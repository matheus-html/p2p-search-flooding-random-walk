from pathlib import Path

import pytest

from p2p.leitor import carregar_rede
from p2p.validador import (
    ARESTA_PARA_SI_MESMO,
    GRAU_FORA_DOS_LIMITES,
    NO_SEM_RECURSOS,
    REDE_PARTICIONADA,
    RedeInvalida,
    exigir_valida,
    validar,
)
from tests.auxiliares import montar_rede

PASTA_CONFIGS = Path(__file__).resolve().parent.parent / "configs"

ANEL_DE_QUATRO = [("n1", "n2"), ("n2", "n3"), ("n3", "n4"), ("n4", "n1")]


def regras(problemas):
    return {problema.regra for problema in problemas}


def nos_citados(problemas):
    return {problema.mensagem.split()[0] for problema in problemas}


def test_exemplo_do_pdf_e_valido():
    rede = carregar_rede(PASTA_CONFIGS / "exemplo_pdf.yaml")
    assert validar(rede) == []


def test_anel_e_valido():
    rede = montar_rede(4, ANEL_DE_QUATRO, min_vizinhos=2, max_vizinhos=2)
    assert validar(rede) == []


def test_rede_de_um_no_e_valida():
    rede = montar_rede(1, [], min_vizinhos=0, max_vizinhos=0)
    assert validar(rede) == []


def test_detecta_rede_particionada():
    rede = montar_rede(4, [("n1", "n2"), ("n3", "n4")])
    problemas = validar(rede)
    assert regras(problemas) == {REDE_PARTICIONADA}
    assert "n3, n4" in problemas[0].mensagem


def test_detecta_grau_abaixo_do_minimo():
    rede = montar_rede(3, [("n1", "n2"), ("n2", "n3")], min_vizinhos=2, max_vizinhos=2)
    problemas = validar(rede)
    assert regras(problemas) == {GRAU_FORA_DOS_LIMITES}
    assert nos_citados(problemas) == {"n1", "n3"}


def test_detecta_grau_acima_do_maximo():
    arestas = [("n1", f"n{numero}") for numero in range(2, 6)]
    rede = montar_rede(5, arestas, min_vizinhos=1, max_vizinhos=3)
    problemas = validar(rede)
    assert regras(problemas) == {GRAU_FORA_DOS_LIMITES}
    assert nos_citados(problemas) == {"n1"}


def test_detecta_no_sem_recursos_vazio_e_ausente():
    recursos = {"n1": {"r1"}, "n2": set()}
    rede = montar_rede(
        3,
        [("n1", "n2"), ("n2", "n3")],
        recursos=recursos,
        min_vizinhos=1,
        max_vizinhos=2,
    )
    problemas = validar(rede)
    assert regras(problemas) == {NO_SEM_RECURSOS}
    assert nos_citados(problemas) == {"n2", "n3"}


def test_detecta_aresta_para_si_mesmo():
    rede = montar_rede(
        3,
        [("n1", "n2"), ("n2", "n3"), ("n2", "n2")],
        min_vizinhos=1,
        max_vizinhos=2,
    )
    problemas = validar(rede)
    assert regras(problemas) == {ARESTA_PARA_SI_MESMO}
    assert nos_citados(problemas) == {"n2"}


def test_aresta_para_si_mesmo_nao_conta_no_grau():
    rede = montar_rede(2, [("n1", "n2"), ("n1", "n1")])
    assert rede.grau("n1") == 1


def test_aresta_repetida_ou_invertida_conta_uma_vez():
    rede = montar_rede(2, [("n1", "n2"), ("n2", "n1"), ("n1", "n2")])
    assert rede.grau("n1") == 1
    assert rede.grau("n2") == 1
    assert rede.num_arestas == 1


def test_acumula_problemas_de_regras_diferentes():
    recursos = {"n1": {"r1"}, "n2": {"r2"}}
    rede = montar_rede(
        4,
        [("n1", "n2"), ("n1", "n1")],
        recursos=recursos,
        min_vizinhos=1,
        max_vizinhos=2,
    )
    assert regras(validar(rede)) == {
        REDE_PARTICIONADA,
        GRAU_FORA_DOS_LIMITES,
        NO_SEM_RECURSOS,
        ARESTA_PARA_SI_MESMO,
    }


def test_exigir_valida_devolve_a_propria_rede():
    rede = montar_rede(4, ANEL_DE_QUATRO, min_vizinhos=2, max_vizinhos=2)
    assert exigir_valida(rede) is rede


def test_exigir_valida_levanta_com_os_problemas():
    rede = montar_rede(4, [("n1", "n2"), ("n3", "n4")])
    with pytest.raises(RedeInvalida) as excecao:
        exigir_valida(rede)
    assert regras(excecao.value.problemas) == {REDE_PARTICIONADA}
