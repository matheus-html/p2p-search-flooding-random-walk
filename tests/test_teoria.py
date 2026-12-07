import pytest

from p2p.teoria import (
    experimento_flooding_por_rodada,
    experimento_random_walk_regular,
    fator_de_retorno,
    mensagens_previstas_por_rodada,
)


def test_formulas_dos_slides():
    assert [mensagens_previstas_por_rodada(4, k) for k in (1, 2, 3)] == [4, 12, 36]
    assert fator_de_retorno(3) == 2
    assert fator_de_retorno(4) == 1.5
    assert fator_de_retorno(6) == 1.25


def test_flooding_em_grafo_regular_segue_d_vezes_d_menos_1_elevado_a_k_menos_1():
    linhas = experimento_flooding_por_rodada(1000, (3, 4), 3, 10, 1)

    assert len(linhas) == 6
    for linha in linhas:
        assert linha["medido"] <= linha["previsto"] + 1e-9
        assert linha["razao"] >= 0.9
    assert all(l["razao"] == 1 for l in linhas if l["rodada"] == 1)


def test_random_walk_em_grafo_regular_segue_o_fator_de_retorno():
    linhas = experimento_random_walk_regular(500, 5, (3, 4, 6), 600, 1)

    for linha in linhas:
        assert linha["razao_medida"] == pytest.approx(linha["fator_previsto"], rel=0.2)
    razoes = [linha["razao_medida"] for linha in linhas]
    assert razoes == sorted(razoes, reverse=True)
