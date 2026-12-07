from collections import deque
from dataclasses import dataclass

from p2p.rede import numero_do_no

REDE_PARTICIONADA = "rede_particionada"
GRAU_FORA_DOS_LIMITES = "grau_fora_dos_limites"
NO_SEM_RECURSOS = "no_sem_recursos"
ARESTA_PARA_SI_MESMO = "aresta_para_si_mesmo"


@dataclass(frozen=True)
class ProblemaDeValidacao:
    regra: str
    mensagem: str


class RedeInvalida(Exception):
    def __init__(self, problemas):
        self.problemas = problemas
        super().__init__("; ".join(problema.mensagem for problema in problemas))


def nos_alcancaveis(rede, origem):
    visitados = {origem}
    fila = deque([origem])
    while fila:
        atual = fila.popleft()
        for vizinho in rede.vizinhos[atual]:
            if vizinho not in visitados:
                visitados.add(vizinho)
                fila.append(vizinho)
    return visitados


def verificar_conectividade(rede):
    primeiro = rede.nos[0]
    alcancaveis = nos_alcancaveis(rede, primeiro)
    inalcancaveis = [no for no in rede.nos if no not in alcancaveis]
    if not inalcancaveis:
        return []
    mensagem = (
        f"rede particionada: {len(alcancaveis)} de {rede.num_nos} nós alcançáveis "
        f"a partir de {primeiro}; inalcançáveis: {', '.join(inalcancaveis)}"
    )
    return [ProblemaDeValidacao(REDE_PARTICIONADA, mensagem)]


def verificar_graus(rede):
    problemas = []
    for no in rede.nos:
        grau = rede.grau(no)
        if grau < rede.min_vizinhos or grau > rede.max_vizinhos:
            mensagem = (
                f"{no} tem {grau} vizinhos, fora do intervalo "
                f"[{rede.min_vizinhos}, {rede.max_vizinhos}]"
            )
            problemas.append(ProblemaDeValidacao(GRAU_FORA_DOS_LIMITES, mensagem))
    return problemas


def verificar_recursos(rede):
    return [
        ProblemaDeValidacao(NO_SEM_RECURSOS, f"{no} não tem recursos")
        for no in rede.nos
        if not rede.recursos[no]
    ]


def verificar_lacos(rede):
    nos_com_laco = sorted(
        {origem for origem, destino in rede.arestas if origem == destino},
        key=numero_do_no,
    )
    return [
        ProblemaDeValidacao(ARESTA_PARA_SI_MESMO, f"{no} tem uma aresta para ele mesmo")
        for no in nos_com_laco
    ]


def validar(rede):
    return [
        *verificar_conectividade(rede),
        *verificar_graus(rede),
        *verificar_recursos(rede),
        *verificar_lacos(rede),
    ]


def exigir_valida(rede):
    problemas = validar(rede)
    if problemas:
        raise RedeInvalida(problemas)
    return rede
