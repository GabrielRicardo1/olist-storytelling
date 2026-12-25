# Olist: from orders to stocks

**English** · [Português](README.pt-BR.md) · [Live site](https://gabrielricardo1.github.io/olist-storytelling/)

[![tests](https://github.com/GabrielRicardo1/olist-storytelling/actions/workflows/tests.yml/badge.svg)](https://github.com/GabrielRicardo1/olist-storytelling/actions/workflows/tests.yml)

A two-part data analysis project on Brazilian e-commerce.

1. The operation. About 97,000 orders from the Olist marketplace, from January 2017 to August 2018: sales, deliveries, payments, customer satisfaction and marketing metrics, written up for the business team.
2. The market. The same sector seen from the stock market, in three analyses:
   - e-commerce stocks on B3 (the Brazilian exchange) and in the US;
   - a machine learning trading strategy;
   - an equities study with 64 B3 stocks: risk, beta, correlation, factors, out-of-sample portfolios and VaR.

There are 8 notebooks (the scenes), a site with every chart and a 24-slide deck generated from the data. The notebooks and deck are in Portuguese; the charts have an English copy and the site has a PT-BR | EN toggle.

| | |
|---|---|
| **Site** | `index.html` at the root, published with GitHub Pages |
| **Deck** | [PDF](presentation/olist-storytelling.pdf) and [PowerPoint](presentation/olist-storytelling.pptx) |
| **Notebooks** | [notebooks/](notebooks/), one per scene, each ending with its conclusions |
| **Tools** | Python: pandas, matplotlib, seaborn, scikit-learn, XGBoost, CatBoost, SHAP, scipy, yfinance and python-pptx |

![Monthly revenue](figures/c1-5-linha-do-tempo.png)

## Part 1: Olist's operation

| Scene | Topic | Notebook |
|---|---|---|
| 1 | Sales over time | [scene-1-sales-trend.ipynb](notebooks/scene-1-sales-trend.ipynb) |
| 2 | Categories, cities and deliveries | [scene-2-grouping-summary.ipynb](notebooks/scene-2-grouping-summary.ipynb) |
| 3 | Payments | [scene-3-payments.ipynb](notebooks/scene-3-payments.ipynb) |
| 4 | Customer satisfaction | [scene-4-satisfaction.ipynb](notebooks/scene-4-satisfaction.ipynb) |
| 5 | Metrics for the marketing team | [scene-5-marketing.ipynb](notebooks/scene-5-marketing.ipynb) |

- From January to August, 2018 had 2.4x the orders and revenue of the same period in 2017. The average ticket stayed flat at R$ 161: growth came from new customers, and only 3% of customers bought more than once.
- November 2017 (Black Friday) was the biggest month in the series. Orders were already growing month after month before it, and in 2018 revenue stayed at around R$ 1 million a month.
- The delivery estimate shown at checkout is 2.3x the actual delivery time. Only 6.7% of orders arrive after the promised date, but when they do, the share of 1-star reviews goes from 8% to 54% of orders. Lateness is counted in calendar days: the estimate is a date with no time, so an order delivered in the afternoon of the promised day is on time.
- The worst review months in the period (Nov/17, Feb/18 and Mar/18) match the months with the most late deliveries.
- 77.5% of customers are satisfied, above the 70% target.
- Credit cards account for 74% of payments, and 67% of credit card purchases are paid in installments. At 10 installments, the average purchase is 4.3x the single-payment purchase.

![Delay and review score](figures/c4-1-atraso-nota.png)

## Part 2: the sector on the stock market

| Scene | Topic | Notebook |
|---|---|---|
| 6 | E-commerce on the stock market: B3, the US, interest rates and the dollar | [scene-6-stock-market.ipynb](notebooks/scene-6-stock-market.ipynb) |
| 7 | Machine learning trading strategy and backtest | [scene-7-trading-strategy.ipynb](notebooks/scene-7-trading-strategy.ipynb) |
| 8 | Equities on B3: risk, factors, portfolios and VaR | [scene-8-equities.ipynb](notebooks/scene-8-equities.ipynb) |

### E-commerce stocks (scene 6)

- B3's official file (COTAHIST) has unadjusted prices: the 8-for-1 split of MGLU3 in 2017 shows up as an 87% drop.
- Between Jan/2017 and Aug/2018, Olist's revenue grew 7.3x and Magazine Luiza's stock 8.1x. The correlation of the levels ranges from 0.60 to 0.89 (S&P 500), but it disappears in the monthly changes.
- From 2012 to 2026, in reais, Amazon rose 8,592% and Mercado Livre 5,724%. Casas Bahia and Americanas lost 99%.

### Machine learning trading (scene 7)

Follows the Kaggle notebook [Building an Asset Trading Strategy](https://www.kaggle.com/code/shtrausslearning/building-an-asset-trading-strategy), with MGLU3 in place of bitcoin.

- XGBoost gets 88% of the moving-average crossover signal right, as in the original. But repeating yesterday's signal gets 97% right: the target is built from the same data as the features.
- Predicting the price direction 5 trading days ahead, the best model falls within the margin of error of a constant guess. That margin treats each test day as independent, but the 5-day targets overlap, so the real margin is wider and the tie only gets stronger.
- In the 2016 to 2026 backtest with costs, trend following limited MGLU3's maximum drawdown to 74%, against 98% for buy and hold. In Mercado Livre, Amazon and the S&P 500, buy and hold did better.

![Backtest](figures/c7-10-backtest.png)

### Equities on B3 (scene 8)

- From 2014 to 2026, BOVA11 returned 11.0% a year, less than one point above the CDI (10.1%), with 24% volatility.
- The Ibovespa had 16 days beyond 4 standard deviations; a normal curve would predict 0.2. The worst were in March 2020 and on October 26, 2026, the first trading day after the presidential runoff.
- High beta did not pay more: the third of stocks with the lowest beta had a median Sharpe of 0.20, against 0.10 for the highest third.
- Domestic companies and commodity exporters form two blocks with little correlation between them.
- Momentum was the only factor with a positive return (7.9% a year long-short), but with a t-stat of 1.3.
- With monthly out-of-sample rebalancing and costs, every portfolio rule beat BOVA11, with Sharpe ratios of 0.23 to 0.54 against 0.16. The Sharpe ratio uses the annualized arithmetic mean of daily returns above the CDI, which sits above the 11.0% compound annual return, so 0.16 does not follow directly from 11.0%, 10.1% and 24%. Minimum variance had the smallest drawdown (-35% against -47%) without having to forecast returns. The universe uses today's tickers and leaves out companies that delisted, so this survivorship bias makes the rules look better than they would have been, especially the ones that buy past winners.
- In the 99% VaR backtest on the Ibovespa, only the historical method (500-day window) passed the Kupiec test. [Lastro](https://github.com/GabrielRicardo1/lastro) reaches a different verdict (plain historical rejected in about 70% of the stocks) because it tests something else: single stocks, a 250-day window and filtered historical simulation (FHS), which is not used here. A diversified index with a longer window is easier for plain historical VaR than a single stock.

![Portfolios](figures/c8-8-carteiras.png)

Nothing here is investment advice.

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate           # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt -c constraints.txt   # constraints.txt: the versions of the last run

python reproduce.py              # runs the 8 scenes in order and builds the deck
python reproduce.py 6 7 8        # only the market scenes (they do not need the Olist dataset)
python reproduce.py --en         # English copies of the charts in figures/en/ (the notebooks are not changed)
```

The notebooks can also be opened one at a time in Jupyter, from the `notebooks/` folder. Each notebook saves its charts to `figures/`.

`presentation/export.ps1` exports the PDF and the slide images used on the site (requires PowerPoint on Windows). To view the site locally, open `index.html` in a browser. On GitHub Pages, publish from the `main` branch, root folder.

The site is also in English: the PT-BR | EN switch in the menu changes the language and saves the choice in the browser. The texts live in `site/i18n/` and `node --test site/*.test.mjs` checks both versions. The charts switch too: `python reproduce.py --en` runs the notebooks with `OLIST_FIG_LANG=en`, and `notebooks/figure_lang.py` translates every text of each chart with `notebooks/figures_en.json` and writes it to `figures/en/` with English number formats. The slides stay in Portuguese.

## Data

### Olist (scenes 1 to 5)

`dataset1.csv` is an already merged version of the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0 license), with orders, items, payments, reviews, products and customers in a single table. `dataset2.csv` has only the payments, one row per payment. The files are not in the repository (71 MB); to run the notebooks, put both in `data/`.

Each row of `dataset1.csv` is a combination of order, item and payment: 116,000 rows for 97,000 orders. Summing `payment_value` directly gives R$ 20.2 million, while the actual revenue is R$ 15.6 million. In the notebooks:

- orders are counted by unique `order_id`;
- revenue is summed after removing duplicate `order_id` + `payment_sequential` pairs;
- revenue by category comes from the items (price + freight), without duplicate `order_id` + `order_item_id` pairs;
- each order counts once in the reviews;
- the series uses complete months, from Jan/2017 to Aug/2018, without canceled or unavailable orders.

These choices change several results compared with the original course material, and the notebooks explain each case.

### Market (scenes 6 to 8)

Downloaded on the first run by `notebooks/market.py` and cached in `data/market/`:

- B3 annual files from the official historical series (COTAHIST), read with B3's fixed-width layout. Prices are not adjusted for dividends or splits.
- Yahoo Finance (via `yfinance`) adjusted prices from 2012 to Nov/2026. In scenes 6 and 7: MGLU3, BHIA3, AMER3, Ibovespa, Amazon, Mercado Livre, eBay, S&P 500 and bitcoin. In scene 8: 64 B3 stocks in 10 sectors and BOVA11 (list in `market.B3_UNIVERSE`).
- Central Bank data (SGS API): daily CDI (series 12) and the PTAX dollar rate (series 1).

Caveats about this data, explained in the notebooks:

- COTAHIST does not adjust for splits and reverse splits;
- three daily Yahoo returns with adjustment errors were checked against B3 and removed (UGPA3, AMER3 and JBSS32);
- the universe uses current tickers (AXIA3, MOTV3, EMBJ3, MBRF3 and AZZA3 keep the history of the old tickers). Companies that delisted were left out, which creates survivorship bias.

## Structure

```
olist-storytelling/
├── index.html                  site with every chart
├── reproduce.py                runs the notebooks and builds the deck
├── requirements.txt
├── requirements-ci.txt         only what the tests need
├── constraints.txt             package versions of the last run of the notebooks
├── site/                       site css, js and fonts (Newsreader and Geist)
├── notebooks/
│   ├── scene-1 ... scene-5     part 1: Olist's operation
│   ├── scene-6 ... scene-8     part 2: financial markets
│   ├── prep.py                 loads the Olist data and builds deduplicated tables
│   ├── style.py                colors and chart helpers for part 1
│   ├── market.py               B3, Yahoo Finance and Central Bank data collection, portfolio metrics
│   ├── market_style.py         dark theme for the market charts
│   └── figure_lang.py          English copies of the charts (figures/en/), with figures_en.json
├── figures/                    charts exported by the notebooks (c1-* to c8-*); en/ has the English copies
├── presentation/
│   ├── build_slides.py         builds the .pptx from the data
│   ├── export.ps1              exports the PDF and slide images (requires PowerPoint)
│   ├── slides/                 slide images used on the site
│   └── olist-storytelling.pptx / .pdf
├── tests/                      tests of the data prep on a small synthetic sample
└── data/                       Olist datasets and market cache (not in git)
```

## Charts

Each chart's title states the conclusion and the subtitle says what is being measured. One highlight color with everything else in gray, labels directly on the data and no dual axes. Some of the course charts (a 24-slice pie, a sunburst, a category funnel) were replaced with bars, small multiples and a heatmap, and scene 5 shows the comparison. The market part uses its own dark theme, with green and red reserved for gains and losses.
