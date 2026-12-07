from p2p.rede import Rede


def montar_rede(num_nos, arestas, recursos=None, min_vizinhos=1, max_vizinhos=4):
    if recursos is None:
        recursos = {f"n{numero}": {f"r{numero}"} for numero in range(1, num_nos + 1)}
    return Rede(num_nos, min_vizinhos, max_vizinhos, recursos, arestas)
