#!/usr/bin/env bash
# Testa o fixer da systemweb pelo formatar.sh: as fixtures (antes/depois), a idempotência, que rodar não deixa
# arquivo nenhum no projeto e que, sem o fixer no cache, ele sai com 3. Com arquivos como argumento, mostra o diff
# deles e sai diferente de 0 quando algum está fora do estilo (o checar_regras.py usa esse modo).
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
FORMATAR="$SKILL/scripts/formatar.sh"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/src" "$WORK/sonda"
printf '<?php\n' > "$WORK/sonda/vazio.php"
rc=0; (cd "$WORK/sonda" && bash "$FORMATAR" --conferir -q vazio.php >/dev/null 2>&1) || rc=$?
if [ "$rc" -eq 3 ]; then bash "$FORMATAR" --instalar; fi
if [ "$#" -gt 0 ]; then
    # prefixo numérico: dois arquivos com o mesmo nome (Rotas.php de temas diferentes) não se sobrescrevem
    i=0
    for f in "$@"; do i=$((i + 1)); cp "$f" "$WORK/src/$i-$(basename "$f")"; done
    (cd "$WORK" && bash "$FORMATAR" --conferir 2>/dev/null)
    exit $?
fi
for entrada in "$SKILL"/assets/php-cs-fixer/fixtures/*.in.php; do
    nome="$(basename "$entrada" .in.php)"
    cp "$entrada" "$WORK/src/$nome.php"
done
falhas=0
antes="$(cd "$WORK" && find . | sort)"
(cd "$WORK" && bash "$FORMATAR" -q)
depois="$(cd "$WORK" && find . | sort)"
if [ "$antes" != "$depois" ]; then
    echo "FALHOU: o formatar.sh deixou arquivo no projeto"; diff <(echo "$antes") <(echo "$depois") || true
    falhas=$((falhas + 1))
fi
for entrada in "$SKILL"/assets/php-cs-fixer/fixtures/*.in.php; do
    nome="$(basename "$entrada" .in.php)"
    if ! diff -u "$SKILL/assets/php-cs-fixer/fixtures/$nome.out.php" "$WORK/src/$nome.php"; then
        echo "FALHOU: $nome"; falhas=$((falhas + 1))
    fi
done
if ! (cd "$WORK" && bash "$FORMATAR" --conferir -q); then
    echo "FALHOU: segunda rodada mudou arquivos (não é idempotente)"; falhas=$((falhas + 1))
fi
rc=0; (cd "$WORK" && SW_FIXER_CACHE="$WORK/sem-fixer" bash "$FORMATAR" -q >/dev/null 2>&1) || rc=$?
if [ "$rc" -ne 3 ]; then echo "FALHOU: sem fixer no cache, saiu com $rc em vez de 3"; falhas=$((falhas + 1)); fi
mkdir -p "$WORK/bin" "$WORK/sintaxe"
ln -s "$(command -v dirname)" "$WORK/bin/dirname"
rc=0; (cd "$WORK" && PATH="$WORK/bin" "$(command -v bash)" "$FORMATAR" -q >/dev/null 2>&1) || rc=$?
if [ "$rc" -ne 2 ]; then echo "FALHOU: sem PHP na máquina, saiu com $rc em vez de 2"; falhas=$((falhas + 1)); fi
printf '<?php\nfunction quebrado( {\n' > "$WORK/sintaxe/Quebrado.php"
rc=0; (cd "$WORK/sintaxe" && bash "$FORMATAR" --conferir -q Quebrado.php >/dev/null 2>&1) || rc=$?
if [ $((rc & 4)) -eq 0 ] || [ "$rc" -eq 2 ] || [ "$rc" -eq 3 ]; then
    echo "FALHOU: arquivo com erro de sintaxe saiu com $rc, sem o bit 4 do fixer"; falhas=$((falhas + 1))
fi
[ "$falhas" -eq 0 ] && echo "fixer ok" || { echo "$falhas falha(s)"; exit 1; }
