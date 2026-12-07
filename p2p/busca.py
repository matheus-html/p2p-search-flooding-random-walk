from p2p.flooding import flooding
from p2p.random_walk import random_walk

ALGORITMOS = ("flooding", "informed_flooding", "random_walk", "informed_random_walk")


def executar_busca(rede, caches, origem, recurso, ttl, algoritmo, aleatorio=None):
    if algoritmo not in ALGORITMOS:
        raise ValueError(
            f"algoritmo desconhecido: {algoritmo} (opções: {', '.join(ALGORITMOS)})"
        )
    informado = algoritmo.startswith("informed_")
    if informado and caches is None:
        raise ValueError(f"{algoritmo} exige caches")
    caches_da_busca = caches if informado else None
    if algoritmo.endswith("flooding"):
        return flooding(rede, origem, recurso, ttl, caches=caches_da_busca)
    return random_walk(rede, origem, recurso, ttl, aleatorio, caches=caches_da_busca)
