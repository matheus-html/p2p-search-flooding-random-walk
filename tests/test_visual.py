import json
import threading
import urllib.error
import urllib.request

import pytest

from p2p.cli import main
from p2p.leitor import carregar_rede
from p2p.visual import PAGINA, SessaoVisual, criar_servidor

CAMINHO = "configs/exemplo_pdf.yaml"


@pytest.fixture
def sessao():
    return SessaoVisual(carregar_rede(CAMINHO), semente=3)


@pytest.fixture
def servidor(sessao):
    servidor = criar_servidor(sessao, porta=0)
    fio = threading.Thread(target=servidor.serve_forever, daemon=True)
    fio.start()
    yield f"http://127.0.0.1:{servidor.server_address[1]}"
    servidor.shutdown()
    servidor.server_close()


def pedir(url, corpo=None):
    dados = None if corpo is None else json.dumps(corpo).encode()
    pedido = urllib.request.Request(url, data=dados, method="GET" if dados is None else "POST")
    try:
        with urllib.request.urlopen(pedido) as resposta:
            return resposta.status, resposta.headers, resposta.read()
    except urllib.error.HTTPError as erro:
        return erro.code, erro.headers, erro.read()


def test_dados_da_rede_trazem_nos_posicoes_recursos_e_arestas(sessao):
    dados = sessao.dados_da_rede()

    assert dados["num_nos"] == 12
    assert len(dados["nos"]) == 12
    assert len(dados["arestas"]) == 16
    assert dados["algoritmos"] == [
        "flooding",
        "informed_flooding",
        "random_walk",
        "informed_random_walk",
    ]
    n1 = dados["nos"][0]
    assert n1["id"] == "n1" and n1["recursos"] == ["r1", "r2", "r3"]
    assert 0 <= n1["x"] <= 1 and 0 <= n1["y"] <= 1


def test_busca_serializa_rodadas_e_totais_iguais_ao_cli(sessao):
    resposta = sessao.buscar(
        {"node_id": "n1", "resource_id": "r17", "ttl": 6, "algo": "flooding"}
    )

    assert resposta["encontrado"] and resposta["dono"] == "n11"
    assert resposta["mensagens_total"] == 23
    assert resposta["mensagens_consulta"] == 20 and resposta["mensagens_hit"] == 3
    assert len(resposta["nos_envolvidos"]) == 12
    assert resposta["caminho_hit"] == ["n11", "n6", "n2", "n1"]
    assert sum(len(rodada) for rodada in resposta["rodadas"]) == 23
    assert resposta["rodadas"][0] == [
        {"tipo": "consulta", "de": "n1", "para": "n2", "ttl": 6},
        {"tipo": "consulta", "de": "n1", "para": "n3", "ttl": 6},
    ]


def test_busca_sem_sucesso_respeita_o_ttl(sessao):
    resposta = sessao.buscar(
        {"node_id": "n1", "resource_id": "r17", "ttl": 2, "algo": "flooding"}
    )

    assert not resposta["encontrado"] and resposta["dono"] is None
    assert resposta["mensagens_total"] == 5
    assert len(resposta["nos_envolvidos"]) == 6


def test_caches_persistem_entre_buscas_informed_e_podem_ser_limpos(sessao):
    parametros = {"node_id": "n1", "resource_id": "r17", "ttl": 6, "algo": "informed_flooding"}

    primeira = sessao.buscar(parametros)
    segunda = sessao.buscar(parametros)

    assert primeira["mensagens_total"] == 23
    assert segunda["mensagens_total"] == 0 and segunda["por_cache"]
    assert segunda["caches"]["n1"] == {"r17": "n11"}

    assert sessao.limpar_caches() == {"caches": {}}
    assert sessao.buscar(parametros)["mensagens_total"] == 23


def test_buscas_cegas_nao_preenchem_caches(sessao):
    resposta = sessao.buscar(
        {"node_id": "n1", "resource_id": "r17", "ttl": 6, "algo": "random_walk"}
    )

    assert resposta["caches"] == {}


@pytest.mark.parametrize(
    "corpo",
    [
        {"node_id": "n99", "resource_id": "r1", "ttl": 3, "algo": "flooding"},
        {"node_id": "n1", "resource_id": "r1", "ttl": 0, "algo": "flooding"},
        {"node_id": "n1", "resource_id": "r1", "ttl": None, "algo": "flooding"},
        {"node_id": "n1", "resource_id": "r1", "ttl": 3, "algo": "outro"},
        {"node_id": "n1", "ttl": 3, "algo": "flooding"},
    ],
)
def test_parametros_invalidos_levantam_valueerror(sessao, corpo):
    with pytest.raises(ValueError):
        sessao.buscar(corpo)


def test_servidor_entrega_a_pagina_e_a_rede(servidor):
    codigo, cabecalhos, corpo = pedir(servidor + "/")
    assert codigo == 200 and "text/html" in cabecalhos["Content-Type"]
    assert corpo == PAGINA.read_bytes()

    codigo, _, corpo = pedir(servidor + "/api/rede")
    assert codigo == 200 and json.loads(corpo)["num_nos"] == 12


def test_servidor_executa_busca_e_devolve_erro_400(servidor):
    codigo, _, corpo = pedir(
        servidor + "/api/buscar",
        {"node_id": "n1", "resource_id": "r17", "ttl": 6, "algo": "flooding"},
    )
    assert codigo == 200 and json.loads(corpo)["mensagens_total"] == 23

    codigo, _, corpo = pedir(
        servidor + "/api/buscar",
        {"node_id": "n99", "resource_id": "r17", "ttl": 6, "algo": "flooding"},
    )
    assert codigo == 400 and "n99" in json.loads(corpo)["erro"]

    assert pedir(servidor + "/nada")[0] == 404
    assert pedir(servidor + "/api/nada", {})[0] == 404


def test_servidor_limpa_caches(servidor):
    pedir(
        servidor + "/api/buscar",
        {"node_id": "n1", "resource_id": "r17", "ttl": 6, "algo": "informed_flooding"},
    )
    _, _, corpo = pedir(servidor + "/api/caches")
    assert json.loads(corpo)["caches"]

    pedir(servidor + "/api/limpar", {})
    _, _, corpo = pedir(servidor + "/api/caches")
    assert json.loads(corpo)["caches"] == {}


def test_comando_visualizar_rejeita_rede_invalida(tmp_path):
    arquivo = tmp_path / "ruim.yaml"
    arquivo.write_text(
        "num_nodes: 2\nmin_neighbors: 1\nmax_neighbors: 1\nresources:\n    n1: r1\n    n2:\nedges:\n    n1, n2\n",
        encoding="utf-8",
    )
    saida = []

    codigo = main(["visualizar", "--rede", str(arquivo), "--nao_abrir"], escrever=saida.append)

    assert codigo == 1
    assert any("n2 não tem recursos" in linha for linha in saida)


def test_pagina_usa_a_api_do_servidor():
    texto = PAGINA.read_text(encoding="utf-8")

    for rota in ("/api/rede", "/api/buscar", "/api/limpar"):
        assert rota in texto


def test_dados_da_rede_trazem_sugestoes_e_as_quatro_verificacoes(sessao):
    dados = sessao.dados_da_rede()

    assert [v["ok"] for v in dados["verificacoes"]] == [True] * 4
    assert [s["algo"] for s in dados["sugestoes"]] == dados["algoritmos"]
    assert len({(s["node_id"], s["resource_id"]) for s in dados["sugestoes"]}) == 1
    assert "num_nodes: 12" in dados["arquivo"]


def test_sessao_sem_rede_abre_com_o_exemplo_do_enunciado():
    assert SessaoVisual(semente=1).dados_da_rede()["num_nos"] == 12


def test_gerar_cria_rede_valida_e_reaproveita_a_semente(sessao):
    corpo = {"topologia": "small_world", "num_nos": 40, "replicas": 2, "semente": 9}

    primeira = sessao.gerar(corpo)
    arquivo = primeira["rede"]["arquivo"]
    segunda = sessao.gerar(corpo)

    assert primeira["ok"] and primeira["rede"]["num_nos"] == 40
    assert all(v["ok"] for v in primeira["rede"]["verificacoes"])
    assert segunda["rede"]["arquivo"] == arquivo


def test_gerar_rejeita_topologia_desconhecida_e_tamanho_excessivo(sessao):
    with pytest.raises(ValueError):
        sessao.gerar({"topologia": "nenhuma", "num_nos": 20, "replicas": 2})
    with pytest.raises(ValueError):
        sessao.gerar({"topologia": "aleatoria", "num_nos": 10**6, "replicas": 2})


def test_usar_exemplo_troca_a_rede_e_zera_os_caches(sessao):
    sessao.buscar({"node_id": "n1", "resource_id": "r17", "ttl": 6, "algo": "informed_flooding"})

    resposta = sessao.usar_exemplo({"id": "gerado:grade_36"})

    assert resposta["ok"] and resposta["rede"]["num_nos"] == 36
    assert sessao.limpar_caches() == {"caches": {}}
    with pytest.raises(ValueError):
        sessao.usar_exemplo({"id": "nao_existe"})


def test_carregar_arquivo_aceita_a_rede_exportada_e_recusa_a_invalida(sessao):
    texto = sessao.dados_da_rede()["arquivo"]
    assert sessao.carregar_arquivo({"texto": texto, "formato": "yaml"})["ok"]

    sem_recurso = texto.replace("n3: r6", "n3:")
    recusa = sessao.carregar_arquivo({"texto": sem_recurso, "formato": "yaml"})
    assert not recusa["ok"] or any(not v["ok"] for v in recusa["verificacoes"])
    assert sessao.dados_da_rede()["num_nos"] == 12

    ilegivel = sessao.carregar_arquivo({"texto": "num_nodes: 2", "formato": "yaml"})
    assert not ilegivel["ok"] and ilegivel["erro"]


def test_servidor_expoe_exemplos_arquivo_e_troca_de_rede(servidor):
    codigo, _, corpo = pedir(servidor + "/api/exemplos")
    catalogo = json.loads(corpo)
    assert codigo == 200 and len(catalogo["exemplos"]) >= 9 and len(catalogo["topologias"]) == 9

    codigo, cabecalhos, corpo = pedir(servidor + "/api/arquivo")
    assert codigo == 200 and b"num_nodes: 12" in corpo and "attachment" in cabecalhos["Content-Disposition"]

    codigo, _, corpo = pedir(
        servidor + "/api/gerar", {"topologia": "grade", "num_nos": 25, "replicas": 2, "semente": 1}
    )
    assert codigo == 200 and json.loads(corpo)["rede"]["num_nos"] == 25
    assert json.loads(pedir(servidor + "/api/rede")[2])["num_nos"] == 25

    assert pedir(servidor + "/api/gerar", {"topologia": "xyz", "num_nos": 20})[0] == 400


def test_comando_visualizar_aceita_ficar_sem_rede(monkeypatch):
    chamadas = []
    monkeypatch.setattr("p2p.cli.servir", lambda *a: chamadas.append(a))

    assert main(["visualizar", "--nao_abrir"], escrever=lambda _: None) == 0
    assert chamadas and chamadas[0][0] is None


def test_pagina_traz_o_fluxo_do_enunciado():
    texto = PAGINA.read_text(encoding="utf-8")

    for trecho in (
        "/api/exemplos", "/api/gerar", "/api/carregar", "/api/exemplo", "/api/arquivo",
        "node_id", "resource_id", "ttl", "algo",
        "total de mensagens trocadas", "total de nós envolvidos",
    ):
        assert trecho in texto
