# Olist: do pedido à bolsa

[English](README.md) · **Português** · [Site no ar](https://gabrielricardo1.github.io/olist-storytelling/)

[![tests](https://github.com/GabrielRicardo1/olist-storytelling/actions/workflows/tests.yml/badge.svg)](https://github.com/GabrielRicardo1/olist-storytelling/actions/workflows/tests.yml)

Projeto de análise de dados em duas partes sobre o e-commerce brasileiro.

1. **A operação.** Cerca de 97 mil pedidos do marketplace Olist, de janeiro de 2017 a agosto de 2018: vendas, entregas, pagamentos, satisfação e métricas de marketing, contados para a área de negócio.
2. **O mercado.** O mesmo setor visto pela bolsa. São três análises:
   - as ações de e-commerce na B3 e nos EUA;
   - uma estratégia de trading com machine learning;
   - um estudo de ações com 64 papéis da B3: risco, beta, correlação, fatores, carteiras fora da amostra e VaR.

São 8 notebooks (as cenas), um site com todos os gráficos e uma apresentação de 24 slides gerada a partir dos dados.

| | |
|---|---|
| **Site** | `index.html` na raiz, publicado pelo GitHub Pages |
| **Apresentação** | [PDF](presentation/olist-storytelling.pdf) e [PowerPoint](presentation/olist-storytelling.pptx) |
| **Notebooks** | [notebooks/](notebooks/), um por cena, cada um termina com as conclusões |
| **Ferramentas** | Python: pandas, matplotlib, seaborn, scikit-learn, XGBoost, CatBoost, SHAP, scipy, yfinance e python-pptx |

![Receita mensal](figures/c1-5-linha-do-tempo.png)

## Parte 1: a operação da Olist

| Cena | Tema | Notebook |
|---|---|---|
| 1 | Evolução das vendas ao longo do tempo | [scene-1-sales-trend.ipynb](notebooks/scene-1-sales-trend.ipynb) |
| 2 | Categorias, cidades e entregas | [scene-2-grouping-summary.ipynb](notebooks/scene-2-grouping-summary.ipynb) |
| 3 | Pagamentos | [scene-3-payments.ipynb](notebooks/scene-3-payments.ipynb) |
| 4 | Satisfação dos clientes | [scene-4-satisfaction.ipynb](notebooks/scene-4-satisfaction.ipynb) |
| 5 | Métricas para o time de marketing | [scene-5-marketing.ipynb](notebooks/scene-5-marketing.ipynb) |

- De janeiro a agosto, 2018 teve 2,4x os pedidos e a receita do mesmo período de 2017. O ticket médio ficou parado em R$ 161: o crescimento veio de clientes novos, e só 3% dos clientes compraram mais de uma vez.
- Novembro de 2017 (Black Friday) foi o maior mês da série. Os pedidos já cresciam mês a mês antes dele, e em 2018 a receita ficou perto de R$ 1 milhão por mês.
- O prazo que o cliente vê na compra é 2,3x o tempo real de entrega. Só 6,7% dos pedidos chegam depois da data prometida, mas quando atrasam a nota 1 passa de 8% para 54% dos pedidos. O atraso é contado em dias de calendário: o prazo vem só com a data, então um pedido entregue à tarde no dia prometido chegou no prazo.
- As piores notas do período (nov/17, fev/18 e mar/18) coincidem com os meses de mais atraso.
- 77,5% dos clientes estão satisfeitos, acima da meta de 70%.
- Cartão de crédito responde por 74% dos pagamentos, e 67% das compras no cartão são parceladas. Em 10x a compra média é 4,3x a compra à vista.

![Atraso e nota](figures/c4-1-atraso-nota.png)

## Parte 2: o setor na bolsa

| Cena | Tema | Notebook |
|---|---|---|
| 6 | O e-commerce na bolsa: B3, EUA, juros e dólar | [scene-6-stock-market.ipynb](notebooks/scene-6-stock-market.ipynb) |
| 7 | Estratégia de trading com machine learning e backtest | [scene-7-trading-strategy.ipynb](notebooks/scene-7-trading-strategy.ipynb) |
| 8 | Ações na B3: risco, fatores, carteiras e VaR | [scene-8-equities.ipynb](notebooks/scene-8-equities.ipynb) |

### Ações de e-commerce (cena 6)

- O arquivo oficial da B3 (COTAHIST) traz preços sem ajuste: o desdobramento de 8 para 1 da MGLU3 em 2017 aparece como uma queda de 87%.
- Entre jan/2017 e ago/2018 a receita da Olist cresceu 7,3x e a ação da Magazine Luiza, 8,1x. A correlação nos níveis vai de 0,60 a 0,89 (S&P 500), mas some nas variações mensais.
- De 2012 a 2026, em reais, Amazon subiu 8.592% e Mercado Livre 5.724%. Casas Bahia e Americanas perderam 99%.

### Trading com machine learning (cena 7)

Segue o roteiro do notebook [Building an Asset Trading Strategy](https://www.kaggle.com/code/shtrausslearning/building-an-asset-trading-strategy), do Kaggle, com MGLU3 no lugar do bitcoin.

- O XGBoost acerta 88% do sinal de cruzamento de médias, como no original. Só que repetir o sinal de ontem acerta 97%: o alvo é feito com os mesmos dados das variáveis.
- Prevendo a direção do preço em 5 pregões, o melhor modelo fica dentro da margem de erro de um chute fixo. A margem trata cada dia do teste como independente, mas os alvos de 5 pregões se sobrepõem, então a margem real é mais larga e o empate só se reforça.
- No backtest de 2016 a 2026 com custos, seguir a tendência limitou a queda máxima da MGLU3 a 74%, contra 98% de ficar comprado. Em Mercado Livre, Amazon e S&P 500, ficar comprado foi melhor.

![Backtest](figures/c7-10-backtest.png)

### Ações na B3 (cena 8)

- De 2014 a 2026, o BOVA11 rendeu 11,0% ao ano, menos de um ponto acima do CDI (10,1%), com 24% de volatilidade.
- O Ibovespa teve 16 dias além de 4 desvios padrão; uma curva normal preveria 0,2. Os piores foram em março de 2020 e em 26/10/2026, primeiro pregão depois do segundo turno da eleição.
- Beta alto não pagou mais: o terço de ações com beta mais baixo teve Sharpe mediano de 0,20, contra 0,10 do terço mais alto.
- Empresas domésticas e exportadoras de commodities formam dois blocos que pouco se correlacionam.
- Momento foi o único fator com retorno positivo (7,9% ao ano no longo-curto), mas com t de 1,3.
- Com rebalanceamento mensal fora da amostra e custos, todas as regras de carteira bateram o BOVA11, com Sharpe de 0,23 a 0,54 contra 0,16. O Sharpe usa a média aritmética dos retornos diários acima do CDI, anualizada, que fica acima do retorno composto de 11,0% ao ano; por isso o 0,16 não sai direto da conta com 11,0%, 10,1% e 24%. A mínima variância teve a menor queda (-35% contra -47%) sem precisar prever retorno. O universo usa os tickers de hoje e deixa de fora as empresas que saíram da bolsa; esse viés de sobrevivência deixa as regras melhores do que teriam sido, principalmente as que compram as vencedoras do passado.
- No backtest do VaR de 99% do Ibovespa, só o método histórico (janela de 500 pregões) passou no teste de Kupiec. O [Lastro](https://github.com/GabrielRicardo1/lastro) chega a outro resultado (histórico simples reprovado em cerca de 70% das ações) porque testa outra coisa: ações individuais, janela de 250 pregões e simulação histórica filtrada (FHS), que não entra aqui. Um índice diversificado com janela mais longa é mais fácil para o VaR histórico simples do que uma ação sozinha.

![Carteiras](figures/c8-8-carteiras.png)

Nada aqui é recomendação de investimento.

## Como rodar

```bash
python -m venv .venv
.venv\Scripts\activate           # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt -c constraints.txt   # constraints.txt: as versões da última execução

python reproduce.py              # roda as 8 cenas em ordem e monta a apresentação
python reproduce.py 6 7 8        # só as cenas de mercado (não precisam do dataset da Olist)
python reproduce.py --en         # cópias em inglês dos gráficos em figures/en/ (os notebooks não mudam)
```

Os notebooks também podem ser abertos um a um no Jupyter, a partir da pasta `notebooks/`. Cada notebook salva seus gráficos em `figures/`.

`presentation/export.ps1` exporta o PDF e as imagens dos slides usadas no site (precisa do PowerPoint no Windows). Para ver o site localmente, abra `index.html` no navegador. No GitHub Pages, publique a partir da branch `main`, pasta raiz.

O site também está em inglês: o seletor PT-BR | EN no menu troca o idioma e guarda a escolha no navegador. Os textos ficam em `site/i18n/` e `node --test site/*.test.mjs` confere as duas versões. Os gráficos acompanham: `python reproduce.py --en` roda os notebooks com `OLIST_FIG_LANG=en`, e `notebooks/figure_lang.py` traduz cada texto do gráfico com `notebooks/figures_en.json` e grava em `figures/en/`, com números no formato inglês. Os slides continuam em português.

## Dados

### Olist (cenas 1 a 5)

`dataset1.csv` é uma versão já unificada do [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (licença CC BY-NC-SA 4.0), com pedidos, itens, pagamentos, avaliações, produtos e clientes na mesma tabela. `dataset2.csv` tem só os pagamentos, uma linha por pagamento. Os arquivos não estão no repositório (71 MB); para rodar, coloque os dois em `data/`.

Cada linha do `dataset1.csv` é uma combinação de pedido, item e pagamento: são 116 mil linhas para 97 mil pedidos. Somar `payment_value` direto dá R$ 20,2 milhões, quando a receita real é R$ 15,6 milhões. Nos notebooks:

- pedidos são contados por `order_id` único;
- a receita é somada depois de tirar as repetições de `order_id` + `payment_sequential`;
- a receita por categoria vem dos itens (preço + frete), sem repetição de `order_id` + `order_item_id`;
- cada pedido conta uma vez nas avaliações;
- a série usa os meses completos, de jan/2017 a ago/2018, sem pedidos cancelados ou indisponíveis.

Esses cuidados mudam vários resultados em relação ao material do curso de origem, e os notebooks explicam cada caso.

### Mercado (cenas 6 a 8)

Baixados na primeira execução por `notebooks/market.py` e guardados em `data/market/`:

- **B3:** arquivos anuais da série histórica oficial (COTAHIST), lidos no layout de posições fixas da B3. Preços sem ajuste por proventos ou desdobramentos.
- **Yahoo Finance** (via `yfinance`): preços ajustados de 2012 a nov/2026. Nas cenas 6 e 7: MGLU3, BHIA3, AMER3, Ibovespa, Amazon, Mercado Livre, eBay, S&P 500 e bitcoin. Na cena 8: 64 ações da B3 em 10 setores e o BOVA11 (lista em `market.B3_UNIVERSE`).
- **Banco Central** (API SGS): CDI diário (série 12) e dólar PTAX (série 1).

Cuidados com esses dados, explicados nos notebooks:

- o COTAHIST não ajusta desdobramentos e grupamentos;
- três retornos diários do Yahoo com erro de ajuste foram conferidos contra a B3 e retirados (UGPA3, AMER3 e JBSS32);
- o universo usa os códigos atuais (AXIA3, MOTV3, EMBJ3, MBRF3 e AZZA3 guardam o histórico dos códigos antigos). Empresas que saíram da bolsa ficaram de fora, o que gera viés de sobrevivência.

## Estrutura

```
olist-storytelling/
├── index.html                  site com todos os gráficos
├── reproduce.py                roda os notebooks e monta a apresentação
├── requirements.txt
├── requirements-ci.txt         só o que os testes usam
├── constraints.txt             versões dos pacotes na última execução dos notebooks
├── site/                       css, js e fontes do site (Newsreader e Geist)
├── notebooks/
│   ├── scene-1 ... scene-5     parte 1: operação da Olist
│   ├── scene-6 ... scene-8     parte 2: mercado financeiro
│   ├── prep.py                 leitura dos dados da Olist e tabelas sem repetição
│   ├── style.py                cores e funções de gráfico da parte 1
│   ├── market.py               coleta de dados da B3, Yahoo Finance e Banco Central, métricas de carteira
│   ├── market_style.py         tema escuro dos gráficos de mercado
│   └── figure_lang.py          cópias em inglês dos gráficos (figures/en/), com figures_en.json
├── figures/                    gráficos exportados pelos notebooks (c1-* a c8-*); en/ tem as cópias em inglês
├── presentation/
│   ├── build_slides.py         monta o .pptx a partir dos dados
│   ├── export.ps1              exporta PDF e imagens dos slides (precisa do PowerPoint)
│   ├── slides/                 imagens dos slides usadas no site
│   └── olist-storytelling.pptx / .pdf
├── tests/                      testes da preparação dos dados com uma amostra sintética
└── data/                       datasets da Olist e cache de mercado (fora do git)
```

## Gráficos

O título de cada gráfico diz a conclusão e o subtítulo diz o que está sendo medido. Uma cor de destaque, o resto em cinza, rótulos direto nos dados e nada de eixo duplo. Alguns gráficos do curso (pizza com 24 fatias, sunburst, funil de categorias) foram trocados por barras, painéis pequenos e mapa de calor, e a cena 5 mostra a comparação. A parte de mercado usa um tema escuro próprio, com verde e vermelho reservados para alta e queda.
