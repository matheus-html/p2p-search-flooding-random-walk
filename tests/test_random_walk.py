import random
from pathlib import Path

import pytest

from p2p.leitor import carregar_rede
from p2p.mensagem import CONSULTA
from p2p.random_walk import random_walk
from tests.auxiliares import ARESTAS_LINHA, AleatorioRoteirizado, montar_rede, trilha

PASTA_CONFIGS = Path(__file__).resolve().parent.parent / "configs"


def test_origem_com_o_recurso_nao_sorteia_nada():
    rede = montar_rede(4, ARESTAS_LINHA)
    aleatorio = AleatorioRoteirizado([])
    resultado = random_walk(rede, "n1", "r1", 5, aleatorio)
    assert resultado.encontrado
    assert resultado.mensagens_total == 0
    assert aleatorio.opcoes_oferecidas == []


def test_caminhante_ate_o_dono():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = random_walk(rede, "n1", "r3", 5, AleatorioRoteirizado(["n2", "n3"]))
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
    assert resultado.nos_envolvidos == frozenset({"n1", "n2", "n3"})
    assert resultado.caminho_hit == ["n3", "n2", "n1"]


def test_pode_voltar_ao_remetente_e_sorteia_entre_todos_os_vizinhos():
    rede = montar_rede(4, ARESTAS_LINHA)
    aleatorio = AleatorioRoteirizado(["n2", "n1", "n2", "n3"])
    resultado = random_walk(rede, "n1", "r3", 5, aleatorio)
    assert aleatorio.opcoes_oferecidas == [
        ("n2",),
        ("n1", "n3"),
        ("n2",),
        ("n1", "n3"),
    ]
    assert resultado.encontrado
    assert resultado.mensagens_consulta == 4
    assert resultado.mensagens_hit == 2
    assert resultado.caminho_hit == ["n3", "n2", "n1"]
    assert resultado.nos_envolvidos == frozenset({"n1", "n2", "n3"})


def test_ttl_esgotado_termina_sem_encontrar():
    rede = montar_rede(4, ARESTAS_LINHA)
    aleatorio = AleatorioRoteirizado(["n2", "n3"])
    resultado = random_walk(rede, "n1", "r4", 2, aleatorio)
    assert not resultado.encontrado
    assert resultado.dono is None
    assert resultado.caminho_hit == []
    assert resultado.mensagens_consulta == 2
    assert resultado.mensagens_hit == 0
    assert resultado.nos_envolvidos == frozenset({"n1", "n2", "n3"})
    assert aleatorio.escolhas == []


def test_ttl_um_envia_uma_unica_mensagem():
    rede = montar_rede(4, ARESTAS_LINHA)
    resultado = random_walk(rede, "n1", "r3", 1, AleatorioRoteirizado(["n2"]))
    assert not resultado.encontrado
    assert resultado.mensagens_total == 1


def test_rede_de_um_no_sem_vizinhos():
    rede = montar_rede(1, [], min_vizinhos=0, max_vizinhos=0)
    resultado = random_walk(rede, "n1", "inexistente", 4, AleatorioRoteirizado([]))
    assert not resultado.encontrado
    assert resultado.mensagens_total == 0


@pytest.mark.parametrize("ttl", [1, 3, 8, 20])
def test_limites_em_varias_execucoes(ttl):
    rede = carregar_rede(PASTA_CONFIGS / "exemplo_pdf.yaml")
    for semente in range(40):
        resultado = random_walk(rede, "n1", "r19", ttl, random.Random(semente))
        assert resultado.mensagens_consulta <= ttl
        assert resultado.mensagens_hit <= resultado.mensagens_consulta
        for mensagem in resultado.mensagens:
            if mensagem.tipo == CONSULTA:
                assert mensagem.ttl >= 1
                assert mensagem.ttl + mensagem.saltos == ttl
        assert len(set(resultado.caminho_hit)) == len(resultado.caminho_hit)
        if resultado.encontrado:
            assert "r19" in rede.recursos[resultado.dono]
            assert resultado.caminho_hit[0] == resultado.dono
            assert resultado.caminho_hit[-1] == "n1"
            assert resultado.mensagens_hit == len(resultado.caminho_hit) - 1
        else:
            assert resultado.mensagens_hit == 0
            assert resultado.mensagens_consulta == ttl


def test_com_ttl_grande_encontra_o_recurso():
    rede = carregar_rede(PASTA_CONFIGS / "exemplo_pdf.yaml")
    resultado = random_walk(rede, "n1", "r19", 2000, random.Random(7))
    assert resultado.encontrado
    assert resultado.dono == "n12"


def test_mesma_semente_gera_o_mesmo_resultado():
    rede = carregar_rede(PASTA_CONFIGS / "exemplo_pdf.yaml")
    primeiro = random_walk(rede, "n1", "r19", 30, random.Random(3), query_id="q")
    segundo = random_walk(rede, "n1", "r19", 30, random.Random(3), query_id="q")
    assert primeiro.mensagens_por_rodada == segundo.mensagens_por_rodada


@pytest.mark.parametrize("origem, ttl", [("n9", 3), ("n1", 0), ("n1", "3"), ("n1", True)])
def test_parametros_invalidos(origem, ttl):
    rede = montar_rede(4, ARESTAS_LINHA)
    with pytest.raises(ValueError):
        random_walk(rede, origem, "r3", ttl)
