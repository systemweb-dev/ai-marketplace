---
titulo: sw-study-buddy figuras com visual novo
slug: 2026-12-18-sw-study-buddy-figuras-com-visual-novo
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-study-buddy-figuras-ricas-e-variadas
fatia: 1
---

# sw-study-buddy figuras com visual novo

> Fatia 1 do mapa [2026-12-18-sw-study-buddy-figuras-ricas-e-variadas](../2026-12-18-sw-study-buddy-figuras-ricas-e-variadas/spec.md).

## Objetivo & outcome

As figuras de hoje são caixas cinza com setas, 3 formatos e no máximo 2 por página
[visto: plugins/sw-study-buddy/skills/sw-study-buddy/SKILL.md:146] (foto em `referencias/figuras-hoje.png`). O dono
quer mais figuras e visual de ilustração de livro bom [usuário]. Outcome: os 3 tipos saem no estilo A, "livro
ilustrado" (`referencias/amostra-A-escolhida.png`), com ícone, número do passo, cor por papel e nota curta, e a
página pode ter uma figura por seção.

## Arquitetura

Tudo em `scripts/figura.py`; o build continua chamando `expandir` como hoje
[visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:130]
[visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_ficha.py:169].

O nó aceita texto (formato atual, continua válido) ou objeto:

```html
<figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta","destaque":"Middleware","nos":[
  {"rotulo":"Request","sub":"chega do navegador","icone":"carta","papel":"entrada","nota":"GET /pedidos"},
  {"rotulo":"Middleware","sub":"confere o login","icone":"escudo","papel":"processo","nota":"sem token? 401"},
  "Controller",
  {"rotulo":"Resposta","sub":"volta em JSON","icone":"ok","papel":"saida"}]}'></figure>
```

- `_no(item) -> dict` normaliza texto ou objeto em `{rotulo, sub, icone, papel, nota}`; vale para `nos` (fluxo),
  `camadas` e os textos de `valores` (memória).
- **Fluxo:** sempre vertical. Trilho pontilhado à esquerda com o número do passo num círculo da cor do papel;
  cartão com faixa lateral colorida, ícone num círculo, rótulo em negrito e `sub` menor; `nota` à direita, em até
  2 linhas, ligada por um traço. `destaque` ganha borda grossa da cor do papel. O modo horizontal sai.
- **Memória:** variável como etiqueta com o ícone `etiqueta`; seta curva até o valor; valor como cartão com o
  ícone `caixa`. Valor apontado por 2 ou mais variáveis ganha o selo "N referências".
- **Camadas:** faixa com ícone, rótulo, `sub` e a faixa lateral do papel.
- `ICONES`: cerca de 20 ícones de traço em 24×24, desenhados no próprio arquivo (sem pacote): carta, escudo,
  codigo, ok, erro, banco, caixa, etiqueta, usuario, servidor, relogio, cadeado, nuvem, arquivo, engrenagem,
  fila, raio, chave, olho, lixo.
- `papel` ∈ entrada, processo, saida, dado; sem papel, a cor é a do tema (`--accent`).
- `theme.py` ganha `--r-in`, `--r-proc`, `--r-out` e `--r-dado` no claro e no escuro, ao lado de `--done`
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/theme.py:41]
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/theme.py:55]; a sombra usa o `--shadow` que já existe.
- Regra no SKILL.md: sai "no máximo 2 por página"; entra "uma por conceito que pede, no máximo uma por seção
  `<h3>`". O `references/blocos.md` mostra o formato novo, a lista de ícones e a de papéis.

## Erro

Ícone ou papel desconhecido: aviso no terminal (como os avisos de hoje) e a figura sai sem o ícone ou com a cor
do tema; o build não para. Os erros que já existem (JSON inválido, limites) continuam iguais.

## Testes

Unit em `tests/test_figura.py` (pytest):
- formato antigo (só texto) e novo (objeto) geram SVG com todos os rótulos;
- fluxo: número de cada passo, ícone e cor do papel aparecem; `destaque` muda só aquele cartão;
- memória: selo "2 referências" só no valor compartilhado;
- nota longa quebra em no máximo 2 linhas e cabe no `viewBox`;
- ícone desconhecido vira aviso, não erro;
- os testes de build que já existem continuam verdes.

## Não-objetivos

Ilustração livre (fatia 2), formatos novos (fatia 3), animação (fatia 4), mapa do módulo, biblioteca externa.

## Restrição de simplicidade

Layout fixo por tipo, Python stdlib, sem motor de layout; ícones como strings de path no próprio arquivo.

## Appetite

Meio dia; tamanho M.

## Decisões

- **Estilo A** escolhido entre 3 amostras com o mesmo conteúdo [usuário] (`referencias/amostra-A-escolhida.png`,
  `referencias/amostra-B.png`, `referencias/amostra-C.png`). Descartados B (fonte manuscrita, cansa numa página com
  várias figuras) e C como padrão (a metáfora pode entrar no texto).
- **Fluxo só vertical.** Contexto: cartão com subtítulo e nota não cabe lado a lado no celular. Descartado: manter
  o horizontal para nós curtos (duas caras para o mesmo tipo). Consequência: figura mais alta.
- **Ícones próprios em vez de um pacote** (Lucide e afins): zero dependência e nenhuma licença a anexar.
- **Compatível com o formato atual**: páginas já geradas regeram sem quebrar.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Nenhum texto passa do `viewBox` | teste com nota e rótulo longos |
| Fragmento no formato antigo continua gerando figura | teste com marcador só de texto |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| A largura estimada por caractere (`CHAR_W`) serve para `sub` e `nota` em fonte menor | texto vazando do cartão | teste com rótulo longo e foto no Chrome headless em 390 px |
| `color-mix` com os tokens de papel tem contraste no claro e no escuro | ícone apagado no escuro | foto da mesma figura nos dois temas |

## Decisões da execução

- **Texto longo é cortado com …** (rótulo 26 por linha, `sub` 30, nota 2 linhas de 16), com aviso no terminal: a
  figura cabe em 560 de largura e não encolhe no celular.
- **Ids de `<defs>` numerados por figura**: com id repetido, a primeira figura escondida apagava as setas das outras.
- **Maiúscula pesa 0.8** no cálculo da largura (média medida 0.49–0.59 com a fonte real; sigla chega a 0.96).
- Item que não é texto (`42`) continua valendo, como no formato antigo.
