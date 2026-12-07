import json
from pathlib import Path

import pytest

from p2p.cache import criar_caches
from p2p.cli import formatar_caches, formatar_resultado, main
from p2p.flooding import flooding
from p2p.leitor import carregar_rede

CAMINHO_EXEMPLO = Path(__file__).resolve().parent.parent / "configs" / "exemplo_pdf.yaml"


def executar(argumentos, linhas=()):
    saida = []
    pendentes = list(linhas)

    def ler(_convite):
        if not pendentes:
            raise EOFError
        return pendentes.pop(0)

    codigo = main(argumentos, escrever=saida.append, ler=ler)
    return codigo, "\n".join(saida)


def argumentos_de_busca(algoritmo, ttl="8", origem="n1", recurso="r19"):
    return [
        "buscar",
        "--rede",
        str(CAMINHO_EXEMPLO),
        "--node_id",
        origem,
        "--resource_id",
        recurso,
        "--ttl",
        ttl,
        "--algo",
        algoritmo,
    ]


def test_validar_rede_correta():
    codigo, saida = executar(["validar", "--rede", str(CAMINHO_EXEMPLO)])

    assert codigo == 0
    assert saida == "rede válida: 12 nós, 16 arestas"


def test_validar_rede_invalida_lista_os_problemas(tmp_path):
    arquivo = tmp_path / "rede.json"
    arquivo.write_text(
        json.dumps(
            {
                "num_nodes": 4,
                "min_neighbors": 1,
                "max_neighbors": 3,
                "resources": {
                    "n1": ["r1"],
                    "n2": ["r2"],
                    "n3": ["r3"],
                    "n4": ["r4"],
                },
                "edges": [["n1", "n2"], ["n3", "n4"]],
            }
        ),
        encoding="utf-8",
    )

    codigo, saida = executar(["validar", "--rede", str(arquivo)])

    assert codigo == 1
    assert "rede inválida" in saida
    assert "rede_particionada" in saida


def test_arquivo_inexistente_encerra_com_codigo_2(tmp_path):
    codigo, saida = executar(["validar", "--rede", str(tmp_path / "nada.yaml")])

    assert codigo == 2
    assert "erro ao ler a rede" in saida


def test_buscar_mostra_o_mesmo_resultado_da_chamada_direta():
    rede = carregar_rede(CAMINHO_EXEMPLO)
    direto = flooding(rede, "n1", "r19", 8)

    codigo, saida = executar(argumentos_de_busca("flooding"))

    assert codigo == 0
    assert saida == formatar_resultado(direto)
    assert f"mensagens trocadas: {direto.mensagens_total}" in saida
    assert f"nós envolvidos: {direto.num_nos_envolvidos}" in saida
    assert "encontrado em n12" in saida


def test_buscar_sem_sucesso_informa_nao_encontrado():
    codigo, saida = executar(argumentos_de_busca("flooding", ttl="1"))

    assert codigo == 0
    assert "resultado: não encontrado" in saida


def test_random_walk_com_semente_e_reproduzivel():
    argumentos = argumentos_de_busca("random_walk", ttl="30") + ["--semente", "3"]

    primeiro = executar(argumentos)
    segundo = executar(argumentos)

    assert primeiro == segundo


def test_no_de_origem_desconhecido_encerra_com_codigo_2():
    codigo, saida = executar(argumentos_de_busca("flooding", origem="n99"))

    assert codigo == 2
    assert "nó de origem inexistente" in saida


def test_ttl_invalido_encerra_com_codigo_2():
    codigo, saida = executar(argumentos_de_busca("flooding", ttl="0"))

    assert codigo == 2
    assert "ttl" in saida


def test_algoritmo_desconhecido_e_recusado_pelo_parser():
    with pytest.raises(SystemExit):
        executar(argumentos_de_busca("gossip"))


def test_sessao_interativa_mantem_caches_entre_buscas():
    codigo, saida = executar(
        ["interativo", "--rede", str(CAMINHO_EXEMPLO)],
        [
            "buscar n1 r19 8 informed_flooding",
            "buscar n1 r19 8 informed_flooding",
            "caches",
            "sair",
        ],
    )

    assert codigo == 0
    assert "mensagens trocadas: 0 (consultas: 0, hits: 0)" in saida
    assert "encontrado em n12 (informado pelo cache de n1)" in saida
    assert "r19 -> n12" in saida


def test_sessao_interativa_limpar_zera_os_caches():
    codigo, saida = executar(
        ["interativo", "--rede", str(CAMINHO_EXEMPLO)],
        [
            "buscar n1 r19 8 informed_flooding",
            "limpar",
            "caches",
        ],
    )

    assert codigo == 0
    assert "caches limpos" in saida
    assert saida.rstrip().endswith("(caches vazios)")


def test_sessao_interativa_informa_erros_e_continua():
    codigo, saida = executar(
        ["interativo", "--rede", str(CAMINHO_EXEMPLO)],
        [
            "buscar n1 r19",
            "buscar n1 r19 x flooding",
            "buscar n99 r19 5 flooding",
            "buscar n1 r19 8 gossip",
            "buscar n1 r19 8 flooding",
        ],
    )

    assert codigo == 0
    assert "uso: buscar" in saida
    assert "ttl deve ser um inteiro" in saida
    assert "nó de origem inexistente" in saida
    assert "algoritmo desconhecido" in saida
    assert "encontrado em n12" in saida


def test_formatar_caches_ordena_pelos_nos():
    rede = carregar_rede(CAMINHO_EXEMPLO)
    caches = criar_caches(rede)
    caches["n10"]["r1"] = "n1"
    caches["n2"]["r19"] = "n12"
    caches["n2"]["r1"] = "n1"

    assert formatar_caches(caches) == "n2: r1 -> n1, r19 -> n12\nn10: r1 -> n1"


def test_gerar_cria_arquivo_que_a_cli_consegue_validar(tmp_path):
    saida = tmp_path / "redes" / "toro.yaml"

    codigo, texto = executar(
        [
            "gerar",
            "--topologia",
            "toro",
            "--num_nos",
            "100",
            "--replicas",
            "5",
            "--semente",
            "1",
            "--saida",
            str(saida),
        ]
    )

    assert codigo == 0
    assert "rede gerada: toro, 100 nós, 200 arestas, graus de 4 a 4" in texto
    assert executar(["validar", "--rede", str(saida)]) == (
        0,
        "rede válida: 100 nós, 200 arestas",
    )


def test_gerar_aceita_parametros_da_topologia(tmp_path):
    saida = tmp_path / "aleatoria.json"

    codigo, texto = executar(
        [
            "gerar",
            "--topologia",
            "aleatoria",
            "--num_nos",
            "100",
            "--replicas",
            "5",
            "--semente",
            "1",
            "--parametro",
            "grau_medio=3",
            "--saida",
            str(saida),
        ]
    )

    assert codigo == 0
    assert "100 nós, 150 arestas" in texto
    assert executar(["validar", "--rede", str(saida)])[0] == 0


@pytest.mark.parametrize(
    "extras",
    [
        ["--parametro", "grau_medio"],
        ["--parametro", "grau_medio=abc"],
        ["--parametro", "inexistente=3"],
        ["--parametro", "grau_medio=500"],
        ["--replicas", "0"],
    ],
)
def test_gerar_com_parametros_invalidos_encerra_com_codigo_2(tmp_path, extras):
    argumentos = [
        "gerar",
        "--topologia",
        "aleatoria",
        "--num_nos",
        "100",
        "--replicas",
        "5",
        "--saida",
        str(tmp_path / "rede.yaml"),
    ]
    for indice in range(0, len(extras), 2):
        if extras[indice] in argumentos:
            argumentos[argumentos.index(extras[indice]) + 1] = extras[indice + 1]
        else:
            argumentos += extras[indice : indice + 2]

    codigo, texto = executar(argumentos)

    assert codigo == 2
    assert texto.startswith("erro:")
    assert not (tmp_path / "rede.yaml").exists()


def test_gerar_com_topologia_desconhecida_e_recusado_pelo_parser(tmp_path):
    with pytest.raises(SystemExit):
        executar(
            [
                "gerar",
                "--topologia",
                "anel_magico",
                "--num_nos",
                "10",
                "--replicas",
                "1",
                "--saida",
                str(tmp_path / "rede.yaml"),
            ]
        )