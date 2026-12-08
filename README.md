# Robô Trader Evolutivo: uma regra de médias móveis evoluída por um Algoritmo Genético

Trabalho da disciplina **SSC0713 – Sistemas Evolutivos Aplicados à Robótica** (USP, 2026), Prof. Eduardo Simões.

- **Vídeo explicando o projeto:**:_
- **Integrantes:** _João Marcelo Ferreira Battaglini_

---

## 1. O problema

Queremos uma regra automática de **quando comprar e quando vender** uma ação da bolsa brasileira, a **PETR4** (Petrobras). Usamos um **Algoritmo Genético (AG)** para procurar a melhor regra.

O que diferencia este projeto de trabalhos anteriores da disciplina (por exemplo, o "Neuroevolutionary Investor", que evoluía uma rede neural):

1. **A regra é fácil de entender.** O AG não evolui uma caixa-preta: ele ajusta só 3 números de uma regra clássica. No final, o programa imprime a regra em português, por exemplo: _"Compro quando a média de 18 dias cruza para cima a de 31 dias..."_.
2. **O fitness penaliza o risco.** Não basta ganhar muito: estratégias que passam por quedas grandes perdem pontos.
3. **Avaliação honesta.** O AG só enxerga os anos de **2018 a 2023 (treino)**. A regra final é testada em **2024 até hoje (teste)**, dados que a evolução nunca viu.

Depois repetimos exatamente o mesmo processo com uma segunda ação, a **VALE3** (Vale), para ver se o resultado se repete em outra empresa (seção 10).

## 2. O cromossomo

Cada indivíduo da população é uma estratégia, descrita por **3 genes**:


| Gene        | Significado                                                             | Intervalo                                    |
| ----------- | ----------------------------------------------------------------------- | -------------------------------------------- |
| `MM_curta`  | quantos dias entram na média móvel curta                              | 5 a 50 (inteiro)                             |
| `MM_longa`  | quantos dias entram na média móvel longa                              | 20 a 200 (inteiro, sempre maior que a curta) |
| `stop_loss` | quanto o preço pode cair abaixo do preço de compra antes de vendermos | 2% a 15%                                     |

**Os conceitos de mercado, em uma frase cada:**

- **Média móvel de N dias:** em cada dia, a média dos preços de fechamento dos últimos N dias. Ela "alisa" o sobe e desce diário e mostra a tendência. A média curta reage rápido; a longa, devagar.
- **Cruzamento:** quando a média curta passa para **cima** da longa, os preços recentes estão subindo mais que a tendência de longo prazo, o que é sinal de alta. Quando passa para **baixo**, é sinal de queda.
- **Stop loss:** um limite de perda. Se o preço cair X% abaixo do que pagamos, vendemos para não perder mais.

## 3. A regra de negociação

Ficamos sempre **100% comprados** (todo o dinheiro na ação) ou **100% em caixa**.

- **COMPRA** quando a média curta cruza a média longa **para cima**.
- **VENDE** quando a média curta cruza a média longa **para baixo**, **OU** quando o preço cai `stop_loss` abaixo do preço de compra.
- Depois de uma venda pelo stop, só voltamos a comprar no **próximo** cruzamento para cima.
- Cada compra ou venda paga **0,1% de custo** (corretagem e taxas).
- Decidimos com o preço de fechamento do dia e negociamos nesse mesmo preço (simplificação).

> **Por que só médias móveis?** Uma versão anterior também usava o **RSI** (Índice de Força Relativa, um indicador de "sobrecompra/sobrevenda"), com 5 genes. Simplificamos para 3 genes para deixar a regra mais clara e o código mais fácil de explicar. Os resultados da versão anterior também mostravam overfitting.

## 4. Função de fitness

```
fitness = retorno_total − 0,5 × drawdown_máximo
```

- `retorno_total`: quanto o dinheiro rendeu no treino (1,0 = +100%).
- `drawdown_máximo`: a maior queda do dinheiro desde um pico (0,3 = chegou a cair 30%). É a nossa medida de **risco**.
- Exemplo: ganhou 100% mas chegou a cair 40% no caminho → fitness = 1,0 − 0,5 × 0,4 = **0,8**.

A avaliação é um **backtest**: a função `backtest()` simula, dia a dia, o que a estratégia teria feito de 2018 a 2023. Essa é a etapa mais pesada do AG. Para não recalcular, cada média móvel é calculada só na primeira vez que alguém pede aquela janela (`serie.rolling(janela).mean()`) e fica guardada num dicionário. A evolução inteira (4.000 avaliações) leva cerca de **11 segundos**.

**E se uma estratégia nunca operar?** Ela teria retorno 0 e risco 0, e "não fazer nada" poderia vencer. Conferimos que isso não acontece: testamos **todos os 7.830 pares possíveis** de médias (curta de 5 a 50 × longa de 20 a 200), e todos fazem pelo menos **5 operações no treino** e pelo menos **1 no teste** na PETR4 (na VALE3: pelo menos 5 no treino e 2 no teste). Por isso não foi preciso penalizar quem não opera.

## 5. Etapas do AG

Seguimos as 6 etapas do resumo do professor ("Algoritmo Evolutivo: Etapas"), com **uma função para cada etapa** no [main.py](main.py):


| Etapa                 | Função                              | O que faz                                                                                                                                                                                                                                               |
| --------------------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Inicia população | `inicia_populacao()`                  | Sorteia cada gene de forma**uniforme** dentro do seu intervalo. 40 indivíduos.                                                                                                                                                                         |
| 2. Avaliação        | `avalia()`                            | Faz o backtest de cada indivíduo no**treino** e calcula `fit[]`.                                                                                                                                                                                       |
| 3. Seleção          | `torneio()` (padrão) ou `elitismo()` | **Torneio de 2:** sorteia 2 indivíduos e o de maior fitness vira pai; repete para a mãe. **Elitismo:** o melhor é pai de todos. **O melhor nunca é perdido.**                                                                                       |
| 4. Crossover          | `crossover()`                         | Os genes são números, então o filho recebe a**média** de cada gene dos pais (pai com MM 10 e mãe com MM 20 → filho com MM 15).                                                                                                                    |
| 5. Mutação          | `mutacao()`                           | **Todo** filho muta os **3 genes**. Cada um muda um valor aleatório entre −2% e +2% do **tamanho do eixo** do gene, não do seu valor (2% de 180 dias = até ±3,6 dias). Nas médias, a mudança mínima é de 1 dia. Depois limitamos ao intervalo. |
| 6. Rearranjo          | `rearranjo()`                         | Os 39 filhos (guardados num**vetor auxiliar**) substituem **todos** os velhos. O melhor fica na posição 0.                                                                                                                                            |

### Estratégias especiais

- **Mutação variável** (`mutacao_variavel()`): se o melhor fitness não melhora por **10 gerações**, a taxa de mutação **dobra** (2% → 4% → 8% → 16% → 32%, no máximo), para dar saltos maiores e procurar soluções mais longe. Quando o melhor melhora, a taxa volta a 2%.
- **Predação randômica** (`predacao_randomica()`): a cada geração, um indivíduo sorteado (nunca o melhor) é trocado por um novo, sorteado do zero. Isso traz "sangue novo" à população.

### Como o melhor nunca é perdido

1. Ele não recebe filho: os casais geram só `TAM_POP − 1` filhos.
2. Não é mutado: só os filhos mutam.
3. Vai direto para a posição 0 no `rearranjo()`.
4. A predação só sorteia a partir da posição 1.

## 6. Instalação e execução

Requer **Python 3.10+**.

```bash
pip install -r requirements.txt

python main.py            # roda o AG na PETR4 (~11 s), imprime a regra e salva os gráficos
python experimentos.py    # compara 4 configurações × 5 sementes (~4 min)

python main.py VALE3.SA           # o mesmo, para outra ação (código do Yahoo Finance)
python experimentos.py VALE3.SA

python comparativo.py     # pop 40 × 100 vs pop 60 × 200, nas duas ações (~8 min)
```

Para mudar o tamanho da população, o número de gerações, a seleção ou a semente, edite as **constantes no topo do `main.py`**. Cada uma tem um comentário explicando o que é.

Os preços diários vêm do Yahoo Finance (biblioteca `yfinance`). Na primeira execução eles são salvos em `dados/<ação>.csv` (por exemplo, `dados/PETR4.SA.csv`). Nas seguintes, o programa usa esse arquivo, então funciona **sem internet** e o resultado não muda. Para baixar dados novos, apague o arquivo.

Saídas na pasta `resultados/` (os arquivos da VALE3 têm os mesmos nomes, começando com `VALE3_`):


| Arquivo                                         | Conteúdo                                                                                           |
| ----------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `PETR4_1_fitness.png`                           | Melhor fitness e fitness médio por geração, com a taxa de mutação embaixo                      |
| `PETR4_2_operacoes.png`                         | Preço + as duas médias do melhor indivíduo, com compras (▲) e vendas (▼), no treino e no teste |
| `PETR4_3_capital_teste.png`                     | Quanto vale R$ 1,00 no**teste**: estratégia do AG × buy & hold                                    |
| `PETR4_melhor_estrategia.txt`                   | Genes, regra em português e tabela treino × teste                                                 |
| `PETR4_experimentos.csv`, `_resumo.csv`, `.png` | Resultados do`experimentos.py`                                                                      |
| `PETR4_pop60x200_*`                             | Os mesmos 3 gráficos e a regra, para a configuração pop 60 × 200 (gerados pelo `comparativo.py`) |
| `comparativo_semente42.csv`, `comparativo_sementes.csv`, `comparativo_sementes_resumo.csv` | Resultados do `comparativo.py` (as duas ações juntas)                |

## 7. Resultados (configuração padrão: torneio, população 40, 100 gerações, taxa 2%, semente 42)

### Regra final encontrada pela evolução

```
COMPRO quando a média móvel de 18 dias cruza PARA CIMA a média de 31 dias.
VENDO  quando a média de 18 dias cruza PARA BAIXO a de 31 dias,
       OU quando o preço cai 10.6% abaixo do preço que paguei (stop loss).
```

### Treino × teste, comparado com o buy & hold (comprar no 1º dia e nunca vender)


| Período          | Estratégia        |     Retorno | Drawdown máx. | Operações |  Fitness |
| ----------------- | ------------------ | ----------: | -------------: | ----------: | -------: |
| Treino 2018–2023 | **Estratégia AG** | **+537,8%** |      **26,7%** |          25 | **5,25** |
| Treino 2018–2023 | Buy & hold         |     +518,3% |          63,4% |           1 |     4,87 |
| Teste 2024–hoje  | Estratégia AG     |       +0,9% |          41,1% |          13 |   −0,20 |
| Teste 2024–hoje  | **Buy & hold**     |  **+59,2%** |      **32,1%** |           1 | **0,43** |

**No treino, o AG ganhou do buy & hold:** retorno um pouco maior e menos da metade do risco. **No teste, perdeu feio:** praticamente não rendeu (+0,9%) e ainda teve uma queda máxima **maior** que a do buy & hold.

### Evolução do fitness

![Evolução do fitness](resultados/PETR4_1_fitness.png)

- O melhor da população inicial (sorteada ao acaso) já tinha fitness 2,48. A evolução chegou a **5,25**.
- O melhor fitness sobe em **degraus**: fica parado por várias gerações e de repente dá um salto.
- Os três saltos que vieram depois de um período parado (gerações 15, 49 e 64) surgiram em populações criadas com a **taxa de mutação aumentada** (4%, 16% e 4%). Os ajustes finos logo depois (gerações 16 e 66) vieram com a taxa de volta a 2%. É a mutação variável funcionando como planejado.
- Depois da geração 66 ninguém superou o melhor, e a taxa voltou a subir até 16%.
- O fitness médio fica entre 0,9 e 1,8, bem abaixo do melhor. Isso acontece porque todo filho muta os 3 genes e a predação insere um indivíduo aleatório por geração. A população nunca fica toda igual ao melhor.

### Operações no treino e no teste

![Operações](resultados/PETR4_2_operacoes.png)

### Capital no teste

![Capital no teste](resultados/PETR4_3_capital_teste.png)

## 8. Experimentos de tentativa e erro

O resumo do professor diz: _"Método para o projeto de Sistemas Evolutivos? Tentativa e erro!"_. O [experimentos.py](experimentos.py) roda o AG com **4 configurações × 5 sementes** (sementes 0 a 4). Rodar várias sementes é essencial: o AG depende de sorteios, e uma execução isolada pode ter dado sorte ou azar. Todas as configurações usam o **mesmo número de avaliações de fitness** (40 × 100 = 10 × 400 = 4.000), para a comparação ser justa.


| Configuração                                                   | Fitness treino (média ± desvio) | Pior / melhor semente | Retorno treino (média) | Retorno teste (média) | Drawdown teste (média) |
| ---------------------------------------------------------------- | --------------------------------: | --------------------: | ----------------------: | ---------------------: | ----------------------: |
| (a) Torneio, pop 40, 100 ger (**padrão**)                       |                      5,33 ± 0,35 |           5,01 / 5,79 |                   +547% |                  +8,1% |                   41,4% |
| (b) Elitismo, pop 40, 100 ger                                    |                      5,69 ± 0,10 |           5,59 / 5,79 |                   +583% |                  +7,3% |                   42,2% |
| (c) Torneio, pop 10, 400 ger                                     |                      5,68 ± 0,20 |           5,33 / 5,79 |                   +582% |                  +7,4% |                   43,7% |
| (d) Torneio, pop 40, 100 ger,**sem** mut. variável e predação |                      3,91 ± 1,20 |           2,76 / 5,25 |                   +407% |                  +5,8% |                   37,9% |
| _Buy & hold (referência)_                                       |                            _4,87_ |                       |                 _+518%_ |               _+59,2%_ |                 _32,1%_ |

![Experimentos](resultados/PETR4_experimentos.png)

**O que aprendemos:**

1. **As estratégias especiais fazem diferença.** Sem mutação variável e predação (d), a média caiu de 5,33 para 3,91, e **3 das 5 sementes ficaram presas** com fitness entre 2,76 e 3,45, abaixo até do buy & hold. Com a taxa de mutação fixa e sem "sangue novo", a população fica toda parecida e não consegue sair de um ótimo local (por exemplo, MM 8/143).
2. **Elitismo (b) e população 10 × 400 (c) chegaram mais alto e com menos variação** que o padrão (a). Com só 3 genes o problema é relativamente simples, e convergir rápido não atrapalhou. Mantivemos o torneio como padrão por ser o método principal do resumo do professor, e porque no teste as três configurações ficaram praticamente iguais.
3. **Muitas execuções chegaram à mesma regra.** 6 das 20 execuções terminaram com fitness 5,79 e a regra _MM 21/24, stop entre 7,9% e 9,2%_. A nossa execução padrão (semente 42, fitness 5,25) ficou um pouco abaixo disso. Mais tarde, com população 60 e 200 gerações, a mesma região rendeu um pouco mais (5,83, MM 21/24 com stop de 5,9%; seção 11).
4. **Treinar melhor não melhorou o teste.** 17 das 20 execuções ganharam do buy & hold no treino, mas **nenhuma chegou perto dele no teste**: as médias ficaram entre +6% e +8%, contra +59%, e com drawdown maior (38% a 44%, contra 32%). Mesmo a melhor regra do treino nesses experimentos (MM 21/24) rendeu só +9,9% no teste. (b) e (c) tiveram fitness de treino maior que (a), mas retorno de teste um pouco menor.
5. **Nenhuma estratégia final ficou sem operar:** a que menos operou fez 10 operações no treino e 6 no teste.

## 9. Discussão: overfitting

### Por que foi tão bem no treino?

No gráfico de operações do treino, as médias de 18 e 31 dias acompanharam bem as grandes tendências da PETR4 entre 2018 e 2023. O principal: a estratégia **vendeu em 27/01/2020 (R$ 7,35), antes da queda da COVID**, e voltou a comprar em 17/04/2020 (R$ 4,23), perto do fundo. Esse único movimento explica boa parte da diferença de risco: o drawdown foi de 26,7%, contra 63,4% do buy & hold, que passou pela queda inteira.

### Por que foi mal no teste?

O gráfico de operações e a curva de capital do teste mostram dois problemas:

1. **Mercado lateral (2024–2025):** o preço ficou andando de lado entre R$ 24 e R$ 32. As médias cruzavam toda hora, e a estratégia comprava e logo vendia, quase sempre com prejuízo (o chamado "serrote"). O capital caiu de 1,13 (maio/2024) para 0,67 (jan/2026). Essa é a queda de 41% do drawdown, maior que a do buy & hold.
2. **Devolveu os ganhos de 2026:** a estratégia pegou bem a alta de janeiro a maio de 2026 (comprou a R$ 29,38 e vendeu a R$ 42,30). Na alta seguinte, comprou a R$ 40,10 em julho e viu o preço chegar a R$ 57,97 em outubro, mas só vendeu a R$ 42,30 em novembro, quando as médias cruzaram para baixo. O stop loss não ajudou, porque é medido a partir do **preço de compra** e não do pico. O capital chegou a 1,38 e terminou em 1,01.

### O que isso significa

Esse é o clássico **overfitting**: o AG cumpriu exatamente o que pedimos, que era maximizar o fitness de 2018 a 2023. Mas a regra se ajustou às particularidades daquele período (uma grande queda seguida de anos de alta forte). Em um período diferente, com mercado lateral, ela não funcionou. E não foi azar da semente 42: nas 20 execuções dos experimentos (seção 8), nenhuma regra chegou perto do buy & hold no teste. **Ir bem no passado não garante ir bem no futuro.** Esse é o resultado mais importante do projeto, e só aparece porque separamos treino e teste.

A vantagem de evoluir uma regra **interpretável** é justamente essa: conseguimos olhar o gráfico e **explicar por que** ela falhou. Com uma rede neural, isso seria muito mais difícil.

### Possíveis melhorias

- **Stop móvel:** medir o stop a partir do maior preço desde a compra, para proteger o lucro.
- **Walk-forward:** re-treinar periodicamente (por exemplo, todo ano) com os dados mais recentes.
- Avaliar o fitness em **várias ações ao mesmo tempo**, para evitar uma regra específica demais.
- Exigir uma distância mínima entre as médias, ou um filtro de tendência, para operar menos em mercado lateral.

## 10. Segunda ação: VALE3

Para ver se o resultado da PETR4 se repete em outra empresa, rodamos **exatamente o mesmo processo** na **VALE3** (Vale, mineração). Ela é, junto com a PETR4, uma das ações mais negociadas da bolsa brasileira, mas de outro setor. Usamos a mesma configuração (torneio, população 40, 100 gerações, taxa 2%, semente 42), os mesmos períodos de treino e teste e os mesmos experimentos. Só a ação mudou (`python main.py VALE3.SA` e `python experimentos.py VALE3.SA`).

### Regra final encontrada pela evolução

```
COMPRO quando a média móvel de 33 dias cruza PARA CIMA a média de 43 dias.
VENDO  quando a média de 33 dias cruza PARA BAIXO a de 43 dias,
       OU quando o preço cai 6.8% abaixo do preço que paguei (stop loss).
```

É uma regra bem diferente da encontrada para a PETR4 (médias de 18 e 31 dias, stop de 10,6%). Cada ação tem o seu próprio "melhor ajuste" no passado.

### Treino × teste, comparado com o buy & hold

| Período          | Estratégia        |     Retorno | Drawdown máx. | Operações |   Fitness |
| ----------------- | ------------------ | ----------: | -------------: | ----------: | --------: |
| Treino 2018–2023 | **Estratégia AG** | **+356,1%** |      **26,0%** |          18 |  **3,43** |
| Treino 2018–2023 | Buy & hold         |     +187,8% |          43,7% |           1 |      1,66 |
| Teste 2024–hoje  | Estratégia AG     |      −31,1% |      **33,1%** |           8 |     −0,48 |
| Teste 2024–hoje  | **Buy & hold**     |   **−3,9%** |          37,0% |           1 | **−0,22** |

**No treino, o AG ganhou com folga ainda maior que na PETR4:** quase o dobro do retorno do buy & hold e bem menos risco. **No teste, perdeu:** −31,1% contra −3,9%. No teste o buy & hold também perdeu um pouco, porque a VALE3 terminou o período perto do preço em que começou (R$ 60,61 → R$ 58,30), mas a estratégia perdeu muito mais. O único ponto a favor dela foi uma queda máxima um pouco menor (33,1% contra 37,0%).

### Evolução do fitness

![Evolução do fitness VALE3](resultados/VALE3_1_fitness.png)

- O melhor da população inicial tinha fitness 2,20. Nas gerações 2, 3, 11 e 12, com a taxa de mutação em 2%, ele subiu até 3,155 (regra MM 18/59, stop 7,6%).
- Depois disso o melhor ficou **70 gerações parado**. A mutação variável dobrou a taxa nas gerações 22, 32, 42 e 52, até o máximo de 32%.
- O salto final, na geração 82 (de 3,155 para **3,431**), veio de um **filho** (crossover + mutação) gerado com a taxa em **32%**. Uma mutação grande levou a uma regra bem diferente (MM 33/43). É a mutação variável ajudando o AG a sair de um ótimo local, como planejado.
- O fitness médio mostra o custo disso: com a taxa alta (gerações 33 a 82), muitos filhos saem ruins, e a média caiu de cerca de 2,2 para cerca de 1,0. Quando a taxa voltou a 2%, a média subiu de novo para cerca de 2.

### Operações no treino e no teste

![Operações VALE3](resultados/VALE3_2_operacoes.png)

**Por que foi tão bem no treino?** As médias de 33 e 43 dias pegaram as grandes altas do período: de R$ 23,92 para R$ 33,31 (mai–set/2020, +39%), de R$ 34,76 para R$ 56,41 (out/2020–mar/2021, +62%) e de R$ 46,60 para R$ 64,65 (set/2022–mar/2023, +39%). E, como na PETR4, a estratégia **saiu antes da queda da COVID** (vendeu em 20/02/2020 a R$ 28,17; o preço chegou a R$ 18,40 em março) e voltou em 06/05/2020 a R$ 23,92. O stop loss também ajudou uma vez: vendeu em 17/08/2021 a R$ 64,10, no começo de uma queda que foi até R$ 41,22 em novembro.

**Por que foi mal no teste?** O gráfico de operações e a curva de capital mostram dois problemas:

1. **Queda e mercado lateral (2024 até meados de 2025):** o preço caiu de R$ 60 para cerca de R$ 44 e ficou andando de lado. A estratégia fez 6 operações, e 5 deram prejuízo (entre −4% e −7% cada). É o mesmo "serrote" que aconteceu com a PETR4.
2. **Ficou de fora da grande alta:** comprou em 22/07/2025 a R$ 51,35, mas 9 dias depois o preço caiu 7% e o **stop vendeu** a R$ 47,74. A partir daí a VALE3 subiu até **R$ 87,63** (fevereiro/2026), uma alta de 84%. Só que a média de 33 dias continuou acima da de 43 até 23/03/2026, e a regra só volta a comprar no **próximo cruzamento para cima**. Resultado: a estratégia ficou em caixa durante a alta inteira. Sem o stop, ela teria segurado a ação até o cruzamento para baixo de 23/03/2026 (R$ 75,37) e ganho 47% nessa operação. Em 2026 ela ainda comprou duas vezes perto de R$ 79, já depois do topo, e o capital terminou em 0,69.

### Capital no teste

![Capital no teste VALE3](resultados/VALE3_3_capital_teste.png)

### Experimentos (4 configurações × 5 sementes)

| Configuração                                                   | Fitness treino (média ± desvio) | Pior / melhor semente | Retorno treino (média) | Retorno teste (média) | Drawdown teste (média) |
| ---------------------------------------------------------------- | --------------------------------: | --------------------: | ----------------------: | ---------------------: | ----------------------: |
| (a) Torneio, pop 40, 100 ger (**padrão**)                       |                      3,22 ± 0,09 |           3,15 / 3,36 |                   +336% |                  −8,7% |                   33,3% |
| (b) Elitismo, pop 40, 100 ger                                    |                      3,09 ± 0,07 |           3,03 / 3,16 |                   +322% |                  −4,2% |                   31,7% |
| (c) Torneio, pop 10, 400 ger                                     |                      3,29 ± 0,18 |           3,16 / 3,49 |                   +343% |                 −13,8% |                   33,0% |
| (d) Torneio, pop 40, 100 ger,**sem** mut. variável e predação |                      2,67 ± 0,75 |           1,34 / 3,16 |                   +281% |                  +5,6% |                   30,6% |
| _Buy & hold (referência)_                                       |                            _1,66_ |                       |                 _+188%_ |                _−3,9%_ |                 _37,0%_ |

![Experimentos VALE3](resultados/VALE3_experimentos.png)

**O que aprendemos com a VALE3:**

1. **As estratégias especiais de novo fizeram diferença no treino.** Sem elas (d), a média caiu de 3,22 para 2,67, e a semente 0 ficou presa em 1,34 (MM 41/107), abaixo até do buy & hold.
2. **A melhor configuração depende da ação.** Na PETR4 o elitismo (b) foi o melhor no treino; na VALE3 foi o pior entre (a), (b) e (c). A população 10 × 400 (c) chegou mais alto nas duas ações. Isso é o "tentativa e erro" do resumo do professor: não existe uma configuração que ganha sempre.
3. **Quanto melhor no treino, pior no teste.** 19 das 20 execuções ganharam do buy & hold no treino. Mas as três com **maior** fitness no treino (3,49, 3,49 e 3,36) foram as **piores** no teste (−31%, −31% e −32%). E a única execução com fitness de treino abaixo do buy & hold (1,34, configuração d) foi a **melhor** no teste (+32,4%). A correlação entre o fitness no treino e o retorno no teste foi de **−0,79**: negativa.
4. **O que o AG "melhorou" foi o stop.** Mantendo a regra MM 33/43 e mudando só o stop: com stop de até **7,00%**, o fitness no treino é 3,43, mas o teste dá **−31,1%**; com stop de **7,03%** ou mais, o fitness no treino cai para 3,28, mas o teste dá **+2,8%**. A queda de julho/2025, logo depois da compra, foi de exatamente 7,03%. Ou seja, um ajuste fino no treino, de alguns décimos de ponto percentual no stop, decidiu se a estratégia pegava ou perdia a maior alta do teste.
5. **No teste, ganhar do buy & hold foi fácil, e ganhar dinheiro foi difícil.** 13 das 20 execuções tiveram retorno de teste maior que o do buy & hold (−3,9%), mas só 5 terminaram com lucro, quase todas perto de zero (entre +1% e +4%, fora o +32,4% citado acima).
6. Nenhuma estratégia final ficou sem operar: a que menos operou fez 6 operações no treino e 5 no teste.

### O que a VALE3 acrescenta à discussão

O stop loss **curto** (6,8%) que funcionou bem no treino foi justamente o que tirou a estratégia da maior alta do teste. Na PETR4, o problema foi o contrário: o stop medido a partir do preço de compra não protegeu o lucro. Nos dois casos, o AG ajustou os detalhes da regra ao que aconteceu de 2018 a 2023, e esses detalhes não valeram para 2024–2026. Com duas ações diferentes, a execução padrão teve o mesmo resultado: **venceu o buy & hold no treino e perdeu no teste**. E nos experimentos da VALE3 as regras com fitness de treino mais alto foram as piores no teste. Isso reforça que o problema não é a ação escolhida: é **overfitting**. Otimizar mais o passado não melhorou o futuro.

## 11. Comparativo: população 40 × 100 gerações vs 60 × 200 gerações

Para ver se "procurar mais" ajuda, rodamos as duas ações também com **população 60 e 200 gerações**, mantendo todo o resto igual (torneio, taxa 2%, estratégias especiais, mesmos períodos de treino e teste). O [comparativo.py](comparativo.py) roda tudo.

Atenção: **não é uma comparação com o mesmo orçamento.** 60 × 200 = **12.000 avaliações de fitness**, 3 vezes mais que 40 × 100 = 4.000. Cada execução leva de 30 a 45 segundos, contra 10 a 15 da configuração padrão.

### Semente 42 (a mesma do main.py)

| Ação  | Configuração | Regra encontrada     | Fitness treino | Retorno treino | Retorno teste | Drawdown teste | Operações (treino / teste) | Fitness teste |
| ----- | ------------ | -------------------- | -------------: | -------------: | ------------: | -------------: | -------------------------: | ------------: |
| PETR4 | 40 × 100     | MM 18/31, stop 10,6% |           5,25 |        +537,8% |         +0,9% |          41,1% |                    25 / 13 |         −0,20 |
| PETR4 | 60 × 200     | MM 21/24, stop 5,9%  |       **5,83** |        +596,7% |        +10,9% |          42,2% |                    43 / 24 |         −0,10 |
| PETR4 | Buy & hold   |                      |           4,87 |        +518,3% |    **+59,2%** |          32,1% |                      1 / 1 |      **0,43** |
| VALE3 | 40 × 100     | MM 33/43, stop 6,8%  |       **3,43** |        +356,1% |        −31,1% |          33,1% |                     18 / 8 |         −0,48 |
| VALE3 | 60 × 200     | MM 33/43, stop 6,8%  |       **3,43** |        +356,1% |        −31,1% |          33,1% |                     18 / 8 |         −0,48 |
| VALE3 | Buy & hold   |                      |           1,66 |        +187,8% |     **−3,9%** |          37,0% |                      1 / 1 |     **−0,22** |

**PETR4:** com mais busca, o AG achou uma regra melhor no treino: fitness 5,83, o maior de todas as execuções da PETR4. No teste ela também foi melhor que a da configuração padrão (+10,9% contra +0,9%), mas continuou **muito abaixo do buy & hold** (+59,2%) e com queda máxima maior (42,2% contra 32,1%). As médias de 21 e 24 dias são muito próximas, então cruzam com frequência: 43 operações no treino e 24 no teste. No teste ela sofreu o mesmo "serrote" de 2024–2025 (o capital caiu até 0,66 em janeiro/2026) e devolveu parte dos ganhos de 2026 (o capital chegou a 1,47 em outubro e terminou em 1,11).

**VALE3:** a configuração maior chegou **exatamente à mesma regra** (MM 33/43, stop 6,8%) e ao mesmo fitness. Ela só demorou mais: chegou a 3,431 na geração 111, contra a geração 82 na configuração padrão. Por isso os resultados de treino e teste são idênticos.

![Evolução do fitness PETR4, 60 × 200](resultados/PETR4_pop60x200_1_fitness.png)

- Com 60 indivíduos, o melhor da população inicial já começou mais alto (3,86, contra 2,48 com 40).
- Mesmo com mais indivíduos, o melhor ficou **95 gerações parado** em 5,28 (da geração 18 à 113), boa parte desse tempo com a taxa de mutação no máximo de 32%.
- Os saltos que vieram depois dessas paradas (gerações 113 e 188) surgiram em populações criadas com a taxa em 32%. O ajuste fino da geração 121 veio com a taxa de volta a 2%. É o mesmo padrão da configuração padrão: a mutação variável tira o AG do lugar, e a taxa baixa refina.
- Depois do salto da geração 113, com a taxa de volta a 2%, o fitness médio subiu até 4,34. Na configuração padrão ele nunca passou de 1,78.

![Operações PETR4, 60 × 200](resultados/PETR4_pop60x200_2_operacoes.png)

![Capital no teste PETR4, 60 × 200](resultados/PETR4_pop60x200_3_capital_teste.png)

Os gráficos da VALE3 com 60 × 200 estão em `resultados/VALE3_pop60x200_*`. Os de operações e capital são iguais aos da seção 10, porque a regra é a mesma.

### Sementes 0 a 4: a diferença se repete?

Uma única semente pode enganar (seção 8). Por isso rodamos as duas configurações também com as sementes 0 a 4:

| Ação  | Configuração | Fitness treino (média ± desvio) | Pior / melhor semente | Retorno teste (média) | Drawdown teste (média) |
| ----- | ------------ | ------------------------------: | --------------------: | --------------------: | ---------------------: |
| PETR4 | 40 × 100     |                     5,33 ± 0,35 |           5,01 / 5,79 |                 +8,1% |                  41,4% |
| PETR4 | 60 × 200     |                     5,22 ± 0,50 |           4,51 / 5,79 |                 +7,0% |                  41,4% |
| VALE3 | 40 × 100     |                     3,22 ± 0,09 |           3,15 / 3,36 |                 −8,7% |                  33,3% |
| VALE3 | 60 × 200     |                     3,14 ± 0,07 |           3,03 / 3,21 |                 −1,1% |                  33,0% |

(As linhas 40 × 100 são as mesmas execuções da configuração (a) dos experimentos, seções 8 e 10.)

### O que o comparativo mostra

1. **Na média, buscar 3 vezes mais não melhorou o treino em nenhuma das duas ações** (PETR4: 5,22 contra 5,33; VALE3: 3,14 contra 3,22). Na PETR4, a semente 0 com 60 × 200 ficou presa em 4,51, abaixo até do buy & hold. A melhora da PETR4 com a semente 42 parece ter vindo mais da sorte dessa semente do que da configuração.
2. **Com só 3 genes, o resultado depende mais dos sorteios do que do tempo de busca.** O que decide é se a busca encontra a região certa (por exemplo, MM 21/24 na PETR4), e o AG pode passar dezenas de gerações parado num ótimo local, como as 95 gerações do gráfico acima.
3. **No teste, nada mudou de verdade.** Na PETR4, as duas configurações ficaram entre +7% e +8% em média, contra +59% do buy & hold. Na VALE3, a 60 × 200 teve um teste médio melhor (−1,1% contra −8,7%), mas pelo motivo "errado": ela achou regras um pouco **piores** no treino, com stops entre 7,2% e 11,3%, que não caíram no stop de julho/2025 (seção 10). De novo: melhor no treino não significa melhor no teste.
4. **Conclusão:** aumentar a população e o número de gerações custou 3 vezes mais avaliações e não resolveu o overfitting. O que limita o resultado no teste não é o esforço de busca, e sim o fato de o futuro ser diferente do passado usado no treino.

## 12. Estrutura dos arquivos

```
main.py            # o AG completo: dados, backtest, as 6 etapas, estratégias especiais, gráficos
experimentos.py    # roda 4 configurações × 5 sementes e compara (tentativa e erro)
comparativo.py     # pop 40 × 100 vs pop 60 × 200, nas duas ações
requirements.txt   # bibliotecas necessárias
dados/             # preços baixados (CSV), para não depender da internet
resultados/        # gráficos, tabelas e a regra final
ROTEIRO.md         # roteiro do vídeo/apresentação e perguntas prováveis do professor
GUIA_DO_CODIGO.md  # explicação do main.py etapa por etapa, com os números de linha
```
