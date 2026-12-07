from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

from p2p.experimentos import TOPOLOGIAS_DO_ESTUDO, linha_do_custo
from p2p.tabelas import ORDEM, ROTULOS

SUPERFICIE = "#ffffff"
TEXTO = "#191919"
TEXTO_SECUNDARIO = "#666666"
GRADE = "#e4e4e4"
CABECALHO_DA_TABELA = "#e8eef8"
FAIXA_DA_TABELA = "#f6f7f9"
# Cada algoritmo tem sempre a mesma cor: azul = flooding, laranja = random walk;
# tom escuro = versão sem cache, tom claro = versão informed (com cache).
COR_DO_ALGORITMO = {
    "flooding": "#0072B2",
    "informed_flooding": "#7DC3EE",
    "random_walk": "#C2410C",
    "informed_random_walk": "#F4A86A",
}

NOMES_DOS_ALGORITMOS = {
    "flooding": "flooding",
    "informed_flooding": "informed flooding",
    "random_walk": "random walk",
    "informed_random_walk": "informed random walk",
}
ALGORITMOS_NA_ORDEM = tuple(COR_DO_ALGORITMO)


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


def _barras_horizontais(eixo, rotulos, series, erros=None, inverter=True):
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
    if inverter:
        eixo.invert_yaxis()
    eixo.grid(axis="y", visible=False)
    eixo.margins(x=0.12)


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


def tabela_em_imagem(titulo, cabecalho, registros, caminho, grupo=1):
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
            celula.set_facecolor(
                FAIXA_DA_TABELA if ((linha - 1) // grupo) % 2 == 1 else SUPERFICIE
            )
    eixo.set_title(titulo, color=TEXTO, fontsize=11, fontweight="bold", pad=10)
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(caminho, dpi=150, facecolor=SUPERFICIE, bbox_inches="tight")
    plt.close(figura)


def grafico_topologias(linhas, algoritmo, caminho):
    cor = COR_DO_ALGORITMO[algoritmo]
    nomes = [n for n in _nomes_presentes(linhas)]
    colunas = 4
    quantidade_de_linhas = -(-len(nomes) // colunas)
    figura, eixos = _nova_figura(quantidade_de_linhas, colunas, 16, 3.3 * quantidade_de_linhas)
    for eixo, nome in zip(eixos.flat, nomes):
        serie = _serie(linhas, topologia=nome, algoritmo=algoritmo)
        eixo.plot(
            [l["ttl"] for l in serie],
            [l["sucesso"] for l in serie],
            color=cor,
            marker="o",
            markersize=3.5,
            linewidth=1.8,
        )
        eixo.axhline(0.95, color=TEXTO_SECUNDARIO, linestyle="--", linewidth=0.9)
        escolhida = linha_do_custo(serie)
        if escolhida is not None:
            eixo.scatter(
                [escolhida["ttl"]], [escolhida["sucesso"]], s=46, color=TEXTO, zorder=3
            )
            eixo.annotate(
                f"TTL {escolhida['ttl']}: {_formatar_valor(escolhida['mensagens_media'])} msgs",
                (escolhida["ttl"], escolhida["sucesso"]),
                xytext=(6, -14),
                textcoords="offset points",
                fontsize=7.5,
                color=TEXTO,
            )
        eixo.set_title(ROTULOS[nome], fontsize=9.5)
        eixo.set_ylim(-0.02, 1.08)
        eixo.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v * 100:.0f}%"))
    for eixo in list(eixos.flat)[len(nomes):]:
        eixo.set_visible(False)
    for eixo in eixos[-1]:
        eixo.set_xlabel("TTL")
    for linha in eixos:
        linha[0].set_ylabel("taxa de sucesso")
    _salvar(
        figura,
        caminho,
        f"{NOMES_DOS_ALGORITMOS[algoritmo]}: sucesso conforme o TTL "
        "(ponto = menor TTL com sucesso ≥ 95%, linha tracejada = 95%)",
    )


def _linhas_do_algoritmo(linhas, algoritmo):
    return sorted(
        (linha for linha in linhas if linha["algoritmo"] == algoritmo),
        key=lambda linha: ORDEM[linha["topologia"]],
    )


def _series_por_algoritmo(linhas, campo, campo_erro=None):
    series, erros = [], []
    for algoritmo in ALGORITMOS_NA_ORDEM:
        selecionadas = _linhas_do_algoritmo(linhas, algoritmo)
        series.append(
            (
                NOMES_DOS_ALGORITMOS[algoritmo],
                [linha[campo] for linha in selecionadas],
                COR_DO_ALGORITMO[algoritmo],
            )
        )
        if campo_erro:
            erros.append([linha[campo_erro] for linha in selecionadas])
    rotulos = [
        ROTULOS[linha["topologia"]] for linha in _linhas_do_algoritmo(linhas, "flooding")
    ]
    return rotulos, series, erros


def grafico_custo_por_topologia(linhas, caminho):
    figura, eixos = _nova_figura(1, 1, 11, 15)
    eixo = eixos[0][0]
    rotulos, series, erros = _series_por_algoritmo(linhas, "mensagens_media", "mensagens_ic95")
    _barras_horizontais(eixo, rotulos, series, erros)
    eixo.set_xlabel("mensagens por busca (média ± IC95%)")
    _legenda(eixo, loc="lower right")
    _salvar(
        figura,
        caminho,
        "Mensagens por busca em cada topologia (TTL escolhido na varredura, com sucesso ≥ 95%)",
    )


def grafico_cauda(linhas, caminho):
    figura, eixos = _nova_figura(1, 2, 18, 15, sharey=True)
    for coluna, (titulo, campo) in enumerate(
        (("p95: 5% das buscas custam mais que isso", "mensagens_p95"),
         ("p99: 1% das buscas custam mais que isso", "mensagens_p99"))
    ):
        eixo = eixos[0][coluna]
        rotulos, series, _ = _series_por_algoritmo(linhas, campo)
        _barras_horizontais(eixo, rotulos, series, inverter=coluna == 0)
        eixo.set_title(titulo, fontsize=10)
        eixo.set_xlabel("mensagens por busca")
    _legenda(eixos[0][1], loc="lower right")
    _salvar(figura, caminho, "Buscas mais caras: percentis 95 e 99 do custo")


def grafico_por_topologia(linhas, variavel, rotulo_x, caminho, titulo):
    nomes = _nomes_presentes(linhas)
    figura, eixos = _nova_figura(1, len(nomes), 4.4 * len(nomes), 4.8)
    for coluna, nome in enumerate(nomes):
        eixo = eixos[0][coluna]
        for algoritmo in ALGORITMOS_NA_ORDEM:
            pontos = []
            for valor in sorted({l[variavel] for l in linhas if l["topologia"] == nome}):
                serie = _serie(
                    linhas, topologia=nome, algoritmo=algoritmo, **{variavel: valor}
                )
                escolhida = linha_do_custo(serie)
                if escolhida is not None:
                    pontos.append((valor, escolhida["mensagens_media"]))
            if pontos:
                eixo.plot(
                    [p[0] for p in pontos],
                    [p[1] for p in pontos],
                    color=COR_DO_ALGORITMO[algoritmo],
                    marker="o" if "informed" not in algoritmo else "s",
                    markersize=4.5,
                    linewidth=1.8,
                    label=NOMES_DOS_ALGORITMOS[algoritmo],
                )
        _eixo_logaritmico(eixo, "x")
        valores_x = sorted({l[variavel] for l in linhas if l["topologia"] == nome})
        eixo.set_xticks(valores_x)
        eixo.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        eixo.xaxis.set_minor_formatter(NullFormatter())
        eixo.set_title(ROTULOS[nome], fontsize=10)
        eixo.set_xlabel(rotulo_x)
        eixo.set_ylim(bottom=0)
        eixo.set_ylabel("mensagens por busca (TTL com sucesso ≥ 95%)")
    _legenda(eixos[0][0], loc="upper left")
    _salvar(figura, caminho, titulo)


def grafico_informed(linhas, caminho):
    nomes = _nomes_presentes(linhas)
    ultima = max(linha["janela"] for linha in linhas)
    figura, eixos = _nova_figura(1, 2, 14, 5.6, sharey=False)
    largura = 0.26
    for coluna, base in enumerate(("flooding", "random_walk")):
        eixo = eixos[0][coluna]
        informado = f"informed_{base}"
        sem_cache, frio, quente = [], [], []
        for nome in nomes:
            por_janela = {
                algoritmo: {
                    l["janela"]: l["mensagens_media"]
                    for l in linhas
                    if l["topologia"] == nome and l["algoritmo"] == algoritmo
                }
                for algoritmo in (base, informado)
            }
            sem_cache.append(sum(por_janela[base].values()) / len(por_janela[base]))
            frio.append(por_janela[informado][1])
            quente.append(por_janela[informado][ultima])
        grupos = (
            ("sem cache (média da sessão)", sem_cache, COR_DO_ALGORITMO[base], None),
            ("informed: cache vazio (1ª janela)", frio, COR_DO_ALGORITMO[informado], "///"),
            ("informed: cache aquecido (última janela)", quente, COR_DO_ALGORITMO[informado], None),
        )
        for indice, (nome_do_grupo, valores, cor, hachura) in enumerate(grupos):
            posicoes = [p + (indice - 1) * largura for p in range(len(nomes))]
            eixo.bar(
                posicoes,
                valores,
                width=largura * 0.92,
                color=cor,
                hatch=hachura,
                edgecolor=TEXTO_SECUNDARIO if hachura else SUPERFICIE,
                linewidth=0.6,
                label=nome_do_grupo,
            )
            for posicao, valor in zip(posicoes, valores):
                eixo.annotate(
                    _formatar_valor(valor),
                    (posicao, valor),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    fontsize=7,
                    color=TEXTO,
                )
        eixo.set_xticks(range(len(nomes)))
        eixo.set_xticklabels([ROTULOS[n] for n in nomes], color=TEXTO, fontsize=9)
        eixo.grid(axis="x", visible=False)
        eixo.margins(y=0.38)
        eixo.set_title(NOMES_DOS_ALGORITMOS[base], fontsize=10)
        eixo.set_ylabel("mensagens por busca")
        _legenda(eixo, loc="upper right")
    _salvar(figura, caminho, "Versões informed: cache vazio contra cache aquecido")