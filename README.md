# Busca de recursos em redes P2P não estruturadas

Simulador em Python, de redes peer-to-peer (P2P) não estruturadas com quatro algoritmos de busca: `flooding`, `random_walk`, `informed_flooding` e `informed_random_walk`. O programa lê uma rede de um arquivo YAML ou JSON, valida a rede, executa buscas, mostra a rede e anima a busca no navegador, e roda um estudo comparativo que gera tabelas e gráficos em imagem.

## O que o programa faz

- **Lê e valida a rede.** Rejeita rede particionada, grau fora de `min_neighbors`/`max_neighbors`, nó sem recurso e aresta de um nó para ele mesmo.
- **Executa buscas** a partir de um nó (`node_id`), por um recurso (`resource_id`), com um `ttl` e um algoritmo (`algo`). Ao final informa o número total de mensagens trocadas e o número de nós envolvidos.
- **Mostra a rede e anima a busca** no navegador, rodada por rodada, com os nós envolvidos e as mensagens trocadas.
- **Gera redes** de 9 topologias (aleatória, regular, super-peer, grade, toro, power-law, small-world, comunidades e geométrica).
- **Compara os algoritmos** em 16 configurações de topologia, em vários tamanhos e níveis de replicação, e salva os resultados em CSV, tabelas em imagem e gráficos.

## Requisitos

- Python 3.11 ou superior (testado em 3.13 e 3.14)
- Dependências: PyYAML, matplotlib, numpy e pytest

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
```

No Linux ou macOS, ative o ambiente com `source .venv/bin/activate`. Os testes devem terminar sem falhas.

## Formato do arquivo da rede

YAML (JSON equivalente também é aceito):

```yaml
num_nodes: 12
min_neighbors: 2
max_neighbors: 4
resources:
    n1: r1, r2, r3
    n2: r4, r5
    n3: r6
    ...
edges:
    n1, n2
    n1, n3
    n2, n4
    ...
```

Os nós se chamam `n1` a `nN`. Um exemplo completo está em `configs/exemplo_pdf.yaml`.

## Como usar

Todos os comandos rodam na raiz do projeto com `python -m p2p <comando>`.

### Validar uma rede

```powershell
python -m p2p validar --rede configs\exemplo_pdf.yaml
```

### Executar uma busca

```powershell
python -m p2p buscar --rede configs\exemplo_pdf.yaml --node_id n1 --resource_id r17 --ttl 6 --algo flooding
```

`--algo` aceita `flooding`, `informed_flooding`, `random_walk` e `informed_random_walk`. No random walk, `--semente` torna o sorteio reproduzível.

### Sessão interativa (caches persistem entre as buscas)

```powershell
python -m p2p interativo --rede configs\exemplo_pdf.yaml
```

Comandos da sessão: `buscar <node_id> <resource_id> <ttl> <algo>`, `caches`, `limpar` e `sair`. Nos algoritmos `informed_*`, uma segunda busca pelo mesmo recurso costuma custar menos mensagens, porque os nós aprenderam onde ele está.

### Gerar uma rede

```powershell
python -m p2p gerar --topologia small_world --num_nos 200 --replicas 4 --saida configs\small_world_200.yaml --semente 1
```

Topologias: `aleatoria`, `aleatoria_regular`, `super_peer`, `grade`, `toro`, `power_law`, `small_world`, `comunidades` e `geometrica`. Parâmetros da topologia entram com `--parametro chave=valor` (por exemplo `--parametro p=0.3`). A rede gerada já sai válida.

### Ver a rede e animar a busca no navegador

```powershell
python -m p2p visualizar --rede configs\exemplo_pdf.yaml
```

O comando abre o navegador em `http://127.0.0.1:8000/`. Use `--porta` para trocar a porta, `--semente` para fixar o random walk e `--nao_abrir` para não abrir o navegador sozinho. Ctrl+C encerra.

Na página:

1. Preencha `node_id`, `resource_id`, `ttl` e `algo`, ou clique em um nó para defini-lo como origem.
2. Clique em **Buscar e animar**. A busca é executada no servidor e animada rodada por rodada.
3. Use **Pausar/Continuar**, **◀ ▶** (passo a passo), a barra de rodadas, **Reiniciar** e o controle de velocidade.
4. Os contadores mostram mensagens trocadas, nós envolvidos, consultas e hits; clicar em uma rodada da lista pula para ela.
5. **Limpar caches** esvazia o cache de todos os nós. Zoom com a roda do mouse, arraste para mover, e passe o mouse sobre um nó para ver recursos, vizinhos e cache.

Legenda: laranja é a origem, azul é mensagem de consulta, amarelo é nó envolvido, verde é hit e dono do recurso, cinza é nó não envolvido, e o ponto preto marca nó com cache.

### Rodar o estudo comparativo

```powershell
python -m p2p experimentos --escala completo --saida resultados --semente 2026
```

Escalas: `rapido` (cerca de 15 segundos, para conferência), `completo` (cerca de 15 minutos) e `extenso` (várias horas, mais redes e buscas por caso). Saem três pastas dentro de `--saida`:

- `dados/`: CSV com todas as medições
- `tabelas/` e `graficos/`: imagens (PNG), cada uma com duas subpastas: `normais/` (flooding e random walk) e `informed/` (versões com cache)

Para refazer as imagens a partir dos CSVs, sem repetir os experimentos:

```powershell
python -m p2p graficos --pasta resultados
```

## Como os algoritmos funcionam

- **Flooding:** o nó de origem envia a consulta a todos os vizinhos. Cada nó que recebe uma consulta nova a repassa a todos os vizinhos, exceto quem a enviou; uma consulta já vista é ignorada. O TTL diminui a cada salto, e a consulta é descartada quando chega a zero. As mensagens avançam em rodadas paralelas.
- **Random walk:** a consulta anda de nó em nó, escolhendo um vizinho ao acaso a cada passo, até achar o recurso ou o TTL acabar.
- **Resposta (hit):** quem tem o recurso responde, e a resposta volta ao nó de origem pelo caminho inverso da consulta. A busca termina quando o hit chega à origem. Cada salto de consulta e cada salto de hit contam como uma mensagem.
- **Versões informed:** cada nó mantém um cache `recurso → dono`, atualizado sempre que um hit passa por ele. Um nó que conhece o dono responde pelo cache, sem repassar a consulta. O cache vale durante a sessão. Se a origem já conhece o recurso, o custo é 0 mensagens.

## Resultados do estudo

O estudo mede, em 16 configurações de topologia, o menor TTL com sucesso de pelo menos 95% e o custo em mensagens nesse TTL, com média, intervalo de confiança, mediana, p95 e p99. Também varia o tamanho da rede (100 a 10.000 nós), a replicação dos recursos e compara as versões cegas com as informed. As imagens finais ficam em `resultados/tabelas` e `resultados/graficos`.

Pontos principais da rodada `completo` (1.000 nós, 1% de réplicas):

- O random walk custou menos mensagens que o flooding em 15 das 16 topologias; a exceção foi o anel.
- No flooding o custo cresce com o tamanho da rede e, na maioria das topologias, depois estabiliza; no power-law ele continua crescendo até 10.000 nós. No random walk o custo fica quase constante (no toro sobe um pouco antes de estabilizar), porque N/r é constante com 1% de réplicas.
- As versões informed reduzem bastante o custo conforme o cache esquenta, e a comparação usa o mesmo TTL das versões sem cache em cada topologia.

## Estrutura do projeto

```
configs/       redes de exemplo (YAML)
p2p/           código do programa
  rede.py, leitor.py, validador.py      modelo, leitura e validação
  flooding.py, random_walk.py, busca.py algoritmos de busca
  cache.py, mensagem.py, resultado.py   cache dos nós e resultado da busca
  topologias.py, recursos.py, geracao.py, escritor.py   geração de redes
  carga.py, experimentos.py             estudo comparativo
  tabelas.py, graficos.py, estudo.py    tabelas e gráficos em imagem
  layout.py, visual.py, pagina.html     visualização no navegador
  cli.py                                linha de comando
resultados/    dados (CSV), tabelas e gráficos gerados
tests/         testes automatizados (pytest)
```

## Decisões de modelagem

- O TTL conta saltos: com `ttl = 2` a consulta alcança nós a até 2 saltos da origem.
- Os hits voltam pelo caminho inverso da consulta e contam como mensagens; o custo total é consultas mais hits.
- No flooding, as mensagens da rodada em que o hit chega à origem são contadas, porque a rodada acontece em paralelo.
- No random walk, a escolha do vizinho é uniforme entre todos os vizinhos, incluindo o que enviou a consulta.
- O estudo usa semente fixa (2026) e redes sorteadas por semente derivada, então os resultados são reproduzíveis na mesma versão do Python.

## Testes

```powershell
python -m pytest -q
```