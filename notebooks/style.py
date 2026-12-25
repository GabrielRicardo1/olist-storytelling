"""Visual style and number formatting used across the project notebooks."""
import os
from pathlib import Path

import matplotlib.pyplot as plt

BLUE = '#257de0'
LIGHT_BLUE = '#9cc3f0'
ORANGE = '#f47230'
GRAY = '#c4c4c4'
TEXT = '#191919'
TEXT_2 = '#666666'

GREEN = '#00b894'
YELLOW = '#f2a600'

YEAR_COLOR = {2016: GRAY, 2017: LIGHT_BLUE, 2018: BLUE}
PAYMENT_COLOR = {'Cartão de crédito': BLUE, 'Boleto': ORANGE, 'Voucher': GREEN, 'Cartão de débito': YELLOW}
MONTHS = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
WEEKDAYS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']

FIGURES = Path('../figures')


def apply_style():
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({
        'figure.figsize': (12, 5), 'figure.dpi': 110,
        'savefig.dpi': 150, 'savefig.bbox': 'tight',
        'font.size': 11,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
        'axes.edgecolor': GRAY, 'axes.labelcolor': TEXT_2,
        'axes.titlesize': 15, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left',
        'axes.titlecolor': TEXT,
        'axes.grid': True, 'axes.grid.axis': 'y', 'axes.axisbelow': True,
        'grid.color': '#ececec', 'grid.linewidth': 0.8,
        'xtick.color': TEXT_2, 'ytick.color': TEXT_2,
        'legend.frameon': False,
    })


def brl(v, _=None):
    if abs(v) >= 1e6:
        return f'R$ {v / 1e6:.1f} mi'.replace('.', ',')
    if abs(v) >= 1e3:
        return f'R$ {v / 1e3:.0f} mil'
    if 0 < abs(v) < 1:
        return f'R$ {v:.2f}'.replace('.', ',')
    return f'R$ {v:.0f}'


def pct(v, digits=0):
    return f'{v:.{digits}%}'.replace('.', ',')


def dec(v, digits=1):
    return f'{v:.{digits}f}'.replace('.', ',')


def thousands(v):
    return f'{v:,.0f}'.replace(',', '.')


def title(ax, text, subtitle=None):
    # two "R$" in the same string are parsed as math text by matplotlib
    ax.set_title(text.replace('$', r'\$'), pad=30 if subtitle else 12)
    if subtitle:
        ax.text(0, 1.03, subtitle.replace('$', r'\$'), transform=ax.transAxes, color=TEXT_2, fontsize=11)


def label_bars(ax, fmt=thousands, horizontal=False, bars=None, size=10):
    for b in bars if bars is not None else ax.patches:
        if horizontal:
            v = b.get_width()
            ax.annotate(fmt(v), (v, b.get_y() + b.get_height() / 2), xytext=(4, 0),
                        textcoords='offset points', va='center', color=TEXT, fontsize=size)
        else:
            v = b.get_height()
            ax.annotate(fmt(v), (b.get_x() + b.get_width() / 2, v), xytext=(0, 3),
                        textcoords='offset points', ha='center', color=TEXT, fontsize=size)


def clear_axis(ax, axis='y'):
    ax.grid(False)
    if axis == 'y':
        ax.set_yticks([])
    else:
        ax.set_xticks([])
        ax.spines['bottom'].set_visible(False)


def hbar_ranking(ax, series, highlight=(), color=BLUE, fmt=thousands, reference=None, reference_label=''):
    """Ranking as horizontal bars, largest on top, with highlighted bars and an optional reference line."""
    s = series.iloc[::-1]
    ax.barh(s.index, s.values, color=[color if i in highlight else GRAY for i in s.index], height=0.72)
    label_bars(ax, fmt, horizontal=True)
    ax.grid(False)
    ax.set_xticks([])
    ax.spines['bottom'].set_visible(False)
    ax.tick_params(axis='y', length=0)
    ax.set_ylim(-0.6, len(s) - 0.4)
    ax.set_xlim(0, max(s.max(), reference or 0) * 1.15)
    if reference is not None:
        ax.axvline(reference, color=TEXT_2, lw=1, ls='--')
        ax.text(reference, -0.75, reference_label, color=TEXT_2, fontsize=10, ha='center', va='top')


def save(fig, name):
    if os.environ.get('OLIST_FIG_LANG') == 'en':  # English copy for the site, see figure_lang.py
        from figure_lang import save_english
        save_english(fig, FIGURES / 'en' / f'{name}.png')
    else:
        fig.savefig(FIGURES / f'{name}.png')
