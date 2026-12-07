import random

from p2p.comum import (
    caminho_ate_origem,
    conferir_parametros,
    novo_query_id,
    resultado_local,
)
from p2p.mensagem import CONSULTA, HIT, Mensagem
from p2p.resultado import ResultadoBusca

ALGORITMO = "random_walk"


def random_walk(rede, origem, recurso, ttl, aleatorio=None, query_id=None):
    conferir_parametros(rede, origem, ttl)
    query_id = query_id or novo_query_id()
    if recurso in rede.recursos[origem]:
        return resultado_local(ALGORITMO, origem, recurso, ttl, query_id)
    if aleatorio is None:
        aleatorio = random.Random()

    consultas_vistas = {no: {} for no in rede.nos}
    consultas_vistas[origem][query_id] = None
    envolvidos = {origem}
    mensagens_por_rodada = []
    atual = origem
    ttl_a_enviar = ttl
    saltos = 0

    while rede.vizinhos[atual]:
        escolhido = aleatorio.choice(rede.vizinhos[atual])
        mensagens_por_rodada.append(
            [
                Mensagem(
                    CONSULTA,
                    query_id,
                    origem,
                    recurso,
                    atual,
                    escolhido,
                    ttl_a_enviar,
                    saltos,
                )
            ]
        )
        envolvidos.add(escolhido)
        consultas_vistas[escolhido].setdefault(query_id, atual)
        if recurso in rede.recursos[escolhido]:
            caminho_hit = caminho_ate_origem(consultas_vistas, query_id, escolhido)
            mensagens_por_rodada.extend(
                _mensagens_do_hit(query_id, origem, recurso, caminho_hit)
            )
            return _resultado(
                origem, recurso, ttl, query_id, escolhido, envolvidos,
                mensagens_por_rodada, caminho_hit,
            )
        ttl_a_enviar -= 1
        if ttl_a_enviar == 0:
            break
        saltos += 1
        atual = escolhido

    return _resultado(
        origem, recurso, ttl, query_id, None, envolvidos, mensagens_por_rodada, []
    )


def _mensagens_do_hit(query_id, origem, recurso, caminho_hit):
    dono = caminho_hit[0]
    return [
        [
            Mensagem(
                HIT,
                query_id,
                origem,
                recurso,
                caminho_hit[posicao],
                caminho_hit[posicao + 1],
                None,
                posicao,
                dono,
            )
        ]
        for posicao in range(len(caminho_hit) - 1)
    ]


def _resultado(
    origem, recurso, ttl, query_id, dono, envolvidos, mensagens_por_rodada, caminho_hit
):
    return ResultadoBusca(
        algoritmo=ALGORITMO,
        origem=origem,
        recurso=recurso,
        ttl=ttl,
        query_id=query_id,
        encontrado=dono is not None,
        dono=dono,
        nos_envolvidos=frozenset(envolvidos),
        mensagens_por_rodada=mensagens_por_rodada,
        caminho_hit=caminho_hit,
    )
