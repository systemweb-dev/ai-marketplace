#!/usr/bin/env python3
"""Gate de segurança: procura credenciais e dados pessoais antes de commit/push.

Como este repositório é PÚBLICO, nada de segredo (chave de API, token, chave
privada, .env) nem dado pessoal (caminho do home, e-mail do git) pode vazar.

O script escaneia o CONTEÚDO que está prestes a ir para o git e sai com código
!= 0 se achar algo suspeito — bloqueando o commit/push quando chamado por hook.

Modos:
    python3 scripts/scan_secrets.py staged          # conteúdo staged (pre-commit)
    python3 scripts/scan_secrets.py range A..B       # arquivos do range (pre-push)
    python3 scripts/scan_secrets.py paths a b c       # arquivos específicos no disco

Nada pessoal é embutido aqui: o home (`$HOME`) e o e-mail (`git config user.email`)
são lidos em tempo de execução.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

# Extensões/arquivos binários ou irrelevantes que não precisam ser escaneados.
SKIP_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".gz",
    ".woff", ".woff2", ".ttf", ".eot", ".mp4", ".mov", ".lock",
}

# Valores claramente-placeholder que NÃO são segredo real.
PLACEHOLDER = re.compile(
    r"(?i)(example|exemplo|placeholder|your[-_ ]|seu[-_ ]|sample|dummy|fake|"
    r"changeme|redacted|xxx+|\.\.\.|<[^>]+>|\{\{|process\.env|os\.environ|getenv|env\()"
)

# Endereços públicos de terceiros, liberados pelo valor exato: as redes que o Cloudflare publica em
# https://www.cloudflare.com/ips-v4 (a sw-infra-audit precisa delas), um endereço dentro delas e um DNS do Google,
# os dois usados em testes. Outro IP, mesmo dentro dessas redes, continua barrado.
IPS_LIBERADOS = (
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18",
    "108.162.192.0/18", "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17",
    "162.158.0.0/15", "104.16.0.0/13", "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22",
    "172.64.0.9", "8.8.4.4",
)

# Regras de detecção. Cada uma: (rótulo, regex).
RULES: list[tuple[str, re.Pattern]] = [
    ("chave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(gh[posru]_[A-Za-z0-9]{30,}|github_pat_[0-9A-Za-z_]{20,})\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("OpenAI/Anthropic key", re.compile(r"\b(sk|sk-ant)-[A-Za-z0-9_\-]{20,}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b")),
    ("IP público (endereço real de infra)", re.compile(
        r"(?x) \b(?! (?:" + "|".join(map(re.escape, IPS_LIBERADOS)) + r""") (?![\d.]*\d)
          | 10\.                                   # RFC1918 privada
          | 127\.                                  # loopback
          | 0\.                                    # não-roteável
          | 169\.254\.                             # link-local
          | 192\.168\.                             # RFC1918 privada
          | 172\.(?:1[6-9]|2\d|3[01])\.            # RFC1918 privada
          | 255\.                                  # broadcast
          | 192\.0\.2\. | 198\.51\.100\. | 203\.0\.113\.   # RFC5737: docs, uso livre
        )
        (?:\d{1,3}\.){3}\d{1,3}\b
        """)),
    ("caminho /home", re.compile(r"/home/[A-Za-z][A-Za-z0-9._-]*")),
    ("caminho /Users", re.compile(r"/Users/[A-Za-z][A-Za-z0-9._-]*")),
]

# Atribuição genérica de segredo (chave sensível seguida de valor entre aspas).
GENERIC_SECRET = re.compile(
    r"""(?ix)
    \b(pass(word|wd)?|secret|api[_-]?key|access[_-]?token|auth[_-]?token|
       client[_-]?secret|private[_-]?key|db[_-]?pass|token)\b
    \s*[:=]\s*
    (['"])(?P<val>[^'"]{6,})\3
    """
)


DENYLIST = ".scan-denylist"

# Nome curto ou genérico demais para virar regra: casaria com meio repositório.
_GENERICOS = {"default", "prod", "dev", "test", "local", "staging", "homolog",
              "production", "development", "cluster", "docker", "swarm", "main"}


def _contexts_docker() -> list[str]:
    """Nomes dos contexts do docker desta máquina — o nome do cluster costuma ser o do ambiente."""
    try:
        saida = subprocess.run(["docker", "context", "ls", "--format", "{{.Name}}"],
                               capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [l.strip() for l in saida.splitlines() if l.strip()]


def _termos_proibidos() -> list[str]:
    """Vocabulário que é real NESTA organização e não pode chegar ao repositório público.

    Existe porque o gate procurava credencial, IP e caminho do home — e **nome próprio de
    projeto não é nenhum dos três**. Foi assim que codinomes internos de projeto e um host
    interno chegaram ao plugin publicado, em docstring e em fixture de teste, sem ninguém
    ser avisado.

    Duas fontes, as duas FORA do git: os contexts do docker (automático) e um
    `.scan-denylist` opcional, um termo por linha, para codinome de projeto — que nenhuma
    heurística adivinha. A lista mora fora do versionamento de propósito: publicar a lista
    de nomes proibidos é publicar exatamente o que ela protege.
    """
    termos = list(_contexts_docker())
    try:
        with open(DENYLIST, encoding="utf-8") as f:
            termos += [l.strip() for l in f if l.strip() and not l.startswith("#")]
    except OSError:
        pass
    return [t for t in dict.fromkeys(termos)
            if len(t) >= 5 and t.lower() not in _GENERICOS]


def runtime_rules() -> list[tuple[str, re.Pattern]]:
    """Regras que dependem do ambiente (não ficam escritas no arquivo)."""
    extra = []
    home = os.environ.get("HOME", "")
    if home and home not in ("/root", "/home"):
        extra.append(("seu diretório home", re.compile(re.escape(home))))
    try:
        email = subprocess.run(
            ["git", "config", "user.email"], capture_output=True, text=True
        ).stdout.strip()
        if email:
            extra.append(("seu e-mail do git", re.compile(re.escape(email))))
    except OSError:
        pass
    for termo in _termos_proibidos():
        extra.append((f"nome real desta infra ({termo})",
                      re.compile(r"\b" + re.escape(termo) + r"\b", re.I)))
    return extra


def scan_text(text: str, filename: str, extra_rules) -> list[str]:
    findings = []
    for i, line in enumerate(text.splitlines(), 1):
        if "noscan" in line:  # pragma explícito para exentar uma linha (use com cuidado)
            continue
        for label, rx in RULES + extra_rules:
            if rx.search(line):
                findings.append(f"  {filename}:{i}  [{label}]  {line.strip()[:120]}")
        m = GENERIC_SECRET.search(line)
        if m and not PLACEHOLDER.search(m.group("val")):
            findings.append(f"  {filename}:{i}  [segredo atribuído]  {line.strip()[:120]}")
    return findings


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout


def content_staged(path: str) -> str | None:
    out = subprocess.run(["git", "show", f":{path}"], capture_output=True)
    return out.stdout.decode("utf-8", "ignore") if out.returncode == 0 else None


def content_at(rev: str, path: str) -> str | None:
    out = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True)
    return out.stdout.decode("utf-8", "ignore") if out.returncode == 0 else None


def is_scannable(path: str) -> bool:
    return Path(path).suffix.lower() not in SKIP_SUFFIXES


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    mode = sys.argv[1]
    extra = runtime_rules()
    findings: list[str] = []

    if mode == "staged":
        files = git("diff", "--cached", "--name-only", "--diff-filter=ACMR").split()
        for f in files:
            if not is_scannable(f):
                continue
            text = content_staged(f)
            if text:
                findings += scan_text(text, f, extra)

    elif mode == "range" and len(sys.argv) >= 3:
        rng = sys.argv[2]
        head = rng.split("..")[-1] or "HEAD"
        files = git("diff", "--name-only", "--diff-filter=ACMR", rng).split()
        for f in files:
            if not is_scannable(f):
                continue
            text = content_at(head, f)
            if text:
                findings += scan_text(text, f, extra)

    elif mode == "paths":
        for f in sys.argv[2:]:
            if not is_scannable(f) or not Path(f).is_file():
                continue
            findings += scan_text(Path(f).read_text("utf-8", "ignore"), f, extra)

    else:
        print(f"modo inválido: {mode}", file=sys.stderr)
        return 2

    if findings:
        print("\n🚨 GATE DE SEGURANÇA: possível conteúdo sensível detectado\n", file=sys.stderr)
        print("\n".join(findings), file=sys.stderr)
        print(
            "\nRevise os itens acima. Se for falso positivo, ajuste/whiteliste e rode de novo.\n"
            "Para pular intencionalmente (use com MUITO cuidado): git commit --no-verify\n",
            file=sys.stderr,
        )
        return 1

    print("✓ gate de segurança: nada sensível detectado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
