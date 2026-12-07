import re
from dataclasses import dataclass, field

PADRAO_NO = re.compile(r"^n([1-9][0-9]*)$")


def numero_do_no(identificador):
    return int(identificador[1:])


def identificador_do_no(numero):
    return f"n{numero}"


@dataclass
class Rede:
    num_nos: int
    min_vizinhos: int
    max_vizinhos: int
    recursos: dict
    arestas: list
    vizinhos: dict = field(init=False)

    def __post_init__(self):
        self.recursos = {
            no: frozenset(self.recursos.get(no, ())) for no in self.nos
        }
        conjuntos = {no: set() for no in self.nos}
        for origem, destino in self.arestas:
            if origem != destino:
                conjuntos[origem].add(destino)
                conjuntos[destino].add(origem)
        self.vizinhos = {
            no: tuple(sorted(conjuntos[no], key=numero_do_no)) for no in self.nos
        }

    @property
    def nos(self):
        return [identificador_do_no(numero) for numero in range(1, self.num_nos + 1)]

    @property
    def num_arestas(self):
        return sum(len(vizinhos) for vizinhos in self.vizinhos.values()) // 2

    def grau(self, no):
        return len(self.vizinhos[no])
