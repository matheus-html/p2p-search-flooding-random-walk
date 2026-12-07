import statistics

from p2p.busca import executar_busca
from p2p.carga import gerar_consultas
from p2p.experimentos import aleatorio_de, semente_derivada
from p2p.flooding import flooding
from p2p.geracao import gerar_rede

RECURSO_INEXISTENTE = "recurso_inexistente"


def mensagens_previstas_por_rodada(grau, rodada):
    return grau * (grau - 1) ** (rodada - 1)


def fator_de_retorno(grau):
    return (grau - 1) / (grau - 2)


def experimento_flooding_por_rodada(num_nos, graus, rodadas, origens, semente):
    linhas = []
    for grau in graus:
        rede = gerar_rede(
            "aleatoria_regular",
            num_nos,
            1,
            semente_derivada(semente, "teoria_flooding", grau),
            grau=grau,
        )
        sorteio = aleatorio_de(semente, "teoria_flooding_origens", grau)
        escolhidas = [rede.nos[sorteio.randrange(num_nos)] for _ in range(origens)]
        resultados = [
            flooding(rede, origem, RECURSO_INEXISTENTE, rodadas) for origem in escolhidas
        ]
        for rodada in range(1, rodadas + 1):
            medido = statistics.fmean(
                sum(
                    1
                    for mensagem in resultado.mensagens_por_rodada[rodada - 1]
                    if mensagem.tipo == "consulta"
                )
                for resultado in resultados
            )
            previsto = mensagens_previstas_por_rodada(grau, rodada)
            linhas.append(
                {
                    "grau": grau,
                    "rodada": rodada,
                    "medido": medido,
                    "previsto": previsto,
                    "razao": medido / previsto,
                }
            )
    return linhas


def experimento_random_walk_regular(num_nos, replicas, graus, caminhadas, semente):
    linhas = []
    for grau in graus:
        rede = gerar_rede(
            "aleatoria_regular",
            num_nos,
            replicas,
            semente_derivada(semente, "teoria_rw", grau),
            grau=grau,
        )
        consultas = gerar_consultas(
            rede, caminhadas, aleatorio_de(semente, "teoria_rw_consultas", grau)
        )
        aleatorio = aleatorio_de(semente, "teoria_rw_passos", grau)
        passos = []
        for origem, recurso in consultas:
            resultado = executar_busca(
                rede, None, origem, recurso, 100 * num_nos, "random_walk", aleatorio
            )
            passos.append(resultado.mensagens_consulta)
        ingenuo = num_nos / replicas
        medio = statistics.fmean(passos)
        linhas.append(
            {
                "grau": grau,
                "passos_medios": medio,
                "n_sobre_r": ingenuo,
                "razao_medida": medio / ingenuo,
                "fator_previsto": fator_de_retorno(grau),
                "previsto": ingenuo * fator_de_retorno(grau),
            }
        )
    return linhas
