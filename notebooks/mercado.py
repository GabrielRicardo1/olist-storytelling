"""Coleta de dados de mercado, com cache em dados/mercado/.

- B3: arquivos COTAHIST da série histórica oficial (preços sem ajuste de proventos)
- Yahoo Finance (yfinance): ações da B3 e dos EUA com preços ajustados
- Banco Central (SGS): CDI e dólar
"""
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

DADOS = Path('../dados/mercado')
CABECALHO = {'User-Agent': 'Mozilla/5.0'}


def _baixar(url, timeout=120):
    req = urllib.request.Request(url, headers=CABECALHO)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------------ B3

# posições do layout do COTAHIST (registro tipo 01), contando a partir de 1
_CAMPOS = {
    'data': (3, 10), 'codbdi': (11, 12), 'ticker': (13, 24), 'tpmerc': (25, 27),
    'abertura': (57, 69), 'maxima': (70, 82), 'minima': (83, 95), 'fechamento': (109, 121),
    'negocios': (148, 152), 'quantidade': (153, 170), 'volume': (171, 188), 'fatcot': (211, 217),
}


def cotahist(ano):
    """Cotações diárias do mercado à vista (lote padrão) de um ano, direto da B3."""
    DADOS.mkdir(parents=True, exist_ok=True)
    cache = DADOS / f'cotahist_{ano}.csv'
    if cache.exists():
        return pd.read_csv(cache, parse_dates=['data'])

    bruto = _baixar(f'https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP', timeout=300)
    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        linhas = z.read(z.namelist()[0]).decode('latin-1').splitlines()

    registros = []
    for l in linhas:
        if not l.startswith('01'):
            continue
        r = {k: l[a - 1:b].strip() for k, (a, b) in _CAMPOS.items()}
        if r['codbdi'] != '02' or r['tpmerc'] != '010':  # lote padrão, mercado à vista
            continue
        registros.append(r)

    df = pd.DataFrame(registros)
    df['data'] = pd.to_datetime(df['data'], format='%Y%m%d')
    fator = df['fatcot'].astype(int)
    for c in ['abertura', 'maxima', 'minima', 'fechamento']:
        df[c] = df[c].astype(int) / 100 / fator
    for c in ['negocios', 'quantidade']:
        df[c] = df[c].astype(int)
    df['volume'] = df['volume'].astype(int) / 100
    df = df.drop(columns=['codbdi', 'tpmerc', 'fatcot'])
    df.to_csv(cache, index=False)
    return df


def b3(tickers, anos):
    """Fechamento diário (sem ajuste) dos tickers nos anos pedidos, em colunas."""
    base = pd.concat([cotahist(a) for a in anos])
    base = base[base['ticker'].isin(tickers)]
    return base.pivot_table(index='data', columns='ticker', values='fechamento').sort_index()


# ------------------------------------------------------------------ Yahoo Finance

def yahoo(tickers, inicio, fim, nome='precos', pular_falhas=False):
    """OHLCV diário ajustado. Retorna um DataFrame com MultiIndex de colunas (campo, ticker).

    pular_falhas: ignora tickers sem dados (útil para universos grandes) em vez de parar.
    """
    DADOS.mkdir(parents=True, exist_ok=True)
    cache = DADOS / f'yahoo_{nome}.csv'
    if cache.exists():
        return pd.read_csv(cache, header=[0, 1], index_col=0, parse_dates=True)

    import time
    import yfinance as yf
    partes = {}
    for t in tickers:  # um por vez: o download em paralelo trava o cache do yfinance
        for tentativa in range(3):
            d = yf.download(t, start=inicio, end=fim, auto_adjust=True, progress=False, threads=False)
            if len(d):
                break
            time.sleep(3)
        if d.empty:
            if pular_falhas:
                print(f'sem dados para {t}, ignorado')
                continue
            raise RuntimeError(f'sem dados para {t}')
        d.columns = d.columns.get_level_values(0) if isinstance(d.columns, pd.MultiIndex) else d.columns
        partes[t] = d
    df = pd.concat(partes, axis=1).swaplevel(axis=1).sort_index(axis=1)
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df.to_csv(cache)
    return df


# ------------------------------------------------------------------ Banco Central

SGS = {'cdi': 12, 'dolar': 1, 'selic_meta': 432}


def sgs(serie, inicio, fim):
    """Série do SGS do Banco Central. A API limita séries diárias a 10 anos por consulta."""
    DADOS.mkdir(parents=True, exist_ok=True)
    cache = DADOS / f'sgs_{serie}.csv'
    if cache.exists():
        return pd.read_csv(cache, index_col=0, parse_dates=True)[serie]

    codigo = SGS[serie]
    partes = []
    ini, fim = pd.Timestamp(inicio), pd.Timestamp(fim)
    while ini <= fim:
        ate = min(ini + pd.DateOffset(years=9), fim)
        url = (f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json'
               f'&dataInicial={ini:%d/%m/%Y}&dataFinal={ate:%d/%m/%Y}')
        partes += json.loads(_baixar(url))
        ini = ate + pd.Timedelta(days=1)

    s = pd.DataFrame(partes)
    s = pd.Series(s['valor'].astype(float).values, index=pd.to_datetime(s['data'], dayfirst=True), name=serie)
    s = s[~s.index.duplicated()].sort_index()
    s.to_frame().to_csv(cache)
    return s


# ------------------------------------------------------------------ métricas de carteira

def metricas(retornos, rf=None, periodos=252):
    """Métricas anuais de uma série de retornos diários. rf: retorno diário do ativo livre de risco."""
    r = retornos.dropna()
    acumulado = (1 + r).prod() - 1
    anos = len(r) / periodos
    cagr = (1 + acumulado) ** (1 / anos) - 1 if anos > 0 else np.nan
    vol = r.std() * np.sqrt(periodos)
    excesso = r - (rf.reindex(r.index).fillna(0) if rf is not None else 0)
    sharpe = excesso.mean() / r.std() * np.sqrt(periodos) if r.std() > 0 else np.nan
    curva = (1 + r).cumprod()
    dd = (curva / curva.cummax() - 1).min()
    return pd.Series({'retorno total': acumulado, 'retorno anual': cagr, 'volatilidade': vol,
                      'sharpe': sharpe, 'queda máxima': dd})


def drawdown(retornos):
    curva = (1 + retornos.fillna(0)).cumprod()
    return curva / curva.cummax() - 1


# ------------------------------------------------------------------ ativos usados no projeto

INICIO, FIM = '2012-01-01', '2026-12-01'
ATIVOS = {
    'MGLU3.SA': 'MGLU3', 'BHIA3.SA': 'BHIA3', 'AMER3.SA': 'AMER3', '^BVSP': 'Ibovespa',
    'AMZN': 'AMZN', 'MELI': 'MELI', 'EBAY': 'EBAY', '^GSPC': 'S&P 500', 'BTC-USD': 'BTC',
}
EM_DOLAR = ['AMZN', 'MELI', 'EBAY', 'S&P 500', 'BTC']


def precos(campo='Close'):
    """Um campo (Close, Open, High, Low, Volume) de todos os ativos, com nomes curtos nas colunas."""
    df = yahoo(list(ATIVOS), INICIO, FIM, 'diario')[campo]
    return df.rename(columns=ATIVOS)[list(ATIVOS.values())]


def ohlcv(nome):
    """OHLCV diário de um ativo pelo nome curto (ex.: 'MGLU3'), sem dias vazios."""
    ticker = {v: k for k, v in ATIVOS.items()}[nome]
    df = yahoo(list(ATIVOS), INICIO, FIM, 'diario')
    out = pd.DataFrame({c: df[c][ticker] for c in ['Open', 'High', 'Low', 'Close', 'Volume']})
    return out.dropna(subset=['Close'])


def cdi_diario():
    """Retorno diário do CDI (fração), em dias úteis."""
    return sgs('cdi', INICIO, FIM) / 100


# ------------------------------------------------------------------ universo de ações da B3 (cena 8)

# ações líquidas com histórico desde 2012, pelos códigos atuais (o Yahoo guarda o histórico no código novo:
# AXIA3 era ELET3, MOTV3 era CCRO3, EMBJ3 era EMBR3, MBRF3 era MRFG3, AZZA3 era ARZZ3, JBSS32 é o BDR da JBS).
# Inclui empresas que despencaram (AMER3, BHIA3, USIM5) para reduzir o viés de sobrevivência, mas as que
# saíram da bolsa (BRF, Gol, Odontoprev, Santos Brasil) ficam de fora porque não há mais série no Yahoo.
UNIVERSO_B3 = {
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
FORA_DA_BOLSA = ['BRFS3', 'GOLL4', 'ODPV3', 'STBP3']
SETOR = {t: s for s, ts in UNIVERSO_B3.items() for t in ts}


def universo(campo='Close'):
    """Um campo de todas as ações do universo, com o código sem .SA nas colunas."""
    df = yahoo([f'{t}.SA' for t in SETOR] + ['BOVA11.SA'], INICIO, FIM, 'universo_b3', pular_falhas=True)[campo]
    df.columns = [c.replace('.SA', '') for c in df.columns]
    return df
