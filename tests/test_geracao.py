import pytest

from p2p.geracao import gerar_rede
from p2p.topologias import TOPOLOGIAS
from p2p.validador import validar

CONFIGURACOES = [
    ("aleatoria", {"grau_medio": 3}),
    ("aleatoria", {"grau_medio": 4}),
    ("aleatoria", {"grau_medio": 8}),
    ("aleatoria_regular", {"grau": 3}),
    ("aleatoria_regular", {"grau": 4}),
    ("aleatoria_regular", {"grau": 6}),
    ("super_peer", {"fracao_super": 0.05}),
    ("super_peer", {"fracao_super": 0.1}),
    ("grade", {}),
    ("toro", {}),
    ("power_law", {"m": 2}),
    ("small_world", {"p": 0}),
    ("small_world", {"p": 0.1}),
    ("small_world", {"p": 1}),
    ("comunidades", {}),
    ("geometrica", {}),
]


@pytest.mark.parametrize("num_nos", [100, 300])
@pytest.mark.parametrize("topologia, parametros", CONFIGURACOES)
def test_toda_topologia_gerada_passa_no_validador_do_enunciado(
    topologia, parametros, num_nos
):
    rede = gerar_rede(topologia, num_nos, 5, semente=1, **parametros)

    assert validar(rede) == []
    assert rede.num_nos == num_nos
    assert len(rede.recursos) == num_nos


def test_todas_as_topologias_do_registro_estao_cobertas():
    assert {topologia for topologia, _ in CONFIGURACOES} == set(TOPOLOGIAS)


@pytest.mark.parametrize("topologia, parametros", CONFIGURACOES)
def test_limites_declarados_sao_os_graus_minimo_e_maximo_observados(
    topologia, parametros
):
    rede = gerar_rede(topologia, 100, 5, semente=1, **parametros)
    graus = [rede.grau(no) for no in rede.nos]

    assert rede.min_vizinhos == min(graus)
    assert rede.max_vizinhos == max(graus)
    assert rede.min_vizinhos >= 1


def test_nos_usam_o_formato_n1_a_nN_e_recursos_r1_em_diante():
    rede = gerar_rede("toro", 100, 5, semente=1)

    assert rede.nos[0] == "n1"
    assert rede.nos[-1] == "n100"
    assert set().union(*rede.recursos.values()) == {f"r{i}" for i in range(1, 21)}


def test_mesma_semente_gera_a_mesma_rede_completa():
    primeira = gerar_rede("aleatoria", 100, 5, semente=3, grau_medio=4)
    segunda = gerar_rede("aleatoria", 100, 5, semente=3, grau_medio=4)
    outra = gerar_rede("aleatoria", 100, 5, semente=4, grau_medio=4)

    assert primeira.arestas == segunda.arestas
    assert primeira.recursos == segunda.recursos
    assert primeira.arestas != outra.arestas


def test_mudar_as_replicas_nao_altera_a_topologia_com_a_mesma_semente():
    com_cinco = gerar_rede("power_law", 200, 5, semente=7)
    com_dez = gerar_rede("power_law", 200, 10, semente=7)

    assert com_cinco.arestas == com_dez.arestas
    assert com_cinco.recursos != com_dez.recursos


def test_topologia_desconhecida_e_rejeitada():
    with pytest.raises(ValueError, match="topologia desconhecida"):
        gerar_rede("anel_magico", 100, 5, semente=1)


def test_parametro_desconhecido_da_topologia_e_rejeitado():
    with pytest.raises(TypeError):
        gerar_rede("toro", 100, 5, semente=1, grau=4)


def test_numero_de_nos_menor_que_2_e_rejeitado():
    with pytest.raises(ValueError):
        gerar_rede("aleatoria", 1, 1, semente=1)
