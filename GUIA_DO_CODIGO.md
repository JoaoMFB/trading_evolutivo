# Guia do código: como o `main.py` funciona, etapa por etapa

Este guia explica **onde** está cada parte do Algoritmo Genético no [main.py](main.py) e **como** o código funciona, com exemplos numéricos. Os números de linha são links: clique para ir direto ao trecho.

> Dica de leitura: siga a ordem do guia. Primeiro entenda **o que é um indivíduo** e **como ele recebe uma nota** (partes A e B). Depois as 6 etapas do AG (parte C) fazem muito mais sentido.

---

## Mapa do arquivo


| Linhas                        | O que tem                                    | Parte do guia |
| ----------------------------- | -------------------------------------------- | ------------- |
| [1–40](main.py#L1-L40)       | Resumo do programa e do fluxo                | —            |
| [58–109](main.py#L58-L109)   | Configurações (constantes)                 | A1            |
| [112–131](main.py#L112-L131) | O cromossomo (os 3 genes)                    | A2            |
| [138–186](main.py#L138-L186) | Dados: preços e médias móveis             | A3            |
| [193–280](main.py#L193-L280) | Simulação (backtest), fitness e buy & hold | B             |
| [287–297](main.py#L287-L297) | `corrige_genes()`: função auxiliar         | C0            |
| [300–382](main.py#L300-L382) | **As 6 etapas do AG**                        | C1 a C6       |
| [385–404](main.py#L385-L404) | Estratégias especiais                       | D             |
| [411–475](main.py#L411-L475) | **O laço da evolução** (junta tudo)       | E             |
| [482–585](main.py#L482-L585) | Texto da regra, tabela e gráficos           | F             |
| [592–626](main.py#L592-L626) | `main()`: o programa principal               | F             |

---

## Parte A: preparando o terreno

### A1. Configurações, [linhas 58–109](main.py#L58-L109)

São constantes (valores fixos), escritas em MAIÚSCULAS por convenção. Todas têm um comentário no código. As mais importantes:


| Constante                     | Valor          | Para que serve                                     |
| ----------------------------- | -------------- | -------------------------------------------------- |
| `TICKER`                      | `"PETR4.SA"`   | Qual ação usar                                   |
| `INICIO_TREINO`, `FIM_TREINO` | 2018 a 2023    | Período que o AG**enxerga**                       |
| `INICIO_TESTE`                | 2024 até hoje | Período**escondido**, usado só no final          |
| `TAM_POP`                     | 40             | Quantos indivíduos por geração                  |
| `N_GERACOES`                  | 100            | Quantas gerações                                 |
| `SELECAO`                     | `"torneio"`    | Método de seleção                               |
| `TAXA_MUT_BASE`               | 0.02           | Tamanho da mutação: 2% do eixo do gene           |
| `GERACOES_ESTAGNADO`          | 10             | Gerações sem melhora antes de dobrar a taxa      |
| `TAXA_MUT_MAX`                | 0.32           | Teto da taxa de mutação (32%)                    |
| `SEMENTE`                     | 42             | Ponto de partida do sorteio (resultado repetível) |
| `CUSTO_OPERACAO`              | 0.001          | 0,1% pago em cada compra/venda                     |
| `LAMBDA_DD`                   | 0.5            | Peso do risco no fitness                           |

### A2. O cromossomo, [linhas 112–131](main.py#L112-L131)

Cada **indivíduo** é um vetor numpy com **3 números**, por exemplo:

```python
individuo = np.array([18.0, 31.0, 0.106])
#                     |     |     └─ gene 2: stop_loss = 10,6%
#                     |     └─────── gene 1: MM_longa  = 31 dias
#                     └───────────── gene 0: MM_curta  = 18 dias
```

A **população** é uma matriz (tabela) com 40 linhas (indivíduos) e 3 colunas (genes).

As constantes das linhas [124–131](main.py#L124-L131) descrevem os genes:

```python
MM_CURTA, MM_LONGA, STOP_LOSS = 0, 1, 2        # apelidos para as posições
GENE_MIN = np.array([5.0,  20.0,  0.02])       # menor valor de cada gene
GENE_MAX = np.array([50.0, 200.0, 0.15])       # maior valor de cada gene
GENE_INTEIRO = np.array([True, True, False])   # quais genes são inteiros
TAMANHO_EIXO = GENE_MAX - GENE_MIN             # = [45, 180, 0.13]
```

- Os apelidos servem para escrever `genes[MM_LONGA]` em vez de `genes[1]`, o que é mais fácil de ler.
- `TAMANHO_EIXO` é o comprimento do intervalo de cada gene. Ele é usado na **mutação** (etapa 5).

### A3. Dados, [linhas 138–186](main.py#L138-L186)

Três funções preparam os preços:

**`carrega_dados()`, [linhas 138–158](main.py#L138-L158).** Devolve os preços de fechamento diários da PETR4.

- Se o arquivo `dados/PETR4.SA.csv` **não existe** (linha 148), baixa da internet com o `yfinance` (linha 153) e salva (linha 155).
- Depois sempre lê o arquivo (linha 157). Assim o programa funciona sem internet e o resultado não muda.
- `auto_adjust=True` corrige os preços pelos dividendos, então o buy & hold já inclui os dividendos.

**`prepara_mercado()`, [linhas 161–174](main.py#L161-L174).** Junta num dicionário tudo que a simulação precisa:

- `"precos"`: lista de preços (posição 0 = 02/01/2017, posição 1 = dia seguinte, e assim por diante);
- `"medias"`: dicionário vazio que vai guardar as médias móveis já calculadas;
- `"ini_treino"`, `"fim_treino"`, `"ini_teste"`, `"fim_teste"`: **posições** na lista onde cada período começa e termina. O `searchsorted` (linhas 170–172) procura "em que posição da lista cai a data 2018-01-01?".

**`media_movel()`, [linhas 177–186](main.py#L177-L186).** Devolve a média móvel de N dias.

- Linha 185: `serie.rolling(janela).mean()` calcula, para cada dia, a média dos últimos `janela` preços.
- **Truque para ficar rápido:** o AG pede a mesma janela (por exemplo, 31 dias) milhares de vezes. Por isso, na primeira vez a média é calculada e guardada em `mercado["medias"][31]` (linha 185). Nas próximas, a linha 184 vê que ela já existe e só a devolve (linha 186).

---

## Parte B: como um indivíduo recebe uma nota

### B1. `backtest()`: a simulação, [linhas 193–257](main.py#L193-L257)

É o coração da avaliação. Recebe um indivíduo e um período (`ini` a `fim`) e simula **dia a dia** o que a estratégia teria feito, começando com R$ 1,00.

**Preparação ([linhas 200–214](main.py#L200-L214)):** lê os 3 genes, pega as duas médias móveis e cria as variáveis de controle (`capital = 1.0`, `comprado = False` etc.).

**O laço dos dias ([linha 216](main.py#L216)):** `for t in range(ini, fim)`. Para cada dia `t`, faz 4 passos:

**Passo 1: atualizar o dinheiro ([linhas 219–220](main.py#L219-L220)).** Se estamos com a ação, o capital acompanha o preço:

```
ontem: R$ 30,00   hoje: R$ 31,50   (+5%)
capital = capital × 31,50 / 30,00 = capital × 1,05
```

**Passo 2: detectar o cruzamento ([linhas 223–226](main.py#L223-L226)).** Compara a posição das médias **hoje** e **ontem**:


| Dia   | Média curta | Média longa | Curta acima? | Evento               |
| ----- | ------------ | ------------ | ------------ | -------------------- |
| ontem | 29,8         | 30,0         | não         | —                   |
| hoje  | 30,2         | 30,1         | **sim**      | **cruzou para cima** |

```python
cruzou_para_cima  = curta_acima_hoje and not curta_acima_ontem   # estava abaixo, passou para cima
cruzou_para_baixo = curta_acima_ontem and not curta_acima_hoje   # estava acima, passou para baixo
```

**Passo 3: aplicar a regra ([linhas 229–243](main.py#L229-L243)).**

- **Compra** (linhas 229–234): se **não** estamos comprados e a curta cruzou para cima. Guarda o preço de compra (para o stop) e paga 0,1% de custo.
- **Venda** (linhas 235–243): se estamos comprados e (a curta cruzou para baixo **ou** bateu o stop). Exemplo de stop: comprou a R$ 30,00 com stop de 10,6%; vende se o preço for ≤ 30,00 × (1 − 0,106) = **R$ 26,82**.

**Passo 4: guardar o capital e o drawdown ([linhas 246–248](main.py#L246-L248)).**

```
pico = maior capital já visto
queda de hoje = 1 − capital / pico
Exemplo: o capital subiu até 1,50 (pico) e hoje está em 1,20
         queda = 1 − 1,20 / 1,50 = 0,20  → 20%
drawdown_max = a maior queda de todos os dias
```

**Resultado ([linhas 250–257](main.py#L250-L257)):** um dicionário com retorno, drawdown, número de operações, a curva de capital e os dias de compra e venda (usados nos gráficos).

### B2. `calcula_fitness()`: a nota, [linhas 260–267](main.py#L260-L267)

```python
fitness = retorno − 0,5 × drawdown
```

Exemplo: ganhou 100% (1,0) e chegou a cair 40% (0,4) no caminho → 1,0 − 0,5 × 0,4 = **0,8**. O AG procura o indivíduo com o **maior** fitness.

### B3. `buy_and_hold()`: a comparação, [linhas 270–280](main.py#L270-L280)

Compra no primeiro dia e nunca vende. Não faz parte do AG; serve só de referência nas tabelas e gráficos. A linha 274 (`np.maximum.accumulate`) calcula o "maior valor até cada dia", que é o pico usado no drawdown.

---

## Parte C: as 6 etapas do AG

### C0. Função auxiliar `corrige_genes()`, [linhas 287–297](main.py#L287-L297)

Usada pelas etapas 1, 4 e 5 para garantir que um indivíduo é válido:

```python
individuo = np.clip(individuo, GENE_MIN, GENE_MAX)        # linha 293: corta o que passar do limite
individuo[GENE_INTEIRO] = np.round(individuo[GENE_INTEIRO])  # linha 294: arredonda as janelas
if individuo[MM_LONGA] <= individuo[MM_CURTA]:            # linhas 295–296: a longa tem que
    individuo[MM_LONGA] = individuo[MM_CURTA] + 1         #   ser maior que a curta
```

Exemplo: `[52.3, 31.6, 0.17]` → clip → `[50, 31.6, 0.15]` → arredonda → `[50, 32, 0.15]` → a longa (32) ≤ a curta (50)? Sim → `[50, 51, 0.15]`.

---

### Etapa 1: Inicia a população, [linhas 300–307](main.py#L300-L307)

**Onde é chamada:** [linha 418](main.py#L418), uma única vez, antes do laço das gerações.

```python
populacao = rng.uniform(GENE_MIN, GENE_MAX, size=(tam_pop, N_GENES))   # linha 304
for i in range(tam_pop):
    populacao[i] = corrige_genes(populacao[i])                         # linhas 305–306
```

**Como funciona:**

- `rng.uniform(...)` sorteia uma matriz 40 × 3 de números aleatórios. Como `GENE_MIN` e `GENE_MAX` são vetores, **cada coluna usa o seu próprio intervalo**: a coluna 0 entre 5 e 50, a coluna 1 entre 20 e 200, a coluna 2 entre 0,02 e 0,15.
- "Uniforme" quer dizer que qualquer valor do intervalo tem a mesma chance.
- Depois, cada linha passa pelo `corrige_genes()` (arredonda as janelas e garante longa > curta).

**Exemplo** (3 das 40 linhas):

```
sorteado               depois de corrige_genes
[23.4, 167.2, 0.042]  → [23, 167, 0.042]
[41.7,  35.1, 0.130]  → [42,  43, 0.130]   (a longa era menor: virou curta + 1)
[ 7.9,  88.6, 0.071]  → [ 8,  89, 0.071]
```

`rng` é o gerador de números aleatórios, criado na [linha 415](main.py#L415) com a semente 42.

---

### Etapa 2: Avaliação, [linhas 310–318](main.py#L310-L318)

**Onde é chamada:** [linha 427](main.py#L427), no início de **cada** geração.

```python
fit = np.zeros(len(populacao))                    # vetor de notas, uma por indivíduo
for i in range(len(populacao)):
    resultado = backtest(populacao[i], mercado, mercado["ini_treino"], mercado["fim_treino"])
    fit[i] = calcula_fitness(resultado)
```

**Como funciona:** para cada um dos 40 indivíduos, roda o `backtest()` **só no período de treino** e guarda a nota em `fit[i]`. O período de teste nunca aparece aqui: o AG não pode "colar".

Logo depois, na [linha 428](main.py#L428), `np.argmax(fit)` encontra a **posição** do indivíduo com a maior nota (`i_melhor`). Ela é usada em quase todas as etapas seguintes.

Esta é a etapa mais pesada: são 40 simulações × ~1.500 dias por geração.

---

### Etapa 3: Seleção, [linhas 321–347](main.py#L321-L347)

**Onde é chamada:** [linhas 454–457](main.py#L454-L457). Usa o torneio ou o elitismo, conforme a constante `SELECAO`.

As duas funções devolvem uma **lista de casais** `(pai, mãe)`, um casal para cada filho. São **39 casais** (TAM_POP − 1), porque a 40ª vaga é do melhor.

**Torneio de 2, [linhas 327–341](main.py#L327-L341):**

```python
for i in range(tam_pop):
    if i == i_melhor:            # linha 334: pula a vaga do melhor
        continue
    a, b = rng.integers(0, tam_pop, size=2)   # linha 336: sorteia 2 posições
    pai = a if fit[a] > fit[b] else b         # linha 337: o de maior nota vence
    a, b = rng.integers(0, tam_pop, size=2)   # sorteia mais 2
    mae = a if fit[a] > fit[b] else b         # outro vencedor
    casais.append((pai, mae))
```

Exemplo: sorteou os indivíduos 7 (nota 3,1) e 22 (nota 1,4) → o **pai é o 7**. Sorteou 15 (nota 2,0) e 3 (nota 4,5) → a **mãe é a 3**. Casal: `(7, 3)`.

Quem tem nota alta ganha mais torneios e vira pai mais vezes. Mas um indivíduo mediano ainda pode vencer se for sorteado contra um pior, e isso mantém a variedade.

**Elitismo, [linhas 344–347](main.py#L344-L347):**

```python
return [(i_melhor, i) for i in range(len(fit)) if i != i_melhor]
```

O melhor é o **pai de todos**: casais `(melhor, 0)`, `(melhor, 1)`, `(melhor, 2)`... (pulando ele mesmo).

---

### Etapa 4: Crossover, [linhas 350–355](main.py#L350-L355)

**Onde é chamada:** [linha 465](main.py#L465), uma vez para cada casal.

```python
filho = (pai + mae) / 2        # linha 354: média gene a gene
return corrige_genes(filho)    # arredonda as janelas etc.
```

**Exemplo:**

```
pai   = [10,  40,  0.05]
mãe   = [21,  60,  0.09]
média = [15.5, 50, 0.07]
filho = [16,  50,  0.07]   (15,5 arredondado: o numpy arredonda .5 para o par mais próximo)
```

Como os genes são números, o resumo do professor manda usar a **média de cada lócus** (lócus = posição do gene).

---

### Etapa 5: Mutação, [linhas 358–372](main.py#L358-L372)

**Onde é chamada:** [linha 466](main.py#L466), em cada filho logo depois do crossover.

```python
mutante = individuo.copy()                                  # linha 364: trabalha numa cópia
for g in range(N_GENES):                                    # os 3 genes mutam
    delta = rng.uniform(-taxa, taxa) * TAMANHO_EIXO[g]      # linha 366: quanto muda
    if GENE_INTEIRO[g] and abs(delta) < 1:                  # linhas 369–370: mínimo de 1 dia
        delta = 1.0 if delta >= 0 else -1.0
    mutante[g] = mutante[g] + delta
return corrige_genes(mutante)                               # linha 372: volta ao intervalo
```

**As 3 perguntas do resumo do professor:**

1. **Quantos indivíduos mutam?** Todos os filhos. O melhor não é filho, então nunca muta.
2. **Quantos genes mutam?** Os 3.
3. **Quanto muda?** Um valor aleatório entre −taxa e +taxa vezes o **tamanho do eixo** do gene, e não do valor do gene.

**Exemplo com taxa = 2%:**


| Gene      | Eixo                | Mudança máxima (2% do eixo)      | Observação                        |
| --------- | ------------------- | ---------------------------------- | ----------------------------------- |
| MM_curta  | 50 − 5 = 45        | ±0,9 dia                          | menor que 1, então vira**±1 dia** |
| MM_longa  | 200 − 20 = 180     | ±3,6 dias                         |                                     |
| stop_loss | 0,15 − 0,02 = 0,13 | ±0,0026 (±0,26 ponto percentual) |                                     |

Exemplo completo: filho `[16, 50, 0.070]`. Suponha que o sorteio deu −40%, +70% e −30% da mudança máxima de cada gene:

- MM_curta: −0,4 × 0,9 = −0,36 → menor que 1 dia → vira **−1**
- MM_longa: +0,7 × 3,6 = **+2,52**
- stop_loss: −0,3 × 0,0026 = **−0,00078**

Resultado: `[15, 52.52, 0.0692]` → `corrige_genes` arredonda → `[15, 53, 0.0692]`.

**Por que "do eixo" e não "do valor"?** Os genes têm escalas muito diferentes (até 200 dias contra até 0,15). Com % do eixo, a mesma taxa faz sentido para todos. Com % do valor, um gene pequeno quase não mudaria.

---

### Etapa 6: Rearranjo da população, [linhas 375–382](main.py#L375-L382)

**Onde é chamada:** [linha 469](main.py#L469).

```python
nova_populacao = np.zeros_like(populacao)   # linha 379: tabela nova, do mesmo tamanho (40 × 3)
nova_populacao[0] = populacao[i_melhor]     # linha 380: o melhor vai para a posição 0
nova_populacao[1:] = filhos                 # linha 381: os 39 filhos ocupam as posições 1 a 39
```

**Como funciona:** todos os indivíduos velhos são substituídos pelos filhos, **menos o melhor**, que é copiado sem nenhuma alteração. Isso é o item (a) do resumo: "troca todos os velhos pelos novos, gerando TamPop − 1 filhos".

**O vetor auxiliar ([linhas 459–466](main.py#L459-L466)):** os filhos são criados numa matriz separada (`filhos`) e só substituem a população no rearranjo. Se cada filho fosse escrito direto na população, ele apagaria um indivíduo que ainda poderia ser sorteado como pai de outro filho.

---

## Parte D: estratégias especiais

### Mutação variável, [linhas 386–396](main.py#L386-L396)

**Onde é usada:** [linhas 445–451](main.py#L445-L451), antes da seleção.

```python
if melhorou:                                         # o melhor melhorou nesta geração?
    return TAXA_MUT_BASE, 0                          #   volta para 2% e zera o contador
geracoes_sem_melhora = geracoes_sem_melhora + 1
if geracoes_sem_melhora == GERACOES_ESTAGNADO:       # 10 gerações sem melhora?
    return min(taxa * 2, TAXA_MUT_MAX), 0            #   dobra a taxa (teto 32%) e zera o contador
return taxa, geracoes_sem_melhora                    # senão, nada muda
```

**Exemplo de linha do tempo:**

```
geração 5:       o melhor melhora           → taxa 2%, contador = 0
gerações 6 a 15: sem melhora                → contador 1, 2, ..., 10
geração 15:      contador chegou a 10       → taxa dobra: 2% → 4%, contador volta a 0
gerações 16 a 18: ainda sem melhora         → taxa continua 4% (contador 1, 2, 3)
geração 19:      um filho supera o melhor   → taxa volta a 2%
```

Se continuasse sem melhora até a geração 25, a taxa dobraria de novo (4% → 8%), e assim por diante até o teto de 32%.

**Por que existe:** quando a evolução "empaca", os filhos ficam todos parecidos com o melhor. Uma mutação maior dá saltos mais longos e ajuda a sair desse ponto (o ótimo local).

Na [linha 445](main.py#L445), `melhorou` compara a nota do melhor de hoje com a maior nota já vista (`melhor_nota_ate_agora`). As [linhas 448–451](main.py#L448-L451) anotam em que gerações a taxa aumentou, para marcar com linhas vermelhas no gráfico.

### Predação randômica, [linhas 399–404](main.py#L399-L404)

**Onde é usada:** [linhas 472–473](main.py#L472-L473), logo depois do rearranjo.

```python
vitima = rng.integers(1, len(populacao))           # sorteia uma posição de 1 a 39 (nunca a 0!)
populacao[vitima] = inicia_populacao(1, rng)[0]    # troca por um indivíduo novo, sorteado do zero
```

`inicia_populacao(1, rng)` cria uma "população" de 1 indivíduo, e o `[0]` pega esse indivíduo. A posição 0 nunca é sorteada porque é a do melhor (ver etapa 6).

**Por que existe:** traz "sangue novo", ou seja, um indivíduo sem parentesco com os outros, que pode estar numa região do espaço de busca que ninguém visitou.

---

## Parte E: o laço da evolução (tudo junto), [linhas 411–475](main.py#L411-L475)

A função `executa_ag()` encadeia todas as etapas:

```
linha 415   cria o gerador aleatório com a semente
linha 418   ETAPA 1: inicia_populacao()
linha 425   para cada geração (0 a 99):
linha 427       ETAPA 2: avalia()  → fit[]
linha 428       acha o melhor (i_melhor)
linhas 430–432  guarda melhor nota, nota média e taxa (para o gráfico)
linhas 435–439  imprime o andamento (a cada 10 gerações)
linhas 441–442  se é a última geração: para aqui
linhas 445–451  MUTAÇÃO VARIÁVEL: ajusta a taxa
linhas 454–457  ETAPA 3: torneio() ou elitismo()  → 39 casais
linhas 462–466  para cada casal: ETAPA 4 crossover() + ETAPA 5 mutacao()  → matriz filhos
linha 469       ETAPA 6: rearranjo()  → melhor na posição 0 + 39 filhos
linhas 472–473  PREDAÇÃO RANDÔMICA: troca 1 indivíduo por um novo
                (volta para o início do laço: avalia a nova população...)
linha 475   devolve o melhor indivíduo, a nota dele e o histórico
```

**Conta do custo:** 40 indivíduos × 100 gerações = **4.000 avaliações** (4.000 backtests). Leva cerca de 11 segundos.

### Como o melhor nunca é perdido (regra (a) do professor)


| Proteção                                                                        | Onde                                                  |
| --------------------------------------------------------------------------------- | ----------------------------------------------------- |
| A seleção gera só TAM_POP − 1 = 39 filhos: a vaga do melhor não recebe filho | [linha 334](main.py#L334) e [linha 462](main.py#L462) |
| O melhor não é filho, então não passa por crossover nem mutação             | [linhas 463–466](main.py#L463-L466)                  |
| O rearranjo copia o melhor, sem alteração, para a posição 0                   | [linha 380](main.py#L380)                             |
| A predação só sorteia as posições 1 a 39                                     | [linha 403](main.py#L403)                             |

Por isso o "melhor fitness" no gráfico **nunca desce**: ele só sobe ou fica parado.

---

## Parte F: depois da evolução

### `main()`, [linhas 592–622](main.py#L592-L622)

É o que roda quando você digita `python main.py` (por causa das [linhas 625–626](main.py#L625-L626)):

1. **Linhas 594–598:** carrega os preços e prepara o dicionário `mercado`.
2. **Linhas 601–605:** roda o AG (`executa_ag`) e mede o tempo.
3. **Linhas 608–613:** monta e imprime o texto com os genes, a regra em português e a tabela treino × teste.
4. **Linhas 615–622:** salva o texto e os 3 gráficos na pasta `resultados/`.

### Funções de saída, [linhas 482–585](main.py#L482-L585)


| Função                  | Linhas                        | O que faz                                                                                                            |
| ------------------------- | ----------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `formata_genes()`         | [482–484](main.py#L482-L484) | Texto curto:`[MM 18/31, stop 10.6%]`                                                                                 |
| `regra_em_portugues()`    | [487–492](main.py#L487-L492) | Transforma os 3 números na frase "COMPRO quando..."                                                                 |
| `tabela_treino_teste()`   | [495–511](main.py#L495-L511) | Roda o backtest do melhor e o buy & hold no**treino** e no **teste**. É aqui que o teste aparece pela primeira vez. |
| `grafico_fitness()`       | [514–536](main.py#L514-L536) | Gráfico 1: melhor e média por geração, com a taxa de mutação embaixo                                           |
| `grafico_operacoes()`     | [539–563](main.py#L539-L563) | Gráfico 2: preço, as 2 médias e os triângulos de compra e venda                                                  |
| `grafico_capital_teste()` | [566–585](main.py#L566-L585) | Gráfico 3: R$ 1,00 no teste, estratégia × buy & hold                                                              |

---

## E o `experimentos.py`?

Ele **não tem AG próprio**: faz `import main as ag` e chama `ag.executa_ag(...)` 20 vezes (4 configurações × 5 sementes), mudando `selecao`, `tam_pop`, `n_geracoes` e `estrategias_especiais`. Depois calcula as médias e desenha os boxplots. A lista das configurações está no topo do arquivo (`CONFIGURACOES`).

---

## Glossário rápido

**Algoritmo genético**

- **Indivíduo / cromossomo:** uma solução candidata; aqui, um vetor de 3 genes (uma estratégia).
- **Gene / lócus:** cada número do cromossomo / a posição dele no vetor.
- **População:** o conjunto de indivíduos de uma geração (matriz 40 × 3).
- **Fitness:** a nota de um indivíduo; quanto maior, melhor.
- **Geração:** uma volta completa do laço (avaliar → selecionar → cruzar → mutar → rearranjar).
- **Ótimo local:** uma solução boa em relação às vizinhas, mas não a melhor de todas. O AG pode "empacar" nela.
- **Semente:** o número que define a sequência de sorteios. Mesma semente = mesmo resultado.

**Mercado**

- **Pregão:** um dia de funcionamento da bolsa.
- **Média móvel de N dias:** média dos últimos N preços de fechamento; mostra a tendência.
- **Stop loss:** venda automática se o preço cair X% abaixo do preço de compra.
- **Drawdown:** a maior queda do capital desde um pico; mede o risco.
- **Buy & hold:** comprar no primeiro dia e nunca vender (a referência de comparação).
- **Backtest:** simular uma estratégia em dados do passado.
- **Overfitting:** a regra se ajusta demais aos dados de treino e falha em dados novos.
