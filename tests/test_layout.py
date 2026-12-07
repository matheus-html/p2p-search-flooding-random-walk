import pytest

from p2p.geracao import gerar_rede
from p2p.layout import calcular_layout
from tests.auxiliares import ARESTAS_LINHA, montar_rede


def test_layout_cobre_todos_os_nos_dentro_do_quadrado_unitario():
    rede = gerar_rede("aleatoria", 60, 3, semente=1)
    posicoes = calcular_layout(rede)

    assert set(posicoes) == set(rede.nos)
    for x, y in posicoes.values():
        assert 0 <= x <= 1 and 0 <= y <= 1


def test_layout_e_reprodutivel_e_depende_da_semente():
    rede = gerar_rede("aleatoria", 40, 3, semente=1)

    assert calcular_layout(rede, 5) == calcular_layout(rede, 5)
    assert calcular_layout(rede, 5) != calcular_layout(rede, 6)


def test_layout_aproxima_vizinhos_mais_que_nos_distantes():
    rede = montar_rede(4, ARESTAS_LINHA)
    posicoes = calcular_layout(rede)

    def distancia(a, b):
        return ((posicoes[a][0] - posicoes[b][0]) ** 2 + (posicoes[a][1] - posicoes[b][1]) ** 2) ** 0.5

    assert distancia("n1", "n2") < distancia("n1", "n4")


def test_layout_de_rede_com_um_no():
    rede = montar_rede(1, [], min_vizinhos=0)

    assert calcular_layout(rede) == {"n1": (0.5, 0.5)}


@pytest.mark.parametrize("topologia", ["grade", "power_law", "small_world"])
def test_layout_funciona_nas_topologias_do_estudo(topologia):
    rede = gerar_rede(topologia, 64, 2, semente=2)

    assert len(calcular_layout(rede)) == 64
