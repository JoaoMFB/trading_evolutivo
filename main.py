"""
===============================================================================
 ROBÔ TRADER EVOLUTIVO
 SSC0713 - Sistemas Evolutivos Aplicados à Robótica (USP, 2026)
===============================================================================

O QUE ESTE PROGRAMA FAZ
-----------------------
Usa um Algoritmo Genético (AG) para descobrir uma regra simples de compra e
venda de uma ação da bolsa. A regra usa duas MÉDIAS MÓVEIS e um STOP LOSS:

    COMPRO quando a média dos últimos X dias cruza PARA CIMA a média dos
    últimos Y dias.
    VENDO quando ela cruza PARA BAIXO, ou quando o preço cai Z% abaixo do
    preço que paguei (stop loss).

O AG descobre os melhores valores de X, Y e Z. Cada "indivíduo" da população é
uma estratégia (um trio X, Y, Z). As melhores estratégias têm mais filhos, e a
população melhora a cada geração, como na seleção natural.

FLUXO DO PROGRAMA (função main, no fim do arquivo)
--------------------------------------------------
  1. Lê os preços diários da ação (baixa da internet na primeira vez).
  2. Cria a população inicial: TAM_POP estratégias sorteadas ao acaso.
  3. Repete por N_GERACOES gerações as 6 etapas do resumo do professor:
        avalia()                -> simula cada estratégia no período de TREINO
        torneio() / elitismo()  -> escolhe os pais
        crossover()             -> o filho é a média dos pais
        mutacao()               -> pequena alteração aleatória no filho
        rearranjo()             -> os filhos substituem os pais (o melhor fica)
     e as 2 estratégias especiais: mutacao_variavel() e predacao_randomica().
  4. Pega a melhor estratégia e testa no período de TESTE (dados que o AG
     nunca viu), comparando com o "buy & hold" (comprar e nunca vender).
  5. Imprime a regra em português e uma tabela treino x teste, e salva 3
     gráficos na pasta resultados/.

COMO RODAR:  python main.py
Para mudar a ação, o tamanho da população etc., edite as constantes abaixo.
===============================================================================
"""

import os
import sys
import time

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # salva os gráficos direto em arquivo PNG, sem abrir janela
import matplotlib.pyplot as plt

# Faz os acentos aparecerem certos no terminal do Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# =============================================================================
# CONFIGURAÇÕES
# =============================================================================

# --- Ação e períodos ---------------------------------------------------------

# Código da ação no Yahoo Finance. ".SA" indica que é da bolsa brasileira (B3).
TICKER = "PETR4.SA"

# Baixamos 1 ano ANTES do treino só para "aquecer" as médias: uma média de 200
# dias só existe depois de 200 dias de dados. Assim, em 2018 todas já existem.
INICIO_DADOS = "2017-01-01"

# O AG só enxerga o TREINO. O TESTE fica escondido até o final, para vermos se
# a regra funciona em dados novos (como funcionaria "no futuro").
INICIO_TREINO = "2018-01-01"
FIM_TREINO = "2023-12-31"
INICIO_TESTE = "2024-01-01"    # o teste vai até o último dia disponível (hoje)

# --- Parâmetros do AG ---------------------------------------------------------

TAM_POP = 40           # quantas estratégias (indivíduos) existem em cada geração
N_GERACOES = 100       # quantas gerações a evolução roda
SELECAO = "torneio"    # como escolher os pais: "torneio" (padrão) ou "elitismo"

# Taxa de mutação: QUANTO cada gene muda, como % do TAMANHO DO EIXO do gene.
# Ex.: o eixo da MM longa vai de 20 a 200 (tamanho 180). Com 2%, ela muda
# no máximo 0,02 x 180 = 3,6 dias para cima ou para baixo.
TAXA_MUT_BASE = 0.02

# Mutação variável: se o melhor não melhora por GERACOES_ESTAGNADO gerações
# seguidas, a taxa DOBRA (2% -> 4% -> 8% ...), até no máximo TAXA_MUT_MAX.
GERACOES_ESTAGNADO = 10
TAXA_MUT_MAX = 0.32

# Semente do sorteio. O computador não sorteia números "de verdade": ele usa
# uma fórmula que parte de um número inicial (a semente). Com a mesma semente,
# os sorteios são sempre os mesmos e o resultado pode ser repetido exatamente.
SEMENTE = 42

# --- Mercado e fitness ---------------------------------------------------------

# Custo de cada compra ou venda (corretagem e taxas da bolsa): 0,1% do valor.
CUSTO_OPERACAO = 0.001

# Fitness = retorno - LAMBDA_DD x drawdown.  O drawdown é a maior queda do
# dinheiro desde um pico (mede o RISCO). LAMBDA_DD diz quanto o risco pesa:
# 0 ignoraria o risco; 0,5 desconta metade do drawdown do retorno.
LAMBDA_DD = 0.5

PASTA_DADOS = "dados"            # onde os preços baixados ficam guardados
PASTA_RESULTADOS = "resultados"  # onde os gráficos e a regra final são salvos


# =============================================================================
# O CROMOSSOMO (os genes de cada indivíduo)
# =============================================================================
# Cada indivíduo é um vetor com 3 números:
#
#   gene 0  MM_curta   janela da média móvel curta (dias)    5 a 50    inteiro
#   gene 1  MM_longa   janela da média móvel longa (dias)   20 a 200   inteiro, maior que a curta
#   gene 2  stop_loss  vende se cair isso desde a compra   0,02 a 0,15  (2% a 15%)
#
# A população inteira é uma tabela (matriz) com TAM_POP linhas e 3 colunas.

NOMES_GENES = ["MM_curta", "MM_longa", "stop_loss"]
MM_CURTA, MM_LONGA, STOP_LOSS = 0, 1, 2      # posição de cada gene no vetor
N_GENES = 3

# Menor e maior valor permitido de cada gene (na ordem: curta, longa, stop)
GENE_MIN = np.array([5.0, 20.0, 0.02])
GENE_MAX = np.array([50.0, 200.0, 0.15])
GENE_INTEIRO = np.array([True, True, False])  # as janelas são número de dias
TAMANHO_EIXO = GENE_MAX - GENE_MIN            # [45, 180, 0.13], usado na mutação


# =============================================================================
# DADOS
# =============================================================================

def carrega_dados(ticker):
    """Devolve os preços de fechamento diários da ação (uma pandas Series).

    Na primeira vez, baixa do Yahoo Finance e salva em dados/<ticker>.csv.
    Nas próximas, lê esse arquivo: funciona sem internet e o resultado não
    muda. Para baixar dados mais novos, basta apagar o arquivo.
    """
    os.makedirs(PASTA_DADOS, exist_ok=True)
    arquivo = os.path.join(PASTA_DADOS, f"{ticker}.csv")

    if not os.path.exists(arquivo):
        print(f"Baixando {ticker} do Yahoo Finance...")
        import yfinance as yf
        # auto_adjust=True: preços corrigidos por dividendos e desdobramentos.
        # Assim o "buy & hold" já inclui os dividendos que o acionista recebeu.
        tabela = yf.Ticker(ticker).history(start=INICIO_DADOS, auto_adjust=True)
        tabela.index = tabela.index.tz_localize(None)   # tira o fuso horário das datas
        tabela[["Close"]].to_csv(arquivo, index_label="Date")

    tabela = pd.read_csv(arquivo, index_col=0, parse_dates=True)
    return tabela["Close"].dropna()


def prepara_mercado(serie):
    """Junta num dicionário tudo que a simulação precisa sobre a ação."""
    datas = serie.index
    return {
        "serie": serie,                   # preços com as datas (para os gráficos)
        "precos": serie.tolist(),         # só os preços, numa lista (mais rápido no laço)
        "medias": {},                     # médias móveis já calculadas (ver media_movel)
        # Posição (índice) do primeiro e do último+1 dia de cada período.
        # searchsorted procura em que posição da lista de datas cada data cai.
        "ini_treino": datas.searchsorted(pd.Timestamp(INICIO_TREINO)),
        "fim_treino": datas.searchsorted(pd.Timestamp(FIM_TREINO), side="right"),
        "ini_teste": datas.searchsorted(pd.Timestamp(INICIO_TESTE)),
        "fim_teste": len(serie),
    }


def media_movel(mercado, janela):
    """Média móvel de 'janela' dias: em cada dia, a média dos preços dos
    últimos 'janela' dias. Ela "alisa" o preço e mostra a tendência.

    O AG pede as mesmas janelas muitas vezes. Por isso cada média é calculada
    só na primeira vez e guardada no dicionário mercado["medias"].
    """
    if janela not in mercado["medias"]:
        mercado["medias"][janela] = mercado["serie"].rolling(janela).mean().tolist()
    return mercado["medias"][janela]


# =============================================================================
# SIMULAÇÃO DA ESTRATÉGIA (BACKTEST) E FITNESS
# =============================================================================

def backtest(genes, mercado, ini, fim):
    """Simula, dia a dia, o que a estratégia teria feito entre os dias ini e fim.

    Começamos com R$ 1,00 em caixa. A cada dia ficamos 100% comprados (todo o
    dinheiro na ação) ou 100% em caixa. Decidimos com o preço de fechamento do
    dia e negociamos nesse mesmo preço (uma simplificação).
    """
    curta = int(genes[MM_CURTA])
    longa = int(genes[MM_LONGA])
    stop = genes[STOP_LOSS]
    precos = mercado["precos"]
    mm_curta = media_movel(mercado, curta)
    mm_longa = media_movel(mercado, longa)

    capital = 1.0          # quanto dinheiro temos (começa em 1,00)
    pico = 1.0             # o maior valor que o capital já atingiu
    drawdown_max = 0.0     # a maior queda desde um pico (ex.: 0,25 = caiu 25%)
    comprado = False       # estamos com a ação agora?
    preco_compra = 0.0     # preço da última compra (para o stop loss)
    curva = []             # capital em cada dia (para o gráfico)
    dias_compra = []       # em que dias compramos (para o gráfico)
    dias_venda = []

    for t in range(ini, fim):
        # 1) Se estamos com a ação, o dinheiro sobe ou cai junto com o preço.
        #    Ex.: preço foi de 10,00 para 10,50 (+5%) -> capital x 1,05.
        if comprado:
            capital = capital * precos[t] / precos[t - 1]

        # 2) A média curta cruzou a longa hoje? Comparamos hoje com ontem.
        curta_acima_hoje = mm_curta[t] > mm_longa[t]
        curta_acima_ontem = mm_curta[t - 1] > mm_longa[t - 1]
        cruzou_para_cima = curta_acima_hoje and not curta_acima_ontem
        cruzou_para_baixo = curta_acima_ontem and not curta_acima_hoje

        # 3) Aplica a regra
        if not comprado and cruzou_para_cima:
            # COMPRA: o preço recente passou a subir mais que a tendência longa
            comprado = True
            preco_compra = precos[t]
            capital = capital * (1 - CUSTO_OPERACAO)     # paga 0,1% de custo
            dias_compra.append(t)
        elif comprado:
            # Stop loss: o preço caiu 'stop' (ex.: 8%) abaixo do que pagamos?
            bateu_stop = precos[t] <= preco_compra * (1 - stop)
            if cruzou_para_baixo or bateu_stop:
                # VENDE. Obs.: depois de um stop, só voltamos a comprar no
                # PRÓXIMO cruzamento para cima.
                comprado = False
                capital = capital * (1 - CUSTO_OPERACAO)
                dias_venda.append(t)

        # 4) Guarda o capital do dia e atualiza o drawdown
        curva.append(capital)
        pico = max(pico, capital)
        drawdown_max = max(drawdown_max, 1 - capital / pico)

    return {
        "retorno": capital - 1.0,          # ex.: 0,35 = ganhou 35%
        "drawdown": drawdown_max,
        "n_operacoes": len(dias_compra),   # quantas vezes compramos
        "curva": curva,
        "dias_compra": dias_compra,
        "dias_venda": dias_venda,
    }


def calcula_fitness(resultado):
    """Nota da estratégia: retorno - LAMBDA_DD x drawdown.

    Exemplo: ganhou 100% (1,0) mas chegou a cair 40% (0,4) no caminho
    -> fitness = 1,0 - 0,5 x 0,4 = 0,8.
    Assim o AG prefere quem ganha bem SEM passar por quedas muito grandes.
    """
    return resultado["retorno"] - LAMBDA_DD * resultado["drawdown"]


def buy_and_hold(mercado, ini, fim):
    """Estratégia de comparação: compra no primeiro dia e nunca vende."""
    precos = mercado["serie"].iloc[ini:fim].to_numpy()
    curva = precos / precos[0] * (1 - CUSTO_OPERACAO)
    pico = np.maximum.accumulate(curva)        # maior valor até cada dia
    return {
        "retorno": curva[-1] - 1.0,
        "drawdown": float(np.max(1 - curva / pico)),
        "n_operacoes": 1,
        "curva": curva,
    }


# =============================================================================
# ETAPAS DO ALGORITMO GENÉTICO
# =============================================================================

def corrige_genes(individuo):
    """Garante que o indivíduo é válido (usada após sorteio, crossover e mutação):
    - cada gene fica dentro do seu intervalo (np.clip "corta" o que passar);
    - as janelas das médias viram números inteiros de dias;
    - a média longa fica sempre maior que a curta.
    """
    individuo = np.clip(individuo, GENE_MIN, GENE_MAX)
    individuo[GENE_INTEIRO] = np.round(individuo[GENE_INTEIRO])
    if individuo[MM_LONGA] <= individuo[MM_CURTA]:
        individuo[MM_LONGA] = individuo[MM_CURTA] + 1
    return individuo


# ---- 1) INICIA A POPULAÇÃO ---------------------------------------------------
def inicia_populacao(tam_pop, rng):
    """Sorteia cada gene de cada indivíduo de forma UNIFORME (qualquer valor do
    intervalo tem a mesma chance). Devolve uma matriz tam_pop x 3."""
    populacao = rng.uniform(GENE_MIN, GENE_MAX, size=(tam_pop, N_GENES))
    for i in range(tam_pop):
        populacao[i] = corrige_genes(populacao[i])
    return populacao


# ---- 2) AVALIAÇÃO ------------------------------------------------------------
def avalia(populacao, mercado):
    """Dá uma nota (fitness) para cada indivíduo, simulando a estratégia dele
    no período de TREINO. O período de teste nunca é usado aqui."""
    fit = np.zeros(len(populacao))
    for i in range(len(populacao)):
        resultado = backtest(populacao[i], mercado, mercado["ini_treino"], mercado["fim_treino"])
        fit[i] = calcula_fitness(resultado)
    return fit


# ---- 3) SELEÇÃO --------------------------------------------------------------
# Regras do professor: (a) nunca perder o melhor de todos; (b) quem tem nota
# maior tem mais chance de ser pai. As duas funções devolvem uma lista de
# casais (pai, mãe), um para cada filho. São TAM_POP - 1 filhos, porque a
# vaga que sobra fica com o melhor indivíduo.

def torneio(fit, i_melhor, rng):
    """Torneio de 2: sorteia 2 indivíduos e o de maior nota vira o pai.
    Repete para escolher a mãe. Os bons ganham mais torneios, mas os outros
    ainda têm alguma chance (isso mantém a variedade na população)."""
    tam_pop = len(fit)
    casais = []
    for i in range(tam_pop):
        if i == i_melhor:      # a vaga do melhor não recebe filho
            continue
        a, b = rng.integers(0, tam_pop, size=2)    # sorteia 2 competidores
        pai = a if fit[a] > fit[b] else b
        a, b = rng.integers(0, tam_pop, size=2)
        mae = a if fit[a] > fit[b] else b
        casais.append((pai, mae))
    return casais


def elitismo(fit, i_melhor):
    """Elitismo: o melhor indivíduo é o pai de TODOS os filhos.
    Converge rápido, mas a população fica toda parecida com o melhor."""
    return [(i_melhor, i) for i in range(len(fit)) if i != i_melhor]


# ---- 4) CROSSOVER ------------------------------------------------------------
def crossover(pai, mae):
    """Como os genes são números, o filho recebe a MÉDIA de cada gene dos pais.
    Ex.: pai com MM curta 10 e mãe com 20 -> filho com 15."""
    filho = (pai + mae) / 2
    return corrige_genes(filho)


# ---- 5) MUTAÇÃO --------------------------------------------------------------
def mutacao(individuo, taxa, rng):
    """Todo filho muta os 3 genes. Cada gene muda um valor aleatório entre
    -taxa e +taxa vezes o TAMANHO DO EIXO do gene (e não do valor do gene).
    Ex.: taxa 2% no stop loss (eixo de 0,02 a 0,15 = 0,13) -> muda até +-0,0026.
    """
    mutante = individuo.copy()
    for g in range(N_GENES):
        delta = rng.uniform(-taxa, taxa) * TAMANHO_EIXO[g]
        # Nas janelas (dias inteiros), uma mudança menor que 1 dia sumiria no
        # arredondamento. Então a mudança mínima é de 1 dia, para cima ou para baixo.
        if GENE_INTEIRO[g] and abs(delta) < 1:
            delta = 1.0 if delta >= 0 else -1.0
        mutante[g] = mutante[g] + delta
    return corrige_genes(mutante)


# ---- 6) REARRANJO DA POPULAÇÃO -----------------------------------------------
def rearranjo(populacao, filhos, i_melhor):
    """Os filhos substituem TODOS os indivíduos antigos, menos o melhor.
    O melhor vai para a posição 0 e os TAM_POP - 1 filhos ocupam o resto."""
    nova_populacao = np.zeros_like(populacao)
    nova_populacao[0] = populacao[i_melhor]
    nova_populacao[1:] = filhos
    return nova_populacao


# ---- ESTRATÉGIAS ESPECIAIS ---------------------------------------------------
def mutacao_variavel(taxa, geracoes_sem_melhora, melhorou):
    """Se a evolução "empacou" (o melhor não melhora há GERACOES_ESTAGNADO
    gerações), dobra a taxa de mutação para dar saltos maiores e procurar
    soluções mais longe. Quando o melhor melhora, volta para a taxa base.
    Devolve a nova taxa e o novo contador de gerações sem melhora."""
    if melhorou:
        return TAXA_MUT_BASE, 0
    geracoes_sem_melhora = geracoes_sem_melhora + 1
    if geracoes_sem_melhora == GERACOES_ESTAGNADO:
        return min(taxa * 2, TAXA_MUT_MAX), 0       # dobra e zera o contador
    return taxa, geracoes_sem_melhora


def predacao_randomica(populacao, rng):
    """Mata um indivíduo sorteado e põe no lugar um novo, sorteado do zero.
    Isso traz "sangue novo" a cada geração. Sorteia a partir da posição 1,
    porque a posição 0 é a do melhor (ver rearranjo), que nunca morre."""
    vitima = rng.integers(1, len(populacao))
    populacao[vitima] = inicia_populacao(1, rng)[0]


# =============================================================================
# O LAÇO DA EVOLUÇÃO
# =============================================================================

def executa_ag(mercado, tam_pop=TAM_POP, n_geracoes=N_GERACOES, selecao=SELECAO,
               semente=SEMENTE, estrategias_especiais=True, mostra_progresso=True):
    """Roda o AG completo. Devolve o melhor indivíduo, a nota dele e o
    histórico (para o gráfico de evolução)."""
    rng = np.random.default_rng(semente)     # gerador de números aleatórios

    # 1- Inicia a população
    populacao = inicia_populacao(tam_pop, rng)

    historico = {"melhor": [], "media": [], "taxa": [], "aumentos_taxa": []}
    taxa = TAXA_MUT_BASE
    geracoes_sem_melhora = 0
    melhor_nota_ate_agora = -np.inf

    for geracao in range(n_geracoes):
        # 2- Avaliação
        fit = avalia(populacao, mercado)
        i_melhor = int(np.argmax(fit))       # posição do indivíduo com maior nota

        historico["melhor"].append(fit[i_melhor])
        historico["media"].append(fit.mean())
        historico["taxa"].append(taxa)

        # Mostra o andamento ~10 vezes ao longo da evolução
        intervalo = max(1, n_geracoes // 10)
        if mostra_progresso and (geracao % intervalo == 0 or geracao == n_geracoes - 1):
            print(f"  Geração {geracao:3d} | melhor nota {fit[i_melhor]:7.3f} | "
                  f"nota média {fit.mean():7.3f} | taxa de mutação {taxa * 100:4.1f}% | "
                  f"melhor: {formata_genes(populacao[i_melhor])}")

        if geracao == n_geracoes - 1:
            break      # última geração: já temos o resultado, não precisa de filhos

        # Mutação variável (estratégia especial)
        melhorou = fit[i_melhor] > melhor_nota_ate_agora
        melhor_nota_ate_agora = max(melhor_nota_ate_agora, fit[i_melhor])
        if estrategias_especiais:
            taxa_antes = taxa
            taxa, geracoes_sem_melhora = mutacao_variavel(taxa, geracoes_sem_melhora, melhorou)
            if taxa > taxa_antes:
                historico["aumentos_taxa"].append(geracao)

        # 3- Seleção dos pais
        if selecao == "torneio":
            casais = torneio(fit, i_melhor, rng)
        else:
            casais = elitismo(fit, i_melhor)

        # 4- Crossover e 5- Mutação. Os filhos vão para um VETOR AUXILIAR
        # (a matriz 'filhos'): não podemos apagar os pais enquanto ainda
        # estamos escolhendo pais na população atual.
        filhos = np.zeros((tam_pop - 1, N_GENES))
        for k in range(len(casais)):
            pai, mae = casais[k]
            filho = crossover(populacao[pai], populacao[mae])
            filhos[k] = mutacao(filho, taxa, rng)

        # 6- Rearranjo: filhos no lugar dos velhos, melhor preservado
        populacao = rearranjo(populacao, filhos, i_melhor)

        # Predação randômica (estratégia especial)
        if estrategias_especiais:
            predacao_randomica(populacao, rng)

    return populacao[i_melhor], fit[i_melhor], historico


# =============================================================================
# RESULTADOS: TEXTO E GRÁFICOS
# =============================================================================

def formata_genes(genes):
    """Texto curto com os genes, ex.: [MM 12/47, stop 8.0%]"""
    return f"[MM {int(genes[MM_CURTA])}/{int(genes[MM_LONGA])}, stop {genes[STOP_LOSS] * 100:.1f}%]"


def regra_em_portugues(genes):
    """Traduz o cromossomo para uma regra que qualquer pessoa entende."""
    curta, longa = int(genes[MM_CURTA]), int(genes[MM_LONGA])
    return (f"COMPRO quando a média móvel de {curta} dias cruza PARA CIMA a média de {longa} dias.\n"
            f"VENDO  quando a média de {curta} dias cruza PARA BAIXO a de {longa} dias,\n"
            f"       OU quando o preço cai {genes[STOP_LOSS] * 100:.1f}% abaixo do preço que paguei (stop loss).")


def tabela_treino_teste(genes, mercado):
    """Compara a estratégia do AG com o buy & hold, no treino e no teste.
    É aqui que aparece o OVERFITTING: ir bem no treino e mal no teste."""
    periodos = [("TREINO", mercado["ini_treino"], mercado["fim_treino"]),
                ("TESTE", mercado["ini_teste"], mercado["fim_teste"])]
    datas = mercado["serie"].index
    cabecalho = (f"{'Período':7s} {'Datas':25s} {'Estratégia':14s} "
                 f"{'Retorno':>9s} {'Drawdown':>9s} {'Operações':>10s} {'Fitness':>8s}")
    linhas = [cabecalho, "-" * len(cabecalho)]
    for nome, ini, fim in periodos:
        texto_datas = f"{datas[ini]:%d/%m/%Y} a {datas[fim - 1]:%d/%m/%Y}"
        for estrategia, res in [("Estratégia AG", backtest(genes, mercado, ini, fim)),
                                ("Buy & hold", buy_and_hold(mercado, ini, fim))]:
            linhas.append(f"{nome:7s} {texto_datas:25s} {estrategia:14s} "
                          f"{res['retorno'] * 100:8.1f}% {res['drawdown'] * 100:8.1f}% "
                          f"{res['n_operacoes']:10d} {calcula_fitness(res):8.3f}")
    return "\n".join(linhas)


def grafico_fitness(historico, arquivo):
    """Gráfico 1: melhor nota e nota média a cada geração. Embaixo, a taxa de
    mutação; as linhas vermelhas pontilhadas marcam quando ela aumentou."""
    geracoes = range(len(historico["melhor"]))
    fig, (cima, baixo) = plt.subplots(2, 1, figsize=(10, 7), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 1]})
    cima.plot(geracoes, historico["melhor"], color="tab:blue", lw=2, label="Melhor fitness")
    cima.plot(geracoes, historico["media"], color="tab:orange", label="Fitness médio")
    for g in historico["aumentos_taxa"]:
        cima.axvline(g, color="tab:red", ls=":", alpha=0.6)
        baixo.axvline(g, color="tab:red", ls=":", alpha=0.6)
    cima.plot([], [], color="tab:red", ls=":", label="Mutação variável aumentou")  # só para a legenda
    cima.set_ylabel("Fitness (retorno - 0,5 x drawdown)")
    cima.set_title(f"{TICKER}: evolução do fitness")
    cima.legend()
    cima.grid(alpha=0.3)
    baixo.step(geracoes, np.array(historico["taxa"]) * 100, where="post", color="tab:red")
    baixo.set_ylabel("Taxa mut. (%)")
    baixo.set_xlabel("Geração")
    baixo.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=120)
    plt.close(fig)


def grafico_operacoes(genes, mercado, arquivo):
    """Gráfico 2: preço e as duas médias móveis do melhor indivíduo, com as
    compras (triângulo verde) e vendas (triângulo vermelho), no treino e no teste."""
    serie = mercado["serie"]
    curta, longa = int(genes[MM_CURTA]), int(genes[MM_LONGA])
    periodos = [("TREINO", mercado["ini_treino"], mercado["fim_treino"]),
                ("TESTE (dados que o AG nunca viu)", mercado["ini_teste"], mercado["fim_teste"])]
    fig, eixos = plt.subplots(2, 1, figsize=(12, 9))
    for ax, (nome, ini, fim) in zip(eixos, periodos):
        res = backtest(genes, mercado, ini, fim)
        datas = serie.index[ini:fim]
        ax.plot(datas, serie.iloc[ini:fim], color="black", lw=1, label="Preço")
        ax.plot(datas, media_movel(mercado, curta)[ini:fim], color="tab:blue", lw=1, label=f"Média de {curta} dias")
        ax.plot(datas, media_movel(mercado, longa)[ini:fim], color="tab:orange", lw=1, label=f"Média de {longa} dias")
        ax.scatter(serie.index[res["dias_compra"]], serie.iloc[res["dias_compra"]],
                   marker="^", color="green", s=70, zorder=5, label="Compra")
        ax.scatter(serie.index[res["dias_venda"]], serie.iloc[res["dias_venda"]],
                   marker="v", color="red", s=70, zorder=5, label="Venda")
        ax.set_title(f"{TICKER} - {nome}: {res['n_operacoes']} operações, retorno {res['retorno'] * 100:.1f}%")
        ax.set_ylabel("Preço (R$)")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=120)
    plt.close(fig)


def grafico_capital_teste(genes, mercado, arquivo):
    """Gráfico 3: quanto vale R$ 1,00 aplicado no início do TESTE, dia a dia,
    na estratégia do AG e no buy & hold."""
    ini, fim = mercado["ini_teste"], mercado["fim_teste"]
    datas = mercado["serie"].index[ini:fim]
    ag = backtest(genes, mercado, ini, fim)
    bh = buy_and_hold(mercado, ini, fim)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(datas, ag["curva"], color="tab:blue", lw=2,
            label=f"Estratégia AG ({ag['retorno'] * 100:+.1f}%, drawdown {ag['drawdown'] * 100:.1f}%)")
    ax.plot(datas, bh["curva"], color="gray", lw=1.5,
            label=f"Buy & hold ({bh['retorno'] * 100:+.1f}%, drawdown {bh['drawdown'] * 100:.1f}%)")
    ax.axhline(1.0, color="black", lw=0.8, ls="--")      # linha do valor inicial
    ax.set_title(f"{TICKER} - Capital no período de TESTE (começa em R$ 1,00)")
    ax.set_ylabel("Capital (R$)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=120)
    plt.close(fig)


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================

def main():
    # 1. Dados
    serie = carrega_dados(TICKER)
    mercado = prepara_mercado(serie)
    datas = serie.index
    print(f"\nAção: {TICKER} | {len(serie)} pregões (dias de bolsa) de "
          f"{datas[0]:%d/%m/%Y} a {datas[-1]:%d/%m/%Y}")

    # 2 e 3. Evolução
    print(f"Rodando o AG: população {TAM_POP}, {N_GERACOES} gerações, seleção por {SELECAO}, "
          f"taxa de mutação {TAXA_MUT_BASE * 100:.0f}%, semente {SEMENTE}")
    inicio = time.time()
    melhor, nota, historico = executa_ag(mercado)
    print(f"Tempo da evolução: {time.time() - inicio:.1f} s")

    # 4 e 5. Resultado: regra, tabela treino x teste e gráficos
    texto = (f"MELHOR ESTRATÉGIA ENCONTRADA ({TICKER})\n"
             f"Genes: MM_curta={int(melhor[MM_CURTA])}, MM_longa={int(melhor[MM_LONGA])}, "
             f"stop_loss={melhor[STOP_LOSS]:.3f}  |  fitness no treino: {nota:.3f}\n\n"
             f"{regra_em_portugues(melhor)}\n\n"
             f"{tabela_treino_teste(melhor, mercado)}\n")
    print("\n" + "=" * 90 + "\n" + texto + "=" * 90)

    os.makedirs(PASTA_RESULTADOS, exist_ok=True)
    nome = TICKER.replace(".SA", "")
    with open(os.path.join(PASTA_RESULTADOS, f"{nome}_melhor_estrategia.txt"), "w", encoding="utf-8") as f:
        f.write(texto)
    grafico_fitness(historico, os.path.join(PASTA_RESULTADOS, f"{nome}_1_fitness.png"))
    grafico_operacoes(melhor, mercado, os.path.join(PASTA_RESULTADOS, f"{nome}_2_operacoes.png"))
    grafico_capital_teste(melhor, mercado, os.path.join(PASTA_RESULTADOS, f"{nome}_3_capital_teste.png"))
    print(f"Gráficos salvos na pasta '{PASTA_RESULTADOS}/'.")


if __name__ == "__main__":
    main()
