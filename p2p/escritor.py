import json
import re
from pathlib import Path


def _chave_natural(texto):
    return [
        int(parte) if parte.isdigit() else parte for parte in re.split(r"(\d+)", texto)
    ]


def formatar_yaml(rede):
    linhas = [
        f"num_nodes: {rede.num_nos}",
        f"min_neighbors: {rede.min_vizinhos}",
        f"max_neighbors: {rede.max_vizinhos}",
        "resources:",
    ]
    for no in rede.nos:
        recursos = sorted(rede.recursos[no], key=_chave_natural)
        linhas.append(f"    {no}: {', '.join(recursos)}")
    linhas.append("edges:")
    for origem, destino in rede.arestas:
        linhas.append(f"    {origem}, {destino}")
    return "\n".join(linhas) + "\n"


def formatar_json(rede):
    dados = {
        "num_nodes": rede.num_nos,
        "min_neighbors": rede.min_vizinhos,
        "max_neighbors": rede.max_vizinhos,
        "resources": {
            no: sorted(rede.recursos[no], key=_chave_natural) for no in rede.nos
        },
        "edges": [[origem, destino] for origem, destino in rede.arestas],
    }
    return json.dumps(dados, indent=2) + "\n"


def salvar_rede(rede, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    formatar = formatar_json if caminho.suffix.lower() == ".json" else formatar_yaml
    caminho.write_text(formatar(rede), encoding="utf-8")
