import math
from collections import deque

TENTATIVAS = 100


def _par(a, b):
    return (a, b) if a < b else (b, a)


def componentes_conexas(num_nos, arestas):
    adjacentes = [[] for _ in range(num_nos)]
    for a, b in arestas:
        adjacentes[a].append(b)
        adjacentes[b].append(a)
    visto = [False] * num_nos
    componentes = []
    for inicio in range(num_nos):
        if visto[inicio]:
            continue
        visto[inicio] = True
        componente = [inicio]
        fila = deque([inicio])
        while fila:
            atual = fila.popleft()
            for vizinho in adjacentes[atual]:
                if not visto[vizinho]:
                    visto[vizinho] = True
                    componente.append(vizinho)
                    fila.append(vizinho)
        componentes.append(componente)
    return componentes


def _arestas_conectadas_aleatorias(nos, num_arestas, aleatorio):
    ordem = list(nos)
    aleatorio.shuffle(ordem)
    arestas = set()
    for posicao in range(1, len(ordem)):
        pai = ordem[aleatorio.randrange(posicao)]
        arestas.add(_par(ordem[posicao], pai))
    maximo = len(ordem) * (len(ordem) - 1) // 2
    alvo = min(max(num_arestas, len(ordem) - 1), maximo)
    while len(arestas) < alvo:
        a = ordem[aleatorio.randrange(len(ordem))]
        b = ordem[aleatorio.randrange(len(ordem))]
        if a != b:
            arestas.add(_par(a, b))
    return sorted(arestas)


def aleatoria(num_nos, aleatorio, grau_medio=4):
    num_arestas = round(num_nos * grau_medio / 2)
    maximo = num_nos * (num_nos - 1) // 2
    if num_arestas < num_nos - 1 or num_arestas > maximo:
        raise ValueError(
            f"grau_medio {grau_medio} é incompatível com uma rede simples e "
            f"conexa de {num_nos} nós"
        )
    return _arestas_conectadas_aleatorias(range(num_nos), num_arestas, aleatorio)


def aleatoria_regular(num_nos, aleatorio, grau=3):
    if grau < 3 or grau >= num_nos:
        raise ValueError("grau deve ser pelo menos 3 e menor que num_nos")
    if num_nos * grau % 2 != 0:
        raise ValueError("num_nos * grau deve ser par")
    arestas = {
        _par(no, (no + salto) % num_nos)
        for salto in range(1, grau // 2 + 1)
        for no in range(num_nos)
    }
    if grau % 2 == 1:
        arestas.update(_par(no, (no + num_nos // 2) % num_nos) for no in range(num_nos))
    lista = sorted(arestas)
    for _ in range(TENTATIVAS):
        _embaralhar_arestas(lista, arestas, aleatorio)
        if len(componentes_conexas(num_nos, lista)) == 1:
            return sorted(lista)
    raise RuntimeError("não foi possível gerar uma rede regular conexa")


def _embaralhar_arestas(lista, arestas, aleatorio):
    for _ in range(10 * len(lista)):
        i = aleatorio.randrange(len(lista))
        j = aleatorio.randrange(len(lista))
        if i == j:
            continue
        a, b = lista[i]
        c, d = lista[j]
        if aleatorio.random() < 0.5:
            c, d = d, c
        if a == d or c == b:
            continue
        nova_i = _par(a, d)
        nova_j = _par(c, b)
        if nova_i == nova_j or nova_i in arestas or nova_j in arestas:
            continue
        arestas.discard(lista[i])
        arestas.discard(lista[j])
        arestas.add(nova_i)
        arestas.add(nova_j)
        lista[i] = nova_i
        lista[j] = nova_j


def super_peer(num_nos, aleatorio, fracao_super=0.05, grau_super=4):
    if not 0 < fracao_super < 1:
        raise ValueError("fracao_super deve estar entre 0 e 1")
    num_super = max(1, round(num_nos * fracao_super))
    if num_super >= num_nos:
        raise ValueError("fracao_super deixa a rede sem nós comuns")
    ordem = list(range(num_nos))
    aleatorio.shuffle(ordem)
    supers = ordem[:num_super]
    folhas = ordem[num_super:]
    arestas = set(
        _arestas_conectadas_aleatorias(
            supers, round(num_super * grau_super / 2), aleatorio
        )
    )
    for folha in folhas:
        arestas.add(_par(folha, supers[aleatorio.randrange(num_super)]))
    return sorted(arestas)


def _dimensoes(num_nos):
    for linhas in range(math.isqrt(num_nos), 0, -1):
        if num_nos % linhas == 0:
            return linhas, num_nos // linhas


def grade(num_nos, aleatorio):
    linhas, colunas = _dimensoes(num_nos)
    if linhas < 2:
        raise ValueError(f"{num_nos} nós não formam uma grade com pelo menos 2 linhas")
    arestas = []
    for linha in range(linhas):
        for coluna in range(colunas):
            no = linha * colunas + coluna
            if coluna + 1 < colunas:
                arestas.append((no, no + 1))
            if linha + 1 < linhas:
                arestas.append((no, no + colunas))
    return sorted(arestas)


def toro(num_nos, aleatorio):
    linhas, colunas = _dimensoes(num_nos)
    if linhas < 3:
        raise ValueError(f"{num_nos} nós não formam um toro com pelo menos 3 linhas")
    arestas = set()
    for linha in range(linhas):
        for coluna in range(colunas):
            no = linha * colunas + coluna
            arestas.add(_par(no, linha * colunas + (coluna + 1) % colunas))
            arestas.add(_par(no, ((linha + 1) % linhas) * colunas + coluna))
    return sorted(arestas)


def power_law(num_nos, aleatorio, m=2):
    if m < 1 or num_nos < m + 1:
        raise ValueError("m deve ser pelo menos 1 e menor que num_nos")
    arestas = set()
    alvos = []
    for a in range(m + 1):
        for b in range(a + 1, m + 1):
            arestas.add((a, b))
        alvos.extend([a] * m)
    for novo in range(m + 1, num_nos):
        escolhidos = set()
        while len(escolhidos) < m:
            escolhidos.add(alvos[aleatorio.randrange(len(alvos))])
        for destino in sorted(escolhidos):
            arestas.add((destino, novo))
            alvos.append(destino)
        alvos.extend([novo] * m)
    return sorted(arestas)


def small_world(num_nos, aleatorio, k=4, p=0.1):
    if k < 2 or k % 2 != 0 or k >= num_nos:
        raise ValueError("k deve ser par, pelo menos 2 e menor que num_nos")
    if not 0 <= p <= 1:
        raise ValueError("p deve estar entre 0 e 1")
    for _ in range(TENTATIVAS):
        arestas = _religar(num_nos, aleatorio, k, p)
        if len(componentes_conexas(num_nos, arestas)) == 1:
            return sorted(arestas)
    raise RuntimeError("não foi possível gerar uma rede small-world conexa")


def _religar(num_nos, aleatorio, k, p):
    arestas = {
        _par(no, (no + salto) % num_nos)
        for salto in range(1, k // 2 + 1)
        for no in range(num_nos)
    }
    for salto in range(1, k // 2 + 1):
        for no in range(num_nos):
            if aleatorio.random() >= p:
                continue
            antiga = _par(no, (no + salto) % num_nos)
            for _ in range(TENTATIVAS):
                destino = aleatorio.randrange(num_nos)
                nova = _par(no, destino)
                if destino != no and nova not in arestas:
                    arestas.remove(antiga)
                    arestas.add(nova)
                    break
    return arestas


def comunidades(num_nos, aleatorio, num_comunidades=5, grau_interno=6, ligacoes=3):
    if num_comunidades < 2 or num_nos // num_comunidades < 3:
        raise ValueError("são necessárias pelo menos 2 comunidades com 3 nós cada")
    if ligacoes < 1 or ligacoes > (num_nos // num_comunidades) ** 2:
        raise ValueError("ligacoes fora do intervalo possível")
    base, resto = divmod(num_nos, num_comunidades)
    grupos = []
    inicio = 0
    for indice in range(num_comunidades):
        tamanho = base + (1 if indice < resto else 0)
        grupos.append(list(range(inicio, inicio + tamanho)))
        inicio += tamanho
    arestas = set()
    for grupo in grupos:
        arestas.update(
            _arestas_conectadas_aleatorias(
                grupo, round(len(grupo) * grau_interno / 2), aleatorio
            )
        )
    vizinhas = {_par(i, (i + 1) % num_comunidades) for i in range(num_comunidades)}
    for a, b in sorted(vizinhas):
        novas = set()
        while len(novas) < ligacoes:
            novas.add(
                _par(
                    grupos[a][aleatorio.randrange(len(grupos[a]))],
                    grupos[b][aleatorio.randrange(len(grupos[b]))],
                )
            )
        arestas.update(novas)
    return sorted(arestas)


def _distancia2(ponto_a, ponto_b):
    return (ponto_a[0] - ponto_b[0]) ** 2 + (ponto_a[1] - ponto_b[1]) ** 2


def geometrica(num_nos, aleatorio, grau_medio=6):
    if grau_medio <= 0:
        raise ValueError("grau_medio deve ser positivo")
    raio = math.sqrt(grau_medio / (math.pi * num_nos))
    pontos = [(aleatorio.random(), aleatorio.random()) for _ in range(num_nos)]
    celulas = {}
    for indice, (x, y) in enumerate(pontos):
        celulas.setdefault((int(x / raio), int(y / raio)), []).append(indice)
    arestas = set()
    for (cx, cy), membros in celulas.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for a in membros:
                    for b in celulas.get((cx + dx, cy + dy), ()):
                        if a < b and _distancia2(pontos[a], pontos[b]) <= raio * raio:
                            arestas.add((a, b))
    _ligar_componentes(pontos, arestas)
    return sorted(arestas)


def _ligar_componentes(pontos, arestas):
    componentes = sorted(
        componentes_conexas(len(pontos), arestas), key=lambda c: (-len(c), min(c))
    )
    principal = set(componentes[0])
    for componente in componentes[1:]:
        _, a, b = min(
            (_distancia2(pontos[u], pontos[v]), u, v)
            for u in componente
            for v in principal
        )
        arestas.add(_par(a, b))
        principal.update(componente)


TOPOLOGIAS = {
    "aleatoria": aleatoria,
    "aleatoria_regular": aleatoria_regular,
    "super_peer": super_peer,
    "grade": grade,
    "toro": toro,
    "power_law": power_law,
    "small_world": small_world,
    "comunidades": comunidades,
    "geometrica": geometrica,
}
