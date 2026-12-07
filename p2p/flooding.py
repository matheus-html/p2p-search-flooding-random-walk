from p2p.comum import (
    caminho_ate_origem,
    conferir_parametros,
    novo_query_id,
    resultado_local,
)
from p2p.mensagem import CONSULTA, HIT, Mensagem
from p2p.resultado import ResultadoBusca

ALGORITMO = "flooding"


def flooding(rede, origem, recurso, ttl, query_id=None):
    conferir_parametros(rede, origem, ttl)
    query_id = query_id or novo_query_id()
    if recurso in rede.recursos[origem]:
        return resultado_local(ALGORITMO, origem, recurso, ttl, query_id)

    consultas_vistas = {no: {} for no in rede.nos}
    consultas_vistas[origem][query_id] = None
    envolvidos = {origem}
    mensagens_por_rodada = []
    dono_informado = None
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
                    _receber_consulta(rede, consultas_vistas, envolvidos, mensagem)
                )
            else:
                if mensagem.destinatario == origem and dono_informado is None:
                    dono_informado = mensagem.dono
                proximas.extend(_receber_hit(consultas_vistas, mensagem))
        if dono_informado is not None:
            break
        em_voo = proximas

    encontrado = dono_informado is not None
    caminho_hit = (
        caminho_ate_origem(consultas_vistas, query_id, dono_informado)
        if encontrado
        else []
    )
    return ResultadoBusca(
        algoritmo=ALGORITMO,
        origem=origem,
        recurso=recurso,
        ttl=ttl,
        query_id=query_id,
        encontrado=encontrado,
        dono=dono_informado,
        nos_envolvidos=frozenset(envolvidos),
        mensagens_por_rodada=mensagens_por_rodada,
        caminho_hit=caminho_hit,
    )


def _receber_consulta(rede, consultas_vistas, envolvidos, mensagem):
    no = mensagem.destinatario
    if mensagem.query_id in consultas_vistas[no]:
        return []
    consultas_vistas[no][mensagem.query_id] = mensagem.remetente
    envolvidos.add(no)
    if mensagem.recurso in rede.recursos[no]:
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


def _receber_hit(consultas_vistas, mensagem):
    no = mensagem.destinatario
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
        )
    ]
