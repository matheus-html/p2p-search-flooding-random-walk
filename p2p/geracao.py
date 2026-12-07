import random

from p2p.recursos import distribuir_recursos
from p2p.rede import Rede, identificador_do_no
from p2p.topologias import TOPOLOGIAS
from p2p.validador import exigir_valida


def gerar_rede(
    topologia, num_nos, replicas, semente=None, num_recursos=None, **parametros
):
    if topologia not in TOPOLOGIAS:
        raise ValueError(
            f"topologia desconhecida: {topologia} (opções: {', '.join(TOPOLOGIAS)})"
        )
    if num_nos < 2:
        raise ValueError("num_nos deve ser pelo menos 2")
    aleatorio = random.Random(semente)
    indices = TOPOLOGIAS[topologia](num_nos, aleatorio, **parametros)
    arestas = [
        (identificador_do_no(a + 1), identificador_do_no(b + 1)) for a, b in indices
    ]
    recursos = distribuir_recursos(num_nos, replicas, aleatorio, num_recursos)
    graus = [0] * num_nos
    for a, b in indices:
        graus[a] += 1
        graus[b] += 1
    rede = Rede(num_nos, min(graus), max(graus), recursos, arestas)
    return exigir_valida(rede)
