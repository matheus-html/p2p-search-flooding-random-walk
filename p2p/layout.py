import numpy as np

from p2p.rede import numero_do_no

LOTE = 400


def _repulsao(posicoes, k):
    total = len(posicoes)
    forcas = np.zeros_like(posicoes)
    for inicio in range(0, total, LOTE):
        bloco = posicoes[inicio : inicio + LOTE]
        delta = bloco[:, None, :] - posicoes[None, :, :]
        distancia = np.maximum(np.linalg.norm(delta, axis=2), 1e-9)
        forcas[inicio : inicio + LOTE] = (
            delta / distancia[:, :, None] * (k * k / distancia)[:, :, None]
        ).sum(axis=1)
    return forcas


def _iteracoes(total):
    return int(min(300, max(40, 2.5e8 / (total * total))))


def calcular_layout(rede, semente=1):
    nos = rede.nos
    total = len(nos)
    if total == 1:
        return {nos[0]: (0.5, 0.5)}
    aleatorio = np.random.default_rng(semente)
    posicoes = aleatorio.random((total, 2))
    pares = np.array(
        [(numero_do_no(a) - 1, numero_do_no(b) - 1) for a, b in rede.arestas if a != b]
    )
    k = np.sqrt(1.0 / total)
    iteracoes = _iteracoes(total)
    for passo in range(iteracoes):
        forcas = _repulsao(posicoes, k)
        if len(pares):
            delta = posicoes[pares[:, 0]] - posicoes[pares[:, 1]]
            distancia = np.maximum(np.linalg.norm(delta, axis=1), 1e-9)
            atracao = delta * (distancia / k)[:, None]
            np.subtract.at(forcas, pares[:, 0], atracao)
            np.add.at(forcas, pares[:, 1], atracao)
        modulo = np.maximum(np.linalg.norm(forcas, axis=1), 1e-9)
        temperatura = 0.1 * (1 - passo / iteracoes) + 0.002
        posicoes += forcas / modulo[:, None] * np.minimum(modulo, temperatura)[:, None]
    minimos, maximos = posicoes.min(axis=0), posicoes.max(axis=0)
    amplitude = np.maximum(maximos - minimos, 1e-9)
    normalizadas = 0.04 + 0.92 * (posicoes - minimos) / amplitude
    return {no: (float(x), float(y)) for no, (x, y) in zip(nos, normalizadas)}
