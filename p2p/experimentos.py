import csv
import math
import random
import statistics
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from p2p.busca import executar_busca
from p2p.cache import criar_caches
from p2p.carga import gerar_consultas
from p2p.geracao import gerar_rede

ALVO_DE_SUCESSO = 0.95
ALVO_DE_SATURACAO = 0.99
CONFIRMACOES_DE_SATURACAO = 2
TOLERANCIA_DO_PLATO = 0.01
TETO_FLOODING = 1000
TETO_RANDOM_WALK_POR_NO = 20
PARAMETROS_DA_VARREDURA = {
    "flooding": {"ttl_inicial": 1, "fator": 1.25, "exigir_plato": True},
    "random_walk": {"ttl_inicial": 10, "fator": 1.5, "exigir_plato": False},
}


@dataclass(frozen=True)
class ConfigTopologia:
    nome: str
    rotulo: str
    tipo: str
    parametros: dict


TOPOLOGIAS_DO_ESTUDO = (
    ConfigTopologia("aleatoria_g3", "aleatória (grau 3)", "aleatoria", {"grau_medio": 3}),
    ConfigTopologia("aleatoria_g4", "aleatória (grau 4)", "aleatoria", {"grau_medio": 4}),
    ConfigTopologia("aleatoria_g8", "aleatória (grau 8)", "aleatoria", {"grau_medio": 8}),
    ConfigTopologia("regular_d3", "regular (d=3)", "aleatoria_regular", {"grau": 3}),
    ConfigTopologia("regular_d4", "regular (d=4)", "aleatoria_regular", {"grau": 4}),
    ConfigTopologia("regular_d6", "regular (d=6)", "aleatoria_regular", {"grau": 6}),
    ConfigTopologia("super_peer_5", "super-peer (5%)", "super_peer", {"fracao_super": 0.05}),
    ConfigTopologia("super_peer_10", "super-peer (10%)", "super_peer", {"fracao_super": 0.1}),
    ConfigTopologia("grade", "grade 2D", "grade", {}),
    ConfigTopologia("toro", "toro", "toro", {}),
    ConfigTopologia("power_law", "power-law", "power_law", {"m": 2}),
    ConfigTopologia("anel", "anel (p=0)", "small_world", {"p": 0}),
    ConfigTopologia("small_world", "small-world (p=0,1)", "small_world", {"p": 0.1}),
    ConfigTopologia("quase_aleatoria", "quase aleatória (p=1)", "small_world", {"p": 1}),
    ConfigTopologia("comunidades", "comunidades", "comunidades", {}),
    ConfigTopologia("geometrica", "geométrica", "geometrica", {}),
)

NOMES_DO_SUBCONJUNTO = ("aleatoria_g4", "power_law", "small_world", "toro")
ALGORITMOS_CEGOS = ("flooding", "random_walk")
ALGORITMOS_DO_ESTUDO = (
    "flooding",
    "informed_flooding",
    "random_walk",
    "informed_random_walk",
)


def topologias_por_nome(nomes):
    por_nome = {config.nome: config for config in TOPOLOGIAS_DO_ESTUDO}
    return [por_nome[nome] for nome in nomes]


@dataclass(frozen=True)
class Escala:
    nome: str
    num_nos: int
    replicas: int
    consultas: int
    redes_por_caso: int
    tamanhos: tuple
    consultas_por_tamanho: int
    replicas_estudadas: tuple
    realizacoes: int
    consultas_por_realizacao: int
    sessao: int
    janelas: int
    expoente_zipf: float


ESCALAS = {
    "rapido": Escala(
        nome="rapido",
        num_nos=200,
        replicas=4,
        consultas=30,
        redes_por_caso=2,
        tamanhos=(100, 200),
        consultas_por_tamanho=20,
        replicas_estudadas=(1, 4, 20),
        realizacoes=2,
        consultas_por_realizacao=30,
        sessao=100,
        janelas=4,
        expoente_zipf=1.2,
    ),
    "completo": Escala(
        nome="completo",
        num_nos=1000,
        replicas=10,
        consultas=100,
        redes_por_caso=5,
        tamanhos=(100, 500, 1000, 2500, 5000, 10000),
        consultas_por_tamanho=40,
        replicas_estudadas=(1, 2, 5, 10, 20, 50),
        realizacoes=5,
        consultas_por_realizacao=200,
        sessao=1000,
        janelas=10,
        expoente_zipf=1.2,
    ),
    "extenso": Escala(
        nome="extenso",
        num_nos=1000,
        replicas=10,
        consultas=100,
        redes_por_caso=10,
        tamanhos=(100, 250, 500, 1000, 2500, 5000, 10000),
        consultas_por_tamanho=40,
        replicas_estudadas=(1, 2, 5, 10, 20, 50, 100),
        realizacoes=20,
        consultas_por_realizacao=500,
        sessao=2000,
        janelas=10,
        expoente_zipf=1.2,
    ),
}


def aleatorio_de(semente, *partes):
    return random.Random("|".join(str(parte) for parte in (semente, *partes)))


def semente_derivada(semente, *partes):
    return aleatorio_de(semente, *partes).getrandbits(32)


@dataclass(frozen=True)
class Medicao:
    encontrado: bool
    mensagens: int
    consultas: int
    nos_envolvidos: int
    rodadas: int
    por_cache: bool


def medir(resultado):
    return Medicao(
        encontrado=resultado.encontrado,
        mensagens=resultado.mensagens_total,
        consultas=resultado.mensagens_consulta,
        nos_envolvidos=resultado.num_nos_envolvidos,
        rodadas=resultado.rodadas,
        por_cache=resultado.por_cache,
    )


def avaliar(rede, algoritmo, ttl, consultas, aleatorio):
    caches = criar_caches(rede)
    return [
        medir(executar_busca(rede, caches, origem, recurso, ttl, algoritmo, aleatorio))
        for origem, recurso in consultas
    ]


def percentil(valores, p):
    ordenados = sorted(valores)
    posicao = (len(ordenados) - 1) * p / 100
    base = math.floor(posicao)
    if base + 1 >= len(ordenados):
        return float(ordenados[base])
    return ordenados[base] + (ordenados[base + 1] - ordenados[base]) * (posicao - base)


def _estatistica_de(valores, funcao):
    return funcao(valores) if valores else math.nan


def resumir(medicoes):
    total = len(medicoes)
    mensagens = [medicao.mensagens for medicao in medicoes]
    bem_sucedidas = [medicao for medicao in medicoes if medicao.encontrado]
    rodadas_sucesso = [medicao.rodadas for medicao in bem_sucedidas]
    desvio = statistics.stdev(mensagens) if total > 1 else 0.0
    return {
        "buscas": total,
        "sucesso": len(bem_sucedidas) / total,
        "mensagens_media": statistics.fmean(mensagens),
        "mensagens_desvio": desvio,
        "mensagens_ic95": 1.96 * desvio / math.sqrt(total),
        "mensagens_mediana": statistics.median(mensagens),
        "mensagens_p95": percentil(mensagens, 95),
        "mensagens_p99": percentil(mensagens, 99),
        "mensagens_max": max(mensagens),
        "mensagens_media_sucesso": _estatistica_de(
            [m.mensagens for m in bem_sucedidas], statistics.fmean
        ),
        "nos_media": statistics.fmean(m.nos_envolvidos for m in medicoes),
        "rodadas_media": statistics.fmean(m.rodadas for m in medicoes),
        "rodadas_sucesso_mediana": _estatistica_de(rodadas_sucesso, statistics.median),
        "rodadas_sucesso_p95": _estatistica_de(
            rodadas_sucesso, lambda valores: percentil(valores, 95)
        ),
        "respostas_por_cache": (
            sum(1 for m in bem_sucedidas if m.por_cache) / len(bem_sucedidas)
            if bem_sucedidas
            else math.nan
        ),
    }


def proximo_ttl(ttl, fator):
    if ttl < 8:
        return ttl + 1
    return max(ttl + 1, math.ceil(ttl * fator))


def teto_de_ttl(algoritmo, rede):
    if algoritmo == "flooding":
        return TETO_FLOODING
    return TETO_RANDOM_WALK_POR_NO * rede.num_nos


def avaliar_em_redes(pares, algoritmo, ttl, semente, contexto):
    medicoes = []
    for indice, (rede, consultas) in enumerate(pares):
        aleatorio = aleatorio_de(semente, contexto, algoritmo, ttl, indice)
        medicoes.extend(avaliar(rede, algoritmo, ttl, consultas, aleatorio))
    return medicoes


def varrer_ttl_em_redes(pares, algoritmo, semente, contexto):
    parametros = PARAMETROS_DA_VARREDURA[algoritmo]
    teto = max(teto_de_ttl(algoritmo, rede) for rede, _ in pares)
    linhas = []
    ttl = parametros["ttl_inicial"]
    saturadas = 0
    anterior = None
    while True:
        medicoes = avaliar_em_redes(pares, algoritmo, ttl, semente, contexto)
        linha = {"algoritmo": algoritmo, "ttl": ttl, **resumir(medicoes)}
        linhas.append(linha)
        saturadas = saturadas + 1 if linha["sucesso"] >= ALVO_DE_SATURACAO else 0
        custo = linha["mensagens_media"]
        estavel = not parametros["exigir_plato"] or (
            anterior is not None
            and abs(custo - anterior) / anterior < TOLERANCIA_DO_PLATO
        )
        if (saturadas >= CONFIRMACOES_DE_SATURACAO and estavel) or ttl >= teto:
            return linhas
        anterior = custo
        ttl = min(proximo_ttl(ttl, parametros["fator"]), teto)


def varrer_ttl(rede, algoritmo, consultas, semente, contexto):
    return varrer_ttl_em_redes([(rede, consultas)], algoritmo, semente, contexto)


def menor_ttl_para(linhas, alvo=ALVO_DE_SUCESSO):
    candidatas = [linha for linha in linhas if linha["sucesso"] >= alvo]
    return min(candidatas, key=lambda linha: linha["ttl"]) if candidatas else None


def linha_do_custo(linhas_do_algoritmo, alvo=ALVO_DE_SUCESSO):
    """Linha usada nas comparações: nas versões sem cache, a do menor TTL com
    sucesso >= alvo; nas versões informed, a única linha medida (no TTL da
    versão sem cache correspondente)."""
    if not linhas_do_algoritmo:
        return None
    if linhas_do_algoritmo[0]["algoritmo"].startswith("informed_"):
        return linhas_do_algoritmo[0]
    return menor_ttl_para(linhas_do_algoritmo, alvo)


def diametro(rede):
    maior = 0
    for origem in rede.nos:
        distancias = {origem: 0}
        fila = deque([origem])
        while fila:
            atual = fila.popleft()
            for vizinho in rede.vizinhos[atual]:
                if vizinho not in distancias:
                    distancias[vizinho] = distancias[atual] + 1
                    fila.append(vizinho)
        maior = max(maior, max(distancias.values()))
    return maior


def descrever_rede(rede):
    graus = [rede.grau(no) for no in rede.nos]
    return {
        "num_nos": rede.num_nos,
        "num_arestas": rede.num_arestas,
        "grau_medio": statistics.fmean(graus),
        "grau_max": max(graus),
    }


def rede_do_estudo(config, num_nos, replicas, semente, realizacao=0):
    return gerar_rede(
        config.tipo,
        num_nos,
        replicas,
        semente_derivada(semente, "rede", config.nome, num_nos, replicas, realizacao),
        **config.parametros,
    )


def _pares(config, num_nos, replicas, quantidade_redes, quantidade_consultas, semente, nome):
    pares = []
    for realizacao in range(quantidade_redes):
        rede = rede_do_estudo(config, num_nos, replicas, semente, realizacao)
        consultas = gerar_consultas(
            rede,
            quantidade_consultas,
            aleatorio_de(semente, "consultas", nome, config.nome, num_nos, replicas, realizacao),
        )
        pares.append((rede, consultas))
    return pares


def _descrever_pares(pares):
    descricoes = [descrever_rede(rede) for rede, _ in pares]
    media = {
        chave: sum(d[chave] for d in descricoes) / len(descricoes) for chave in descricoes[0]
    }
    return media


def experimento_topologias(escala, semente):
    linhas = []
    for config in TOPOLOGIAS_DO_ESTUDO:
        pares = _pares(
            config, escala.num_nos, escala.replicas, escala.redes_por_caso,
            escala.consultas, semente, "topologias",
        )
        base = {
            "topologia": config.nome,
            "rotulo": config.rotulo,
            "replicas": escala.replicas,
            "redes": len(pares),
            "diametro": round(sum(diametro(rede) for rede, _ in pares) / len(pares)),
            **_descrever_pares(pares),
        }
        for algoritmo in ALGORITMOS_CEGOS:
            for linha in varrer_ttl_em_redes(
                pares, algoritmo, semente, f"topologias|{config.nome}"
            ):
                linhas.append({**base, **linha})
    return linhas


def _experimento_sobre_subconjunto(semente, casos, quantidade_consultas, quantidade_redes, nome):
    linhas = []
    for config in topologias_por_nome(NOMES_DO_SUBCONJUNTO):
        for num_nos, replicas in casos:
            pares = _pares(
                config, num_nos, replicas, quantidade_redes, quantidade_consultas, semente, nome
            )
            base = {
                "topologia": config.nome,
                "rotulo": config.rotulo,
                "replicas": replicas,
                "redes": len(pares),
                **_descrever_pares(pares),
            }
            for algoritmo in ALGORITMOS_CEGOS:
                contexto = f"{nome}|{config.nome}|{num_nos}|{replicas}"
                serie = varrer_ttl_em_redes(pares, algoritmo, semente, contexto)
                linhas.extend({**base, **linha} for linha in serie)
                escolhida = menor_ttl_para(serie)
                ttl = escolhida["ttl"] if escolhida else max(l["ttl"] for l in serie)
                informado = f"informed_{algoritmo}"
                medicoes = avaliar_em_redes(pares, informado, ttl, semente, contexto)
                linhas.append(
                    {**base, "algoritmo": informado, "ttl": ttl, **resumir(medicoes)}
                )
    return linhas


def experimento_tamanho(escala, semente):
    casos = [(num_nos, max(1, round(num_nos * 0.01))) for num_nos in escala.tamanhos]
    return _experimento_sobre_subconjunto(
        semente, casos, escala.consultas_por_tamanho, escala.redes_por_caso, "tamanho"
    )


def experimento_replicacao(escala, semente):
    casos = [(escala.num_nos, replicas) for replicas in escala.replicas_estudadas]
    return _experimento_sobre_subconjunto(
        semente, casos, escala.consultas, escala.redes_por_caso, "replicacao"
    )


def experimento_distribuicao(escala, semente, linhas_topologias):
    linhas = []
    for config in TOPOLOGIAS_DO_ESTUDO:
        redes = [
            rede_do_estudo(config, escala.num_nos, escala.replicas, semente, realizacao)
            for realizacao in range(escala.realizacoes)
        ]
        for base in ALGORITMOS_CEGOS:
            serie = [
                linha
                for linha in linhas_topologias
                if linha["topologia"] == config.nome and linha["algoritmo"] == base
            ]
            escolhida = menor_ttl_para(serie)
            ttl = escolhida["ttl"] if escolhida else max(l["ttl"] for l in serie)
            for algoritmo in (base, f"informed_{base}"):
                medicoes = []
                for realizacao, rede in enumerate(redes):
                    consultas = gerar_consultas(
                        rede,
                        escala.consultas_por_realizacao,
                        aleatorio_de(semente, "dist-consultas", config.nome, realizacao),
                    )
                    medicoes.extend(
                        avaliar(
                            rede,
                            algoritmo,
                            ttl,
                            consultas,
                            aleatorio_de(semente, "dist", config.nome, algoritmo, realizacao),
                        )
                    )
                resumo = resumir(medicoes)
                linhas.append(
                    {
                        "topologia": config.nome,
                        "rotulo": config.rotulo,
                        "algoritmo": algoritmo,
                        "ttl": ttl,
                        "atingiu_alvo": resumo["sucesso"] >= ALVO_DE_SUCESSO,
                        "realizacoes": escala.realizacoes,
                        **resumo,
                    }
                )
    return linhas


def _ttl_da_varredura(linhas_topologias, topologia, algoritmo):
    serie = [
        linha
        for linha in linhas_topologias
        if linha["topologia"] == topologia and linha["algoritmo"] == algoritmo
    ]
    escolhida = menor_ttl_para(serie)
    return escolhida["ttl"] if escolhida else max(linha["ttl"] for linha in serie)


def experimento_informed(escala, semente, linhas_topologias):
    linhas = []
    tamanho_janela = escala.sessao // escala.janelas
    for config in topologias_por_nome(NOMES_DO_SUBCONJUNTO):
        ttls = {
            base: _ttl_da_varredura(linhas_topologias, config.nome, base)
            for base in ALGORITMOS_CEGOS
        }
        rede = rede_do_estudo(config, escala.num_nos, escala.replicas, semente)
        consultas = gerar_consultas(
            rede,
            escala.sessao,
            aleatorio_de(semente, "consultas", "informed", config.nome),
            escala.expoente_zipf,
        )
        for base_algoritmo, ttl in ttls.items():
            for algoritmo in (base_algoritmo, f"informed_{base_algoritmo}"):
                medicoes = avaliar(
                    rede,
                    algoritmo,
                    ttl,
                    consultas,
                    aleatorio_de(semente, "informed", config.nome, base_algoritmo),
                )
                for janela in range(escala.janelas):
                    inicio = janela * tamanho_janela
                    linhas.append(
                        {
                            "topologia": config.nome,
                            "rotulo": config.rotulo,
                            "algoritmo": algoritmo,
                            "ttl": ttl,
                            "janela": janela + 1,
                            **resumir(medicoes[inicio : inicio + tamanho_janela]),
                        }
                    )
    return linhas


def salvar_csv(linhas, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)


def _converter(texto):
    if texto in ("True", "False"):
        return texto == "True"
    for tipo in (int, float):
        try:
            return tipo(texto)
        except ValueError:
            continue
    return texto


def carregar_csv(caminho):
    with Path(caminho).open(newline="", encoding="utf-8") as arquivo:
        return [
            {chave: _converter(valor) for chave, valor in linha.items()}
            for linha in csv.DictReader(arquivo)
        ]
