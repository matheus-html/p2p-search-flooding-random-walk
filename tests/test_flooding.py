from pathlib import Path

import pytest

from p2p.flooding import flooding
from p2p.leitor import carregar_rede
from p2p.mensagem import CONSULTA
from tests.auxiliares import ARESTAS_LINHA, distancias_a_partir_de, montar_rede, trilha

PASTA_CONFIGS = Path(__file__).resolve().parent.parent / "configs"


def test_origem_com_o_recurso_nao_envia_nada():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = flooding(rede, "n1", "r1", 3)
    assert resultado.encontrado
    assert resultado.dono == "n1"
    assert resultado.mensagens_total == 0
    assert resultado.nos_envolvidos == frozenset({"n1"})
    assert resultado.rodadas == 0


def test_linha_com_dono_a_dois_saltos():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = flooding(rede, "n1", "r3", 3, query_id="q")
    assert resultado.encontrado
    assert resultado.dono == "n3"
    assert trilha(resultado) == [
        [("n1", "n2", "consulta")],
        [("n2", "n3", "consulta")],
        [("n3", "n2", "hit")],
        [("n2", "n1", "hit")],
    ]
    assert resultado.mensagens_consulta == 2
    assert resultado.mensagens_hit == 2
    assert resultado.mensagens_total == 4
    assert resultado.nos_envolvidos == frozenset({"n1", "n2", "n3"})
    assert resultado.caminho_hit == ["n3", "n2", "n1"]


def test_dono_para_de_encaminhar():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = flooding(rede, "n1", "r3", 5)
    assert not any(
        mensagem.tipo == CONSULTA and mensagem.remetente == "n3"
        for mensagem in resultado.mensagens
    )
    assert "n4" not in resultado.nos_envolvidos


def test_nao_reenvia_ao_remetente():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = flooding(rede, "n1", "r4", 3)
    enviadas = {item for rodada in trilha(resultado) for item in rodada}
    assert ("n2", "n1", "consulta") not in enviadas
    assert ("n3", "n2", "consulta") not in enviadas


def test_ttl_insuficiente_termina_sem_encontrar():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = flooding(rede, "n1", "r4", 2)
    assert not resultado.encontrado
    assert resultado.dono is None
    assert resultado.caminho_hit == []
    assert resultado.mensagens_consulta == 2
    assert resultado.mensagens_hit == 0
    assert resultado.nos_envolvidos == frozenset({"n1", "n2", "n3"})
    assert resultado.rodadas == 2


def test_ttl_no_limite_encontra():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = flooding(rede, "n1", "r4", 3)
    assert resultado.encontrado
    assert resultado.mensagens_consulta == 3
    assert resultado.mensagens_hit == 3
    assert resultado.rodadas == 6


def test_duplicatas_contam_como_mensagem():
    rede = montar_rede(3, [("n1", "n2"), ("n1", "n3"), ("n2", "n3")])
    resultado = flooding(rede, "n1", "inexistente", 2)
    assert resultado.mensagens_consulta == 4
    assert resultado.mensagens_hit == 0
    assert resultado.nos_envolvidos == frozenset({"n1", "n2", "n3"})
    segunda_rodada = trilha(resultado)[1]
    assert ("n2", "n3", "consulta") in segunda_rodada
    assert ("n3", "n2", "consulta") in segunda_rodada


def test_ciclo_de_quatro_atinge_o_limite_de_consultas():
    arestas = [("n1", "n2"), ("n2", "n3"), ("n3", "n4"), ("n4", "n1")]
    rede = montar_rede(4, arestas)
    resultado = flooding(rede, "n1", "inexistente", 5)
    assert resultado.mensagens_consulta == 2 * rede.num_arestas - rede.num_nos + 1
    assert resultado.nos_envolvidos == frozenset(rede.nos)


@pytest.mark.parametrize("ttl", [1, 2, 3, 4, 6, 12])
def test_propriedades_no_exemplo_de_doze_nos(ttl):
    rede = carregar_rede(PASTA_CONFIGS / "exemplo_pdf.yaml")
    limite_de_consultas = 2 * rede.num_arestas - rede.num_nos + 1
    recursos = sorted({r for conjunto in rede.recursos.values() for r in conjunto})
    for origem in rede.nos:
        distancias = distancias_a_partir_de(rede, origem)
        for recurso in recursos:
            donos = [no for no in rede.nos if recurso in rede.recursos[no]]
            mais_proximo = min(distancias[dono] for dono in donos)
            resultado = flooding(rede, origem, recurso, ttl)
            assert resultado.encontrado == (mais_proximo <= ttl)
            assert resultado.mensagens_consulta <= limite_de_consultas
            assert origem in resultado.nos_envolvidos
            assert resultado.num_nos_envolvidos <= rede.num_nos
            for mensagem in resultado.mensagens:
                if mensagem.tipo == CONSULTA:
                    assert mensagem.ttl >= 1
                    assert mensagem.ttl + mensagem.saltos == ttl
            if resultado.encontrado:
                assert resultado.dono in donos
                assert resultado.rodadas == 2 * mais_proximo
                assert len(resultado.caminho_hit) == mais_proximo + 1
                assert resultado.caminho_hit[-1] == origem
            else:
                assert resultado.mensagens_hit == 0


def test_resultado_e_deterministico():
    rede = carregar_rede(PASTA_CONFIGS / "exemplo_pdf.yaml")
    primeiro = flooding(rede, "n1", "r19", 6, query_id="q")
    segundo = flooding(rede, "n1", "r19", 6, query_id="q")
    assert primeiro.mensagens_por_rodada == segundo.mensagens_por_rodada


def test_query_id_gerado_e_unico():
    rede = montar_rede(4, ARESTAS_LINHA)
    assert flooding(rede, "n1", "r3", 3).query_id != flooding(rede, "n1", "r3", 3).query_id


@pytest.mark.parametrize("origem, ttl", [("n9", 3), ("n1", 0), ("n1", -2), ("n1", "3"), ("n1", True)])
def test_parametros_invalidos(origem, ttl):
    rede = montar_rede(4, ARESTAS_LINHA)
    with pytest.raises(ValueError):
        flooding(rede, origem, "r3", ttl)
