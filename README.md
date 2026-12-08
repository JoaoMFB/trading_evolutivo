# Robô Trader Evolutivo: uma regra de médias móveis evoluída por um Algoritmo Genético

Trabalho da disciplina **SSC0713 – Sistemas Evolutivos Aplicados à Robótica** (USP, 2026), Prof. Eduardo Simões.

- **Vídeo explicando o projeto:**:_
- **Integrantes:** _João Marcelo Ferreira Battaglini_

> **Base teórica:** o funcionamento do algoritmo genético, os conceitos de mercado, a metodologia e a discussão completa dos resultados estão nos [slides da apresentação](slides.pdf). Este README é um **guia de instalação e uso**, com um resumo do projeto e dos resultados.

---

## 1. Resumo do projeto

Um **Algoritmo Genético (AG)** procura a melhor regra de **quando comprar e quando vender** uma ação da bolsa brasileira. A regra é simples e fácil de ler:

> **COMPRO** quando a média móvel curta cruza **para cima** a média móvel longa.
> **VENDO** quando ela cruza **para baixo**, ou quando o preço cai X% abaixo do preço de compra (stop loss).

Cada indivíduo do AG é uma estratégia com **3 genes**:

| Gene        | Significado                                    | Intervalo                     |
| ----------- | ---------------------------------------------- | ----------------------------- |
| `MM_curta`  | janela da média móvel curta (dias)             | 5 a 50                        |
| `MM_longa`  | janela da média móvel longa (dias)             | 20 a 200 (maior que a curta)  |
| `stop_loss` | queda máxima aceita desde o preço de compra    | 2% a 15%                      |

- **Fitness:** `retorno − 0,5 × drawdown máximo`. Premia o lucro e penaliza a maior queda do capital no caminho.
- **Treino e teste:** o AG só enxerga **2018–2023 (treino)**. A melhor regra é avaliada em **2024 até 08/12/2026 (teste)**, dados que a evolução nunca viu, e comparada com o **buy & hold** (comprar no primeiro dia e nunca vender).
- **AG:** as 6 etapas do resumo do professor (inicia população, avaliação, seleção por torneio ou elitismo, crossover pela média, mutação, rearranjo), mais duas estratégias especiais: **mutação variável** e **predação randômica**.
- **Ações estudadas:** **PETR4** (Petrobras) e **VALE3** (Vale).

## 2. Instalação

Requer **Python 3.10 ou mais novo**.

```bash
git clone https://github.com/JoaoMFB/trading_evolutivo.git
cd trading_evolutivo
pip install -r requirements.txt
```

As bibliotecas usadas são `numpy`, `pandas`, `matplotlib` e `yfinance` (para baixar os preços).

## 3. Como usar

### Rodar o AG

```bash
python main.py              # PETR4 (padrão), leva ~10 a 15 s
python main.py VALE3.SA     # outra ação
```

O programa mostra o andamento da evolução e, no final, a regra encontrada e a tabela treino × teste:

```
COMPRO quando a média móvel de 18 dias cruza PARA CIMA a média de 31 dias.
VENDO  quando a média de 18 dias cruza PARA BAIXO a de 31 dias,
       OU quando o preço cai 10.6% abaixo do preço que paguei (stop loss).

Período Datas                     Estratégia       Retorno  Drawdown  Operações  Fitness
----------------------------------------------------------------------------------------
TREINO  02/01/2018 a 28/12/2023   Estratégia AG     537.8%     26.7%         25    5.245
TREINO  02/01/2018 a 28/12/2023   Buy & hold        518.3%     63.4%          1    4.866
TESTE   02/01/2024 a 08/12/2026   Estratégia AG       0.9%     41.1%         13   -0.196
TESTE   02/01/2024 a 08/12/2026   Buy & hold         59.2%     32.1%          1    0.432
```

Também salva 3 gráficos e a regra na pasta `resultados/` (veja "Arquivos gerados", mais abaixo).

### Usar outra ação

Passe o código da ação no Yahoo Finance; as ações brasileiras terminam em `.SA` (ex.: `ITUB4.SA`, `BBDC4.SA`). Na **primeira** vez, o programa baixa os preços e salva em `dados/<ação>.csv`. Nas seguintes, usa esse arquivo, então funciona **sem internet** e o resultado não muda. Para baixar preços mais novos, apague o arquivo.

### Mudar a configuração

As configurações ficam nas **constantes no topo do [main.py](main.py)**, cada uma com um comentário:

| Constante                             | Padrão                     | O que controla                                                       |
| ------------------------------------- | -------------------------- | -------------------------------------------------------------------- |
| `TICKER`                              | `"PETR4.SA"`               | ação usada quando nenhuma é passada na linha de comando              |
| `INICIO_TREINO`, `FIM_TREINO`         | 2018-01-01, 2023-12-31     | período de treino (o único que o AG enxerga)                         |
| `INICIO_TESTE`                        | 2024-01-01                 | início do teste (vai até o último dia dos dados)                     |
| `TAM_POP`, `N_GERACOES`               | 40, 100                    | tamanho da população e número de gerações                            |
| `SELECAO`                             | `"torneio"`                | `"torneio"` ou `"elitismo"`                                          |
| `TAXA_MUT_BASE`                       | 0.02                       | taxa de mutação (fração do tamanho do intervalo de cada gene)        |
| `GERACOES_ESTAGNADO`, `TAXA_MUT_MAX`  | 10, 0.32                   | mutação variável: dobra a taxa após 10 gerações sem melhora, até 32% |
| `SEMENTE`                             | 42                         | semente dos sorteios (mesma semente → mesmo resultado)               |
| `CUSTO_OPERACAO`                      | 0.001                      | custo de cada compra ou venda (0,1%)                                 |
| `LAMBDA_DD`                           | 0.5                        | peso do drawdown no fitness                                          |

### Experimentos e comparativo

```bash
python experimentos.py            # PETR4: 4 configurações × 5 sementes (~4 min)
python experimentos.py VALE3.SA   # o mesmo para outra ação
python comparativo.py             # pop 40 × 100 vs pop 60 × 200, PETR4 e VALE3 (~8 min)
```

- **[experimentos.py](experimentos.py):** roda o AG com 4 configurações, cada uma com as sementes 0 a 4: (a) torneio 40 × 100 (padrão), (b) elitismo 40 × 100, (c) torneio 10 × 400 e (d) torneio 40 × 100 sem as estratégias especiais. Todas têm o mesmo número de avaliações de fitness (4.000).
- **[comparativo.py](comparativo.py):** compara a configuração padrão com população 60 e 200 gerações (12.000 avaliações), nas duas ações, com a semente 42 e com as sementes 0 a 4. As ações ficam na lista `ACOES` no topo do arquivo.

### Arquivos gerados em `resultados/`

| Arquivo                                                  | Gerado por        | Conteúdo                                                                  |
| -------------------------------------------------------- | ----------------- | ------------------------------------------------------------------------- |
| `<AÇÃO>_1_fitness.png`                                   | `main.py`         | melhor fitness e fitness médio por geração, com a taxa de mutação embaixo |
| `<AÇÃO>_2_operacoes.png`                                 | `main.py`         | preço, as duas médias, compras (▲) e vendas (▼), no treino e no teste     |
| `<AÇÃO>_3_capital_teste.png`                             | `main.py`         | quanto vale R$ 1,00 no teste: estratégia do AG × buy & hold               |
| `<AÇÃO>_melhor_estrategia.txt`                           | `main.py`         | genes, regra em português e tabela treino × teste                         |
| `<AÇÃO>_experimentos.csv`, `_resumo.csv`, `.png`         | `experimentos.py` | resultados de cada execução, médias e boxplot                             |
| `<AÇÃO>_pop60x200_*`                                     | `comparativo.py`  | os mesmos gráficos e a regra, para a configuração 60 × 200                |
| `comparativo_semente42.csv`, `comparativo_sementes*.csv` | `comparativo.py`  | tabelas do comparativo, com as duas ações                                 |

## 4. Resumo dos resultados

Configuração padrão (torneio, população 40, 100 gerações, semente 42). Entre parênteses, a maior queda do capital (drawdown).

| Ação e regra encontrada        | Período          | Estratégia do AG  | Buy & hold        |
| ------------------------------ | ---------------- | ----------------: | ----------------: |
| **PETR4**: MM 18/31, stop 10,6% | Treino 2018–2023 | **+537,8%** (26,7%) | +518,3% (63,4%) |
|                                | Teste 2024–2026  | +0,9% (41,1%)     | **+59,2%** (32,1%) |
| **VALE3**: MM 33/43, stop 6,8%  | Treino 2018–2023 | **+356,1%** (26,0%) | +187,8% (43,7%) |
|                                | Teste 2024–2026  | −31,1% (33,1%)    | **−3,9%** (37,0%) |

![Capital no teste, PETR4](resultados/PETR4_3_capital_teste.png)

**Principais conclusões:**

1. **Nas duas ações, o AG venceu o buy & hold no treino e perdeu no teste.** É o resultado central do trabalho: **overfitting**. A regra se ajusta às particularidades de 2018–2023 e não funciona num período diferente.
2. **As estratégias especiais ajudam a evolução.** Sem mutação variável e predação, o fitness médio no treino caiu (PETR4: 5,33 → 3,91; VALE3: 3,22 → 2,67), e algumas sementes ficaram presas abaixo do buy & hold.
3. **Otimizar mais o passado não melhora o futuro.** Nos experimentos da VALE3, as regras com maior fitness no treino foram as piores no teste (correlação de −0,79). Na PETR4, nenhuma das 20 execuções chegou perto do buy & hold no teste.
4. **Buscar mais não resolveu.** Com população 60 e 200 gerações (3 vezes mais avaliações), a média de 5 sementes não melhorou o treino (PETR4: 5,22 contra 5,33; VALE3: 3,14 contra 3,22) nem o teste.

Os gráficos, as tabelas completas e a discussão de cada resultado estão nos [slides](slides.pdf) e na pasta [resultados/](resultados/).

## 5. Estrutura dos arquivos

```
main.py            # o AG completo: dados, backtest, as 6 etapas, estratégias especiais, gráficos
experimentos.py    # 4 configurações × 5 sementes (tentativa e erro)
comparativo.py     # pop 40 × 100 vs pop 60 × 200, nas duas ações
requirements.txt   # bibliotecas necessárias
slides.pdf         # slides da apresentação: base teórica e discussão dos resultados
dados/             # preços diários baixados (CSV), para não depender da internet
resultados/        # gráficos, tabelas e regras encontradas
```
