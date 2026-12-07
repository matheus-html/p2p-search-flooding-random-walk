import math
import random

import pytest

from p2p.carga import gerar_consultas
from p2p.experimentos import (
    ESCALAS,
    TOPOLOGIAS_DO_ESTUDO,
    Medicao,
    aleatorio_de,
    avaliar,
    diametro,
    experimento_informed,
    experimento_replicacao,
    experimento_tamanho,
    experimento_topologias,
    experimento_distribuicao,
    ALGORITMOS_DO_ESTUDO,
    menor_ttl_para,
    percentil,
    proximo_ttl,
    resumir,
    salvar_csv,
    semente_derivada,
    varrer_ttl,
)
from p2p.geracao import gerar_rede
from tests.auxiliares import ARESTAS_LINHA, escala_minima, montar_rede


def medicao(encontrado, mensagens, nos=3, rodadas=2, por_cache=False):
    return Medicao(encontrado, mensagens, mensagens, nos, rodadas, por_cache)


def test_resumir_calcula_medias_e_taxa_de_sucesso():
    resumo = resumir(
        [medicao(True, 10), medicao(True, 20, por_cache=True), medicao(False, 30)]
    )

    assert resumo["buscas"] == 3
    assert resumo["sucesso"] == pytest.approx(2 / 3)
    assert resumo["mensagens_media"] == pytest.approx(20)
    assert resumo["mensagens_media_sucesso"] == pytest.approx(15)
    assert resumo["mensagens_desvio"] == pytest.approx(10)
    assert resumo["mensagens_ic95"] == pytest.approx(1.96 * 10 / math.sqrt(3))
    assert resumo["respostas_por_cache"] == pytest.approx(0.5)
    assert resumo["mensagens_mediana"] == pytest.approx(20)
    assert resumo["mensagens_p95"] == pytest.approx(29)
    assert resumo["mensagens_p99"] == pytest.approx(29.8)
    assert resumo["mensagens_max"] == 30


def test_percentil_interpola_linearmente():
    assert percentil([1, 2, 3, 4], 50) == pytest.approx(2.5)
    assert percentil([5], 99) == 5
    assert percentil([1, 2, 3, 4], 0) == 1
    assert percentil([1, 2, 3, 4], 100) == 4


def test_proximo_ttl_soma_um_e_depois_cresce_geometricamente():
    assert proximo_ttl(3, 1.25) == 4
    assert proximo_ttl(8, 1.25) == 10
    assert proximo_ttl(100, 1.5) == 150


def test_resumir_sem_sucesso_deixa_medias_de_sucesso_indefinidas():
    resumo = resumir([medicao(False, 5), medicao(False, 7)])

    assert resumo["sucesso"] == 0
    assert math.isnan(resumo["mensagens_media_sucesso"])
    assert math.isnan(resumo["respostas_por_cache"])


def test_menor_ttl_para_escolhe_o_menor_ttl_que_atinge_o_alvo():
    linhas = [
        {"ttl": 4, "sucesso": 0.96},
        {"ttl": 1, "sucesso": 0.2},
        {"ttl": 2, "sucesso": 0.95},
        {"ttl": 8, "sucesso": 1.0},
    ]

    assert menor_ttl_para(linhas)["ttl"] == 2
    assert menor_ttl_para(linhas, 0.99)["ttl"] == 8
    assert menor_ttl_para([{"ttl": 1, "sucesso": 0.5}]) is None


def test_avaliar_na_linha_conta_mensagens_e_sucesso():
    rede = montar_rede(4, ARESTAS_LINHA)
    medicoes = avaliar(rede, "flooding", 3, [("n1", "r4"), ("n1", "r2")], random.Random(1))

    assert [m.encontrado for m in medicoes] == [True, True]
    assert medicoes[0].mensagens == 6
    assert medicoes[1].mensagens == 2


def test_avaliar_informed_no_primeiro_pedido_equivale_ao_cego():
    rede = gerar_rede("aleatoria", 100, 5, semente=2)
    consultas = gerar_consultas(rede, 1, random.Random(1))
    for base in ("flooding", "random_walk"):
        cego = avaliar(rede, base, 30, consultas, random.Random(7))
        informado = avaliar(rede, f"informed_{base}", 30, consultas, random.Random(7))
        assert cego == informado


def test_avaliar_informed_flooding_aquecido_responde_pelo_cache():
    rede = montar_rede(4, ARESTAS_LINHA)
    medicoes = avaliar(
        rede, "informed_flooding", 5, [("n1", "r4"), ("n1", "r4")], random.Random(1)
    )

    assert medicoes[1].mensagens == 0
    assert medicoes[1].por_cache


def test_varredura_do_flooding_cresce_ate_saturar_e_nao_perde_sucesso():
    rede = gerar_rede("toro", 100, 3, semente=1)
    consultas = gerar_consultas(rede, 40, random.Random(1))
    linhas = varrer_ttl(rede, "flooding", consultas, 1, "t")
    ttls = [linha["ttl"] for linha in linhas]
    taxas = [linha["sucesso"] for linha in linhas]

    assert ttls[:8] == [1, 2, 3, 4, 5, 6, 7, 8][: len(ttls[:8])]
    assert ttls == sorted(set(ttls))
    assert taxas == sorted(taxas)
    assert taxas[-1] >= 0.99
    assert taxas[-2] >= 0.99


def test_varredura_do_random_walk_para_no_teto_quando_nao_satura():
    rede = gerar_rede("small_world", 40, 1, semente=1, p=0, k=2)
    consultas = gerar_consultas(rede, 10, random.Random(1))
    linhas = varrer_ttl(rede, "random_walk", consultas, 1, "t")

    assert linhas[0]["ttl"] == 10
    assert linhas[-1]["ttl"] <= 20 * 40
    assert all(a["ttl"] < b["ttl"] for a, b in zip(linhas, linhas[1:]))


def test_varredura_e_reprodutivel_com_a_mesma_semente():
    rede = gerar_rede("aleatoria", 100, 5, semente=1)
    consultas = gerar_consultas(rede, 20, random.Random(1))

    primeira = varrer_ttl(rede, "random_walk", consultas, 5, "x")
    segunda = varrer_ttl(rede, "random_walk", consultas, 5, "x")

    assert primeira == segunda


def test_aleatorios_derivados_sao_estaveis_e_distintos():
    assert aleatorio_de(1, "a").random() == aleatorio_de(1, "a").random()
    assert aleatorio_de(1, "a").random() != aleatorio_de(1, "b").random()
    assert semente_derivada(1, "a") == semente_derivada(1, "a")
    assert semente_derivada(1, "a") != semente_derivada(2, "a")


def test_diametro_da_linha_e_do_anel():
    assert diametro(montar_rede(4, ARESTAS_LINHA)) == 3
    assert diametro(gerar_rede("small_world", 20, 2, semente=1, p=0, k=2)) == 10


def test_escalas_declaram_todos_os_campos_e_o_estudo_cobre_16_topologias():
    assert set(ESCALAS) == {"rapido", "completo", "extenso"}
    assert len(TOPOLOGIAS_DO_ESTUDO) == 16
    assert len({config.nome for config in TOPOLOGIAS_DO_ESTUDO}) == 16


def test_experimento_topologias_cobre_as_16_topologias_com_varredura_adaptativa():
    escala = escala_minima()
    linhas = experimento_topologias(escala, 1)

    assert {linha["topologia"] for linha in linhas} == {c.nome for c in TOPOLOGIAS_DO_ESTUDO}
    assert {linha["algoritmo"] for linha in linhas} == {"flooding", "random_walk"}
    assert all(linha["diametro"] >= 1 for linha in linhas)
    assert all("mensagens_p99" in linha for linha in linhas)
    assert linhas == experimento_topologias(escala, 1)


def test_experimentos_de_tamanho_e_replicacao_cobrem_o_subconjunto():
    escala = escala_minima()
    tamanho = experimento_tamanho(escala, 1)
    replicacao = experimento_replicacao(escala, 1)

    assert {linha["num_nos"] for linha in tamanho} == {60, 100}
    assert {linha["replicas"] for linha in tamanho} == {1}
    assert {linha["algoritmo"] for linha in tamanho} == set(ALGORITMOS_DO_ESTUDO)
    assert {linha["algoritmo"] for linha in replicacao} == set(ALGORITMOS_DO_ESTUDO)
    informadas = [l for l in tamanho if l["algoritmo"].startswith("informed_")]
    assert len(informadas) == 4 * 2 * 2
    assert {linha["replicas"] for linha in replicacao} == {1, 3}
    assert len({linha["topologia"] for linha in tamanho}) == 4
    assert len({linha["topologia"] for linha in replicacao}) == 4


def test_experimento_distribuicao_junta_realizacoes_no_ttl_escolhido():
    escala = escala_minima()
    topologias = experimento_topologias(escala, 1)
    linhas = experimento_distribuicao(escala, 1, topologias)

    assert len(linhas) == 16 * 4
    assert {(l["topologia"], l["algoritmo"]) for l in linhas} == {
        (c.nome, a) for c in TOPOLOGIAS_DO_ESTUDO for a in ALGORITMOS_DO_ESTUDO
    }
    for linha in linhas:
        assert linha["buscas"] == escala.realizacoes * escala.consultas_por_realizacao
        assert linha["mensagens_mediana"] <= linha["mensagens_p95"] <= linha["mensagens_p99"] <= linha["mensagens_max"]
    por_topologia = {}
    for linha in linhas:
        por_topologia.setdefault(linha["topologia"], {})[linha["algoritmo"]] = linha
    for algoritmos in por_topologia.values():
        assert algoritmos["informed_flooding"]["ttl"] == algoritmos["flooding"]["ttl"]
        assert algoritmos["informed_random_walk"]["ttl"] == algoritmos["random_walk"]["ttl"]


def test_experimento_informed_gera_janelas_para_os_quatro_algoritmos():
    escala = escala_minima()
    linhas = experimento_informed(escala, 1, experimento_topologias(escala, 1))

    assert len(linhas) == 4 * 2 * 2 * 4
    assert {linha["algoritmo"] for linha in linhas} == {
        "flooding",
        "informed_flooding",
        "random_walk",
        "informed_random_walk",
    }
    assert {linha["janela"] for linha in linhas} == {1, 2, 3, 4}
    assert all(linha["buscas"] == 6 for linha in linhas)
    cegas = [l for l in linhas if not l["algoritmo"].startswith("informed_")]
    assert all(l["respostas_por_cache"] == 0 or math.isnan(l["respostas_por_cache"]) for l in cegas)


def test_salvar_csv_grava_cabecalho_e_linhas(tmp_path):
    caminho = tmp_path / "pasta" / "dados.csv"
    salvar_csv([{"a": 1, "b": 2}, {"a": 3, "b": 4}], caminho)

    assert caminho.read_text(encoding="utf-8").splitlines() == ["a,b", "1,2", "3,4"]