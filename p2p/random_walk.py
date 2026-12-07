import random

from p2p.cache import aprender, dono_conhecido
from p2p.comum import (
    caminho_ate_origem,
    conferir_parametros,
    nome_do_algoritmo,
    novo_query_id,
    resultado_local,
)
from p2p.mensagem import CONSULTA, HIT, Mensagem
from p2p.resultado import ResultadoBusca


def random_walk(rede, origem, recurso, ttl, aleatorio=None, query_id=None, caches=None):
    conferir_parametros(rede, origem, ttl)
    query_id = query_id or novo_query_id()
    algoritmo = nome_do_algoritmo("random_walk", caches)
    dono_local = dono_conhecido(rede, caches, origem, recurso)
    if dono_local is not None:
        return resultado_local(
            algoritmo, origem, recurso, ttl, query_id, dono_local, dono_local != origem
        )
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
        dono = dono_conhecido(rede, caches, escolhido, recurso)
        if dono is not None:
            caminho_hit = caminho_ate_origem(consultas_vistas, query_id, escolhido)
            mensagens_por_rodada.extend(
                _mensagens_do_hit(query_id, origem, recurso, caminho_hit, dono)
            )
            for no in caminho_hit[1:]:
                aprender(caches, no, recurso, dono)
            return _resultado(
                algoritmo=algoritmo,
                origem=origem,
                recurso=recurso,
                ttl=ttl,
                query_id=query_id,
                dono=dono,
                por_cache=dono != escolhido,
                envolvidos=envolvidos,
                mensagens_por_rodada=mensagens_por_rodada,
                caminho_hit=caminho_hit,
            )
        ttl_a_enviar -= 1
        if ttl_a_enviar == 0:
            break
        saltos += 1
        atual = escolhido

    return _resultado(
        algoritmo=algoritmo,
        origem=origem,
        recurso=recurso,
        ttl=ttl,
        query_id=query_id,
        dono=None,
        por_cache=False,
        envolvidos=envolvidos,
        mensagens_por_rodada=mensagens_por_rodada,
        caminho_hit=[],
    )


def _mensagens_do_hit(query_id, origem, recurso, caminho_hit, dono):
    respondedor = caminho_hit[0]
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
                respondedor,
            )
        ]
        for posicao in range(len(caminho_hit) - 1)
    ]


def _resultado(
    algoritmo,
    origem,
    recurso,
    ttl,
    query_id,
    dono,
    por_cache,
    envolvidos,
    mensagens_por_rodada,
    caminho_hit,
):
    return ResultadoBusca(
        algoritmo=algoritmo,
        origem=origem,
        recurso=recurso,
        ttl=ttl,
        query_id=query_id,
        encontrado=dono is not None,
        dono=dono,
        nos_envolvidos=frozenset(envolvidos),
        mensagens_por_rodada=mensagens_por_rodada,
        caminho_hit=caminho_hit,
        por_cache=por_cache,
    )