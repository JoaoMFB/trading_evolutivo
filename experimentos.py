"""
===============================================================================
 EXPERIMENTOS DE "TENTATIVA E ERRO"
===============================================================================
O resumo do professor diz: "Método para o projeto de Sistemas Evolutivos?
Tentativa e Erro!!!". Este script roda o AG do main.py com 4 configurações
diferentes e compara os resultados:

  (a) Base:      torneio, população 40, 100 gerações
  (b) Elitismo:  o melhor é pai de todos, população 40, 100 gerações
  (c) Torneio com população 10 e 400 gerações
  (d) Base SEM as estratégias especiais (sem mutação variável e sem predação)

Todas usam o MESMO número de avaliações de fitness (40 x 100 = 10 x 400 =
4000), para a comparação ser justa.

Cada configuração roda com 5 sementes diferentes. Como o AG depende de
sorteios, uma única execução pode ter dado sorte ou azar; olhando a média de
várias sementes a comparação fica mais confiável.

COMO RODAR:  python experimentos.py            (PETR4; leva 3 a 4 minutos)
             python experimentos.py VALE3.SA   (outra ação)
===============================================================================
"""

import os
import sys
import time

import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import main as ag   # reaproveita todas as funções do AG que estão no main.py

SEMENTES = [0, 1, 2, 3, 4]

# Cada configuração: (nome, parâmetros passados para ag.executa_ag)
CONFIGURACOES = [
    ("(a) Torneio 40 x 100",
     dict(selecao="torneio", tam_pop=40, n_geracoes=100, estrategias_especiais=True)),
    ("(b) Elitismo 40 x 100",
     dict(selecao="elitismo", tam_pop=40, n_geracoes=100, estrategias_especiais=True)),
    ("(c) Torneio 10 x 400",
     dict(selecao="torneio", tam_pop=10, n_geracoes=400, estrategias_especiais=True)),
    ("(d) Torneio 40 x 100 sem estrat. especiais",
     dict(selecao="torneio", tam_pop=40, n_geracoes=100, estrategias_especiais=False)),
]


def main():
    mercado = ag.prepara_mercado(ag.carrega_dados(ag.TICKER))
    treino = (mercado["ini_treino"], mercado["fim_treino"])
    teste = (mercado["ini_teste"], mercado["fim_teste"])

    # Referência: buy & hold (comprar no primeiro dia e nunca vender)
    bh_treino = ag.buy_and_hold(mercado, *treino)
    bh_teste = ag.buy_and_hold(mercado, *teste)
    print(f"{ag.TICKER} | Buy & hold: fitness no treino {ag.calcula_fitness(bh_treino):.3f}, "
          f"retorno no teste {bh_teste['retorno'] * 100:.1f}%\n")

    # Roda todas as configurações com todas as sementes
    linhas = []
    inicio = time.time()
    for nome, parametros in CONFIGURACOES:
        for semente in SEMENTES:
            melhor, nota, _ = ag.executa_ag(mercado, semente=semente, mostra_progresso=False, **parametros)
            r_treino = ag.backtest(melhor, mercado, *treino)
            r_teste = ag.backtest(melhor, mercado, *teste)
            linhas.append({
                "configuracao": nome,
                "semente": semente,
                "genes": ag.formata_genes(melhor),
                "fitness_treino": nota,
                "retorno_treino_%": r_treino["retorno"] * 100,
                "drawdown_treino_%": r_treino["drawdown"] * 100,
                "operacoes_treino": r_treino["n_operacoes"],
                "retorno_teste_%": r_teste["retorno"] * 100,
                "drawdown_teste_%": r_teste["drawdown"] * 100,
                "operacoes_teste": r_teste["n_operacoes"],
                "fitness_teste": ag.calcula_fitness(r_teste),
            })
            print(f"  {nome:42s} semente {semente}: {ag.formata_genes(melhor):24s} "
                  f"fitness treino {nota:6.3f} | retorno teste {r_teste['retorno'] * 100:6.1f}% "
                  f"| {time.time() - inicio:4.0f} s")

    tabela = pd.DataFrame(linhas)
    nome_acao = ag.TICKER.replace(".SA", "")
    os.makedirs(ag.PASTA_RESULTADOS, exist_ok=True)
    tabela.to_csv(os.path.join(ag.PASTA_RESULTADOS, f"{nome_acao}_experimentos.csv"),
                  index=False, float_format="%.3f")

    # Resumo: média (e desvio-padrão) entre as 5 sementes de cada configuração
    resumo = tabela.groupby("configuracao", sort=False).agg(
        fitness_treino_media=("fitness_treino", "mean"),
        fitness_treino_desvio=("fitness_treino", "std"),
        retorno_treino_media=("retorno_treino_%", "mean"),
        retorno_teste_media=("retorno_teste_%", "mean"),
        drawdown_teste_media=("drawdown_teste_%", "mean"),
        fitness_teste_media=("fitness_teste", "mean"),
    ).round(2)
    print("\nRESUMO (média das 5 sementes)")
    print(resumo.to_string())
    print(f"\nMenor número de operações de uma estratégia final: treino {tabela.operacoes_treino.min()}, "
          f"teste {tabela.operacoes_teste.min()}")
    resumo.to_csv(os.path.join(ag.PASTA_RESULTADOS, f"{nome_acao}_experimentos_resumo.csv"))

    # Gráfico: uma "caixa" por configuração, mostrando como os 5 resultados variam
    nomes = [nome for nome, _ in CONFIGURACOES]
    fig, (esquerda, direita) = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    esquerda.boxplot([tabela[tabela.configuracao == n]["fitness_treino"] for n in nomes], vert=False)
    esquerda.axvline(ag.calcula_fitness(bh_treino), color="gray", ls="--", label="Buy & hold")
    esquerda.set_title("Fitness no TREINO (maior = melhor)")
    esquerda.legend()
    direita.boxplot([tabela[tabela.configuracao == n]["retorno_teste_%"] for n in nomes], vert=False)
    direita.axvline(bh_teste["retorno"] * 100, color="gray", ls="--", label="Buy & hold")
    direita.axvline(0, color="black", lw=0.8)
    direita.set_title("Retorno no TESTE (%) - dados que o AG nunca viu")
    direita.legend(loc="lower right")
    for ax in (esquerda, direita):
        ax.grid(alpha=0.3)
    # Nomes das configurações no eixo vertical (depois dos dois boxplots,
    # porque cada boxplot reescreve os rótulos do eixo que os dois dividem)
    esquerda.set_yticks(range(1, len(nomes) + 1), nomes)
    esquerda.invert_yaxis()   # configuração (a) no topo
    fig.suptitle(f"{ag.TICKER}: 5 sementes por configuração")
    fig.tight_layout()
    fig.savefig(os.path.join(ag.PASTA_RESULTADOS, f"{nome_acao}_experimentos.png"), dpi=120)
    print(f"Tabelas e gráfico salvos em '{ag.PASTA_RESULTADOS}/'.")


if __name__ == "__main__":
    # Opcional: escolher outra ação na linha de comando, ex.: python experimentos.py VALE3.SA
    if len(sys.argv) > 1:
        ag.TICKER = sys.argv[1]
    main()
