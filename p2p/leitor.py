import json
import re
from pathlib import Path

import yaml

from p2p.rede import PADRAO_NO, Rede

CHAVES_OBRIGATORIAS = (
    "num_nodes",
    "min_neighbors",
    "max_neighbors",
    "resources",
    "edges",
)


class ErroDeLeitura(Exception):
    pass


def carregar_rede(caminho):
    caminho = Path(caminho)
    try:
        texto = caminho.read_text(encoding="utf-8")
    except OSError as erro:
        raise ErroDeLeitura(f"não foi possível ler {caminho}: {erro}") from erro
    formato = "json" if caminho.suffix.lower() == ".json" else "yaml"
    return interpretar_rede(texto, formato)


def interpretar_rede(texto, formato="yaml"):
    dados = _decodificar(texto, formato)
    if not isinstance(dados, dict):
        raise ErroDeLeitura("o arquivo deve conter um mapeamento com as chaves da rede")
    ausentes = [chave for chave in CHAVES_OBRIGATORIAS if chave not in dados]
    if ausentes:
        raise ErroDeLeitura(f"chaves ausentes: {', '.join(ausentes)}")
    num_nos = _ler_inteiro(dados, "num_nodes", 1)
    min_vizinhos = _ler_inteiro(dados, "min_neighbors", 0)
    max_vizinhos = _ler_inteiro(dados, "max_neighbors", 0)
    if min_vizinhos > max_vizinhos:
        raise ErroDeLeitura("min_neighbors não pode ser maior que max_neighbors")
    recursos = _ler_recursos(dados["resources"], num_nos)
    arestas = _ler_arestas(dados["edges"], num_nos)
    return Rede(num_nos, min_vizinhos, max_vizinhos, recursos, arestas)


def _decodificar(texto, formato):
    try:
        if formato == "json":
            return json.loads(texto)
        return yaml.safe_load(texto)
    except (json.JSONDecodeError, yaml.YAMLError) as erro:
        raise ErroDeLeitura(f"arquivo malformado: {erro}") from erro


def _ler_inteiro(dados, chave, minimo):
    valor = dados[chave]
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ErroDeLeitura(f"'{chave}' deve ser um inteiro")
    if valor < minimo:
        raise ErroDeLeitura(f"'{chave}' deve ser maior ou igual a {minimo}")
    return valor


def _conferir_no(identificador, num_nos):
    correspondencia = PADRAO_NO.match(identificador)
    if correspondencia is None or int(correspondencia.group(1)) > num_nos:
        raise ErroDeLeitura(
            f"identificador de nó inválido: '{identificador}' (esperado n1 a n{num_nos})"
        )
    return identificador


def _dividir_lista(valor):
    if valor is None:
        return []
    if isinstance(valor, str):
        itens = valor.split(",")
    elif isinstance(valor, (list, tuple)):
        itens = valor
    else:
        raise ErroDeLeitura(f"lista de recursos inválida: {valor!r}")
    return [str(item).strip() for item in itens if str(item).strip()]


def _ler_recursos(bruto, num_nos):
    if bruto is None:
        return {}
    if not isinstance(bruto, dict):
        raise ErroDeLeitura("'resources' deve mapear cada nó à sua lista de recursos")
    recursos = {}
    for chave, valor in bruto.items():
        no = _conferir_no(str(chave).strip(), num_nos)
        recursos[no] = frozenset(_dividir_lista(valor))
    return recursos


def _separar_simbolos(texto):
    return [simbolo for simbolo in re.split(r"[,\s]+", texto.strip()) if simbolo]


def _parear(simbolos):
    if len(simbolos) % 2 != 0:
        raise ErroDeLeitura("'edges' tem um número ímpar de identificadores de nó")
    return list(zip(simbolos[0::2], simbolos[1::2]))


def _extrair_par(item):
    if isinstance(item, str):
        simbolos = _separar_simbolos(item)
    elif isinstance(item, (list, tuple)):
        simbolos = [str(simbolo).strip() for simbolo in item]
    else:
        raise ErroDeLeitura(f"aresta inválida: {item!r}")
    if len(simbolos) != 2:
        raise ErroDeLeitura(f"aresta deve ter exatamente dois nós: {item!r}")
    return simbolos[0], simbolos[1]


def _ler_arestas(bruto, num_nos):
    if bruto is None:
        return []
    if isinstance(bruto, str):
        pares = _parear(_separar_simbolos(bruto))
    elif isinstance(bruto, list):
        pares = [_extrair_par(item) for item in bruto]
    else:
        raise ErroDeLeitura("'edges' deve ser uma lista de pares de nós")
    return [
        (_conferir_no(origem, num_nos), _conferir_no(destino, num_nos))
        for origem, destino in pares
    ]
