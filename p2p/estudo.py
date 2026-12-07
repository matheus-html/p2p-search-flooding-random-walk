from pathlib import Path

from p2p import graficos, tabelas, teoria
from p2p.experimentos import (
    amostras_das_linhas,
    carregar_csv,
    experimento_distribuicao,
    experimento_informed,
    experimento_replicacao,
    experimento_tamanho,
    experimento_topologias,
    linhas_das_amostras,
    salvar_csv,
)

GRAUS_DA_TEORIA = (3, 4, 6)


def executar_estudo(escala, pasta, semente, escrever=print):
    pasta = Path(pasta)
    dados = pasta / "dados"

    escrever("topologias: flooding e random walk, TTL crescente até saturar")
    topologias = experimento_topologias(escala, semente)
    salvar_csv(topologias, dados / "topologias.csv")

    escrever("distribuição do custo (média, mediana, p95, p99) em várias redes")
    distribuicao, amostras = experimento_distribuicao(escala, semente, topologias)
    salvar_csv(distribuicao, dados / "distribuicao.csv")
    salvar_csv(linhas_das_amostras(amostras), dados / "distribuicao_amostras.csv")

    escrever("tamanho da rede")
    salvar_csv(experimento_tamanho(escala, semente), dados / "tamanho.csv")

    escrever("replicação dos recursos")
    salvar_csv(experimento_replicacao(escala, semente), dados / "replicacao.csv")

    escrever("versões informed: cache frio contra cache aquecido")
    salvar_csv(experimento_informed(escala, semente), dados / "informed.csv")

    escrever("conferência com a teoria")
    salvar_csv(
        teoria.experimento_flooding_por_rodada(
            escala.num_nos_teoria,
            GRAUS_DA_TEORIA,
            escala.rodadas_teoria,
            escala.origens_teoria,
            semente,
        ),
        dados / "teoria_flooding.csv",
    )
    salvar_csv(
        teoria.experimento_random_walk_regular(
            escala.num_nos,
            escala.replicas,
            GRAUS_DA_TEORIA,
            escala.caminhadas_teoria,
            semente,
        ),
        dados / "teoria_random_walk.csv",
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
    amostras = amostras_das_linhas(carregar_csv(dados / "distribuicao_amostras.csv"))
    tamanho = carregar_csv(dados / "tamanho.csv")
    replicacao = carregar_csv(dados / "replicacao.csv")
    informed = carregar_csv(dados / "informed.csv")
    por_rodada = carregar_csv(dados / "teoria_flooding.csv")
    passos = carregar_csv(dados / "teoria_random_walk.csv")
    base = topologias[0]
    contexto = f"{int(base['num_nos'])} nós, {int(base['replicas'])} réplicas por recurso"

    graficos.tabela_em_imagem(
        f"Custo no menor TTL com sucesso ≥ 95% ({contexto})",
        *tabelas.tabela_topologias(topologias),
        tabelas_img / "topologias.png",
    )
    graficos.grafico_topologias(topologias, "flooding", figuras / "topologias_flooding.png")
    graficos.grafico_topologias(
        topologias, "random_walk", figuras / "topologias_random_walk.png"
    )
    graficos.tabela_em_imagem(
        f"Custo por busca no TTL escolhido, em várias redes ({contexto})",
        *tabelas.tabela_distribuicao(distribuicao),
        tabelas_img / "distribuicao.png",
    )
    graficos.grafico_custo_por_topologia(distribuicao, figuras / "custo_por_topologia.png")
    graficos.grafico_cauda(distribuicao, figuras / "cauda_por_topologia.png")
    graficos.grafico_boxplot(amostras, figuras / "distribuicao_boxplot.png")
    graficos.grafico_ecdf(amostras, figuras / "distribuicao_ecdf.png")
    graficos.tabela_em_imagem(
        "Efeito do tamanho da rede (1% de réplicas, sucesso ≥ 95%)",
        *tabelas.tabela_variacao(tamanho, "num_nos", "nós"),
        tabelas_img / "tamanho.png",
    )
    graficos.grafico_variacao(
        tamanho,
        "num_nos",
        "número de nós (replicação de 1%)",
        figuras / "tamanho.png",
        "Efeito do tamanho da rede",
    )
    graficos.tabela_em_imagem(
        "Efeito da replicação dos recursos (sucesso ≥ 95%)",
        *tabelas.tabela_variacao(replicacao, "replicas", "réplicas por recurso"),
        tabelas_img / "replicacao.png",
    )
    graficos.grafico_replicacao(replicacao, figuras / "replicacao.png")
    graficos.tabela_em_imagem(
        "Versões informed: primeira e última janela da sessão",
        *tabelas.tabela_informed(informed),
        tabelas_informed / "informed.png",
    )
    graficos.grafico_informed(informed, figuras_informed / "informed.png")
    graficos.grafico_informed_resumo(informed, figuras_informed / "informed_resumo.png")
    graficos.tabela_em_imagem(
        "Flooding por rodada em grafo regular: medido contra a fórmula dos slides",
        *tabelas.tabela_flooding_por_rodada(por_rodada),
        tabelas_img / "teoria_flooding.png",
    )
    graficos.tabela_em_imagem(
        "Random walk em grafo regular: passos até o recurso",
        *tabelas.tabela_random_walk_regular(passos),
        tabelas_img / "teoria_random_walk.png",
    )
    graficos.grafico_teoria(por_rodada, passos, figuras / "teoria.png")
    escrever(f"tabelas e gráficos gravados em {pasta}")