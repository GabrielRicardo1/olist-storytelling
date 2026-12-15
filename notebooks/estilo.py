"""Padrão visual e formatação usados nos notebooks do projeto."""
from pathlib import Path

import matplotlib.pyplot as plt

AZUL = '#257de0'
AZUL_CLARO = '#9cc3f0'
LARANJA = '#f47230'
CINZA = '#c4c4c4'
TEXTO = '#191919'
TEXTO_2 = '#666666'

VERDE = '#00b894'
AMARELO = '#f2a600'

COR_ANO = {2016: CINZA, 2017: AZUL_CLARO, 2018: AZUL}
COR_PAGAMENTO = {'Cartão de crédito': AZUL, 'Boleto': LARANJA, 'Voucher': VERDE, 'Cartão de débito': AMARELO}
MESES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
DIAS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']

FIGURAS = Path('../figuras')


def aplicar():
    FIGURAS.mkdir(exist_ok=True)
    plt.rcParams.update({
        'figure.figsize': (12, 5), 'figure.dpi': 110,
        'savefig.dpi': 150, 'savefig.bbox': 'tight',
        'font.size': 11,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
        'axes.edgecolor': CINZA, 'axes.labelcolor': TEXTO_2,
        'axes.titlesize': 15, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left',
        'axes.titlecolor': TEXTO,
        'axes.grid': True, 'axes.grid.axis': 'y', 'axes.axisbelow': True,
        'grid.color': '#ececec', 'grid.linewidth': 0.8,
        'xtick.color': TEXTO_2, 'ytick.color': TEXTO_2,
        'legend.frameon': False,
    })


def reais(v, _=None):
    if abs(v) >= 1e6:
        return f'R$ {v / 1e6:.1f} mi'.replace('.', ',')
    if abs(v) >= 1e3:
        return f'R$ {v / 1e3:.0f} mil'
    if 0 < abs(v) < 1:
        return f'R$ {v:.2f}'.replace('.', ',')
    return f'R$ {v:.0f}'


def pct(v, casas=0):
    return f'{v:.{casas}%}'.replace('.', ',')


def dec(v, casas=1):
    return f'{v:.{casas}f}'.replace('.', ',')


def milhar(v):
    return f'{v:,.0f}'.replace(',', '.')


def titulo(ax, texto, subtitulo=None):
    # dois "R$" no mesmo texto viram fórmula no matplotlib
    ax.set_title(texto.replace('$', r'\$'), pad=30 if subtitulo else 12)
    if subtitulo:
        ax.text(0, 1.03, subtitulo.replace('$', r'\$'), transform=ax.transAxes, color=TEXTO_2, fontsize=11)


def rotular(ax, fmt=milhar, horizontal=False, barras=None, tamanho=10):
    for b in barras if barras is not None else ax.patches:
        if horizontal:
            v = b.get_width()
            ax.annotate(fmt(v), (v, b.get_y() + b.get_height() / 2), xytext=(4, 0),
                        textcoords='offset points', va='center', color=TEXTO, fontsize=tamanho)
        else:
            v = b.get_height()
            ax.annotate(fmt(v), (b.get_x() + b.get_width() / 2, v), xytext=(0, 3),
                        textcoords='offset points', ha='center', color=TEXTO, fontsize=tamanho)


def limpar_eixo(ax, eixo='y'):
    ax.grid(False)
    if eixo == 'y':
        ax.set_yticks([])
    else:
        ax.set_xticks([])
        ax.spines['bottom'].set_visible(False)


def barras_h(ax, serie, destaque=(), cor=AZUL, fmt=milhar, referencia=None, rotulo_ref=''):
    """Ranking em barras horizontais, maior em cima, com destaque e linha de referência opcional."""
    s = serie.iloc[::-1]
    ax.barh(s.index, s.values, color=[cor if i in destaque else CINZA for i in s.index], height=0.72)
    rotular(ax, fmt, horizontal=True)
    ax.grid(False)
    ax.set_xticks([])
    ax.spines['bottom'].set_visible(False)
    ax.tick_params(axis='y', length=0)
    ax.set_ylim(-0.6, len(s) - 0.4)
    ax.set_xlim(0, max(s.max(), referencia or 0) * 1.15)
    if referencia is not None:
        ax.axvline(referencia, color=TEXTO_2, lw=1, ls='--')
        ax.text(referencia, -0.75, rotulo_ref, color=TEXTO_2, fontsize=10, ha='center', va='top')


def salvar(fig, nome):
    fig.savefig(FIGURAS / f'{nome}.png')
