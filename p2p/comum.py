import itertools

from p2p.resultado import ResultadoBusca

_contador = itertools.count(1)


def novo_query_id():
    return f"q{next(_contador)}"


def nome_do_algoritmo(base, caches):
    return base if caches is None else f"informed_{base}"


def conferir_parametros(rede, origem, ttl):
    if origem not in rede.recursos:
        raise ValueError(f"nó de origem inexistente: {origem}")
    if isinstance(ttl, bool) or not isinstance(ttl, int) or ttl < 1:
        raise ValueError("ttl deve ser um inteiro maior ou igual a 1")


def caminho_ate_origem(consultas_vistas, query_id, no):
    caminho = [no]
    while consultas_vistas[caminho[-1]][query_id] is not None:
        caminho.append(consultas_vistas[caminho[-1]][query_id])
    return caminho


def resultado_local(algoritmo, origem, recurso, ttl, query_id, dono, por_cache):
    return ResultadoBusca(
        algoritmo=algoritmo,
        origem=origem,
        recurso=recurso,
        ttl=ttl,
        query_id=query_id,
        encontrado=True,
        dono=dono,
        nos_envolvidos=frozenset({origem}),
        caminho_hit=[origem],
        por_cache=por_cache,
    )