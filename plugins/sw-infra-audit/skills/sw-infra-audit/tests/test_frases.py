# tests/test_frases.py
"""A frase grande sai dos dados: singular, plural e o caso sem medida."""
import pytest

from lib import frases


@pytest.mark.parametrize("obtida, esperada", [
    (frases.inicio(None, 0), "Sem nota nesta rodada."),
    (frases.inicio(None, 3), "Sem nota nesta rodada, com três coisas para fazer agora."),
    (frases.inicio({"base": 5, "online": 5}, 1), "Tudo no ar, com uma coisa para fazer agora."),
    (frases.inicio({"base": 5, "online": 3}, 0), "2 serviços fora do ar."),
    (frases.inicio({"base": 5, "online": 4, "limites": {"parciais": 1}}, 0), "Quase tudo no ar."),
    (frases.inicio({"base": 5, "online": 5, "com_alerta": 2}, 0), "Tudo no ar, com alertas para acompanhar."),
    (frases.fazer(0, 0), "Nada a fazer nesta rodada."),
    (frases.fazer(0, 4), "Nada urgente. O resto pode esperar."),
    (frases.fazer(1, 0), "Uma coisa agora."),
    (frases.fazer(12, 4), "12 coisas agora. O resto pode esperar."),
    (frases.sistemas({}), "Nenhum sistema foi medido."),
    (frases.sistemas({"ok": 4}), "Sim. Todos no ar."),
    (frases.sistemas({"ok": 4, "warn": 1}), "Quase tudo. 1 sistema pede atenção."),
    (frases.sistemas({"crit": 2}), "2 sistemas estão fora do ar."),
    (frases.maquinas([{"nome": "a"}]), "O uso das máquinas não foi medido."),
    (frases.maquinas([{"nome": "a", "cpu": 20}]), "Nenhuma. Todas têm folga."),
    (frases.maquinas([{"nome": "a", "cpu": 20}, {"nome": "b"}]), "Nenhuma das medidas. 1 não foi medida."),
    (frases.maquinas([{"nome": "a", "disco": 84}]), "Nenhuma cheia. A maior é a, em 84% do disco."),
    (frases.maquinas([{"nome": "a", "cpu": 20}], 2), "2 máquinas estão fora do ar."),
    (frases.maquinas([{"nome": "a", "disco": 93}, {"nome": "b", "cpu": 10}]), "Uma: a, em 93% do disco."),
    (frases.maquinas([{"nome": "a", "disco": 86}, {"nome": "b", "memoria": 91}]), "Duas. A pior é b, em 91% da memória."),
    (frases.sites(None, 0, 0), "Os acessos não foram medidos."),
    (frases.sites(99, 0, 1), "1 endereço está fora do ar."),
    (frases.sites(99, 2, 0), "2 certificados vencem em breve."),
    (frases.dados(1, 2, 9, 0), "1 fila está parada."),
    (frases.dados(0, 0, 9, 0), "As filas estão andando."),
    (frases.cair([], True), "Nenhum ponto único de falha apontado."),
    (frases.seguranca(1, 3, True), "1 falha grave para corrigir."),
    (frases.seguranca(0, 1, True), "Nada grave. 1 cuidado a tomar."),
    (frases.seguranca(0, 0, True), "Nenhuma falha encontrada."),
    (frases.sistemas({"ok": 4}, parcial=True), "No que foi lido, todos no ar."),
    (frases.inicio({"base": 5, "online": 5}, 0, parcial=True), "Tudo no ar no que foi lido."),
    (frases.ferramentas(0, 0), "Nenhuma ferramenta respondeu."),
    (frases.registro(4, 1), "1 risco aceito venceu."),
])
def test_frase(obtida, esperada):
    assert obtida == esperada


@pytest.mark.parametrize("argumentos, esperado", [
    (({"agora", "depois"},), "agir"), ((set(), True), "agir"), (({"depois"},), "atencao"),
    ((set(), False, True), "atencao"), ((set(),), "ok"), ((set(), False, False, False), "sem_medida")])
def test_estado_vale_o_primeiro_que_casar(argumentos, esperado):
    assert frases.estado(*argumentos) == esperado
