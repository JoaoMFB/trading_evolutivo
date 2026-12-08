# Robô Trader Evolutivo: uma regra de médias móveis evoluída por um Algoritmo Genético

Trabalho da disciplina **SSC0713 – Sistemas Evolutivos Aplicados à Robótica** (USP, 2026), Prof. Eduardo Simões.

- **Vídeo explicando o projeto:** _[colocar o link aqui]_
- **Integrantes:** _[preencher]_

---

## 1. O problema

Queremos uma regra automática de **quando comprar e quando vender** uma ação da bolsa brasileira, a **PETR4** (Petrobras). Usamos um **Algoritmo Genético (AG)** para procurar a melhor regra.

O que diferencia este projeto de trabalhos anteriores da disciplina (por exemplo, o "Neuroevolutionary Investor", que evoluía uma rede neural):

1. **A regra é fácil de entender.** O AG não evolui uma caixa-preta: ele ajusta só 3 números de uma regra clássica. No final, o programa imprime a regra em português, por exemplo: _"Compro quando a média de 18 dias cruza para cima a de 31 dias..."_.
2. **O fitness penaliza o risco.** Não basta ganhar muito: estratégias que passam por quedas grandes perdem pontos.
3. **Avaliação honesta.** O AG só enxerga os anos de **2018 a 2023 (treino)**. A regra final é testada em **2024 até hoje (teste)**, dados que a evolução nunca viu.

## 2. O cromossomo

Cada indivíduo da população é uma estratégia, descrita por **3 genes**:

| Gene | Significado | Intervalo |
|---|---|---|
| `MM_curta` | quantos dias entram na média móvel curta | 5 a 50 (inteiro) |
| `MM_longa` | quantos dias entram na média móvel longa | 20 a 200 (inteiro, sempre maior que a curta) |
| `stop_loss` | quanto o preço pode cair abaixo do preço de compra antes de vendermos | 2% a 15% |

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

**E se uma estratégia nunca operar?** Ela teria retorno 0 e risco 0, e "não fazer nada" poderia vencer. Conferimos que isso não acontece: testamos **todos os 7.830 pares possíveis** de médias (curta de 5 a 50 × longa de 20 a 200), e todos fazem pelo menos **5 operações no treino** e pelo menos **1 no teste**. Por isso não foi preciso penalizar quem não opera.

## 5. Etapas do AG

Seguimos as 6 etapas do resumo do professor ("Algoritmo Evolutivo: Etapas"), com **uma função para cada etapa** no [main.py](main.py):

| Etapa | Função | O que faz |
|---|---|---|
| 1. Inicia população | `inicia_populacao()` | Sorteia cada gene de forma **uniforme** dentro do seu intervalo. 40 indivíduos. |
| 2. Avaliação | `avalia()` | Faz o backtest de cada indivíduo no **treino** e calcula `fit[]`. |
| 3. Seleção | `torneio()` (padrão) ou `elitismo()` | **Torneio de 2:** sorteia 2 indivíduos e o de maior fitness vira pai; repete para a mãe. **Elitismo:** o melhor é pai de todos. **O melhor nunca é perdido.** |
| 4. Crossover | `crossover()` | Os genes são números, então o filho recebe a **média** de cada gene dos pais (pai com MM 10 e mãe com MM 20 → filho com MM 15). |
| 5. Mutação | `mutacao()` | **Todo** filho muta os **3 genes**. Cada um muda um valor aleatório entre −2% e +2% do **tamanho do eixo** do gene, não do seu valor (2% de 180 dias = até ±3,6 dias). Nas médias, a mudança mínima é de 1 dia. Depois limitamos ao intervalo. |
| 6. Rearranjo | `rearranjo()` | Os 39 filhos (guardados num **vetor auxiliar**) substituem **todos** os velhos. O melhor fica na posição 0. |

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

python main.py            # roda o AG (~11 s), imprime a regra e salva os gráficos
python experimentos.py    # compara 4 configurações × 5 sementes (~4 min)
```

Para mudar a ação, o tamanho da população, o número de gerações, a seleção ou a semente, edite as **constantes no topo do `main.py`**. Cada uma tem um comentário explicando o que é.

Os preços diários vêm do Yahoo Finance (biblioteca `yfinance`). Na primeira execução eles são salvos em `dados/PETR4.SA.csv`. Nas seguintes, o programa usa esse arquivo, então funciona **sem internet** e o resultado não muda. Para baixar dados novos, apague o arquivo.

Saídas na pasta `resultados/`:

| Arquivo | Conteúdo |
|---|---|
| `PETR4_1_fitness.png` | Melhor fitness e fitness médio por geração, com a taxa de mutação embaixo |
| `PETR4_2_operacoes.png` | Preço + as duas médias do melhor indivíduo, com compras (▲) e vendas (▼), no treino e no teste |
| `PETR4_3_capital_teste.png` | Quanto vale R$ 1,00 no **teste**: estratégia do AG × buy & hold |
| `PETR4_melhor_estrategia.txt` | Genes, regra em português e tabela treino × teste |
| `PETR4_experimentos.csv`, `_resumo.csv`, `.png` | Resultados do `experimentos.py` |

## 7. Resultados (configuração padrão: torneio, população 40, 100 gerações, taxa 2%, semente 42)

### Regra final encontrada pela evolução
```
COMPRO quando a média móvel de 18 dias cruza PARA CIMA a média de 31 dias.
VENDO  quando a média de 18 dias cruza PARA BAIXO a de 31 dias,
       OU quando o preço cai 10.6% abaixo do preço que paguei (stop loss).
```

### Treino × teste, comparado com o buy & hold (comprar no 1º dia e nunca vender)
| Período | Estratégia | Retorno | Drawdown máx. | Operações | Fitness |
|---|---|---:|---:|---:|---:|
| Treino 2018–2023 | **Estratégia AG** | **+537,8%** | **26,7%** | 25 | **5,25** |
| Treino 2018–2023 | Buy & hold | +518,3% | 63,4% | 1 | 4,87 |
| Teste 2024–hoje | Estratégia AG | +0,9% | 41,1% | 13 | −0,20 |
| Teste 2024–hoje | **Buy & hold** | **+59,2%** | **32,1%** | 1 | **0,43** |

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

| Configuração | Fitness treino (média ± desvio) | Pior / melhor semente | Retorno treino (média) | Retorno teste (média) | Drawdown teste (média) |
|---|---:|---:|---:|---:|---:|
| (a) Torneio, pop 40, 100 ger (**padrão**) | 5,33 ± 0,35 | 5,01 / 5,79 | +547% | +8,1% | 41,4% |
| (b) Elitismo, pop 40, 100 ger | 5,69 ± 0,10 | 5,59 / 5,79 | +583% | +7,3% | 42,2% |
| (c) Torneio, pop 10, 400 ger | 5,68 ± 0,20 | 5,33 / 5,79 | +582% | +7,4% | 43,7% |
| (d) Torneio, pop 40, 100 ger, **sem** mut. variável e predação | 3,91 ± 1,20 | 2,76 / 5,25 | +407% | +5,8% | 37,9% |
| _Buy & hold (referência)_ | _4,87_ | | _+518%_ | _+59,2%_ | _32,1%_ |

![Experimentos](resultados/PETR4_experimentos.png)

**O que aprendemos:**

1. **As estratégias especiais fazem diferença.** Sem mutação variável e predação (d), a média caiu de 5,33 para 3,91, e **3 das 5 sementes ficaram presas** com fitness entre 2,76 e 3,45, abaixo até do buy & hold. Com a taxa de mutação fixa e sem "sangue novo", a população fica toda parecida e não consegue sair de um ótimo local (por exemplo, MM 8/143).
2. **Elitismo (b) e população 10 × 400 (c) chegaram mais alto e com menos variação** que o padrão (a). Com só 3 genes o problema é relativamente simples, e convergir rápido não atrapalhou. Mantivemos o torneio como padrão por ser o método principal do resumo do professor, e porque no teste as três configurações ficaram praticamente iguais.
3. **Muitas execuções chegaram à mesma regra.** 6 das 20 execuções terminaram com fitness 5,79 e a regra _MM 21/24, stop entre 7,9% e 9,2%_, provavelmente o melhor possível no treino. A nossa execução padrão (semente 42, fitness 5,25) ficou um pouco abaixo disso.
4. **Treinar melhor não melhorou o teste.** 17 das 20 execuções ganharam do buy & hold no treino, mas **nenhuma chegou perto dele no teste**: as médias ficaram entre +6% e +8%, contra +59%, e com drawdown maior (38% a 44%, contra 32%). Mesmo a melhor regra do treino (MM 21/24) rendeu só +9,9% no teste. (b) e (c) tiveram fitness de treino maior que (a), mas retorno de teste um pouco menor.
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

## 10. Estrutura dos arquivos

```
main.py            # o AG completo: dados, backtest, as 6 etapas, estratégias especiais, gráficos
experimentos.py    # roda 4 configurações × 5 sementes e compara (tentativa e erro)
requirements.txt   # bibliotecas necessárias
dados/             # preços baixados (CSV), para não depender da internet
resultados/        # gráficos, tabelas e a regra final
ROTEIRO.md         # roteiro do vídeo/apresentação e perguntas prováveis do professor
GUIA_DO_CODIGO.md  # explicação do main.py etapa por etapa, com os números de linha
```
