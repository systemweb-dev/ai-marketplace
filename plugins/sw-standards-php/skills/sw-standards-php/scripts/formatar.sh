#!/usr/bin/env bash
# Formata PHP no estilo da systemweb com o php-cs-fixer do cache da máquina e a config da skill.
# Roda da raiz do projeto. Nada de formatação fica no projeto: a config vem da skill e o cache do fixer é desligado.
#   formatar.sh [arquivos]             formata (sem arquivos: o projeto inteiro)
#   formatar.sh --conferir [arquivos]  só mostra o diff; sai 8 quando há o que formatar
#   formatar.sh --instalar             instala o fixer no cache (só com a aprovação do usuário)
# Saída: 0 ok · 8 há o que formatar · 3 fixer fora do cache · 2 falta PHP (ou composer, no --instalar).
# Os outros códigos são do php-cs-fixer: com o bit 4 (4, 12...) há arquivo com erro de sintaxe; 16, 32 e 64 são
# erro de config ou exceção.
set -uo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
CACHE="${SW_FIXER_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/sw-standards-php/php-cs-fixer}"
FIXER="$CACHE/vendor/bin/php-cs-fixer"
CONFIG="$SKILL/assets/php-cs-fixer/config.php"

if [ "${1:-}" = "--instalar" ]; then
    command -v php >/dev/null || { echo "falta o PHP na máquina"; exit 2; }
    command -v composer >/dev/null || { echo "falta o composer na máquina"; exit 2; }
    mkdir -p "$CACHE" && cd "$CACHE" || exit 2
    [ -f composer.json ] || composer init -n --name=sw/fixer-cache >/dev/null
    if ! composer require -n --dev -q "friendsofphp/php-cs-fixer:^3.95"; then
        echo "o composer não conseguiu instalar o fixer (rede ou permissão); nada foi gravado no projeto"
        exit 1
    fi
    echo "fixer instalado em $CACHE"
    exit 0
fi

command -v php >/dev/null || { echo "falta o PHP na máquina"; exit 2; }

if [ ! -x "$FIXER" ]; then
    echo "fixer não instalado: rode formatar.sh --instalar, com a aprovação do usuário"
    exit 3
fi

modo=(fix)
if [ "${1:-}" = "--conferir" ]; then
    shift
    modo=(fix --dry-run --diff)
fi
exec "$FIXER" "${modo[@]}" --config="$CONFIG" --using-cache=no "$@"
