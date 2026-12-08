"""
===============================================================================
 COMPARATIVO: população 40 x 100 gerações  vs  população 60 x 200 gerações
===============================================================================
Roda o AG do main.py nas duas ações (PETR4 e VALE3) com duas configurações:

  - pop 40 x 100 ger: a configuração padrão do main.py (4.000 avaliações)
  - pop 60 x 200 ger: população maior e mais gerações (12.000 avaliações,
                      ou seja, 3 vezes mais "esforço" de busca)

Todo o resto é igual: seleção por torneio, taxa de mutação 2%, estratégias
especiais ligadas, mesmos períodos de treino e teste.

O que o script faz, para cada ação:
  1. Roda as duas configurações com a semente 42 (a mesma do main.py).
     Salva os 3 gráficos e a regra da configuração 60 x 200 com o sufixo
     "_pop60x200" (os da 40 x 100 são os mesmos que o main.py gera).
  2. Roda as duas configurações também com as sementes 0 a 4, para ver se a
     diferença se repete ou se foi sorte/azar de uma única semente.

COMO RODAR:  python comparativo.py      (leva cerca de 8 minutos)
===============================================================================
"""

import os
import time

import pandas as pd

import main as ag   # reaproveita todas as funções do AG que estão no main.py

ACOES = ["PETR4.SA", "VALE3.SA"]

# Cada configuração: (nome, tamanho da população, número de gerações)
CONFIGURACOES = [
    ("pop 40 x 100 ger", 40, 100),
    ("pop 60 x 200 ger", 60, 200),
]

SEMENTE_PRINCIPAL = 42          # a mesma do main.py
SEMENTES_EXTRAS = [0, 1, 2, 3, 4]


def roda_configuracao(mercado, tam_pop, n_geracoes, semente):
    """Roda o AG uma vez e devolve o melhor indivíduo, o histórico e uma linha
    de tabela com os resultados no treino e no teste."""
    inicio = time.time()
    melhor, nota, historico = ag.executa_ag(mercado, tam_pop=tam_pop, n_geracoes=n_geracoes,
                                            semente=semente, mostra_progresso=False)
    treino = ag.backtest(melhor, mercado, mercado["ini_treino"], mercado["fim_treino"])
    teste = ag.backtest(melhor, mercado, mercado["ini_teste"], mercado["fim_teste"])
    linha = {
        "acao": ag.TICKER.replace(".SA", ""),
        "configuracao": f"pop {tam_pop} x {n_geracoes} ger",
        "avaliacoes": tam_pop * n_geracoes,
        "semente": semente,
        "genes": ag.formata_genes(melhor),
        "fitness_treino": nota,
        "retorno_treino_%": treino["retorno"] * 100,
        "drawdown_treino_%": treino["drawdown"] * 100,
        "operacoes_treino": treino["n_operacoes"],
        "retorno_teste_%": teste["retorno"] * 100,
        "drawdown_teste_%": teste["drawdown"] * 100,
        "operacoes_teste": teste["n_operacoes"],
        "fitness_teste": ag.calcula_fitness(teste),
        "tempo_s": time.time() - inicio,
    }
    return melhor, historico, linha


def linha_buy_and_hold(mercado):
    """Linha de referência: comprar no primeiro dia e nunca vender."""
    treino = ag.buy_and_hold(mercado, mercado["ini_treino"], mercado["fim_treino"])
    teste = ag.buy_and_hold(mercado, mercado["ini_teste"], mercado["fim_teste"])
    return {
        "acao": ag.TICKER.replace(".SA", ""),
        "configuracao": "Buy & hold",
        "fitness_treino": ag.calcula_fitness(treino),
        "retorno_treino_%": treino["retorno"] * 100,
        "drawdown_treino_%": treino["drawdown"] * 100,
        "operacoes_treino": 1,
        "retorno_teste_%": teste["retorno"] * 100,
        "drawdown_teste_%": teste["drawdown"] * 100,
        "operacoes_teste": 1,
        "fitness_teste": ag.calcula_fitness(teste),
    }


def main():
    os.makedirs(ag.PASTA_RESULTADOS, exist_ok=True)
    linhas_42 = []        # semente 42 (tabela principal do comparativo)
    linhas_sementes = []  # sementes 0 a 4 (para conferir se a diferença se repete)

    for acao in ACOES:
        ag.TICKER = acao   # as funções de gráfico usam ag.TICKER no título
        mercado = ag.prepara_mercado(ag.carrega_dados(acao))
        nome = acao.replace(".SA", "")
        print(f"\n===== {acao} =====")

        # 1. Semente 42: tabela principal e gráficos da configuração 60 x 200
        for nome_config, tam_pop, n_geracoes in CONFIGURACOES:
            melhor, historico, linha = roda_configuracao(mercado, tam_pop, n_geracoes, SEMENTE_PRINCIPAL)
            linhas_42.append(linha)
            print(f"  {nome_config} | semente 42: {linha['genes']:24s} fitness treino {linha['fitness_treino']:.3f} "
                  f"| retorno teste {linha['retorno_teste_%']:6.1f}% | {linha['tempo_s']:.0f} s")
            if tam_pop == 60:
                prefixo = os.path.join(ag.PASTA_RESULTADOS, f"{nome}_pop60x200")
                ag.grafico_fitness(historico, f"{prefixo}_1_fitness.png")
                ag.grafico_operacoes(melhor, mercado, f"{prefixo}_2_operacoes.png")
                ag.grafico_capital_teste(melhor, mercado, f"{prefixo}_3_capital_teste.png")
                with open(f"{prefixo}_melhor_estrategia.txt", "w", encoding="utf-8") as f:
                    f.write(f"MELHOR ESTRATÉGIA ENCONTRADA ({acao}) - população 60, 200 gerações, semente 42\n"
                            f"Genes: {linha['genes']}  |  fitness no treino: {linha['fitness_treino']:.3f}\n\n"
                            f"{ag.regra_em_portugues(melhor)}\n\n"
                            f"{ag.tabela_treino_teste(melhor, mercado)}\n")
        linhas_42.append(linha_buy_and_hold(mercado))

        # 2. Sementes 0 a 4, para as duas configurações
        for nome_config, tam_pop, n_geracoes in CONFIGURACOES:
            for semente in SEMENTES_EXTRAS:
                _, _, linha = roda_configuracao(mercado, tam_pop, n_geracoes, semente)
                linhas_sementes.append(linha)
                print(f"  {nome_config} | semente {semente}: {linha['genes']:24s} "
                      f"fitness treino {linha['fitness_treino']:.3f} | retorno teste {linha['retorno_teste_%']:6.1f}%")

    # Tabelas
    tabela_42 = pd.DataFrame(linhas_42)
    tabela_42.to_csv(os.path.join(ag.PASTA_RESULTADOS, "comparativo_semente42.csv"),
                     index=False, float_format="%.3f")
    tabela_sementes = pd.DataFrame(linhas_sementes)
    tabela_sementes.to_csv(os.path.join(ag.PASTA_RESULTADOS, "comparativo_sementes.csv"),
                           index=False, float_format="%.3f")

    # Resumo das sementes 0 a 4: média (e desvio-padrão) de cada ação e configuração
    resumo = tabela_sementes.groupby(["acao", "configuracao"], sort=False).agg(
        fitness_treino_media=("fitness_treino", "mean"),
        fitness_treino_desvio=("fitness_treino", "std"),
        fitness_treino_min=("fitness_treino", "min"),
        fitness_treino_max=("fitness_treino", "max"),
        retorno_teste_media=("retorno_teste_%", "mean"),
        drawdown_teste_media=("drawdown_teste_%", "mean"),
        fitness_teste_media=("fitness_teste", "mean"),
        tempo_medio_s=("tempo_s", "mean"),
    ).round(2)
    resumo.to_csv(os.path.join(ag.PASTA_RESULTADOS, "comparativo_sementes_resumo.csv"))

    colunas = ["acao", "configuracao", "genes", "fitness_treino", "retorno_treino_%", "drawdown_treino_%",
               "operacoes_treino", "retorno_teste_%", "drawdown_teste_%", "operacoes_teste", "fitness_teste"]
    print("\nSEMENTE 42")
    print(tabela_42[colunas].round(3).to_string(index=False))
    print("\nSEMENTES 0 A 4 (média)")
    print(resumo.to_string())
    print(f"\nTabelas e gráficos salvos em '{ag.PASTA_RESULTADOS}/'.")


if __name__ == "__main__":
    main()
