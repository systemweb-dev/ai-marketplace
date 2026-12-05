#!/usr/bin/env bash
# grava a demo do fixture e confere as restrições do spec
set -euo pipefail
SK=$(cd "$(dirname "$0")/.." && pwd)
PY=~/.cache/sw-screencast/venv/bin/python
PROJ=$(mktemp -d)
cp -r "$SK/tests/app-fixture" "$PROJ/app"
PORTA=$($PY -c "import socket;s=socket.socket();s.bind(('127.0.0.1',0));print(s.getsockname()[1])")
$PY -m http.server "$PORTA" --bind 127.0.0.1 --directory "$PROJ/app" >/dev/null 2>&1 & SRV=$!
trap 'kill $SRV 2>/dev/null; rm -rf "$PROJ"' EXIT
sleep 1
printf 'DEMO_USER=demo@exemplo.com\nDEMO_PASS=demo123\n' > "$PROJ/.env"
$PY "$SK/scripts/screencast.py" preparar --raiz "$PROJ" >/dev/null
cat > "$PROJ/docs/demos/config.yml" <<EOF
alvo:
  url: http://127.0.0.1:$PORTA
  login: { url: "/login.html", campos: { usuario: "#email", senha: "#senha", entrar: "button[type=submit]" }, usuario_env: DEMO_USER, senha_env: DEMO_PASS }
voz: { motor: fake }
EOF
D="$PROJ/$($PY "$SK/scripts/screencast.py" pasta --raiz "$PROJ" --tipo funcionalidade --modulo clientes --slug cadastro)"
cat > "$D/roteiro.yml" <<'EOF'
titulo: Cadastro de cliente
mascarar: [".cpf"]
passos:
  - { fala: "Abrimos o menu Clientes para ver o cadastro.", acao: { clicar: "#menu-clientes" } }
  - { fala: "Digitamos o nome do cliente.", acao: { preencher: { "#nome": "Padaria {{rodada}}" } } }
  - { fala: "Salvamos.", acao: { clicar: "#salvar" } }
EOF
falha() { echo "FALHOU: $*"; exit 1; }
$PY "$SK/scripts/screencast.py" ensaiar --raiz "$PROJ" --roteiro "$D/roteiro.yml" || falha "ensaio"
# 9. storyboard: PNG de 1600 px, ritmo e vozes em cache
$PY "$SK/scripts/screencast.py" storyboard --raiz "$PROJ" --roteiro "$D/roteiro.yml" >/dev/null || falha "storyboard"
[ -s "$D/storyboard-01.png" ] && [ -s "$D/ritmo.json" ] || falha "storyboard sem png ou ritmo"
[ "$($PY -c "import struct;print(struct.unpack('>I',open('$D/storyboard-01.png','rb').read()[16:20])[0])")" = "1600" ] || falha "storyboard sem 1600 px"
NVOZ=$(ls "$D/.vozes" | wc -l)
$PY "$SK/scripts/screencast.py" gravar --raiz "$PROJ" --roteiro "$D/roteiro.yml" --teste-flash --manter-tmp >/dev/null || falha "gravar"
# 10. gravado = aprovado: o gravar não gera voz nova; nada do home no storyboard
[ "$(ls "$D/.vozes" | wc -l)" = "$NVOZ" ] && [ -z "$(find "$D/.vozes" -newer "$D/ritmo.json")" ] || falha "gravar gerou voz nova"
if grep -rlE '/(home|Users)/' "$D/.vozes" "$D/ritmo.json" "$D"/storyboard-*.png >/dev/null; then falha "caminho do home no storyboard"; fi

# 1. faixas
F=$(ffprobe -v error -show_entries stream=codec_name -of csv=p=0 "$D/demo.mp4" | sort | tr '\n' ' ')
[ "$F" = "aac h264 mov_text " ] || falha "faixas: $F"
# 2. duração = soma de max(ação, fala) de cada passo (fim - início) ± 0,5 s
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$D/demo.mp4")
ESP=$($PY -c "import json;t=json.load(open('$D/.tmp/tempos.json'));print(sum(p['fim_ms']-p['inicio_ms'] for p in t['passos'])/1000)")
$PY -c "import sys;sys.exit(0 if abs($DUR-$ESP)<=0.5 else 1)" || falha "duracao $DUR vs $ESP"
# 3. sincronia < 200 ms
ERR=$($PY "$SK/tests/sincronia.py" "$D/demo.mp4" "$D/demo.vtt")
$PY -c "import sys;sys.exit(0 if $ERR<0.2 else 1)" || falha "sincronia $ERR s"
# 4. legenda em file://
[ "$(node "$SK/tests/checa_legenda.mjs" "$D/guia.html")" -ge 1 ] || falha "legenda em file://"
# 5. sem caminho absoluto na pasta da demo
! grep -rIl "$PROJ" "$D" --exclude-dir=.tmp || falha "caminho absoluto na demo"
# 8. sessão do login salva de verdade (fixture servido por HTTP grava localStorage)
grep -q '"logado"' "$PROJ/docs/demos/.auth/127.0.0.1.json" || falha "sessao sem o localStorage do login"
# 7. página na tela inteira e vídeo final em 1920x1080
$PY -c "import json,sys;t=json.load(open('$D/.tmp/tela.json'));sys.exit(0 if t['client_width']==t['largura']==1920 else 1)" || falha "pagina cortada"
[ "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$D/demo.mp4")" = "1920,1080" ] || falha "resolucao do mp4"
# 6. remontar sem regravar (o gravar acima usou --manter-tmp)
$PY "$SK/scripts/screencast.py" montar --raiz "$PROJ" --roteiro "$D/roteiro.yml" >/dev/null || falha "montar a partir de .tmp"
for f in guia.pdf demo.vtt passos/01.png passos/03.png; do [ -s "$D/$f" ] || falha "falta $f"; done
[ -f "$PROJ/docs/demos/index.html" ] || falha "falta index.html"
# 11. manifesto e galeria por categoria
$PY -c "import json,sys;d=json.load(open('$PROJ/docs/demos/demos.json'));sys.exit(0 if d[0]['caminho']=='funcionalidades/clientes/cadastro' and d[0]['tipo']=='funcionalidade' else 1)" || falha "demos.json"
grep -q 'funcionalidades/clientes/cadastro/guia.html' "$PROJ/docs/demos/index.html" || falha "galeria sem a categoria"
echo "smoke ok (duracao ${DUR}s, sincronia ${ERR}s)"
