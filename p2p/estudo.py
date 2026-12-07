from pathlib import Path

from p2p import graficos, tabelas
from p2p.experimentos import (
    carregar_csv,
    experimento_distribuicao,
    experimento_informed,
    experimento_replicacao,
    experimento_tamanho,
    experimento_topologias,
    salvar_csv,
)


def executar_estudo(escala, pasta, semente, escrever=print):
    pasta = Path(pasta)
    dados = pasta / "dados"

    escrever("topologias: flooding e random walk, TTL crescente até saturar")
    topologias = experimento_topologias(escala, semente)
    salvar_csv(topologias, dados / "topologias.csv")

    escrever("custo das 4 versões (média, p95, p99) em várias redes")
    salvar_csv(
        experimento_distribuicao(escala, semente, topologias),
        dados / "distribuicao.csv",
    )

    escrever("tamanho da rede")
    salvar_csv(experimento_tamanho(escala, semente), dados / "tamanho.csv")

    escrever("replicação dos recursos")
    salvar_csv(experimento_replicacao(escala, semente), dados / "replicacao.csv")

    escrever("versões informed: cache frio contra cache aquecido")
    salvar_csv(
        experimento_informed(escala, semente, topologias), dados / "informed.csv"
    )

    desenhar_estudo(pasta, escrever)


def desenhar_estudo(pasta, escrever=print):
    pasta = Path(pasta)
    dados = pasta / "dados"
    tabelas_img, figuras = pasta / "tabelas" / "normais", pasta / "graficos" / "normais"
    tabelas_informed, figuras_informed = (
        pasta / "tabelas" / "informed",
        pasta / "graficos" / "informed",
    )
    topologias = carregar_csv(dados / "topologias.csv")
    distribuicao = carregar_csv(dados / "distribuicao.csv")
    tamanho = carregar_csv(dados / "tamanho.csv")
    replicacao = carregar_csv(dados / "replicacao.csv")
    informed = carregar_csv(dados / "informed.csv")
    base = topologias[0]
    contexto = f"{int(base['num_nos'])} nós, {int(base['replicas'])} réplicas por recurso"

    graficos.tabela_em_imagem(
        f"Mensagens por busca no TTL escolhido na varredura, com sucesso ≥ 95% ({contexto}; informed começa com cache vazio)",
        *tabelas.tabela_distribuicao(distribuicao),
        tabelas_img / "distribuicao.png",
        grupo=4,
    )
    graficos.grafico_custo_por_topologia(distribuicao, figuras / "custo_por_topologia.png")
    graficos.grafico_cauda(distribuicao, figuras / "cauda_por_topologia.png")

    graficos.tabela_em_imagem(
        f"Menor TTL com sucesso ≥ 95% e seu custo ({contexto})",
        *tabelas.tabela_topologias(topologias),
        tabelas_img / "topologias.png",
    )
    graficos.grafico_topologias(topologias, "flooding", figuras / "topologias_flooding.png")
    graficos.grafico_topologias(
        topologias, "random_walk", figuras / "topologias_random_walk.png"
    )

    graficos.tabela_em_imagem(
        "Efeito do tamanho da rede (1% de réplicas; TTL com sucesso ≥ 95%)",
        *tabelas.tabela_variacao(tamanho, "num_nos", "nós"),
        tabelas_img / "tamanho.png",
    )
    graficos.grafico_por_topologia(
        tamanho,
        "num_nos",
        "número de nós (1% de réplicas)",
        figuras / "tamanho.png",
        "Efeito do tamanho da rede",
    )
    graficos.tabela_em_imagem(
        "Efeito da replicação dos recursos (TTL com sucesso ≥ 95%)",
        *tabelas.tabela_variacao(replicacao, "replicas", "réplicas por recurso"),
        tabelas_img / "replicacao.png",
    )
    graficos.grafico_por_topologia(
        replicacao,
        "replicas",
        "réplicas por recurso",
        figuras / "replicacao.png",
        "Efeito da replicação dos recursos",
    )

    graficos.tabela_em_imagem(
        "Versões informed: primeira e última janela da sessão",
        *tabelas.tabela_informed(informed),
        tabelas_informed / "informed.png",
    )
    graficos.grafico_informed(informed, figuras_informed / "informed.png")
    escrever(f"tabelas e gráficos gravados em {pasta}")
