from collections import deque

from p2p.rede import Rede

ARESTAS_LINHA = [("n1", "n2"), ("n2", "n3"), ("n3", "n4")]


def montar_rede(num_nos, arestas, recursos=None, min_vizinhos=1, max_vizinhos=4):
    if recursos is None:
        recursos = {f"n{numero}": {f"r{numero}"} for numero in range(1, num_nos + 1)}
    return Rede(num_nos, min_vizinhos, max_vizinhos, recursos, arestas)


def distancias_a_partir_de(rede, origem):
    distancias = {origem: 0}
    fila = deque([origem])
    while fila:
        atual = fila.popleft()
        for vizinho in rede.vizinhos[atual]:
            if vizinho not in distancias:
                distancias[vizinho] = distancias[atual] + 1
                fila.append(vizinho)
    return distancias


def trilha(resultado):
    return [
        [(m.remetente, m.destinatario, m.tipo) for m in rodada]
        for rodada in resultado.mensagens_por_rodada
    ]


class AleatorioRoteirizado:
    def __init__(self, escolhas):
        self.escolhas = list(escolhas)
        self.opcoes_oferecidas = []

    def choice(self, opcoes):
        self.opcoes_oferecidas.append(tuple(opcoes))
        escolha = self.escolhas.pop(0)
        assert escolha in opcoes
        return escolha


def escala_minima():
    from dataclasses import replace

    from p2p.experimentos import ESCALAS

    return replace(
        ESCALAS["rapido"],
        nome="minima",
        num_nos=60,
        redes_por_caso=2,
        replicas=3,
        consultas=8,
        realizacoes=2,
        consultas_por_realizacao=6,
        tamanhos=(60, 100),
        consultas_por_tamanho=6,
        replicas_estudadas=(1, 3),
        sessao=24,
        janelas=4,
        ttl_flooding_informed=4,
        ttl_random_walk_informed=60,
        num_nos_teoria=100,
        origens_teoria=4,
        caminhadas_teoria=30,
        rodadas_teoria=3,
    )
