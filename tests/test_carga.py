import random
from collections import Counter

import pytest

from p2p.carga import gerar_consultas
from p2p.geracao import gerar_rede


def rede_de_teste():
    return gerar_rede("aleatoria", 100, 5, semente=1)


def test_gera_a_quantidade_pedida_sem_buscar_recurso_que_a_origem_possui():
    rede = rede_de_teste()
    consultas = gerar_consultas(rede, 300, random.Random(1))

    assert len(consultas) == 300
    assert all(recurso not in rede.recursos[origem] for origem, recurso in consultas)
    assert all(origem in rede.recursos for origem, _ in consultas)


def test_mesma_semente_gera_as_mesmas_consultas():
    rede = rede_de_teste()

    assert gerar_consultas(rede, 50, random.Random(3)) == gerar_consultas(
        rede, 50, random.Random(3)
    )
    assert gerar_consultas(rede, 50, random.Random(3)) != gerar_consultas(
        rede, 50, random.Random(4)
    )


def test_popularidade_zipf_favorece_os_primeiros_recursos():
    rede = rede_de_teste()
    uniforme = Counter(r for _, r in gerar_consultas(rede, 4000, random.Random(1)))
    zipf = Counter(r for _, r in gerar_consultas(rede, 4000, random.Random(1), 1.2))

    assert zipf["r1"] > 5 * zipf["r20"]
    assert zipf["r1"] > 3 * uniforme["r1"]
    assert max(uniforme.values()) < 2 * min(uniforme.values())


def test_rede_em_que_todos_tem_tudo_e_rejeitada():
    rede = gerar_rede("toro", 100, 100, semente=1)

    with pytest.raises(ValueError):
        gerar_consultas(rede, 10, random.Random(1))
