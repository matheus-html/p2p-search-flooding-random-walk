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


def flooding(rede, origem, recurso, ttl, query_id=None, caches=None):
    conferir_parametros(rede, origem, ttl)
    query_id = query_id or novo_query_id()
    algoritmo = nome_do_algoritmo("flooding", caches)
    dono_local = dono_conhecido(rede, caches, origem, recurso)
    if dono_local is not None:
        return resultado_local(
            algoritmo, origem, recurso, ttl, query_id, dono_local, dono_local != origem
        )

    consultas_vistas = {no: {} for no in rede.nos}
    consultas_vistas[origem][query_id] = None
    envolvidos = {origem}
    mensagens_por_rodada = []
    dono_informado = None
    respondedor = None
    em_voo = [
        Mensagem(CONSULTA, query_id, origem, recurso, origem, vizinho, ttl, 0)
        for vizinho in rede.vizinhos[origem]
    ]

    while em_voo:
        mensagens_por_rodada.append(em_voo)
        proximas = []
        for mensagem in em_voo:
            if mensagem.tipo == CONSULTA:
                proximas.extend(
                    _receber_consulta(
                        rede, caches, consultas_vistas, envolvidos, mensagem
                    )
                )
            else:
                if mensagem.destinatario == origem and dono_informado is None:
                    dono_informado = mensagem.dono
                    respondedor = mensagem.respondedor
                proximas.extend(_receber_hit(caches, consultas_vistas, mensagem))
        if dono_informado is not None:
            break
        em_voo = proximas

    encontrado = dono_informado is not None
    caminho_hit = (
        caminho_ate_origem(consultas_vistas, query_id, respondedor)
        if encontrado
        else []
    )
    return ResultadoBusca(
        algoritmo=algoritmo,
        origem=origem,
        recurso=recurso,
        ttl=ttl,
        query_id=query_id,
        encontrado=encontrado,
        dono=dono_informado,
        nos_envolvidos=frozenset(envolvidos),
        mensagens_por_rodada=mensagens_por_rodada,
        caminho_hit=caminho_hit,
        por_cache=encontrado and respondedor != dono_informado,
    )


def _receber_consulta(rede, caches, consultas_vistas, envolvidos, mensagem):
    no = mensagem.destinatario
    if mensagem.query_id in consultas_vistas[no]:
        return []
    consultas_vistas[no][mensagem.query_id] = mensagem.remetente
    envolvidos.add(no)
    dono = dono_conhecido(rede, caches, no, mensagem.recurso)
    if dono is not None:
        return [
            Mensagem(
                HIT,
                mensagem.query_id,
                mensagem.origem,
                mensagem.recurso,
                no,
                mensagem.remetente,
                None,
                0,
                dono,
                no,
            )
        ]
    ttl_restante = mensagem.ttl - 1
    if ttl_restante == 0:
        return []
    return [
        Mensagem(
            CONSULTA,
            mensagem.query_id,
            mensagem.origem,
            mensagem.recurso,
            no,
            vizinho,
            ttl_restante,
            mensagem.saltos + 1,
        )
        for vizinho in rede.vizinhos[no]
        if vizinho != mensagem.remetente
    ]


def _receber_hit(caches, consultas_vistas, mensagem):
    no = mensagem.destinatario
    aprender(caches, no, mensagem.recurso, mensagem.dono)
    if no == mensagem.origem:
        return []
    anterior = consultas_vistas[no][mensagem.query_id]
    return [
        Mensagem(
            HIT,
            mensagem.query_id,
            mensagem.origem,
            mensagem.recurso,
            no,
            anterior,
            None,
            mensagem.saltos + 1,
            mensagem.dono,
            mensagem.respondedor,
        )
    ]