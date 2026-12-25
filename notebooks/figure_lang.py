"""English copies of the charts, for the English version of the site.

The notebooks draw every chart in Portuguese. When the environment variable OLIST_FIG_LANG is "en"
(`python reproduce.py --en`), save() in style.py and market_style.py calls save_english() instead: each text
in the figure goes through translate() and the chart is written to figures/en/ with the same name.

translate() swaps numbers, month and weekday abbreviations for placeholders, looks the rest of the sentence up in
figures_en.json and puts the values back in English format (7.316 -> 7,316 and 4,26 -> 4.26). Texts that are not
in the dictionary stay in Portuguese and are listed in figures/en/missing.txt, so a new chart shows up there.
"""
import json
import re
from pathlib import Path

import matplotlib.ticker as mtick
from matplotlib.text import Text

HERE = Path(__file__).resolve().parent
DICTIONARY = json.loads((HERE / 'figures_en.json').read_text(encoding='utf-8'))

MONTHS = dict(zip(['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'],
                  ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']))
WEEKDAYS = dict(zip(['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom'], ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']))

# 7.316 | 4,26 | 12 (a digit glued to a letter before it, as in MGLU3 or c4, is not a number)
NUMBER = re.compile(r'(?<![\w.,])(\d{1,3}(?:\.\d{3})+(?!\d)|\d+)(,\d+)?(?!\d)')
MONTH = re.compile(r'(?<![\w])(' + '|'.join(MONTHS) + r')(?![\w])', re.I)
WEEKDAY = re.compile(r'(?<![\w])(' + '|'.join(WEEKDAYS) + r')(?![\w])', re.I)
SLOT = re.compile(r'\{([nmw])(\d+)\}')
# abbreviations too short to be caught as missing words
ABBREVIATIONS = {' a.a.': ' a year'}
# 26/10/2026 is ambiguous in English: written as 2026-10-26
DATE = re.compile(r'(?<!\d)(\d{2})/(\d{2})/(\d{4})(?!\d)')

missing = set()


def _same_case(word, model):
    # English capitalizes month and weekday names even where Portuguese writes them in lowercase
    return word.upper() if model.isupper() else word.capitalize()


def _english_number(integer, decimals):
    value = integer.replace('.', '')
    if '.' in integer:  # it had thousands separators in Portuguese, so it keeps them in English
        value = f'{int(value):,}'
    return value + ('.' + decimals[1:] if decimals else '')


def template(text):
    """Portuguese text -> (template with {n0}, {m0}, {w0} slots, values in English)."""
    values = {'n': [], 'm': [], 'w': []}

    def number(m):
        values['n'].append(_english_number(m.group(1), m.group(2)))
        return '{n%d}' % (len(values['n']) - 1)

    def word(kind, table):
        def sub(m):
            values[kind].append(_same_case(table[m.group(1).lower()], m.group(1)))
            return '{%s%d}' % (kind, len(values[kind]) - 1)
        return sub

    t = NUMBER.sub(number, text)
    t = MONTH.sub(word('m', MONTHS), t)
    t = WEEKDAY.sub(word('w', WEEKDAYS), t)
    return t, values


def translate(text):
    text = '' if text is None else str(text)
    if not text or not text.strip() or '\\mathdefault' in text:
        return text
    t, values = template(DATE.sub(r'\3-\2-\1', text))
    english = DICTIONARY.get(t)
    if english is None:
        english = t
        if re.search(r'[A-Za-zÀ-ú]{2,}', SLOT.sub('', t).replace('R\\$', '')):
            missing.add(t)
    english = SLOT.sub(lambda m: values[m.group(1)][int(m.group(2))], english)
    for pt, en in ABBREVIATIONS.items():
        english = english.replace(pt, en)
    return english


class _English(mtick.Formatter):
    """Wraps a tick formatter and translates what it writes."""

    def __init__(self, inner):
        self.inner = inner

    def set_axis(self, axis):
        super().set_axis(axis)
        self.inner.set_axis(axis)

    def set_locs(self, locs):
        self.inner.set_locs(locs)

    def __call__(self, x, pos=None):
        return translate(self.inner(x, pos))

    def format_ticks(self, values):
        return [translate(s) for s in self.inner.format_ticks(values)]

    def get_offset(self):
        return translate(self.inner.get_offset())


def save_english(fig, path):
    path = Path(path)
    path.parent.mkdir(exist_ok=True)
    fig.canvas.draw()
    ticks = set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                ticks.update((id(tick.label1), id(tick.label2)))
            if not isinstance(axis.get_major_formatter(), _English):
                axis.set_major_formatter(_English(axis.get_major_formatter()))
                axis.set_minor_formatter(_English(axis.get_minor_formatter()))
    for t in fig.findobj(Text):
        if id(t) not in ticks and t.get_visible():
            t.set_text(translate(t.get_text()))
    fig.savefig(path)
    if missing:
        with open(path.parent / 'missing.txt', 'a', encoding='utf-8') as f:
            f.writelines(f'{path.stem}\t{m}\n' for m in sorted(missing))
        missing.clear()
