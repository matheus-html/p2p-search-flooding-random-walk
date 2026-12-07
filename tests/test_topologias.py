import random
from collections import Counter

import pytest

from p2p.topologias import (
    TOPOLOGIAS,
    aleatoria,
    aleatoria_regular,
    comunidades,
    componentes_conexas,
    grade,
    power_law,
    small_world,
    super_peer,
    toro,
)


def graus(num_nos, arestas):
    contagem = Counter()
    for a, b in arestas:
        contagem[a] += 1
        contagem[b] += 1
    return [contagem[no] for no in range(num_nos)]


def conexa(num_nos, arestas):
    return len(componentes_conexas(num_nos, arestas)) == 1


@pytest.mark.parametrize("nome", sorted(TOPOLOGIAS))
def test_geradores_produzem_grafos_simples_conexos_e_reprodutiveis(nome):
    num_nos = 120
    arestas = TOPOLOGIAS[nome](num_nos, random.Random(5))

    assert all(0 <= a < b < num_nos for a, b in arestas)
    assert len(set(arestas)) == len(arestas)
    assert conexa(num_nos, arestas)
    assert arestas == TOPOLOGIAS[nome](num_nos, random.Random(5))


@pytest.mark.parametrize(
    "nome, parametros",
    [
        ("aleatoria", {"grau_medio": 2}),
        ("aleatoria", {"grau_medio": 8}),
        ("aleatoria_regular", {"grau": 6}),
        ("super_peer", {"fracao_super": 0.1}),
        ("small_world", {"p": 1.0}),
        ("small_world", {"p": 0}),
        ("geometrica", {"grau_medio": 1}),
        ("comunidades", {"num_comunidades": 8}),
    ],
)
def test_variacoes_de_parametros_continuam_conexas(nome, parametros):
    num_nos = 160
    arestas = TOPOLOGIAS[nome](num_nos, random.Random(2), **parametros)

    assert conexa(num_nos, arestas)
    assert len(set(arestas)) == len(arestas)


def test_sementes_diferentes_geram_redes_diferentes():
    primeira = aleatoria(100, random.Random(1))
    segunda = aleatoria(100, random.Random(2))

    assert primeira != segunda


@pytest.mark.parametrize("grau_medio", [3, 4, 8])
def test_aleatoria_tem_o_numero_de_arestas_do_grau_medio(grau_medio):
    arestas = aleatoria(200, random.Random(1), grau_medio=grau_medio)

    assert len(arestas) == 200 * grau_medio // 2


@pytest.mark.parametrize("grau_medio", [1, 250])
def test_aleatoria_rejeita_grau_medio_impossivel(grau_medio):
    with pytest.raises(ValueError):
        aleatoria(100, random.Random(1), grau_medio=grau_medio)


@pytest.mark.parametrize("grau", [3, 4, 6])
def test_aleatoria_regular_tem_todos_os_nos_com_o_mesmo_grau(grau):
    arestas = aleatoria_regular(100, random.Random(1), grau=grau)

    assert set(graus(100, arestas)) == {grau}
    assert len(arestas) == 100 * grau // 2


def test_aleatoria_regular_difere_do_reticulado_inicial():
    arestas = aleatoria_regular(100, random.Random(1), grau=4)
    reticulado = small_world(100, random.Random(1), k=4, p=0)

    assert arestas != reticulado


@pytest.mark.parametrize(
    "num_nos, grau", [(7, 3), (100, 2), (10, 10)]
)
def test_aleatoria_regular_rejeita_parametros_impossiveis(num_nos, grau):
    with pytest.raises(ValueError):
        aleatoria_regular(num_nos, random.Random(1), grau=grau)


def test_super_peer_liga_cada_no_comum_a_um_unico_super_peer():
    arestas = super_peer(200, random.Random(1), fracao_super=0.05, grau_super=4)
    valores = graus(200, arestas)

    assert len(arestas) == 190 + 20
    assert sum(1 for grau in valores if grau == 1) == 190
    assert all(grau > 1 for grau in sorted(valores)[-10:])


@pytest.mark.parametrize("fracao", [0, 1, 1.5])
def test_super_peer_rejeita_fracao_invalida(fracao):
    with pytest.raises(ValueError):
        super_peer(100, random.Random(1), fracao_super=fracao)


def test_grade_tem_os_graus_e_as_arestas_de_uma_grade_10_por_12():
    arestas = grade(120, random.Random(1))
    valores = graus(120, arestas)

    assert len(arestas) == 10 * 11 + 12 * 9
    assert min(valores) == 2
    assert max(valores) == 4
    assert valores.count(2) == 4
    assert valores.count(3) == 2 * (10 - 2) + 2 * (12 - 2)


def test_grade_rejeita_numero_primo_de_nos():
    with pytest.raises(ValueError):
        grade(13, random.Random(1))


def test_toro_tem_grau_4_em_todos_os_nos():
    arestas = toro(120, random.Random(1))

    assert set(graus(120, arestas)) == {4}
    assert len(arestas) == 240


@pytest.mark.parametrize("num_nos", [13, 14])
def test_toro_rejeita_dimensoes_menores_que_3(num_nos):
    with pytest.raises(ValueError):
        toro(num_nos, random.Random(1))


def test_power_law_tem_arestas_esperadas_grau_minimo_m_e_hubs():
    arestas = power_law(1000, random.Random(1), m=2)
    valores = graus(1000, arestas)

    assert len(arestas) == 3 + (1000 - 3) * 2
    assert min(valores) == 2
    assert max(valores) >= 20


@pytest.mark.parametrize("m", [0, 1000])
def test_power_law_rejeita_m_invalido(m):
    with pytest.raises(ValueError):
        power_law(1000, random.Random(1), m=m)


def test_small_world_sem_religacao_e_o_reticulado_em_anel():
    arestas = small_world(50, random.Random(1), k=4, p=0)
    esperado = sorted(
        {
            (min(no, (no + salto) % 50), max(no, (no + salto) % 50))
            for salto in (1, 2)
            for no in range(50)
        }
    )

    assert arestas == esperado
    assert set(graus(50, arestas)) == {4}


@pytest.mark.parametrize("p", [0.1, 1.0])
def test_small_world_religado_preserva_arestas_e_grau_minimo(p):
    arestas = small_world(200, random.Random(1), k=4, p=p)
    reticulado = small_world(200, random.Random(1), k=4, p=0)

    assert len(arestas) == 400
    assert min(graus(200, arestas)) >= 2
    assert arestas != reticulado


def test_small_world_com_mais_religacao_encurta_mais_os_caminhos():
    def diametro_aproximado(arestas, num_nos):
        adjacentes = [[] for _ in range(num_nos)]
        for a, b in arestas:
            adjacentes[a].append(b)
            adjacentes[b].append(a)
        distancias = {0: 0}
        fila = [0]
        for atual in fila:
            for vizinho in adjacentes[atual]:
                if vizinho not in distancias:
                    distancias[vizinho] = distancias[atual] + 1
                    fila.append(vizinho)
        return max(distancias.values())

    anel = small_world(400, random.Random(1), k=4, p=0)
    pequeno_mundo = small_world(400, random.Random(1), k=4, p=0.1)
    aleatorio = small_world(400, random.Random(1), k=4, p=1.0)

    assert (
        diametro_aproximado(anel, 400)
        > diametro_aproximado(pequeno_mundo, 400)
        > diametro_aproximado(aleatorio, 400)
    )


@pytest.mark.parametrize(
    "parametros", [{"k": 3}, {"k": 0}, {"k": 100}, {"p": -0.1}, {"p": 1.1}]
)
def test_small_world_rejeita_parametros_invalidos(parametros):
    with pytest.raises(ValueError):
        small_world(100, random.Random(1), **parametros)


def test_comunidades_tem_arestas_internas_e_ligacoes_entre_comunidades():
    arestas = comunidades(
        100, random.Random(1), num_comunidades=5, grau_interno=6, ligacoes=3
    )
    internas = [(a, b) for a, b in arestas if a // 20 == b // 20]
    externas = [(a, b) for a, b in arestas if a // 20 != b // 20]

    assert len(internas) == 5 * 60
    assert len(externas) == 5 * 3
    assert {(a // 20, b // 20) for a, b in externas} == {
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (0, 4),
    }


@pytest.mark.parametrize(
    "parametros",
    [{"num_comunidades": 1}, {"num_comunidades": 60}, {"ligacoes": 0}, {"ligacoes": 500}],
)
def test_comunidades_rejeita_parametros_invalidos(parametros):
    with pytest.raises(ValueError):
        comunidades(100, random.Random(1), **parametros)
