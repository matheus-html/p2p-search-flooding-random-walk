def _chave_recurso(recurso):
    return (len(recurso), recurso)


def gerar_consultas(rede, quantidade, aleatorio, expoente=None):
    recursos = sorted(set().union(*rede.recursos.values()), key=_chave_recurso)
    if all(len(rede.recursos[no]) == len(recursos) for no in rede.nos):
        raise ValueError("todos os nós têm todos os recursos: não há o que buscar")
    pesos = None
    if expoente is not None:
        pesos = [1 / posicao**expoente for posicao in range(1, len(recursos) + 1)]
    nos = rede.nos
    consultas = []
    while len(consultas) < quantidade:
        origem = nos[aleatorio.randrange(len(nos))]
        if pesos is None:
            recurso = recursos[aleatorio.randrange(len(recursos))]
        else:
            recurso = aleatorio.choices(recursos, weights=pesos)[0]
        if recurso not in rede.recursos[origem]:
            consultas.append((origem, recurso))
    return consultas
