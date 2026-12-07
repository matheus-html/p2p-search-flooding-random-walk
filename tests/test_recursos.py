import random
from collections import Counter

import pytest

from p2p.recursos import distribuir_recursos


def donos_por_recurso(recursos):
    contagem = Counter()
    for conjunto in recursos.values():
        contagem.update(conjunto)
    return contagem


def test_cada_no_tem_pelo_menos_um_recurso_e_cada_recurso_tem_as_replicas_pedidas():
    recursos = distribuir_recursos(100, 5, random.Random(1))
    donos = donos_por_recurso(recursos)

    assert len(recursos) == 100
    assert all(len(conjunto) >= 1 for conjunto in recursos.values())
    assert len(donos) == 20
    assert set(donos.values()) == {5}


def test_recurso_unico_da_um_recurso_distinto_a_cada_no():
    recursos = distribuir_recursos(50, 1, random.Random(1))
    donos = donos_por_recurso(recursos)

    assert len(donos) == 50
    assert set(donos.values()) == {1}
    assert all(len(conjunto) == 1 for conjunto in recursos.values())


def test_replicas_que_nao_dividem_o_numero_de_nos_arredondam_o_numero_de_recursos():
    recursos = distribuir_recursos(10, 3, random.Random(1))
    donos = donos_por_recurso(recursos)

    assert len(donos) == 4
    assert set(donos.values()) == {3}
    assert all(len(conjunto) >= 1 for conjunto in recursos.values())
    assert sum(len(conjunto) for conjunto in recursos.values()) == 12


def test_replicas_em_todos_os_nos_espalha_o_mesmo_recurso_por_toda_a_rede():
    recursos = distribuir_recursos(8, 8, random.Random(1))

    assert all(conjunto == frozenset({"r1"}) for conjunto in recursos.values())


def test_numero_de_recursos_explicito_pode_gerar_nos_com_varios_recursos():
    recursos = distribuir_recursos(10, 2, random.Random(1), num_recursos=8)
    donos = donos_por_recurso(recursos)

    assert len(donos) == 8
    assert set(donos.values()) == {2}
    assert all(len(conjunto) >= 1 for conjunto in recursos.values())
    assert sum(len(conjunto) for conjunto in recursos.values()) == 16


@pytest.mark.parametrize(
    "num_nos, replicas, num_recursos", [(10, 2, 4), (10, 0, None), (10, 11, None)]
)
def test_parametros_que_deixariam_nos_sem_recurso_ou_invalidos_sao_rejeitados(
    num_nos, replicas, num_recursos
):
    with pytest.raises(ValueError):
        distribuir_recursos(num_nos, replicas, random.Random(1), num_recursos)


def test_mesma_semente_gera_a_mesma_distribuicao():
    assert distribuir_recursos(60, 4, random.Random(9)) == distribuir_recursos(
        60, 4, random.Random(9)
    )
    assert distribuir_recursos(60, 4, random.Random(9)) != distribuir_recursos(
        60, 4, random.Random(10)
    )
