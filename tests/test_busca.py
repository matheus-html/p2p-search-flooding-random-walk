import random

import pytest

from p2p.busca import ALGORITMOS, executar_busca
from p2p.cache import criar_caches
from tests.auxiliares import ARESTAS_LINHA, montar_rede


def rede_linha():
    return montar_rede(4, ARESTAS_LINHA)


def test_lista_de_algoritmos_segue_os_nomes_do_enunciado():
    assert ALGORITMOS == (
        "flooding",
        "informed_flooding",
        "random_walk",
        "informed_random_walk",
    )


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_cada_algoritmo_devolve_seu_proprio_nome(algoritmo):
    rede = rede_linha()
    resultado = executar_busca(
        rede, criar_caches(rede), "n1", "r4", 10, algoritmo, random.Random(1)
    )

    assert resultado.algoritmo == algoritmo
    assert resultado.origem == "n1"
    assert resultado.recurso == "r4"


def test_algoritmo_desconhecido_e_rejeitado():
    rede = rede_linha()
    with pytest.raises(ValueError, match="algoritmo desconhecido"):
        executar_busca(rede, criar_caches(rede), "n1", "r4", 3, "gossip")


@pytest.mark.parametrize("algoritmo", ["informed_flooding", "informed_random_walk"])
def test_variante_informada_sem_caches_e_rejeitada(algoritmo):
    rede = rede_linha()
    with pytest.raises(ValueError, match="exige caches"):
        executar_busca(rede, None, "n1", "r4", 3, algoritmo)


@pytest.mark.parametrize("algoritmo", ["flooding", "random_walk"])
def test_variante_cega_nao_usa_nem_altera_os_caches(algoritmo):
    rede = rede_linha()
    caches = criar_caches(rede)
    resultado = executar_busca(
        rede, caches, "n1", "r4", 10, algoritmo, random.Random(1)
    )

    assert resultado.encontrado
    assert all(not conteudo for conteudo in caches.values())


def test_variante_cega_funciona_sem_caches():
    rede = rede_linha()
    resultado = executar_busca(rede, None, "n1", "r4", 10, "flooding")

    assert resultado.encontrado
    assert resultado.algoritmo == "flooding"


def test_variante_informada_alimenta_os_caches():
    rede = rede_linha()
    caches = criar_caches(rede)
    executar_busca(rede, caches, "n1", "r4", 10, "informed_flooding")

    assert caches["n1"] == {"r4": "n4"}
