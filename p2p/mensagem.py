from dataclasses import dataclass

CONSULTA = "consulta"
HIT = "hit"


@dataclass(frozen=True)
class Mensagem:
    tipo: str
    query_id: str
    origem: str
    recurso: str
    remetente: str
    destinatario: str
    ttl: int | None
    saltos: int
    dono: str | None = None
    respondedor: str | None = None