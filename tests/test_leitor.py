import json
from pathlib import Path

import pytest

from p2p.leitor import ErroDeLeitura, carregar_rede, interpretar_rede

PASTA_CONFIGS = Path(__file__).resolve().parent.parent / "configs"

REDE_NO_FORMATO_DO_PDF = """
num_nodes: 4
min_neighbors: 1
max_neighbors: 3
resources:
    n1: r1, r2
    n2: r3
    n3: r4
    n4: r5
edges:
    n1, n2
    n1, n3
    n3, n4
"""

REDE_EM_YAML_ESTRUTURADO = """
num_nodes: 4
min_neighbors: 1
max_neighbors: 3
resources:
  n1: [r1, r2]
  n2: [r3]
  n3: [r4]
  n4: [r5]
edges:
  - [n1, n2]
  - n1, n3
  - [n3, n4]
"""

REDE_EM_JSON = json.dumps(
    {
        "num_nodes": 4,
        "min_neighbors": 1,
        "max_neighbors": 3,
        "resources": {"n1": ["r1", "r2"], "n2": ["r3"], "n3": ["r4"], "n4": ["r5"]},
        "edges": [["n1", "n2"], ["n1", "n3"], ["n3", "n4"]],
    }
)


def montar_texto(
    num_nodes="2",
    min_neighbors="1",
    max_neighbors="1",
    recursos="  n1: r1\n  n2: r2\n",
    arestas="  n1, n2\n",
):
    return (
        f"num_nodes: {num_nodes}\n"
        f"min_neighbors: {min_neighbors}\n"
        f"max_neighbors: {max_neighbors}\n"
        f"resources:\n{recursos}"
        f"edges:\n{arestas}"
    )


def test_carrega_o_exemplo_de_doze_nos():
    rede = carregar_rede(PASTA_CONFIGS / "exemplo_pdf.yaml")
    assert rede.num_nos == 12
    assert rede.min_vizinhos == 2
    assert rede.max_vizinhos == 4
    assert rede.recursos["n1"] == frozenset({"r1", "r2", "r3"})
    assert len(rede.arestas) == 16
    assert rede.vizinhos["n1"] == ("n2", "n3")


def test_tres_formatos_equivalentes_geram_a_mesma_rede():
    do_pdf = interpretar_rede(REDE_NO_FORMATO_DO_PDF, "yaml")
    estruturado = interpretar_rede(REDE_EM_YAML_ESTRUTURADO, "yaml")
    em_json = interpretar_rede(REDE_EM_JSON, "json")
    assert do_pdf == estruturado == em_json
    assert do_pdf.arestas == [("n1", "n2"), ("n1", "n3"), ("n3", "n4")]
    assert do_pdf.recursos["n1"] == frozenset({"r1", "r2"})


def test_extensao_json_usa_o_leitor_json(tmp_path):
    arquivo = tmp_path / "rede.json"
    arquivo.write_text(REDE_EM_JSON, encoding="utf-8")
    assert carregar_rede(arquivo) == interpretar_rede(REDE_EM_JSON, "json")


def test_extensao_yaml_usa_o_leitor_yaml(tmp_path):
    arquivo = tmp_path / "rede.yaml"
    arquivo.write_text(REDE_NO_FORMATO_DO_PDF, encoding="utf-8")
    assert carregar_rede(arquivo) == interpretar_rede(REDE_NO_FORMATO_DO_PDF, "yaml")


def test_no_sem_valor_vira_conjunto_vazio():
    rede = interpretar_rede(montar_texto(recursos="  n1: r1\n  n2:\n"))
    assert rede.recursos["n2"] == frozenset()


def test_no_ausente_de_resources_vira_conjunto_vazio():
    rede = interpretar_rede(montar_texto(recursos="  n1: r1\n"))
    assert rede.recursos["n2"] == frozenset()


def test_arestas_sao_nao_direcionadas():
    rede = interpretar_rede(montar_texto(arestas="  n2, n1\n"))
    assert rede.vizinhos["n1"] == ("n2",)
    assert rede.vizinhos["n2"] == ("n1",)


def test_arquivo_inexistente(tmp_path):
    with pytest.raises(ErroDeLeitura, match="não foi possível ler"):
        carregar_rede(tmp_path / "nao_existe.yaml")


@pytest.mark.parametrize(
    "texto, trecho",
    [
        (
            "num_nodes: 2\nmin_neighbors: 1\nmax_neighbors: 1\nresources:\n  n1: r1\n  n2: r2\n",
            "chaves ausentes: edges",
        ),
        (montar_texto(num_nodes="quatro"), "'num_nodes' deve ser um inteiro"),
        (montar_texto(num_nodes="0"), "maior ou igual a 1"),
        (montar_texto(min_neighbors="3", max_neighbors="1"), "min_neighbors não pode"),
        (montar_texto(arestas="  n1, n9\n"), "identificador de nó inválido"),
        (montar_texto(arestas="  n01, n2\n"), "identificador de nó inválido"),
        (montar_texto(recursos="  n1: r1\n  n5: r2\n"), "identificador de nó inválido"),
        (montar_texto(arestas="  n1, n2\n  n1\n"), "número ímpar"),
        (montar_texto(arestas="  - [n1, n2, n1]\n"), "exatamente dois nós"),
        ("- a\n- b\n", "mapeamento"),
        ("num_nodes: [\n", "malformado"),
    ],
)
def test_entradas_invalidas_levantam_erro_de_leitura(texto, trecho):
    with pytest.raises(ErroDeLeitura, match=trecho):
        interpretar_rede(texto)
