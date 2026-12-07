from dataclasses import dataclass, field

from p2p.mensagem import CONSULTA, HIT


@dataclass
class ResultadoBusca:
    algoritmo: str
    origem: str
    recurso: str
    ttl: int
    query_id: str
    encontrado: bool
    dono: str | None
    nos_envolvidos: frozenset
    mensagens_por_rodada: list = field(default_factory=list)
    caminho_hit: list = field(default_factory=list)
    por_cache: bool = False

    @property
    def mensagens(self):
        return [
            mensagem for rodada in self.mensagens_por_rodada for mensagem in rodada
        ]

    @property
    def mensagens_consulta(self):
        return sum(1 for mensagem in self.mensagens if mensagem.tipo == CONSULTA)

    @property
    def mensagens_hit(self):
        return sum(1 for mensagem in self.mensagens if mensagem.tipo == HIT)

    @property
    def mensagens_total(self):
        return len(self.mensagens)

    @property
    def num_nos_envolvidos(self):
        return len(self.nos_envolvidos)

    @property
    def rodadas(self):
        return len(self.mensagens_por_rodada)