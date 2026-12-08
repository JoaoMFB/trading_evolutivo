# Roteiro: vídeo (~5 min) e apresentação

Dica: grave a tela com o VS Code aberto no `main.py` e os gráficos da pasta `resultados/`.

## 1. O problema (30 s)

- "Quero uma regra automática de quando comprar e vender PETR4."
- "Em vez de uma rede neural caixa-preta, o AG ajusta só 3 números de uma regra clássica de médias móveis. No final eu consigo **ler** a regra."
- "O fitness penaliza o risco, não só o lucro. E eu testo a regra em anos que o AG nunca viu."

## 2. O cromossomo e a regra (1 min), seções 2 e 3 do README

- 3 genes: **MM curta** (5 a 50 dias), **MM longa** (20 a 200 dias), **stop loss** (2% a 15%).
- Média móvel = média dos últimos N preços; mostra a tendência.
- Regra: **compra** quando a curta cruza a longa para cima; **vende** quando cruza para baixo ou quando cai X% abaixo do preço de compra.
- "Uma versão anterior também usava o RSI, mas simplifiquei para 3 genes para a regra ficar mais clara."

## 3. Fitness (30 s)

- `retorno − 0,5 × drawdown`. Drawdown = maior queda desde um pico = risco.
- Avaliação = backtest: simula dia a dia de 2018 a 2023 (~11 s para a evolução inteira).
- "Conferi os 7.830 pares possíveis de médias: todos operam pelo menos 5 vezes no treino, então não precisei penalizar quem não opera."

## 4. As 6 etapas no código (1 min 30 s), mostrar as funções no `main.py`

1. `inicia_populacao()`: sorteio uniforme, 40 indivíduos.
2. `avalia()`: backtest só no **treino**.
3. `torneio()`: sorteia 2, o melhor vira pai (e de novo para a mãe). `elitismo()` como alternativa.
4. `crossover()`: o filho é a média dos pais.
5. `mutacao()`: todo filho muta os 3 genes, até ±2% do **eixo** de cada gene.
6. `rearranjo()`: os 39 filhos (vetor auxiliar) substituem os velhos; o melhor fica na posição 0.

- Estratégias especiais: **mutação variável** (dobra a taxa após 10 gerações sem melhora) e **predação randômica** (1 indivíduo novo por geração).

## 5. Rodar e mostrar os resultados (1 min)

- `python main.py`: mostrar o terminal com o fitness subindo e a regra impressa em português:
  _"Compro quando a média de 18 dias cruza para cima a de 31 dias; vendo quando cruza para baixo ou cai 10,6%."_
- **Gráfico 1 (fitness):** degraus. Os saltos das gerações 15, 49 e 64 vieram logo depois de a taxa de mutação subir (linhas vermelhas).
- **Gráfico 2 (operações):** compras ▲ e vendas ▼. No treino, vendeu antes da queda da COVID (jan/2020) e recomprou perto do fundo (abr/2020).
- **Gráfico 3 (capital no teste):** estratégia × buy & hold.

## 6. Discussão honesta (1 min), o ponto mais importante

- **Treino:** o AG **ganhou** do buy & hold: +538% contra +518%, com drawdown de 27% contra 63%.
- **Teste:** o AG **perdeu**: +0,9% contra +59%, e com drawdown **maior** (41% contra 32%). **Overfitting.**
- Por quê (gráfico 2 do teste):
  - 2024–2025, mercado de lado: as médias cruzavam toda hora, a estratégia comprava e vendia no prejuízo ("serrote"). O capital caiu de 1,13 para 0,67.
  - 2026: comprou a R$ 40, o preço foi a R$ 58, mas só vendeu a R$ 42. O stop é medido a partir do preço de compra, não protege o lucro.
- **Experimentos** (`experimentos.py`, 4 configurações × 5 sementes):
  - **Sem mutação variável e predação:** fitness médio de 3,91 contra 5,33, e 3 das 5 sementes ficaram presas abaixo do buy & hold. As estratégias especiais ajudam a sair de ótimos locais.
  - Elitismo e população 10 × 400 chegaram um pouco mais alto no treino (~5,7) e com menos variação.
  - 6 das 20 execuções acharam a mesma regra (MM 21/24), provavelmente o ótimo do treino. No teste ela rendeu só +9,9%.
  - **No teste, todas ficaram entre +6% e +8% em média, contra +59% do buy & hold.** Não foi azar de uma semente.
- Conclusão: "O AG otimiza muito bem o passado, mas isso não garante o futuro. Como a regra é interpretável, eu consigo mostrar no gráfico **por que** ela falhou."
- Melhorias: stop móvel (a partir do pico), re-treinar todo ano (walk-forward), treinar em várias ações.

## Perguntas prováveis do professor

**O que é cada gene?**
`MM_curta`: quantos dias entram na média móvel curta (5 a 50). `MM_longa`: quantos dias entram na média longa (20 a 200, sempre maior que a curta). `stop_loss`: quanto o preço pode cair abaixo do preço de compra antes de vender (2% a 15%).

**O que é a semente?**
O número inicial do gerador de números aleatórios. O computador não sorteia "de verdade": ele usa uma fórmula que parte da semente. Com a mesma semente (42), os sorteios e o resultado são sempre os mesmos, então o experimento pode ser repetido. Com outra semente, o resultado muda; por isso os experimentos usam 5 sementes.

**Por que a mutação é % do eixo e não do valor?**
Porque os genes têm escalas diferentes: dias (até 200) e stop (até 0,15). Com % do eixo, a mesma taxa de 2% faz sentido para todos: até ±3,6 dias na média longa e até ±0,26 ponto percentual no stop. Se fosse % do valor, um gene com valor pequeno quase não mudaria, e um gene em zero nunca sairia do lugar.

**Como o melhor nunca é perdido?**
Ele não recebe filho (são gerados só TAM_POP − 1 filhos), não é mutado, vai direto para a posição 0 no `rearranjo()`, e a predação só sorteia a partir da posição 1.

**O AG ganhou do buy & hold?**
No treino, sim: retorno um pouco maior (+538% contra +518%) e menos da metade do risco (27% contra 63% de drawdown). No teste, não: +0,9% contra +59%, e com drawdown maior. É overfitting: a regra se ajustou ao período de 2018–2023 e não funcionou no mercado lateral de 2024–2025.

**O teste foi usado na evolução?**
Não. `avalia()` só simula de 2018 a 2023. O teste só é usado depois que a evolução termina.

**Por que torneio e não elitismo?**
No elitismo todo filho é filho do melhor, então a população fica parecida rápido e perde variedade. O torneio favorece os bons, mas ainda deixa os outros terem filhos. Nos experimentos, com só 3 genes, o elitismo foi até um pouco melhor no treino (5,69 contra 5,33). Mantive o torneio como padrão porque é o método principal do resumo e porque, no teste, os dois deram praticamente o mesmo resultado (+7% a +8%).
