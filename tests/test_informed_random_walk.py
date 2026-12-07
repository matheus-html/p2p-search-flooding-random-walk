import random
from pathlib import Path

from p2p.cache import criar_caches
from p2p.leitor import carregar_rede
from p2p.random_walk import random_walk
from tests.auxiliares import AleatorioRoteirizado, montar_rede, trilha

ARESTAS_Y = [("n1", "n2"), ("n2", "n3"), ("n3", "n4"), ("n2", "n5")]
CAMINHO_EXEMPLO = Path(__file__).resolve().parent.parent / "configs" / "exemplo_pdf.yaml"


def rede_y():
    return montar_rede(5, ARESTAS_Y)


def test_caminhada_informada_aprende_no_caminho_de_volta():
    rede = rede_y()
    caches = criar_caches(rede)
    resultado = random_walk(
        rede,
        "n1",
        "r4",
        5,
        aleatorio=AleatorioRoteirizado(["n2", "n3", "n4"]),
        caches=caches,
    )

    assert resultado.algoritmo == "informed_random_walk"
    assert resultado.encontrado
    assert resultado.dono == "n4"
    assert not resultado.por_cache
    assert resultado.mensagens_consulta == 3
    assert resultado.mensagens_hit == 3
    assert resultado.caminho_hit == ["n4", "n3", "n2", "n1"]
    for no in ("n1", "n2", "n3"):
        assert caches[no] == {"r4": "n4"}
    assert caches["n4"] == {}
    assert caches["n5"] == {}


def test_caminhada_para_no_no_que_conhece_o_dono_pelo_cache():
    rede = rede_y()
    caches = criar_caches(rede)
    random_walk(
        rede,
        "n1",
        "r4",
        5,
        aleatorio=AleatorioRoteirizado(["n2", "n3", "n4"]),
        caches=caches,
    )

    resultado = random_walk(
        rede, "n5", "r4", 1, aleatorio=AleatorioRoteirizado(["n2"]), caches=caches
    )

    assert resultado.encontrado
    assert resultado.dono == "n4"
    assert resultado.por_cache
    assert resultado.caminho_hit == ["n2", "n5"]
    assert trilha(resultado) == [
        [("n5", "n2", "consulta")],
        [("n2", "n5", "hit")],
    ]
    assert resultado.mensagens_por_rodada[1][0].respondedor == "n2"


def test_busca_repetida_na_origem_nao_envia_mensagens():
    rede = rede_y()
    caches = criar_caches(rede)
    random_walk(
        rede,
        "n1",
        "r4",
        5,
        aleatorio=AleatorioRoteirizado(["n2", "n3", "n4"]),
        caches=caches,
    )

    resultado = random_walk(
        rede, "n1", "r4", 5, aleatorio=AleatorioRoteirizado([]), caches=caches
    )

    assert resultado.encontrado
    assert resultado.por_cache
    assert resultado.mensagens_total == 0


def test_caminhada_malsucedida_nao_altera_os_caches():
    rede = rede_y()
    caches = criar_caches(rede)
    resultado = random_walk(
        rede,
        "n1",
        "r4",
        2,
        aleatorio=AleatorioRoteirizado(["n2", "n3"]),
        caches=caches,
    )

    assert not resultado.encontrado
    assert all(not conteudo for conteudo in caches.values())


def test_cache_vazio_equivale_exatamente_a_caminhada_cega():
    rede = carregar_rede(CAMINHO_EXEMPLO)
    for semente in range(20):
        for origem in ("n1", "n6", "n11"):
            cega = random_walk(
                rede, origem, "r19", 12, random.Random(semente), query_id="q"
            )
            informada = random_walk(
                rede,
                origem,
                "r19",
                12,
                random.Random(semente),
                query_id="q",
                caches=criar_caches(rede),
            )
            assert informada.mensagens_por_rodada == cega.mensagens_por_rodada
            assert informada.encontrado == cega.encontrado
            assert informada.nos_envolvidos == cega.nos_envolvidos
