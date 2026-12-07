import math

from p2p.rede import identificador_do_no


def distribuir_recursos(num_nos, replicas, aleatorio, num_recursos=None):
    if replicas < 1 or replicas > num_nos:
        raise ValueError("replicas deve estar entre 1 e num_nos")
    if num_recursos is None:
        num_recursos = math.ceil(num_nos / replicas)
    if num_recursos * replicas < num_nos:
        raise ValueError(
            "num_recursos * replicas deve ser pelo menos num_nos para que "
            "todo nó tenha ao menos um recurso"
        )
    copias = [
        numero for numero in range(1, num_recursos + 1) for _ in range(replicas)
    ]
    aleatorio.shuffle(copias)
    nos = [identificador_do_no(numero) for numero in range(1, num_nos + 1)]
    posse = {no: set() for no in nos}
    for no, numero in zip(nos, copias):
        posse[no].add(f"r{numero}")
    for numero in copias[num_nos:]:
        recurso = f"r{numero}"
        candidatos = [no for no in nos if recurso not in posse[no]]
        posse[candidatos[aleatorio.randrange(len(candidatos))]].add(recurso)
    return {no: frozenset(recursos) for no, recursos in posse.items()}
