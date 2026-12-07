import json
import random
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from p2p.busca import ALGORITMOS, executar_busca
from p2p.cache import criar_caches
from p2p.layout import calcular_layout
from p2p.rede import numero_do_no

PAGINA = Path(__file__).with_name("pagina.html")


class SessaoVisual:
    def __init__(self, rede, semente=None):
        self.rede = rede
        self.caches = criar_caches(rede)
        self.aleatorio = random.Random(semente)
        self.posicoes = calcular_layout(rede)

    def dados_da_rede(self):
        return {
            "num_nos": self.rede.num_nos,
            "algoritmos": list(ALGORITMOS),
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

    def caches_preenchidos(self):
        return {no: dict(entradas) for no, entradas in self.caches.items() if entradas}

    def buscar(self, corpo):
        try:
            origem = corpo["node_id"]
            recurso = corpo["resource_id"]
            ttl = corpo["ttl"]
            algoritmo = corpo["algo"]
        except (KeyError, TypeError) as erro:
            raise ValueError(f"parâmetro ausente: {erro}") from erro
        resultado = executar_busca(
            self.rede, self.caches, origem, recurso, ttl, algoritmo, self.aleatorio
        )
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
            "caches": self.caches_preenchidos(),
        }

    def limpar_caches(self):
        self.caches = criar_caches(self.rede)
        return {"caches": {}}


def criar_manipulador(sessao):
    class Manipulador(BaseHTTPRequestHandler):
        def log_message(self, formato, *argumentos):
            pass

        def _responder(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._responder(
                    200, PAGINA.read_bytes(), "text/html; charset=utf-8"
                )
            elif self.path == "/api/rede":
                self._responder(200, sessao.dados_da_rede())
            elif self.path == "/api/caches":
                self._responder(200, {"caches": sessao.caches_preenchidos()})
            else:
                self._responder(404, {"erro": "não encontrado"})

        def do_POST(self):
            tamanho = int(self.headers.get("Content-Length") or 0)
            try:
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
            except json.JSONDecodeError:
                self._responder(400, {"erro": "JSON inválido"})
                return
            if self.path == "/api/limpar":
                self._responder(200, sessao.limpar_caches())
            elif self.path == "/api/buscar":
                try:
                    self._responder(200, sessao.buscar(corpo))
                except ValueError as erro:
                    self._responder(400, {"erro": str(erro)})
            else:
                self._responder(404, {"erro": "não encontrado"})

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
