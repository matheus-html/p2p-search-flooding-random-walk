from pathlib import Path

import pytest

from p2p.escritor import salvar_rede
from p2p.geracao import gerar_rede
from p2p.leitor import carregar_rede

CAMINHO_EXEMPLO = Path(__file__).resolve().parent.parent / "configs" / "exemplo_pdf.yaml"


def mesma_rede(a, b):
    return (
        a.num_nos == b.num_nos
        and a.min_vizinhos == b.min_vizinhos
        and a.max_vizinhos == b.max_vizinhos
        and a.recursos == b.recursos
        and a.vizinhos == b.vizinhos
    )


@pytest.mark.parametrize("extensao", ["yaml", "json"])
def test_rede_gerada_volta_identica_ao_ser_salva_e_lida(tmp_path, extensao):
    rede = gerar_rede("comunidades", 100, 4, semente=2)
    caminho = tmp_path / f"rede.{extensao}"

    salvar_rede(rede, caminho)

    assert mesma_rede(carregar_rede(caminho), rede)


@pytest.mark.parametrize("extensao", ["yaml", "json"])
def test_rede_do_enunciado_volta_identica_ao_ser_salva_e_lida(tmp_path, extensao):
    rede = carregar_rede(CAMINHO_EXEMPLO)
    caminho = tmp_path / f"copia.{extensao}"

    salvar_rede(rede, caminho)

    assert mesma_rede(carregar_rede(caminho), rede)


def test_yaml_salvo_segue_o_formato_do_enunciado(tmp_path):
    rede = carregar_rede(CAMINHO_EXEMPLO)
    caminho = tmp_path / "copia.yaml"

    salvar_rede(rede, caminho)
    linhas = caminho.read_text(encoding="utf-8").splitlines()

    assert linhas[:4] == [
        "num_nodes: 12",
        "min_neighbors: 2",
        "max_neighbors: 4",
        "resources:",
    ]
    assert "    n1: r1, r2, r3" in linhas
    assert "edges:" in linhas
    assert "    n1, n2" in linhas


def test_salvar_cria_as_pastas_que_faltam(tmp_path):
    rede = gerar_rede("toro", 100, 5, semente=1)
    caminho = tmp_path / "configs" / "geradas" / "toro.yaml"

    salvar_rede(rede, caminho)

    assert caminho.exists()
