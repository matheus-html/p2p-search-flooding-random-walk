import json
import random
import re
import threading
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from p2p.busca import ALGORITMOS, executar_busca
from p2p.cache import criar_caches
from p2p.escritor import formatar_yaml
from p2p.geracao import gerar_rede
from p2p.layout import calcular_layout
from p2p.leitor import ErroDeLeitura, interpretar_rede
from p2p.rede import numero_do_no
from p2p.topologias import TOPOLOGIAS
from p2p.validador import RedeInvalida, validar

PAGINA = Path(__file__).with_name("pagina.html")
PASTA_DE_EXEMPLOS = Path(__file__).resolve().parent.parent / "configs"

LIMITE_DO_ARQUIVO = 5_000_000
MAXIMO_DE_NOS_GERADOS = 2000
MAXIMO_DE_NOS_NO_TEXTO = 300

EXEMPLO_PDF = """num_nodes: 12
min_neighbors: 2
max_neighbors: 4
resources:
    n1: r1, r2, r3
    n2: r4, r5
    n3: r6
    n4: r7, r8
    n5: r9
    n6: r10
    n7: r11, r12
    n8: r13
    n9: r14, r5
    n10: r15, r16
    n11: r17
    n12: r18, r19
edges:
    n1, n2
    n1, n3
    n2, n4
    n2, n6
    n3, n5
    n4, n5
    n4, n8
    n5, n9
    n5, n10
    n6, n7
    n6, n11
    n7, n8
    n7, n12
    n8, n12
    n9, n10
    n11, n12
"""

# As quatro verificações exigidas no enunciado, na ordem em que aparecem.
VERIFICACOES = (
    ("rede_particionada", "A rede não está particionada (há caminho entre quaisquer dois nós)"),
    ("grau_fora_dos_limites", "O número de vizinhos de cada nó respeita min_neighbors e max_neighbors"),
    ("no_sem_recursos", "Não há nós sem recursos"),
    ("aresta_para_si_mesmo", "Não há arestas de um nó para ele mesmo"),
)

ROTULOS_DAS_TOPOLOGIAS = {
    "aleatoria": "Aleatória",
    "aleatoria_regular": "Regular (todos com o mesmo grau)",
    "super_peer": "Super-peer",
    "grade": "Grade",
    "toro": "Toro",
    "power_law": "Power-law",
    "small_world": "Small-world",
    "comunidades": "Comunidades",
    "geometrica": "Geométrica",
}

# Exemplos que o próprio programa gera (sempre com a mesma semente).
EXEMPLOS_GERADOS = (
    ("regular_50", "Regular, grau 3", "aleatoria_regular", 50, 2),
    ("super_peer_60", "Super-peer", "super_peer", 60, 2),
    ("grade_36", "Grade", "grade", 36, 2),
    ("comunidades_60", "Comunidades", "comunidades", 60, 2),
    ("geometrica_80", "Geométrica", "geometrica", 80, 3),
)
SEMENTE_DOS_EXEMPLOS = 7

TITULOS_DOS_ARQUIVOS = {
    "aleatoria_100": "Aleatória",
    "small_world_200": "Small-world",
    "power_law_1000": "Power-law",
}


def _distancias(rede, origem):
    distancias = {origem: 0}
    fila = deque([origem])
    while fila:
        atual = fila.popleft()
        for vizinho in rede.vizinhos[atual]:
            if vizinho not in distancias:
                distancias[vizinho] = distancias[atual] + 1
                fila.append(vizinho)
    return distancias


def calcular_sugestoes(rede):
    """Uma busca de exemplo por algoritmo: mesmo nó e mesmo recurso nas quatro,
    com um recurso que está a poucos saltos da origem."""
    aleatorio = random.Random(11)
    origem = aleatorio.choice(rede.nos)
    distancias = _distancias(rede, origem)
    mais_perto = {}
    for no in rede.nos:
        for recurso in rede.recursos[no]:
            if recurso in rede.recursos[origem]:
                continue
            if recurso not in mais_perto or distancias[no] < mais_perto[recurso]:
                mais_perto[recurso] = distancias[no]
    if not mais_perto:
        return []
    alvo = min(3, max(mais_perto.values()))
    candidatos = sorted(recurso for recurso, d in mais_perto.items() if d == alvo)
    recurso = aleatorio.choice(candidatos)
    ttl_flooding = alvo + 2
    ttl_random_walk = max(50, min(5000, 8 * rede.num_nos))
    return [
        {
            "algo": algoritmo,
            "node_id": origem,
            "resource_id": recurso,
            "ttl": ttl_flooding if algoritmo.endswith("flooding") else ttl_random_walk,
        }
        for algoritmo in ALGORITMOS
    ]


def verificar(rede):
    problemas = validar(rede)
    resultado = []
    for regra, titulo in VERIFICACOES:
        mensagens = [p.mensagem for p in problemas if p.regra == regra]
        resultado.append(
            {
                "regra": regra,
                "titulo": titulo,
                "ok": not mensagens,
                "total": len(mensagens),
                "detalhes": mensagens[:5],
            }
        )
    return resultado


def listar_exemplos():
    exemplos = [
        {
            "id": "pdf",
            "titulo": "Exemplo do enunciado",
            "descricao": "12 nós, o mesmo da aula",
            "nos": 12,
        }
    ]
    if PASTA_DE_EXEMPLOS.is_dir():
        for caminho in sorted(PASTA_DE_EXEMPLOS.glob("*.yaml")):
            if caminho.stem == "exemplo_pdf":
                continue
            correspondencia = re.search(
                r"^num_nodes:\s*(\d+)", caminho.read_text(encoding="utf-8"), re.M
            )
            nos = int(correspondencia.group(1)) if correspondencia else 0
            exemplos.append(
                {
                    "id": f"arquivo:{caminho.stem}",
                    "titulo": TITULOS_DOS_ARQUIVOS.get(caminho.stem, caminho.stem),
                    "descricao": f"{nos} nós, arquivo configs/{caminho.name}",
                    "nos": nos,
                }
            )
    for identificador, titulo, _, nos, _ in EXEMPLOS_GERADOS:
        exemplos.append(
            {
                "id": f"gerado:{identificador}",
                "titulo": titulo,
                "descricao": f"{nos} nós, gerada pelo programa",
                "nos": nos,
            }
        )
    return exemplos


def rede_do_exemplo(identificador):
    if identificador == "pdf":
        return interpretar_rede(EXEMPLO_PDF), "Exemplo do enunciado"
    tipo, _, nome = str(identificador).partition(":")
    if tipo == "arquivo" and nome in {p.stem for p in PASTA_DE_EXEMPLOS.glob("*.yaml")}:
        texto = (PASTA_DE_EXEMPLOS / f"{nome}.yaml").read_text(encoding="utf-8")
        return interpretar_rede(texto), TITULOS_DOS_ARQUIVOS.get(nome, nome)
    if tipo == "gerado":
        for chave, titulo, topologia, nos, replicas in EXEMPLOS_GERADOS:
            if chave == nome:
                rede = gerar_rede(topologia, nos, replicas, SEMENTE_DOS_EXEMPLOS)
                return rede, titulo
    raise ValueError(f"exemplo desconhecido: {identificador}")


def _inteiro(corpo, chave, minimo, maximo=None, padrao=None):
    valor = corpo.get(chave, padrao)
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"'{chave}' deve ser um número inteiro")
    if valor < minimo or (maximo is not None and valor > maximo):
        limite = f"entre {minimo} e {maximo}" if maximo is not None else f"pelo menos {minimo}"
        raise ValueError(f"'{chave}' deve estar {limite}")
    return valor


class SessaoVisual:
    def __init__(self, rede=None, semente=None, titulo=None):
        self.aleatorio = random.Random(semente)
        self.trava = threading.Lock()
        if rede is None:
            rede, titulo = interpretar_rede(EXEMPLO_PDF), "Exemplo do enunciado"
        self.definir_rede(rede, titulo or "Rede carregada")

    def definir_rede(self, rede, titulo):
        self.rede = rede
        self.titulo = titulo
        self.caches = criar_caches(rede)
        self.posicoes = calcular_layout(rede)
        self.sugestoes = calcular_sugestoes(rede)

    def dados_da_rede(self):
        exibir_arquivo = self.rede.num_nos <= MAXIMO_DE_NOS_NO_TEXTO
        return {
            "titulo": self.titulo,
            "num_nos": self.rede.num_nos,
            "min_neighbors": self.rede.min_vizinhos,
            "max_neighbors": self.rede.max_vizinhos,
            "algoritmos": list(ALGORITMOS),
            "sugestoes": self.sugestoes,
            "verificacoes": verificar(self.rede),
            "arquivo": formatar_yaml(self.rede) if exibir_arquivo else None,
            "nos": [
                {
                    "id": no,
                    "x": self.posicoes[no][0],
                    "y": self.posicoes[no][1],
                    "recursos": sorted(self.rede.recursos[no]),
                }
                for no in self.rede.nos
            ],
            "arestas": [
                [a, b]
                for a in self.rede.nos
                for b in self.rede.vizinhos[a]
                if numero_do_no(a) < numero_do_no(b)
            ],
        }

    def arquivo_da_rede(self):
        return formatar_yaml(self.rede)

    def caches_preenchidos(self):
        return {no: dict(entradas) for no, entradas in self.caches.items() if entradas}

    def carregar_arquivo(self, corpo):
        texto, formato = corpo.get("texto"), corpo.get("formato", "yaml")
        if not isinstance(texto, str) or formato not in ("yaml", "json"):
            raise ValueError("informe 'texto' e 'formato' (yaml ou json)")
        try:
            rede = interpretar_rede(texto, formato)
        except ErroDeLeitura as erro:
            return {"ok": False, "erro": str(erro), "verificacoes": []}
        verificacoes = verificar(rede)
        if not all(item["ok"] for item in verificacoes):
            return {
                "ok": False,
                "erro": "a rede não passou nas verificações",
                "verificacoes": verificacoes,
            }
        with self.trava:
            self.definir_rede(rede, "Arquivo carregado")
            return {"ok": True, "rede": self.dados_da_rede()}

    def gerar(self, corpo):
        topologia = corpo.get("topologia")
        if topologia not in TOPOLOGIAS:
            raise ValueError(f"topologia desconhecida: {topologia}")
        num_nos = _inteiro(corpo, "num_nos", 2, MAXIMO_DE_NOS_GERADOS)
        replicas = _inteiro(corpo, "replicas", 1, padrao=2)
        semente = corpo.get("semente")
        if semente is not None:
            semente = _inteiro(corpo, "semente", 0)
        try:
            rede = gerar_rede(topologia, num_nos, replicas, semente)
        except (ValueError, TypeError, RedeInvalida) as erro:
            return {"ok": False, "erro": str(erro), "verificacoes": []}
        titulo = f"{ROTULOS_DAS_TOPOLOGIAS[topologia]} · {num_nos} nós"
        with self.trava:
            self.definir_rede(rede, titulo)
            return {"ok": True, "rede": self.dados_da_rede()}

    def usar_exemplo(self, corpo):
        rede, titulo = rede_do_exemplo(corpo.get("id"))
        with self.trava:
            self.definir_rede(rede, titulo)
            return {"ok": True, "rede": self.dados_da_rede()}

    def buscar(self, corpo):
        try:
            origem = corpo["node_id"]
            recurso = corpo["resource_id"]
            ttl = corpo["ttl"]
            algoritmo = corpo["algo"]
        except (KeyError, TypeError) as erro:
            raise ValueError(f"parâmetro ausente: {erro}") from erro
        with self.trava:
            resultado = executar_busca(
                self.rede, self.caches, origem, recurso, ttl, algoritmo, self.aleatorio
            )
            caches = self.caches_preenchidos()
        return {
            "algoritmo": resultado.algoritmo,
            "origem": resultado.origem,
            "recurso": resultado.recurso,
            "ttl": resultado.ttl,
            "encontrado": resultado.encontrado,
            "dono": resultado.dono,
            "por_cache": resultado.por_cache,
            "mensagens_total": resultado.mensagens_total,
            "mensagens_consulta": resultado.mensagens_consulta,
            "mensagens_hit": resultado.mensagens_hit,
            "nos_envolvidos": sorted(resultado.nos_envolvidos, key=numero_do_no),
            "caminho_hit": list(resultado.caminho_hit),
            "rodadas": [
                [
                    {
                        "tipo": mensagem.tipo,
                        "de": mensagem.remetente,
                        "para": mensagem.destinatario,
                        "ttl": mensagem.ttl,
                    }
                    for mensagem in rodada
                ]
                for rodada in resultado.mensagens_por_rodada
            ],
            "caches": caches,
        }

    def limpar_caches(self):
        with self.trava:
            self.caches = criar_caches(self.rede)
        return {"caches": {}}


def criar_manipulador(sessao):
    class Manipulador(BaseHTTPRequestHandler):
        def log_message(self, formato, *argumentos):
            pass

        def _responder(self, codigo, corpo, tipo="application/json; charset=utf-8", extras=()):
            if isinstance(corpo, bytes):
                dados = corpo
            elif isinstance(corpo, str):
                dados = corpo.encode()
            else:
                dados = json.dumps(corpo).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            for chave, valor in extras:
                self.send_header(chave, valor)
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._responder(200, PAGINA.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/rede":
                self._responder(200, sessao.dados_da_rede())
            elif self.path == "/api/caches":
                self._responder(200, {"caches": sessao.caches_preenchidos()})
            elif self.path == "/api/exemplos":
                self._responder(
                    200,
                    {
                        "exemplos": listar_exemplos(),
                        "topologias": [
                            {"id": chave, "rotulo": ROTULOS_DAS_TOPOLOGIAS[chave]}
                            for chave in TOPOLOGIAS
                        ],
                        "maximo_de_nos": MAXIMO_DE_NOS_GERADOS,
                    },
                )
            elif self.path == "/api/arquivo":
                self._responder(
                    200,
                    sessao.arquivo_da_rede(),
                    "text/plain; charset=utf-8",
                    (("Content-Disposition", 'attachment; filename="rede.yaml"'),),
                )
            else:
                self._responder(404, {"erro": "não encontrado"})

        def do_POST(self):
            tamanho = int(self.headers.get("Content-Length") or 0)
            if tamanho > LIMITE_DO_ARQUIVO:
                self._responder(400, {"erro": "arquivo grande demais"})
                return
            try:
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
            except json.JSONDecodeError:
                self._responder(400, {"erro": "JSON inválido"})
                return
            if not isinstance(corpo, dict):
                self._responder(400, {"erro": "o corpo deve ser um objeto JSON"})
                return
            rotas = {
                "/api/limpar": lambda _: sessao.limpar_caches(),
                "/api/buscar": sessao.buscar,
                "/api/carregar": sessao.carregar_arquivo,
                "/api/gerar": sessao.gerar,
                "/api/exemplo": sessao.usar_exemplo,
            }
            if self.path not in rotas:
                self._responder(404, {"erro": "não encontrado"})
                return
            try:
                self._responder(200, rotas[self.path](corpo))
            except ValueError as erro:
                self._responder(400, {"erro": str(erro)})

    return Manipulador


def criar_servidor(sessao, porta=8000, endereco="127.0.0.1"):
    return ThreadingHTTPServer((endereco, porta), criar_manipulador(sessao))


def servir(rede, porta=8000, semente=None, abrir=True, escrever=print):
    sessao = SessaoVisual(rede, semente)
    servidor = criar_servidor(sessao, porta)
    endereco = f"http://127.0.0.1:{servidor.server_address[1]}/"
    escrever(f"visualização em {endereco} (Ctrl+C para encerrar)")
    if abrir:
        webbrowser.open(endereco)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()