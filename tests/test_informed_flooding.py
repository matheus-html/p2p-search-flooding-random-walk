import copy
from pathlib import Path

from p2p.cache import criar_caches
from p2p.flooding import flooding
from p2p.leitor import carregar_rede
from tests.auxiliares import montar_rede, trilha

ARESTAS_Y = [("n1", "n2"), ("n2", "n3"), ("n3", "n4"), ("n2", "n5")]
CAMINHO_EXEMPLO = Path(__file__).resolve().parent.parent / "configs" / "exemplo_pdf.yaml"


def rede_y():
    return montar_rede(5, ARESTAS_Y)


def recursos_da_rede(rede):
    return sorted(set().union(*rede.recursos.values()))


def test_primeira_busca_informada_aprende_ao_longo_do_caminho_do_hit():
    rede = rede_y()
    caches = criar_caches(rede)
    resultado = flooding(rede, "n1", "r4", 5, caches=caches)

    assert resultado.algoritmo == "informed_flooding"
    assert resultado.encontrado
    assert resultado.dono == "n4"
    assert not resultado.por_cache
    assert resultado.mensagens_consulta == 4
    assert resultado.mensagens_hit == 3
    assert resultado.mensagens_total == 7
    assert resultado.caminho_hit == ["n4", "n3", "n2", "n1"]
    for no in ("n1", "n2", "n3"):
        assert caches[no] == {"r4": "n4"}
    assert caches["n4"] == {}
    assert caches["n5"] == {}


def test_busca_repetida_na_origem_usa_o_proprio_cache_sem_mensagens():
    rede = rede_y()
    caches = criar_caches(rede)
    flooding(rede, "n1", "r4", 5, caches=caches)
    repetida = flooding(rede, "n1", "r4", 5, caches=caches)

    assert repetida.encontrado
    assert repetida.dono == "n4"
    assert repetida.por_cache
    assert repetida.mensagens_total == 0
    assert repetida.nos_envolvidos == frozenset({"n1"})


def test_no_intermediario_responde_pelo_cache_e_interrompe_o_ramo():
    rede = rede_y()
    caches = criar_caches(rede)
    flooding(rede, "n1", "r4", 5, caches=caches)

    informada = flooding(rede, "n5", "r4", 2, caches=caches)
    cega = flooding(rede, "n5", "r4", 2)

    assert informada.encontrado
    assert informada.dono == "n4"
    assert informada.por_cache
    assert informada.caminho_hit == ["n2", "n5"]
    assert informada.mensagens_consulta == 1
    assert informada.mensagens_hit == 1
    assert informada.nos_envolvidos == frozenset({"n5", "n2"})
    assert not cega.encontrado
    assert cega.mensagens_consulta == 3


def test_cache_nao_e_aprendido_quando_a_busca_falha():
    rede = rede_y()
    caches = criar_caches(rede)
    resultado = flooding(rede, "n1", "r4", 2, caches=caches)

    assert not resultado.encontrado
    assert all(not conteudo for conteudo in caches.values())


def test_cache_vazio_equivale_exatamente_a_busca_cega():
    rede = carregar_rede(CAMINHO_EXEMPLO)
    for origem in rede.nos:
        for recurso in recursos_da_rede(rede):
            for ttl in (1, 3, 6):
                cega = flooding(rede, origem, recurso, ttl, query_id="q")
                informada = flooding(
                    rede, origem, recurso, ttl, query_id="q", caches=criar_caches(rede)
                )
                assert informada.mensagens_por_rodada == cega.mensagens_por_rodada
                assert informada.encontrado == cega.encontrado
                assert informada.nos_envolvidos == cega.nos_envolvidos


def test_cache_aquecido_nunca_piora_a_busca_cega():
    rede = carregar_rede(CAMINHO_EXEMPLO)
    recursos = recursos_da_rede(rede)
    caches = criar_caches(rede)
    for origem in rede.nos:
        for recurso in recursos:
            flooding(rede, origem, recurso, 6, caches=caches)

    caches_parciais = criar_caches(rede)
    for recurso in recursos[::2]:
        flooding(rede, "n1", recurso, 6, caches=caches_parciais)

    for estado in (caches, caches_parciais):
        for origem in rede.nos:
            for recurso in recursos:
                for ttl in (1, 2, 3, 4, 6):
                    cega = flooding(rede, origem, recurso, ttl)
                    informada = flooding(
                        rede, origem, recurso, ttl, caches=copy.deepcopy(estado)
                    )
                    if cega.encontrado:
                        assert informada.encontrado
                        assert informada.rodadas <= cega.rodadas


def test_resposta_do_cache_e_do_dono_corretos_na_trilha_de_mensagens():
    rede = rede_y()
    caches = criar_caches(rede)
    flooding(rede, "n1", "r4", 5, caches=caches)
    informada = flooding(rede, "n5", "r4", 2, caches=caches)

    assert trilha(informada) == [
        [("n5", "n2", "consulta")],
        [("n2", "n5", "hit")],
    ]
    assert informada.mensagens_por_rodada[1][0].dono == "n4"
    assert informada.mensagens_por_rodada[1][0].respondedor == "n2"
