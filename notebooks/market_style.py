"""Visual style for the market notebooks: dark theme, green for gains and red for losses."""
import os
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

BACKGROUND = '#0d1117'
PANEL = '#161b22'
GRID = '#262d38'
TEXT = '#e6edf3'
TEXT_2 = '#8b949e'

UP = '#16c784'
DOWN = '#ea3943'
GOLD = '#f5b700'
CYAN = '#3fa7ff'
PURPLE = '#a371f7'
NEUTRAL = '#4b5563'

# one fixed color per asset, so the same asset has the same color in every chart
ASSET_COLOR = {
    'MGLU3': GOLD, 'BHIA3': PURPLE, 'AMER3': DOWN, 'Ibovespa': TEXT_2,
    'AMZN': CYAN, 'MELI': UP, 'EBAY': '#ff6b9d', 'S&P 500': '#c9d1d9',
    'Olist': '#ffffff', 'CDI': TEXT_2, 'BTC': '#f7931a', 'BTOW3': PURPLE, 'LAME4': DOWN,
}

FIGURES = Path('../figures')


def apply_style():
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({
        'figure.figsize': (12, 5), 'figure.dpi': 110,
        'savefig.dpi': 150, 'savefig.bbox': 'tight', 'savefig.facecolor': BACKGROUND,
        'figure.facecolor': BACKGROUND, 'axes.facecolor': BACKGROUND,
        'font.size': 11, 'text.color': TEXT,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
        'axes.edgecolor': GRID, 'axes.labelcolor': TEXT_2,
        'axes.titlesize': 15, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'axes.titlecolor': TEXT,
        'axes.grid': True, 'axes.grid.axis': 'y', 'axes.axisbelow': True,
        'grid.color': GRID, 'grid.linewidth': 0.7,
        'xtick.color': TEXT_2, 'ytick.color': TEXT_2,
        'legend.frameon': False, 'legend.labelcolor': TEXT,
        'lines.linewidth': 1.8,
    })


def pct(v, digits=0, sign=False):
    s = f'{v:+.{digits}%}' if sign else f'{v:.{digits}%}'
    return s.replace('.', ',')


def dec(v, digits=1):
    return f'{v:.{digits}f}'.replace('.', ',')


def brl(v, _=None):
    if abs(v) >= 1e9:
        return f'R$ {v / 1e9:.1f} bi'.replace('.', ',')
    if abs(v) >= 1e6:
        return f'R$ {v / 1e6:.1f} mi'.replace('.', ',')
    if abs(v) >= 1e3:
        return f'R$ {v / 1e3:.0f} mil'
    return f'R$ {v:.2f}'.replace('.', ',')


def title(ax, text, subtitle=None):
    ax.set_title(text.replace('$', r'\$'), pad=30 if subtitle else 12)
    if subtitle:
        ax.text(0, 1.03, subtitle.replace('$', r'\$'), transform=ax.transAxes, color=TEXT_2, fontsize=11)


def fig_title(fig, text, subtitle=None, x=0.07, y=1.0):
    fig.suptitle(text.replace('$', r'\$'), x=x, y=y, ha='left', va='bottom', fontsize=15,
                 fontweight='bold', color=TEXT)
    if subtitle:
        fig.text(x, y - 0.012, subtitle.replace('$', r'\$'), ha='left', va='top', color=TEXT_2, fontsize=11)


def pct_axis(ax, axis='y', digits=0):
    fmt = mtick.FuncFormatter(lambda v, _: pct(v, digits))
    (ax.yaxis if axis == 'y' else ax.xaxis).set_major_formatter(fmt)


def end_label(ax, series, color, text=None, dx=4):
    """Write the name (or value) at the end of the line, in place of a legend."""
    ax.annotate(text if text is not None else series.name, (series.index[-1], series.iloc[-1]),
                xytext=(dx, 0), textcoords='offset points', va='center', color=color, fontsize=10, fontweight='bold')


def save(fig, name):
    if os.environ.get('OLIST_FIG_LANG') == 'en':  # English copy for the site, see figure_lang.py
        from figure_lang import save_english
        save_english(fig, FIGURES / 'en' / f'{name}.png')
    else:
        fig.savefig(FIGURES / f'{name}.png')
