import argparse
import random

from p2p.busca import ALGORITMOS, executar_busca
from p2p.cache import criar_caches
from p2p.escritor import salvar_rede
from p2p.estudo import desenhar_estudo, executar_estudo
from p2p.experimentos import ESCALAS
from p2p.geracao import gerar_rede
from p2p.leitor import ErroDeLeitura, carregar_rede
from p2p.rede import numero_do_no
from p2p.topologias import TOPOLOGIAS
from p2p.visual import servir
from p2p.validador import RedeInvalida, validar

AJUDA_INTERATIVA = (
    "comandos: buscar <node_id> <resource_id> <ttl> <algo> | caches | limpar | sair"
)


def criar_parser():
    parser = argparse.ArgumentParser(
        prog="p2p", description="Busca de recursos em redes P2P não estruturadas"
    )
    subcomandos = parser.add_subparsers(dest="comando", required=True)

    validacao = subcomandos.add_parser("validar", help="valida o arquivo da rede")
    validacao.add_argument("--rede", required=True, help="arquivo YAML ou JSON")

    busca = subcomandos.add_parser("buscar", help="executa uma busca")
    busca.add_argument("--rede", required=True, help="arquivo YAML ou JSON")
    busca.add_argument("--node_id", required=True, help="nó que inicia a busca")
    busca.add_argument("--resource_id", required=True, help="recurso buscado")
    busca.add_argument("--ttl", required=True, type=int, help="TTL da busca")
    busca.add_argument("--algo", required=True, choices=ALGORITMOS)
    busca.add_argument("--semente", type=int, help="semente do random walk")

    interativo = subcomandos.add_parser(
        "interativo", help="sessão com várias buscas e caches persistentes"
    )
    interativo.add_argument("--rede", required=True, help="arquivo YAML ou JSON")
    interativo.add_argument("--semente", type=int, help="semente do random walk")

    geracao = subcomandos.add_parser("gerar", help="gera um arquivo de rede")
    geracao.add_argument("--topologia", required=True, choices=sorted(TOPOLOGIAS))
    geracao.add_argument("--num_nos", required=True, type=int)
    geracao.add_argument("--replicas", required=True, type=int)
    geracao.add_argument("--saida", required=True, help="arquivo .yaml ou .json")
    geracao.add_argument("--semente", type=int)
    geracao.add_argument("--num_recursos", type=int)
    geracao.add_argument(
        "--parametro",
        action="append",
        help="parâmetro da topologia no formato chave=valor (repetível)",
    )

    estudo = subcomandos.add_parser(
        "experimentos", help="roda os experimentos comparativos"
    )
    estudo.add_argument("--escala", choices=sorted(ESCALAS), default="completo")
    estudo.add_argument("--saida", default="resultados")
    estudo.add_argument("--semente", type=int, default=2026)

    visual = subcomandos.add_parser(
        "visualizar", help="mostra a rede no navegador e anima as buscas"
    )
    visual.add_argument(
        "--rede", help="arquivo YAML ou JSON (sem ele, abre com o exemplo do enunciado)"
    )
    visual.add_argument("--porta", type=int, default=8000)
    visual.add_argument("--semente", type=int, help="semente do random walk")
    visual.add_argument("--nao_abrir", action="store_true")

    desenho = subcomandos.add_parser(
        "graficos", help="refaz tabelas e gráficos a partir dos CSVs já gerados"
    )
    desenho.add_argument("--pasta", default="resultados")
    return parser


def _converter_numero(texto):
    for tipo in (int, float):
        try:
            return tipo(texto)
        except ValueError:
            continue
    raise ValueError(f"valor numérico inválido: {texto}")


def interpretar_parametros(itens):
    parametros = {}
    for item in itens or []:
        chave, separador, valor = item.partition("=")
        if not separador or not chave:
            raise ValueError(f"parâmetro inválido: {item} (use chave=valor)")
        parametros[chave] = _converter_numero(valor)
    return parametros


def comando_gerar(argumentos, escrever):
    try:
        parametros = interpretar_parametros(argumentos.parametro)
        rede = gerar_rede(
            argumentos.topologia,
            argumentos.num_nos,
            argumentos.replicas,
            argumentos.semente,
            argumentos.num_recursos,
            **parametros,
        )
    except (ValueError, TypeError, RedeInvalida) as erro:
        escrever(f"erro: {erro}")
        return 2
    salvar_rede(rede, argumentos.saida)
    escrever(
        f"rede gerada: {argumentos.topologia}, {rede.num_nos} nós, "
        f"{rede.num_arestas} arestas, graus de {rede.min_vizinhos} a {rede.max_vizinhos}"
    )
    escrever(f"arquivo: {argumentos.saida}")
    return 0


def carregar_rede_validada(caminho, escrever):
    try:
        rede = carregar_rede(caminho)
    except ErroDeLeitura as erro:
        escrever(f"erro ao ler a rede: {erro}")
        return None, 2
    problemas = validar(rede)
    if problemas:
        escrever("rede inválida:")
        for problema in problemas:
            escrever(f"  - [{problema.regra}] {problema.mensagem}")
        return None, 1
    return rede, 0


def formatar_resultado(resultado):
    if resultado.encontrado:
        detalhe = ""
        if resultado.por_cache:
            detalhe = f" (informado pelo cache de {resultado.caminho_hit[0]})"
        situacao = f"encontrado em {resultado.dono}{detalhe}"
    else:
        situacao = "não encontrado"
    nos = sorted(resultado.nos_envolvidos, key=numero_do_no)
    linhas = [
        f"algoritmo: {resultado.algoritmo}",
        f"busca: {resultado.recurso} a partir de {resultado.origem} (ttl {resultado.ttl})",
        f"resultado: {situacao}",
        f"mensagens trocadas: {resultado.mensagens_total} "
        f"(consultas: {resultado.mensagens_consulta}, hits: {resultado.mensagens_hit})",
        f"nós envolvidos: {resultado.num_nos_envolvidos} ({', '.join(nos)})",
        f"rodadas: {resultado.rodadas}",
    ]
    if len(resultado.caminho_hit) > 1:
        linhas.append(f"caminho do hit: {' -> '.join(resultado.caminho_hit)}")
    return "\n".join(linhas)


def formatar_caches(caches):
    linhas = []
    for no in sorted(caches, key=numero_do_no):
        if caches[no]:
            entradas = ", ".join(
                f"{recurso} -> {dono}" for recurso, dono in sorted(caches[no].items())
            )
            linhas.append(f"{no}: {entradas}")
    return "\n".join(linhas) if linhas else "(caches vazios)"


def _comando_buscar(rede, caches, argumentos, aleatorio, escrever):
    if len(argumentos) != 4:
        escrever("uso: buscar <node_id> <resource_id> <ttl> <algo>")
        return
    origem, recurso, ttl_texto, algoritmo = argumentos
    try:
        ttl = int(ttl_texto)
    except ValueError:
        escrever("erro: ttl deve ser um inteiro")
        return
    try:
        resultado = executar_busca(
            rede, caches, origem, recurso, ttl, algoritmo, aleatorio
        )
    except ValueError as erro:
        escrever(f"erro: {erro}")
        return
    escrever(formatar_resultado(resultado))


def sessao_interativa(rede, aleatorio, ler=input, escrever=print):
    caches = criar_caches(rede)
    escrever(AJUDA_INTERATIVA)
    while True:
        try:
            linha = ler("p2p> ")
        except EOFError:
            break
        partes = linha.split()
        if not partes:
            continue
        comando, argumentos = partes[0], partes[1:]
        if comando == "sair":
            break
        if comando == "buscar":
            _comando_buscar(rede, caches, argumentos, aleatorio, escrever)
        elif comando == "caches":
            escrever(formatar_caches(caches))
        elif comando == "limpar":
            caches = criar_caches(rede)
            escrever("caches limpos")
        else:
            escrever(AJUDA_INTERATIVA)


def main(argv=None, escrever=print, ler=input):
    argumentos = criar_parser().parse_args(argv)
    if argumentos.comando == "gerar":
        return comando_gerar(argumentos, escrever)
    if argumentos.comando == "experimentos":
        executar_estudo(
            ESCALAS[argumentos.escala], argumentos.saida, argumentos.semente, escrever
        )
        return 0
    if argumentos.comando == "graficos":
        desenhar_estudo(argumentos.pasta, escrever)
        return 0
    if argumentos.comando == "visualizar" and argumentos.rede is None:
        servir(None, argumentos.porta, argumentos.semente, not argumentos.nao_abrir, escrever)
        return 0
    rede, codigo = carregar_rede_validada(argumentos.rede, escrever)
    if rede is None:
        return codigo
    if argumentos.comando == "validar":
        escrever(f"rede válida: {rede.num_nos} nós, {rede.num_arestas} arestas")
        return 0
    if argumentos.comando == "visualizar":
        servir(
            rede,
            argumentos.porta,
            argumentos.semente,
            not argumentos.nao_abrir,
            escrever,
        )
        return 0
    aleatorio = random.Random(argumentos.semente)
    if argumentos.comando == "buscar":
        try:
            resultado = executar_busca(
                rede,
                criar_caches(rede),
                argumentos.node_id,
                argumentos.resource_id,
                argumentos.ttl,
                argumentos.algo,
                aleatorio,
            )
        except ValueError as erro:
            escrever(f"erro: {erro}")
            return 2
        escrever(formatar_resultado(resultado))
        return 0
    sessao_interativa(rede, aleatorio, ler, escrever)
    return 0