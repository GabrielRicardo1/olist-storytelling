"""Market data collection, cached in data/market/.

- B3: COTAHIST files from the official historical series (prices not adjusted for corporate actions)
- Yahoo Finance (yfinance): B3 and US stocks with adjusted prices
- Banco Central (SGS): CDI and the US dollar exchange rate
"""
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path('../data/market')
HEADERS = {'User-Agent': 'Mozilla/5.0'}


def _download(url, timeout=120):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------------ B3

# field positions in the COTAHIST layout (record type 01), counting from 1.
# Column names stay in Portuguese: they are stored in the cache files and used by the notebooks.
_FIELDS = {
    'data': (3, 10), 'codbdi': (11, 12), 'ticker': (13, 24), 'tpmerc': (25, 27),
    'abertura': (57, 69), 'maxima': (70, 82), 'minima': (83, 95), 'fechamento': (109, 121),
    'negocios': (148, 152), 'quantidade': (153, 170), 'volume': (171, 188), 'fatcot': (211, 217),
}


def cotahist(year):
    """Daily quotes for the cash market (round lots) for one year, straight from B3."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache = DATA_DIR / f'cotahist_{year}.csv'
    if cache.exists():
        return pd.read_csv(cache, parse_dates=['data'])

    raw = _download(f'https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{year}.ZIP', timeout=300)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        lines = z.read(z.namelist()[0]).decode('latin-1').splitlines()

    records = []
    for line in lines:
        if not line.startswith('01'):
            continue
        r = {k: line[a - 1:b].strip() for k, (a, b) in _FIELDS.items()}
        if r['codbdi'] != '02' or r['tpmerc'] != '010':  # round lot, cash market
            continue
        records.append(r)

    df = pd.DataFrame(records)
    df['data'] = pd.to_datetime(df['data'], format='%Y%m%d')
    factor = df['fatcot'].astype(int)
    for c in ['abertura', 'maxima', 'minima', 'fechamento']:
        df[c] = df[c].astype(int) / 100 / factor
    for c in ['negocios', 'quantidade']:
        df[c] = df[c].astype(int)
    df['volume'] = df['volume'].astype(int) / 100
    df = df.drop(columns=['codbdi', 'tpmerc', 'fatcot'])
    df.to_csv(cache, index=False)
    return df


def b3(tickers, years):
    """Daily close (unadjusted) for the given tickers and years, one column per ticker."""
    base = pd.concat([cotahist(y) for y in years])
    base = base[base['ticker'].isin(tickers)]
    return base.pivot_table(index='data', columns='ticker', values='fechamento').sort_index()


# ------------------------------------------------------------------ Yahoo Finance

def yahoo(tickers, start, end, name='prices', skip_missing=False):
    """Adjusted daily OHLCV. Returns a DataFrame with MultiIndex columns (field, ticker).

    skip_missing: ignore tickers with no data (useful for large universes) instead of stopping.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache = DATA_DIR / f'yahoo_{name}.csv'
    if cache.exists():
        return pd.read_csv(cache, header=[0, 1], index_col=0, parse_dates=True)

    import time
    import yfinance as yf
    parts = {}
    for t in tickers:  # one at a time: parallel downloads lock the yfinance cache
        for attempt in range(3):
            d = yf.download(t, start=start, end=end, auto_adjust=True, progress=False, threads=False)
            if len(d):
                break
            time.sleep(3)
        if d.empty:
            if skip_missing:
                print(f'no data for {t}, skipped')
                continue
            raise RuntimeError(f'no data for {t}')
        d.columns = d.columns.get_level_values(0) if isinstance(d.columns, pd.MultiIndex) else d.columns
        parts[t] = d
    df = pd.concat(parts, axis=1).swaplevel(axis=1).sort_index(axis=1)
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df.to_csv(cache)
    return df


# ------------------------------------------------------------------ Banco Central

# series keys are also the cache file names and the names of the returned series
SGS = {'cdi': 12, 'dolar': 1, 'selic_meta': 432}


def sgs(series, start, end):
    """A series from the Banco Central SGS API. The API caps daily series at 10 years per request."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache = DATA_DIR / f'sgs_{series}.csv'
    if cache.exists():
        return pd.read_csv(cache, index_col=0, parse_dates=True)[series]

    code = SGS[series]
    parts = []
    first, end = pd.Timestamp(start), pd.Timestamp(end)
    while first <= end:
        last = min(first + pd.DateOffset(years=9), end)
        url = (f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json'
               f'&dataInicial={first:%d/%m/%Y}&dataFinal={last:%d/%m/%Y}')
        parts += json.loads(_download(url))
        first = last + pd.Timedelta(days=1)

    s = pd.DataFrame(parts)
    s = pd.Series(s['valor'].astype(float).values, index=pd.to_datetime(s['data'], dayfirst=True), name=series)
    s = s[~s.index.duplicated()].sort_index()
    s.to_frame().to_csv(cache)
    return s


# ------------------------------------------------------------------ portfolio metrics

def metrics(returns, rf=None, periods=252):
    """Annualized metrics for a series of daily returns. rf: daily return of the risk-free asset.

    The labels stay in Portuguese because they appear in the notebook tables.
    """
    r = returns.dropna()
    total = (1 + r).prod() - 1
    years = len(r) / periods
    cagr = (1 + total) ** (1 / years) - 1 if years > 0 else np.nan
    vol = r.std() * np.sqrt(periods)
    excess = r - (rf.reindex(r.index).fillna(0) if rf is not None else 0)
    sharpe = excess.mean() / r.std() * np.sqrt(periods) if r.std() > 0 else np.nan
    curve = (1 + r).cumprod()
    dd = (curve / curve.cummax() - 1).min()
    return pd.Series({'retorno total': total, 'retorno anual': cagr, 'volatilidade': vol,
                      'sharpe': sharpe, 'queda máxima': dd})


def drawdown(returns):
    curve = (1 + returns.fillna(0)).cumprod()
    return curve / curve.cummax() - 1


# ------------------------------------------------------------------ assets used in the project

START, END = '2012-01-01', '2026-12-01'
ASSETS = {
    'MGLU3.SA': 'MGLU3', 'BHIA3.SA': 'BHIA3', 'AMER3.SA': 'AMER3', '^BVSP': 'Ibovespa',
    'AMZN': 'AMZN', 'MELI': 'MELI', 'EBAY': 'EBAY', '^GSPC': 'S&P 500', 'BTC-USD': 'BTC',
}
IN_USD = ['AMZN', 'MELI', 'EBAY', 'S&P 500', 'BTC']


def prices(field='Close'):
    """One field (Close, Open, High, Low, Volume) for every asset, with short names as columns."""
    df = yahoo(list(ASSETS), START, END, 'daily')[field]
    return df.rename(columns=ASSETS)[list(ASSETS.values())]


def ohlcv(name):
    """Daily OHLCV for one asset by its short name (e.g. 'MGLU3'), without empty days."""
    ticker = {v: k for k, v in ASSETS.items()}[name]
    df = yahoo(list(ASSETS), START, END, 'daily')
    out = pd.DataFrame({c: df[c][ticker] for c in ['Open', 'High', 'Low', 'Close', 'Volume']})
    return out.dropna(subset=['Close'])


def daily_cdi():
    """Daily CDI return (as a fraction), on business days."""
    return sgs('cdi', START, END) / 100


# ------------------------------------------------------------------ B3 stock universe (scene 8)

# liquid stocks with history since 2012, under their current tickers (Yahoo keeps the history under the new
# ticker: AXIA3 was ELET3, MOTV3 was CCRO3, EMBJ3 was EMBR3, MBRF3 was MRFG3, AZZA3 was ARZZ3, JBSS32 is the
# JBS BDR). Companies that collapsed (AMER3, BHIA3, USIM5) are included to reduce survivorship bias, but the
# ones that delisted (BRF, Gol, Odontoprev, Santos Brasil) are left out because Yahoo no longer has their series.
# Sector names stay in Portuguese because they are chart labels.
B3_UNIVERSE = {
    'Financeiro': ['ITUB4', 'BBDC4', 'BBAS3', 'SANB11', 'ITSA4', 'B3SA3', 'BBSE3'],
    'Commodities': ['PETR4', 'VALE3', 'SUZB3', 'KLBN11', 'GGBR4', 'GOAU4', 'CSNA3', 'USIM5', 'BRAP4', 'BRKM5', 'PRIO3'],
    'Energia e saneamento': ['AXIA3', 'CMIG4', 'CPLE3', 'SBSP3', 'EQTL3', 'EGIE3', 'TAEE11', 'ENGI11', 'CPFE3'],
    'Consumo e varejo': ['ABEV3', 'LREN3', 'MGLU3', 'RADL3', 'AMER3', 'BHIA3', 'NATU3', 'AZZA3', 'GRND3'],
    'Saúde': ['HYPE3', 'FLRY3'],
    'Indústria e transporte': ['WEGE3', 'EMBJ3', 'RENT3', 'RAPT4', 'TUPY3', 'POMO4', 'ECOR3', 'MOTV3'],
    'Alimentos': ['JBSS32', 'BEEF3', 'MBRF3', 'SLCE3', 'SMTO3'],
    'Imobiliário e shoppings': ['CYRE3', 'MRVE3', 'EZTC3', 'MULT3', 'IGTI11'],
    'Tecnologia e telecom': ['TOTS3', 'VIVT3', 'TIMS3', 'LWSA3'],
    'Combustíveis e logística': ['UGPA3', 'CSAN3', 'VBBR3', 'RAIL3'],
}
DELISTED = ['BRFS3', 'GOLL4', 'ODPV3', 'STBP3']
SECTOR = {t: s for s, ts in B3_UNIVERSE.items() for t in ts}


def universe(field='Close'):
    """One field for every stock in the universe, with the ticker (without .SA) as columns."""
    df = yahoo([f'{t}.SA' for t in SECTOR] + ['BOVA11.SA'], START, END, 'b3_universe', skip_missing=True)[field]
    df.columns = [c.replace('.SA', '') for c in df.columns]
    return df
