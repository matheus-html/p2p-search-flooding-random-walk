import pytest

from p2p.cli import main
from p2p.estudo import executar_estudo
from p2p.experimentos import ESCALAS
from p2p.tabelas import numero, tabela_distribuicao, tabela_topologias
from tests.auxiliares import escala_minima

ARQUIVOS_ESPERADOS = [
    "dados/topologias.csv",
    "dados/distribuicao.csv",
    "dados/distribuicao_amostras.csv",
    "dados/tamanho.csv",
    "dados/replicacao.csv",
    "dados/informed.csv",
    "dados/teoria_flooding.csv",
    "dados/teoria_random_walk.csv",
    "tabelas/normais/topologias.png",
    "tabelas/normais/distribuicao.png",
    "tabelas/normais/tamanho.png",
    "tabelas/normais/replicacao.png",
    "tabelas/informed/informed.png",
    "tabelas/normais/teoria_flooding.png",
    "tabelas/normais/teoria_random_walk.png",
    "graficos/normais/topologias_flooding.png",
    "graficos/normais/topologias_random_walk.png",
    "graficos/normais/custo_por_topologia.png",
    "graficos/normais/cauda_por_topologia.png",
    "graficos/normais/distribuicao_boxplot.png",
    "graficos/normais/distribuicao_ecdf.png",
    "graficos/normais/tamanho.png",
    "graficos/normais/replicacao.png",
    "graficos/informed/informed.png",
    "graficos/informed/informed_resumo.png",
    "graficos/normais/teoria.png",
]


@pytest.fixture(scope="module")
def pasta_do_estudo(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("resultados")
    executar_estudo(escala_minima(), pasta, 1, escrever=lambda texto: None)
    return pasta


def test_estudo_grava_dados_tabelas_e_graficos(pasta_do_estudo):
    for arquivo in ARQUIVOS_ESPERADOS:
        caminho = pasta_do_estudo / arquivo
        assert caminho.exists() and caminho.stat().st_size > 0, arquivo


def test_graficos_e_tabelas_sao_imagens_png(pasta_do_estudo):
    caminhos = list((pasta_do_estudo / "graficos").rglob("*.png"))
    caminhos += list((pasta_do_estudo / "tabelas").rglob("*.png"))
    assert len(caminhos) == 11 + 7
    for caminho in caminhos:
        assert caminho.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_estudo_nao_gera_tabelas_em_markdown(pasta_do_estudo):
    assert not list(pasta_do_estudo.rglob("*.md"))


def test_tabelas_de_dados_tem_uma_linha_por_topologia_e_por_algoritmo(pasta_do_estudo):
    import csv

    def ler(nome):
        with open(pasta_do_estudo / "dados" / nome, encoding="utf-8") as f:
            return [
                {k: (float(v) if v.replace(".", "", 1).replace("-", "", 1).isdigit() else v) for k, v in linha.items()}
                for linha in csv.DictReader(f)
            ]

    cabecalho, registros = tabela_topologias(ler("topologias.csv"))
    assert cabecalho[0] == "topologia"
    assert len(registros) == 16
    assert all(len(r) == len(cabecalho) for r in registros)
    assert any(r[0] == "toro" or "toro" in r[0].lower() for r in registros)

    cabecalho, registros = tabela_distribuicao(ler("distribuicao.csv"))
    assert cabecalho[-3:] == ["p95", "p99", "máximo"]
    assert len(registros) == 32


def test_formatacao_de_numeros():
    assert numero(1234.5, 1) == "1.234,5"
    assert numero(float("nan")) == "—"
    assert numero(None) == "—"


def test_comando_experimentos_roda_o_estudo(tmp_path, monkeypatch):
    monkeypatch.setitem(ESCALAS, "rapido", escala_minima())
    saida = []

    codigo = main(
        ["experimentos", "--escala", "rapido", "--saida", str(tmp_path), "--semente", "1"],
        escrever=saida.append,
    )

    assert codigo == 0
    assert (tmp_path / "graficos" / "normais" / "teoria.png").exists()
    assert saida[-1].startswith("tabelas e gráficos gravados em")


def test_graficos_redesenha_a_partir_dos_csv(pasta_do_estudo, tmp_path):
    import shutil

    copia = tmp_path / "copia"
    shutil.copytree(pasta_do_estudo / "dados", copia / "dados")

    assert main(["graficos", "--pasta", str(copia)]) == 0
    assert len(list((copia / "graficos").rglob("*.png"))) == 11
    assert len(list((copia / "tabelas").rglob("*.png"))) == 7


def test_csv_volta_com_os_mesmos_tipos(pasta_do_estudo):
    from p2p.experimentos import amostras_das_linhas, carregar_csv

    linhas = carregar_csv(pasta_do_estudo / "dados" / "distribuicao.csv")
    assert isinstance(linhas[0]["ttl"], int)
    assert isinstance(linhas[0]["mensagens_media"], float)
    assert isinstance(linhas[0]["atingiu_alvo"], bool)
    assert all(linha["atingiu_alvo"] == (linha["sucesso"] >= 0.95) for linha in linhas)

    amostras = amostras_das_linhas(
        carregar_csv(pasta_do_estudo / "dados" / "distribuicao_amostras.csv")
    )
    assert len(amostras) == 32
