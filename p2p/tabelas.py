import math
from collections import defaultdict

from p2p.experimentos import ALGORITMOS_CEGOS, TOPOLOGIAS_DO_ESTUDO, menor_ttl_para

ROTULOS = {config.nome: config.rotulo for config in TOPOLOGIAS_DO_ESTUDO}
ORDEM = {config.nome: posicao for posicao, config in enumerate(TOPOLOGIAS_DO_ESTUDO)}
ROTULOS_DOS_ALGORITMOS = {"flooding": "flooding", "random_walk": "random walk"}


def numero(valor, casas=1):
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def agrupar(linhas, *chaves):
    grupos = defaultdict(list)
    for linha in linhas:
        grupos[tuple(linha[chave] for chave in chaves)].append(linha)
    return grupos


def custo_para_sucesso(linhas, alvo=0.95):
    escolhida = menor_ttl_para(linhas, alvo)
    if escolhida is None:
        return "—", "—"
    return str(escolhida["ttl"]), numero(escolhida["mensagens_media"], 0)


def tabela_topologias(linhas, alvo=0.95):
    grupos = agrupar(linhas, "topologia", "algoritmo")
    registros = []
    for nome in sorted({linha["topologia"] for linha in linhas}, key=ORDEM.get):
        amostra = next(linha for linha in linhas if linha["topologia"] == nome)
        celulas = [
            ROTULOS[nome],
            numero(amostra["grau_medio"]),
            amostra["grau_max"],
            amostra["diametro"],
        ]
        for algoritmo in ALGORITMOS_CEGOS:
            celulas.extend(custo_para_sucesso(grupos[(nome, algoritmo)], alvo))
        registros.append(celulas)
    cabecalho = [
        "topologia",
        "grau médio",
        "grau máx.",
        "diâmetro",
        "flooding: TTL",
        "flooding: mensagens",
        "random walk: TTL",
        "random walk: mensagens",
    ]
    return cabecalho, registros


def tabela_variacao(linhas, variavel, rotulo_variavel, alvo=0.95):
    grupos = agrupar(linhas, "topologia", variavel, "algoritmo")
    chaves = sorted(
        {(linha["topologia"], linha[variavel]) for linha in linhas},
        key=lambda chave: (ORDEM[chave[0]], chave[1]),
    )
    registros = []
    for nome, valor in chaves:
        celulas = [ROTULOS[nome], valor]
        for algoritmo in ALGORITMOS_CEGOS:
            celulas.extend(custo_para_sucesso(grupos[(nome, valor, algoritmo)], alvo))
        registros.append(celulas)
    cabecalho = [
        "topologia",
        rotulo_variavel,
        "flooding: TTL",
        "flooding: mensagens",
        "random walk: TTL",
        "random walk: mensagens",
    ]
    return cabecalho, registros


def tabela_distribuicao(linhas):
    ordenadas = sorted(
        linhas, key=lambda linha: (ORDEM[linha["topologia"]], linha["algoritmo"])
    )
    registros = [
        [
            ROTULOS[linha["topologia"]],
            ROTULOS_DOS_ALGORITMOS[linha["algoritmo"]],
            linha["ttl"],
            numero(linha["sucesso"] * 100, 0) + "%",
            f"{numero(linha['mensagens_media'], 0)} ± {numero(linha['mensagens_ic95'], 0)}",
            numero(linha["mensagens_mediana"], 0),
            numero(linha["mensagens_p95"], 0),
            numero(linha["mensagens_p99"], 0),
            numero(linha["mensagens_max"], 0),
        ]
        for linha in ordenadas
    ]
    cabecalho = [
        "topologia",
        "algoritmo",
        "TTL",
        "sucesso",
        "média ± IC95",
        "mediana",
        "p95",
        "p99",
        "máximo",
    ]
    return cabecalho, registros


def tabela_informed(linhas):
    grupos = agrupar(linhas, "topologia", "algoritmo")
    ultima = max(linha["janela"] for linha in linhas)
    registros = []
    for nome in sorted({linha["topologia"] for linha in linhas}, key=ORDEM.get):
        for algoritmo in (
            "flooding",
            "informed_flooding",
            "random_walk",
            "informed_random_walk",
        ):
            janelas = {linha["janela"]: linha for linha in grupos[(nome, algoritmo)]}
            primeira, final = janelas[1], janelas[ultima]
            registros.append(
                [
                    ROTULOS[nome],
                    algoritmo,
                    primeira["ttl"],
                    numero(primeira["sucesso"] * 100, 0) + "%",
                    numero(final["sucesso"] * 100, 0) + "%",
                    numero(primeira["mensagens_media"], 0),
                    numero(final["mensagens_media"], 0),
                ]
            )
    cabecalho = [
        "topologia",
        "algoritmo",
        "TTL",
        "sucesso (1ª janela)",
        "sucesso (última)",
        "mensagens (1ª janela)",
        "mensagens (última)",
    ]
    return cabecalho, registros


def tabela_flooding_por_rodada(linhas):
    registros = [
        [
            linha["grau"],
            linha["rodada"],
            numero(linha["medido"], 1),
            numero(linha["previsto"], 0),
            numero(linha["razao"], 3),
        ]
        for linha in linhas
    ]
    cabecalho = ["grau d", "rodada k", "medido", "d(d−1)^(k−1)", "medido / previsto"]
    return cabecalho, registros


def tabela_random_walk_regular(linhas):
    registros = [
        [
            linha["grau"],
            numero(linha["passos_medios"], 1),
            numero(linha["n_sobre_r"], 1),
            numero(linha["razao_medida"], 2),
            numero(linha["fator_previsto"], 2),
            numero(linha["previsto"], 1),
        ]
        for linha in linhas
    ]
    cabecalho = [
        "grau d",
        "passos médios",
        "N/r",
        "passos / (N/r)",
        "(d−1)/(d−2)",
        "(N/r)(d−1)/(d−2)",
    ]
    return cabecalho, registros
