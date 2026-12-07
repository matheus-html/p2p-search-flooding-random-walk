def criar_caches(rede):
    return {no: {} for no in rede.nos}


def dono_conhecido(rede, caches, no, recurso):
    if recurso in rede.recursos[no]:
        return no
    if caches is not None:
        return caches[no].get(recurso)
    return None


def aprender(caches, no, recurso, dono):
    if caches is not None:
        caches[no][recurso] = dono
