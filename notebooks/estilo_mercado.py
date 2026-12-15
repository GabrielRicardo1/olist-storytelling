"""Padrão visual dos notebooks de mercado: tema escuro, verde para alta e vermelho para queda."""
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

FUNDO = '#0d1117'
PAINEL = '#161b22'
GRADE = '#262d38'
TEXTO = '#e6edf3'
TEXTO_2 = '#8b949e'

ALTA = '#16c784'
BAIXA = '#ea3943'
OURO = '#f5b700'
CIANO = '#3fa7ff'
ROXO = '#a371f7'
NEUTRO = '#4b5563'

# cor fixa por ativo, para o mesmo ativo ter a mesma cor em todos os gráficos
COR_ATIVO = {
    'MGLU3': OURO, 'BHIA3': ROXO, 'AMER3': BAIXA, 'Ibovespa': TEXTO_2,
    'AMZN': CIANO, 'MELI': ALTA, 'EBAY': '#ff6b9d', 'S&P 500': '#c9d1d9',
    'Olist': '#ffffff', 'CDI': TEXTO_2, 'BTC': '#f7931a', 'BTOW3': ROXO, 'LAME4': BAIXA,
}

FIGURAS = Path('../figuras')


def aplicar():
    FIGURAS.mkdir(exist_ok=True)
    plt.rcParams.update({
        'figure.figsize': (12, 5), 'figure.dpi': 110,
        'savefig.dpi': 150, 'savefig.bbox': 'tight', 'savefig.facecolor': FUNDO,
        'figure.facecolor': FUNDO, 'axes.facecolor': FUNDO,
        'font.size': 11, 'text.color': TEXTO,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
        'axes.edgecolor': GRADE, 'axes.labelcolor': TEXTO_2,
        'axes.titlesize': 15, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'axes.titlecolor': TEXTO,
        'axes.grid': True, 'axes.grid.axis': 'y', 'axes.axisbelow': True,
        'grid.color': GRADE, 'grid.linewidth': 0.7,
        'xtick.color': TEXTO_2, 'ytick.color': TEXTO_2,
        'legend.frameon': False, 'legend.labelcolor': TEXTO,
        'lines.linewidth': 1.8,
    })


def pct(v, casas=0, sinal=False):
    s = f'{v:+.{casas}%}' if sinal else f'{v:.{casas}%}'
    return s.replace('.', ',')


def dec(v, casas=1):
    return f'{v:.{casas}f}'.replace('.', ',')


def reais(v, _=None):
    if abs(v) >= 1e9:
        return f'R$ {v / 1e9:.1f} bi'.replace('.', ',')
    if abs(v) >= 1e6:
        return f'R$ {v / 1e6:.1f} mi'.replace('.', ',')
    if abs(v) >= 1e3:
        return f'R$ {v / 1e3:.0f} mil'
    return f'R$ {v:.2f}'.replace('.', ',')


def titulo(ax, texto, subtitulo=None):
    ax.set_title(texto.replace('$', r'\$'), pad=30 if subtitulo else 12)
    if subtitulo:
        ax.text(0, 1.03, subtitulo.replace('$', r'\$'), transform=ax.transAxes, color=TEXTO_2, fontsize=11)


def titulo_fig(fig, texto, subtitulo=None, x=0.07, y=1.0):
    fig.suptitle(texto.replace('$', r'\$'), x=x, y=y, ha='left', va='bottom', fontsize=15,
                 fontweight='bold', color=TEXTO)
    if subtitulo:
        fig.text(x, y - 0.012, subtitulo.replace('$', r'\$'), ha='left', va='top', color=TEXTO_2, fontsize=11)


def eixo_pct(ax, eixo='y', casas=0):
    fmt = mtick.FuncFormatter(lambda v, _: pct(v, casas))
    (ax.yaxis if eixo == 'y' else ax.xaxis).set_major_formatter(fmt)


def rotulo_final(ax, serie, cor, texto=None, dx=4):
    """Escreve o nome (ou valor) no fim da linha, no lugar de legenda."""
    ax.annotate(texto if texto is not None else serie.name, (serie.index[-1], serie.iloc[-1]),
                xytext=(dx, 0), textcoords='offset points', va='center', color=cor, fontsize=10, fontweight='bold')


def salvar(fig, nome):
    fig.savefig(FIGURAS / f'{nome}.png')
