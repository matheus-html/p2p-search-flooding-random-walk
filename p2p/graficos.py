from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, LogLocator, MaxNLocator

from p2p.experimentos import NOMES_DO_SUBCONJUNTO, TOPOLOGIAS_DO_ESTUDO, menor_ttl_para
from p2p.tabelas import ORDEM, ROTULOS

SUPERFICIE = "#ffffff"
TEXTO = "#191919"
TEXTO_SECUNDARIO = "#666666"
GRADE = "#e4e4e4"
CABECALHO_DA_TABELA = "#e8eef8"
FAIXA_DA_TABELA = "#f6f7f9"
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17")
MARCADORES = ("o", "s", "^", "D", "P", "X")

GRUPOS = (
    ("aleatórias", ("aleatoria_g3", "aleatoria_g4", "aleatoria_g8")),
    ("regulares", ("regular_d3", "regular_d4", "regular_d6")),
    (
        "estruturadas",
        ("grade", "toro", "anel", "small_world", "quase_aleatoria"),
    ),
    (
        "heterogêneas",
        ("power_law", "super_peer_5", "super_peer_10", "comunidades", "geometrica"),
    ),
)
NOMES_DOS_ALGORITMOS = {"flooding": "flooding", "random_walk": "random walk"}


def _preparar_eixo(eixo):
    eixo.set_facecolor(SUPERFICIE)
    eixo.grid(True, color=GRADE, linewidth=0.6)
    eixo.set_axisbelow(True)
    for lado in ("top", "right"):
        eixo.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        eixo.spines[lado].set_color(TEXTO_SECUNDARIO)
    eixo.tick_params(colors=TEXTO_SECUNDARIO, labelsize=8)
    eixo.xaxis.label.set_color(TEXTO)
    eixo.yaxis.label.set_color(TEXTO)
    eixo.title.set_color(TEXTO)


def _eixo_logaritmico(eixo, nome):
    getattr(eixo, f"set_{nome}scale")("log")
    eixo_alvo = getattr(eixo, f"{nome}axis")
    formatador = FuncFormatter(lambda valor, _: f"{valor:g}")
    eixo_alvo.set_major_locator(LogLocator(base=10))
    eixo_alvo.set_minor_locator(LogLocator(base=10, subs=(2, 5)))
    eixo_alvo.set_major_formatter(formatador)
    eixo_alvo.set_minor_formatter(formatador)


def _eixo_inteiro(eixo, nome):
    getattr(eixo, f"{nome}axis").set_major_locator(MaxNLocator(integer=True))


def _nova_figura(linhas, colunas, largura, altura, **opcoes):
    figura, eixos = plt.subplots(
        linhas, colunas, figsize=(largura, altura), squeeze=False, **opcoes
    )
    figura.patch.set_facecolor(SUPERFICIE)
    for eixo in eixos.flat:
        _preparar_eixo(eixo)
    return figura, eixos


def _salvar(figura, caminho, titulo, rect=(0, 0, 1, 0.95)):
    figura.suptitle(titulo, color=TEXTO, fontsize=12, fontweight="bold")
    figura.tight_layout(rect=rect)
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(caminho, dpi=150, facecolor=SUPERFICIE)
    plt.close(figura)


def _legenda(eixo, **opcoes):
    legenda = eixo.legend(frameon=False, fontsize=7.5, **opcoes)
    for texto in legenda.get_texts():
        texto.set_color(TEXTO)


def _formatar_valor(valor, percentual=False):
    if percentual:
        return f"{valor * 100:.0f}%"
    return f"{valor:,.0f}".replace(",", ".")


def _barras_horizontais(eixo, rotulos, series, erros=None):
    quantidade = len(series)
    altura = 0.8 / quantidade
    for indice, (nome, valores, cor) in enumerate(series):
        posicoes = [
            posicao + (indice - (quantidade - 1) / 2) * altura
            for posicao in range(len(rotulos))
        ]
        erro = None if erros is None else erros[indice]
        eixo.barh(
            posicoes,
            valores,
            height=altura * 0.9,
            color=cor,
            edgecolor=SUPERFICIE,
            linewidth=1,
            xerr=erro,
            error_kw={"ecolor": TEXTO, "elinewidth": 0.8, "capsize": 2},
            label=nome,
        )
        for posicao, valor, folga in zip(
            posicoes, valores, erro if erro is not None else [0] * len(valores)
        ):
            eixo.annotate(
                _formatar_valor(valor),
                (valor + folga, posicao),
                xytext=(3, 0),
                textcoords="offset points",
                va="center",
                fontsize=6.5,
                color=TEXTO,
            )
    eixo.set_yticks(range(len(rotulos)))
    eixo.set_yticklabels(rotulos, color=TEXTO, fontsize=8.5)
    eixo.invert_yaxis()
    eixo.grid(axis="y", visible=False)
    eixo.margins(x=0.12)


def _barras_verticais(eixo, rotulos, series, percentual=False):
    quantidade = len(series)
    largura = 0.8 / quantidade
    for indice, (nome, valores, cor) in enumerate(series):
        posicoes = [
            posicao + (indice - (quantidade - 1) / 2) * largura
            for posicao in range(len(rotulos))
        ]
        presentes = [(p, v) for p, v in zip(posicoes, valores) if v is not None]
        eixo.bar(
            [p for p, _ in presentes],
            [v for _, v in presentes],
            width=largura * 0.9,
            color=cor,
            edgecolor=SUPERFICIE,
            linewidth=1,
            label=nome,
        )
        for posicao, valor in zip(posicoes, valores):
            texto = "—" if valor is None else _formatar_valor(valor, percentual)
            eixo.annotate(
                texto,
                (posicao, 0 if valor is None else valor),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                fontsize=6.5,
                color=TEXTO,
            )
    eixo.set_xticks(range(len(rotulos)))
    eixo.set_xticklabels(rotulos, color=TEXTO, fontsize=8.5)
    eixo.grid(axis="x", visible=False)
    eixo.margins(y=0.12)


def _serie(linhas, **filtros):
    selecionadas = [
        linha
        for linha in linhas
        if all(linha[chave] == valor for chave, valor in filtros.items())
    ]
    return sorted(selecionadas, key=lambda linha: linha["ttl"])


def _nomes_presentes(linhas):
    presentes = {linha["topologia"] for linha in linhas}
    return [config.nome for config in TOPOLOGIAS_DO_ESTUDO if config.nome in presentes]


def tabela_em_imagem(titulo, cabecalho, registros, caminho):
    textos = [[str(celula) for celula in linha] for linha in registros]
    larguras = [
        max(len(str(cabecalho[coluna])), *(len(linha[coluna]) for linha in textos))
        for coluna in range(len(cabecalho))
    ]
    largura = max(6.0, 0.085 * sum(larguras) + 0.35 * len(cabecalho))
    altura = 0.33 * (len(textos) + 1) + 0.9
    figura, eixo = plt.subplots(figsize=(largura, altura))
    figura.patch.set_facecolor(SUPERFICIE)
    eixo.axis("off")
    tabela = eixo.table(
        cellText=textos, colLabels=cabecalho, loc="center", cellLoc="center"
    )
    tabela.auto_set_font_size(False)
    tabela.set_fontsize(9)
    tabela.auto_set_column_width(list(range(len(cabecalho))))
    tabela.scale(1, 1.45)
    for (linha, _), celula in tabela.get_celld().items():
        celula.set_edgecolor(GRADE)
        celula.get_text().set_color(TEXTO)
        if linha == 0:
            celula.set_facecolor(CABECALHO_DA_TABELA)
            celula.get_text().set_fontweight("bold")
        else:
            celula.set_facecolor(FAIXA_DA_TABELA if linha % 2 == 0 else SUPERFICIE)
    eixo.set_title(titulo, color=TEXTO, fontsize=11, fontweight="bold", pad=10)
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(caminho, dpi=150, facecolor=SUPERFICIE, bbox_inches="tight")
    plt.close(figura)


def grafico_topologias(linhas, algoritmo, caminho):
    nome = NOMES_DOS_ALGORITMOS[algoritmo]
    figura, eixos = _nova_figura(2, len(GRUPOS), 18, 7.5, sharex=True)
    presentes = {linha["topologia"] for linha in linhas}
    for coluna, (titulo, nomes) in enumerate(GRUPOS):
        for posicao, topologia in enumerate(n for n in nomes if n in presentes):
            serie = _serie(linhas, topologia=topologia, algoritmo=algoritmo)
            estilo = {
                "color": SERIES[posicao],
                "marker": MARCADORES[posicao],
                "markersize": 4.5,
                "linewidth": 1.8,
                "label": ROTULOS[topologia],
            }
            ttls = [linha["ttl"] for linha in serie]
            eixos[0][coluna].plot(ttls, [l["sucesso"] for l in serie], **estilo)
            eixos[1][coluna].plot(ttls, [l["mensagens_media"] for l in serie], **estilo)
        eixos[0][coluna].set_title(titulo, fontsize=10)
        eixos[0][coluna].set_ylim(-0.02, 1.02)
        _eixo_logaritmico(eixos[1][coluna], "y")
        eixos[1][coluna].set_xlabel("TTL")
        _legenda(eixos[0][coluna], loc="lower right")
        for linha in range(2):
            _eixo_logaritmico(eixos[linha][coluna], "x")
    eixos[0][0].set_ylabel("taxa de sucesso")
    eixos[1][0].set_ylabel("mensagens por busca")
    _salvar(figura, caminho, f"{nome}: sucesso e custo conforme o TTL, por topologia")


def _linhas_do_algoritmo(linhas, algoritmo):
    return sorted(
        (linha for linha in linhas if linha["algoritmo"] == algoritmo),
        key=lambda linha: ORDEM[linha["topologia"]],
    )


def grafico_custo_por_topologia(linhas, caminho):
    figura, eixos = _nova_figura(1, 1, 10, 8)
    eixo = eixos[0][0]
    series, erros = [], []
    for indice, algoritmo in enumerate(("flooding", "random_walk")):
        selecionadas = _linhas_do_algoritmo(linhas, algoritmo)
        series.append(
            (
                NOMES_DOS_ALGORITMOS[algoritmo],
                [linha["mensagens_media"] for linha in selecionadas],
                SERIES[indice],
            )
        )
        erros.append([linha["mensagens_ic95"] for linha in selecionadas])
    rotulos = [ROTULOS[linha["topologia"]] for linha in _linhas_do_algoritmo(linhas, "flooding")]
    _barras_horizontais(eixo, rotulos, series, erros)
    eixo.set_xlabel("mensagens por busca (média ± IC95%)")
    _legenda(eixo, loc="lower right")
    _salvar(
        figura,
        caminho,
        "Custo médio por busca no menor TTL com sucesso ≥ 95%",
    )


def grafico_cauda(linhas, caminho):
    figura, eixos = _nova_figura(1, 2, 16, 8, sharey=True)
    campos = (
        ("mediana", "mensagens_mediana"),
        ("p95", "mensagens_p95"),
        ("p99", "mensagens_p99"),
    )
    for coluna, algoritmo in enumerate(("flooding", "random_walk")):
        eixo = eixos[0][coluna]
        selecionadas = _linhas_do_algoritmo(linhas, algoritmo)
        series = [
            (nome, [linha[campo] for linha in selecionadas], SERIES[indice])
            for indice, (nome, campo) in enumerate(campos)
        ]
        rotulos = [ROTULOS[linha["topologia"]] for linha in selecionadas]
        _barras_horizontais(eixo, rotulos, series)
        eixo.set_title(NOMES_DOS_ALGORITMOS[algoritmo], fontsize=10)
        eixo.set_xlabel("mensagens por busca")
        _legenda(eixo, loc="lower right")
    _salvar(figura, caminho, "Cauda do custo por busca: mediana, p95 e p99")


def grafico_boxplot(amostras, caminho):
    figura, eixos = _nova_figura(1, 2, 16, 8, sharey=True)
    nomes = [config.nome for config in TOPOLOGIAS_DO_ESTUDO]
    for coluna, algoritmo in enumerate(("flooding", "random_walk")):
        eixo = eixos[0][coluna]
        caixas = eixo.boxplot(
            [amostras[(nome, algoritmo)] for nome in nomes],
            orientation="horizontal",
            whis=(5, 95),
            showfliers=False,
            showmeans=True,
            patch_artist=True,
            tick_labels=[ROTULOS[nome] for nome in nomes],
            meanprops={
                "marker": "D",
                "markerfacecolor": SUPERFICIE,
                "markeredgecolor": TEXTO,
                "markersize": 4,
            },
            medianprops={"color": TEXTO, "linewidth": 1.4},
            whiskerprops={"color": TEXTO_SECUNDARIO},
            capprops={"color": TEXTO_SECUNDARIO},
        )
        for caixa in caixas["boxes"]:
            caixa.set_facecolor(SERIES[coluna])
            caixa.set_edgecolor(SUPERFICIE)
        _eixo_logaritmico(eixo, "x")
        eixo.invert_yaxis()
        eixo.set_title(NOMES_DOS_ALGORITMOS[algoritmo], fontsize=10)
        eixo.set_xlabel("mensagens por busca (caixa: quartis; barras: p5–p95; ◇ média)")
        eixo.tick_params(axis="y", labelcolor=TEXTO, labelsize=8.5)
    _salvar(figura, caminho, "Distribuição do custo por busca em cada topologia")


def _ecdf(valores):
    ordenados = sorted(valores)
    total = len(ordenados)
    return ordenados, [(posicao + 1) / total for posicao in range(total)]


def grafico_ecdf(amostras, caminho):
    nomes = [nome for nome in NOMES_DO_SUBCONJUNTO]
    figura, eixos = _nova_figura(1, len(nomes), 4.4 * len(nomes), 4.6, sharey=True)
    for coluna, nome in enumerate(nomes):
        eixo = eixos[0][coluna]
        for indice, algoritmo in enumerate(("flooding", "random_walk")):
            x, y = _ecdf(amostras[(nome, algoritmo)])
            eixo.step(
                x,
                y,
                where="post",
                color=SERIES[indice],
                linewidth=1.8,
                label=NOMES_DOS_ALGORITMOS[algoritmo],
            )
        _eixo_logaritmico(eixo, "x")
        eixo.set_title(ROTULOS[nome], fontsize=10)
        eixo.set_xlabel("mensagens por busca")
        eixo.set_ylim(0, 1.02)
        _legenda(eixo, loc="lower right")
    eixos[0][0].set_ylabel("fração das buscas com custo ≤ x")
    _salvar(figura, caminho, "Distribuição acumulada do custo por busca")


def grafico_variacao(linhas, variavel, rotulo_x, caminho, titulo):
    figura, eixos = _nova_figura(1, 2, 13, 5.2)
    nomes = _nomes_presentes(linhas)
    for coluna, algoritmo in enumerate(("flooding", "random_walk")):
        eixo = eixos[0][coluna]
        for posicao, topologia in enumerate(nomes):
            valores = sorted({l[variavel] for l in linhas if l["topologia"] == topologia})
            pontos = []
            for valor in valores:
                serie = [
                    l
                    for l in linhas
                    if l["topologia"] == topologia
                    and l[variavel] == valor
                    and l["algoritmo"] == algoritmo
                ]
                escolhida = menor_ttl_para(serie)
                if escolhida is not None:
                    pontos.append((valor, escolhida["mensagens_media"]))
            if not pontos:
                continue
            eixo.plot(
                [p[0] for p in pontos],
                [p[1] for p in pontos],
                color=SERIES[posicao],
                marker=MARCADORES[posicao],
                markersize=6,
                linewidth=1.8,
                label=ROTULOS[topologia],
            )
        _eixo_logaritmico(eixo, "x")
        _eixo_logaritmico(eixo, "y")
        eixo.set_xlabel(rotulo_x)
        eixo.set_title(NOMES_DOS_ALGORITMOS[algoritmo], fontsize=10)
        _legenda(eixo, loc="best")
    eixos[0][0].set_ylabel("mensagens por busca (sucesso ≥ 95%)")
    _salvar(figura, caminho, titulo)


def grafico_replicacao(linhas, caminho):
    nomes = _nomes_presentes(linhas)
    replicas = sorted({linha["replicas"] for linha in linhas})
    figura, eixos = _nova_figura(1, 2, 14, 5.4)
    for coluna, algoritmo in enumerate(("flooding", "random_walk")):
        series = []
        for indice, quantidade in enumerate(replicas):
            valores = []
            for nome in nomes:
                serie = [
                    l
                    for l in linhas
                    if l["topologia"] == nome
                    and l["replicas"] == quantidade
                    and l["algoritmo"] == algoritmo
                ]
                escolhida = menor_ttl_para(serie)
                valores.append(None if escolhida is None else escolhida["mensagens_media"])
            series.append((f"{quantidade} réplica(s)", valores, SERIES[indice]))
        eixo = eixos[0][coluna]
        _barras_verticais(eixo, [ROTULOS[nome] for nome in nomes], series)
        eixo.set_title(NOMES_DOS_ALGORITMOS[algoritmo], fontsize=10)
        _legenda(eixo, loc="upper right")
    eixos[0][0].set_ylabel("mensagens por busca (sucesso ≥ 95%)")
    _salvar(figura, caminho, "Efeito da replicação dos recursos (— = não atinge 95%)")


def grafico_informed(linhas, caminho):
    nomes = _nomes_presentes(linhas)
    figura, eixos = _nova_figura(2, len(nomes), 4.2 * len(nomes), 7, sharex=True)
    for coluna, topologia in enumerate(nomes):
        for linha_do_grafico, base in enumerate(("flooding", "random_walk")):
            eixo = eixos[linha_do_grafico][coluna]
            for indice, algoritmo in enumerate((base, f"informed_{base}")):
                serie = sorted(
                    [
                        l
                        for l in linhas
                        if l["topologia"] == topologia and l["algoritmo"] == algoritmo
                    ],
                    key=lambda l: l["janela"],
                )
                eixo.plot(
                    [l["janela"] for l in serie],
                    [l["mensagens_media"] for l in serie],
                    color=SERIES[indice],
                    marker=MARCADORES[indice],
                    markersize=5,
                    linewidth=1.8,
                    label=algoritmo,
                )
            eixo.set_ylim(bottom=0)
            _eixo_inteiro(eixo, "x")
            _legenda(eixo, loc="best")
            if linha_do_grafico == 0:
                eixo.set_title(ROTULOS[topologia], fontsize=10)
            if coluna == 0:
                eixo.set_ylabel(f"{NOMES_DOS_ALGORITMOS[base]}: mensagens por busca")
        eixos[1][coluna].set_xlabel("janela de buscas da sessão")
    _salvar(figura, caminho, "Versões informed: custo ao longo de uma sessão (popularidade Zipf)")


def grafico_informed_resumo(linhas, caminho):
    nomes = _nomes_presentes(linhas)
    ultima = max(linha["janela"] for linha in linhas)
    figura, eixos = _nova_figura(2, 2, 14, 8)
    metricas = (("mensagens_media", "mensagens por busca"), ("sucesso", "taxa de sucesso"))
    for coluna, base in enumerate(("flooding", "random_walk")):
        for linha_do_grafico, (campo, rotulo_y) in enumerate(metricas):
            cego, frio, quente = [], [], []
            for nome in nomes:
                por_janela = {
                    algoritmo: {
                        l["janela"]: l[campo]
                        for l in linhas
                        if l["topologia"] == nome and l["algoritmo"] == algoritmo
                    }
                    for algoritmo in (base, f"informed_{base}")
                }
                cego.append(sum(por_janela[base].values()) / len(por_janela[base]))
                frio.append(por_janela[f"informed_{base}"][1])
                quente.append(por_janela[f"informed_{base}"][ultima])
            eixo = eixos[linha_do_grafico][coluna]
            _barras_verticais(
                eixo,
                [ROTULOS[nome] for nome in nomes],
                [
                    ("cego (média da sessão)", cego, SERIES[0]),
                    ("informed: 1ª janela (cache frio)", frio, SERIES[1]),
                    ("informed: última janela (cache aquecido)", quente, SERIES[2]),
                ],
                percentual=campo == "sucesso",
            )
            eixo.set_ylabel(rotulo_y)
            if campo == "sucesso":
                eixo.set_ylim(0, 1.15)
            if linha_do_grafico == 0:
                eixo.set_title(NOMES_DOS_ALGORITMOS[base], fontsize=10)
            eixo.margins(y=0.2)
    figura.legend(
        *eixos[0][0].get_legend_handles_labels(),
        loc="lower center",
        ncol=3,
        frameon=False,
        fontsize=8.5,
    )
    figura.subplots_adjust(bottom=0.1)
    _salvar(figura, caminho, "Informed: cache frio contra cache aquecido", rect=(0, 0.05, 1, 0.95))


def grafico_teoria(linhas_flooding, linhas_random_walk, caminho):
    figura, eixos = _nova_figura(1, 2, 12, 5)
    eixo = eixos[0][0]
    graus = sorted({linha["grau"] for linha in linhas_flooding})
    for posicao, grau in enumerate(graus):
        serie = [linha for linha in linhas_flooding if linha["grau"] == grau]
        rodadas = [linha["rodada"] for linha in serie]
        eixo.plot(
            rodadas,
            [linha["previsto"] for linha in serie],
            color=SERIES[posicao],
            linestyle="--",
            linewidth=1.2,
        )
        eixo.plot(
            rodadas,
            [linha["medido"] for linha in serie],
            color=SERIES[posicao],
            marker=MARCADORES[posicao],
            linestyle="none",
            markersize=6,
            label=f"d = {grau}",
        )
    eixo.plot([], [], color=TEXTO_SECUNDARIO, linestyle="--", label="previsto: d(d−1)^(k−1)")
    _eixo_logaritmico(eixo, "y")
    _eixo_inteiro(eixo, "x")
    eixo.set_xlabel("rodada k")
    eixo.set_ylabel("mensagens de consulta na rodada")
    eixo.set_title("flooding em grafo regular: medido × fórmula dos slides", fontsize=10)
    _legenda(eixo, loc="upper left")

    eixo = eixos[0][1]
    graus = [linha["grau"] for linha in linhas_random_walk]
    eixo.axhline(1, color=TEXTO_SECUNDARIO, linestyle="--", linewidth=1.2, label="N/r (ingênuo)")
    eixo.plot(
        graus,
        [linha["fator_previsto"] for linha in linhas_random_walk],
        color=SERIES[1],
        marker=MARCADORES[1],
        linewidth=1.8,
        markersize=7,
        label="(d−1)/(d−2)",
    )
    eixo.plot(
        graus,
        [linha["razao_medida"] for linha in linhas_random_walk],
        color=SERIES[0],
        marker=MARCADORES[0],
        linestyle="none",
        markersize=7,
        label="medido",
    )
    eixo.set_ylim(0.9, max(linha["fator_previsto"] for linha in linhas_random_walk) * 1.1)
    _eixo_inteiro(eixo, "x")
    eixo.set_xlabel("grau d")
    eixo.set_ylabel("passos médios até achar ÷ (N/r)")
    eixo.set_title("random walk em grafo regular: passos até o recurso", fontsize=10)
    _legenda(eixo, loc="upper right")
    _salvar(figura, caminho, "Conferência com a teoria")