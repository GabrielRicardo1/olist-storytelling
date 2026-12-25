"""Build the project deck from the data.

Usage: python build_slides.py   (writes olist-storytelling.pptx to this folder)
"""
import sys
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from lxml import etree  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.chart.data import CategoryChartData  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'notebooks'))
import prep  # noqa: E402

prep.DATA_DIR = HERE.parent / 'data'

BLUE = RGBColor(0x25, 0x7D, 0xE0)
LIGHT_BLUE = RGBColor(0x9C, 0xC3, 0xF0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
GRAY = RGBColor(0xC4, 0xC4, 0xC4)
TEXT = RGBColor(0x19, 0x19, 0x19)
TEXT_2 = RGBColor(0x66, 0x66, 0x66)
DARK = RGBColor(0x14, 0x23, 0x3C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = 'Calibri'

# dark theme of the market scenes (same colors as the notebooks)
M_BACKGROUND = RGBColor(0x0D, 0x11, 0x17)
M_TEXT = RGBColor(0xE6, 0xED, 0xF3)
M_TEXT_2 = RGBColor(0x8B, 0x94, 0x9E)
M_UP = RGBColor(0x16, 0xC7, 0x84)
M_GOLD = RGBColor(0xF5, 0xB7, 0x00)
M_CYAN = RGBColor(0x3F, 0xA7, 0xFF)
FIGURES = HERE.parent / 'figures'

# numbers from scenes 6 to 8, taken from the market notebooks
MARKET = {
    'olist_mult': 7.3, 'mglu_mult': 8.1, 'mglu_peak': -0.95,
    'xgb': 0.883, 'persistence': 0.972, 'direction_model': 0.562, 'direction_naive': 0.539,
    'bova_annual': 0.110, 'cdi_annual': 0.101, 'bova_dd': -0.47, 'minvar_dd': -0.35,
    'sharpe': {'Máximo Sharpe': 0.54, 'Momento': 0.43, 'Mínima variância': 0.30, 'Igual peso': 0.29,
               'Inverso da volatilidade': 0.23, 'BOVA11': 0.16},
}

MONTHS = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
WEEKDAYS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']


def br(v, digits=1):
    return f'{v:,.{digits}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def thousands(v):
    return br(v, 0)


# ------------------------------------------------------------------ numbers

def compute():
    df = prep.load()
    orders = prep.orders_table(df)
    items = prep.items_table(df)
    payments = prep.load_payments()
    payments = payments[payments['meio'] != 'Não definido']

    orders['nota'] = df.drop_duplicates('order_id').set_index('order_id')['review_score']
    window = orders[(orders['mes'] >= prep.START) & (orders['mes'] <= prep.END)].copy()
    window['atrasado'] = window['folga'] < 0
    window_items = items[(items['mes'] >= prep.START) & (items['mes'] <= prep.END)].copy()
    delivered = window[window['order_delivered_customer_date'].notna()]
    n = {}

    monthly = window.groupby('mes').agg(pedidos=('receita', 'size'), receita=('receita', 'sum'))
    n['monthly'] = monthly
    jan_aug = orders[(orders['mes'].dt.month <= 8) & orders['mes'].dt.year.isin([2017, 2018])]
    n['period'] = jan_aug.groupby(jan_aug['mes'].dt.year).agg(
        pedidos=('receita', 'size'), receita=('receita', 'sum'), clientes=('customer_unique_id', 'nunique'),
        ticket=('receita', 'mean'))
    n['repeat'] = (window.groupby('customer_unique_id').size() > 1).mean()

    purchase = window['order_purchase_timestamp']
    n['heatmap'] = (pd.crosstab(purchase.dt.day_of_week, purchase.dt.hour)
                    .reindex(index=range(7), columns=range(24), fill_value=0))

    n['top_cat_items'] = items['categoria'].value_counts()
    n['top_cities'] = orders['cidade'].value_counts()
    n['total_orders'] = len(orders)

    lead_time = delivered.groupby('mes').agg(real=('dias_entrega', 'median'), estimado=('dias_estimados', 'median'))
    n['lead_time'] = lead_time
    n['lead_ratio'] = delivered['dias_estimados'].median() / delivered['dias_entrega'].median()
    n['pct_late'] = (delivered['folga'] < 0).mean()
    n['median_delivery'] = delivered['dias_entrega'].median()
    n['median_estimate'] = delivered['dias_estimados'].median()

    t = (items.merge(delivered[['dias_entrega']], left_on='order_id', right_index=True)
         .groupby('categoria')['dias_entrega'].agg(['median', 'size']))
    n['time_by_cat'] = t.loc[t['size'] >= 100, 'median'].sort_values()

    # satisfaction
    bands = pd.cut(-window['folga'], [-np.inf, -7, 0, 3, 7, np.inf],
                   labels=['7+ dias antes', 'até 7 dias antes', '1 a 3 dias de atraso',
                           '4 a 7 dias de atraso', '8+ dias de atraso'])
    n['score_by_band'] = window.groupby(bands, observed=True)['nota'].mean()
    n['score1'] = window.groupby('atrasado')['nota'].apply(lambda s: (s == 1).mean())
    n['score_by_month'] = window.groupby('mes').agg(nota=('nota', 'mean'), atraso=('atrasado', 'mean'))
    by_customer = window.groupby('customer_unique_id')['nota'].mean()
    level = pd.Series(np.select([by_customer > 3, by_customer < 3], ['Satisfeito', 'Insatisfeito'], 'Neutro'),
                      index=by_customer.index)
    n['levels'] = level.value_counts(normalize=True).reindex(['Satisfeito', 'Neutro', 'Insatisfeito'])
    late_customer = window.groupby('customer_unique_id')['atrasado'].any()
    n['sat_late'] = (level[late_customer] == 'Satisfeito').mean()
    n['sat_on_time'] = (level[~late_customer] == 'Satisfeito').mean()
    n['late_unsat'] = late_customer[level == 'Insatisfeito'].mean()
    n['late_customers'] = late_customer.mean()

    # marketing
    window_items['weekend'] = window_items['order_purchase_timestamp'].dt.day_of_week >= 5
    top10 = window_items[window_items['mes'].dt.year == 2018].groupby('categoria')['receita'].sum().nlargest(10).index
    weekend = window_items[window_items['categoria'].isin(top10)].groupby('categoria').apply(
            lambda g: g.loc[g['weekend'], 'receita'].sum() / g['receita'].sum(), include_groups=False)
    n['weekend'] = weekend.sort_values()
    n['weekend_overall'] = window_items.loc[window_items['weekend'], 'receita'].sum() / window_items['receita'].sum()

    all_orders = pd.read_csv(prep.DATA_DIR / 'dataset1.csv',
                             usecols=['order_id', 'order_status', 'order_purchase_timestamp', 'review_score',
                                      'order_delivered_customer_date', 'order_estimated_delivery_date'],
                             parse_dates=['order_purchase_timestamp', 'order_delivered_customer_date',
                                          'order_estimated_delivery_date']).drop_duplicates('order_id')
    month = all_orders['order_purchase_timestamp'].dt.to_period('M')
    all_orders = all_orders[(month >= prep.START) & (month <= prep.END)]
    was_delivered = all_orders['order_status'] == 'delivered'
    # calendar dates: the estimate has no time of day, so a delivery on the promised day is on time
    on_time = was_delivered & (all_orders['order_delivered_customer_date'].dt.normalize()
                               <= all_orders['order_estimated_delivery_date'].dt.normalize())
    n['funnel'] = pd.Series({'Pedidos feitos': len(all_orders), 'Entregues': was_delivered.sum(),
                             'Entregues no prazo': on_time.sum(),
                             'No prazo e nota 4 ou 5': (on_time & (all_orders['review_score'] >= 4)).sum()})

    # payments
    share = payments['meio'].value_counts(normalize=True)
    value = payments.groupby('meio')['payment_value'].sum() / payments['payment_value'].sum()
    order = ['Cartão de crédito', 'Boleto', 'Voucher', 'Cartão de débito']
    n['methods'] = pd.DataFrame({'qtd': share, 'valor': value}).reindex(order)

    credit = payments[(payments['meio'] == 'Cartão de crédito') & (payments['payment_installments'].between(1, 10))].copy()
    credit['parcela'] = credit['payment_value'] / credit['payment_installments']
    inst = credit.groupby('payment_installments').agg(qtd=('payment_value', 'size'), compra=('payment_value', 'mean'),
                                                      parcela=('parcela', 'mean'))
    n['installments'] = inst
    n['pct_installments'] = 1 - inst['qtd'].iloc[0] / inst['qtd'].sum()

    cat = items.groupby('categoria').agg(fat=('receita', 'sum'), itens=('receita', 'size'), ticket=('price', 'mean'))
    cat = cat.sort_values('fat', ascending=False)
    cat['rank_itens'] = cat['itens'].rank(ascending=False, method='min').astype(int)
    n['cat_revenue'] = cat
    n['total_revenue'] = window['receita'].sum()
    n['inflated'] = (df[(df['order_purchase_timestamp'].dt.to_period('M') >= prep.START)
                        & (df['order_purchase_timestamp'].dt.to_period('M') <= prep.END)]['payment_value'].sum()
                     / n['total_revenue'] - 1)
    return n


# ------------------------------------------------------------------ building blocks

def text_box(slide, x, y, w, h, content, size=16, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, name=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = content if isinstance(content, list) else [content]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        parts = line if isinstance(line, list) else [(line, {})]
        for part, fmt in parts:
            r = p.add_run()
            r.text = part
            r.font.name = FONT
            r.font.size = Pt(fmt.get('size', size))
            r.font.bold = fmt.get('bold', bold)
            r.font.color.rgb = fmt.get('color', color)
        if i < len(lines) - 1:
            p.space_after = Pt(12)
    return box


def set_background(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def header(slide, section, title, n_slide):
    text_box(slide, 0.6, 0.4, 10, 0.3, section, size=13, color=TEXT_2, name='secao')
    text_box(slide, 0.6, 0.68, 12.1, 1.2, title, size=30, bold=True, name='titulo')
    text_box(slide, 0.6, 7.0, 8, 0.25, 'Fonte: Olist, pedidos de jan/2017 a ago/2018', size=10, color=TEXT_2, name='fonte')
    text_box(slide, 12.0, 7.0, 0.73, 0.25, str(n_slide), size=10, color=TEXT_2, align=PP_ALIGN.RIGHT, name='numero')


def rule(slide, x, y, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def card(slide, x, y, w, h, number, legend, number_color=BLUE, number_size=40, legend_color=TEXT):
    # supporting number next to the chart: thin rule on top, no box
    number_size = min(number_size, 32)
    rule(slide, x, y, w, 0.03, number_color)
    top_y = y + 0.18
    text_box(slide, x, top_y, w, number_size / 72 + 0.1, number, size=number_size, color=number_color, bold=True)
    text_box(slide, x, top_y + number_size / 72 + 0.2, w, h - number_size / 72 - 0.4, legend, size=14, color=legend_color)


def side_note(slide, x, y, w, lines, size=16):
    return text_box(slide, x, y, w, 4, [[(l, {'size': size})] for l in lines], size=size)


def style_chart(chart, legend=False):
    chart.has_title = False
    chart.font.name = FONT
    chart.font.size = Pt(12)
    chart.font.color.rgb = TEXT_2
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(12)


def skip_labels(chart, step):
    """Show one label every `step` categories, horizontally."""
    cat_ax = chart._chartSpace.find('.//' + qn('c:catAx'))
    skip = etree.SubElement(cat_ax, qn('c:tickLblSkip'))
    skip.set('val', str(step))
    anchor = cat_ax.find(qn('c:noMultiLvlLbl'))
    if anchor is not None:
        anchor.addprevious(skip)
    body = cat_ax.find('.//' + qn('a:bodyPr'))
    if body is not None:
        body.set('rot', '0')
        body.set('vert', 'horz')


def bar_chart(slide, x, y, w, h, categories, values, colors, fmt, horizontal=True, label_size=12, maximum=None,
              text_color=TEXT):
    data = CategoryChartData(number_format=fmt)
    data.categories = categories
    data.add_series('valor', values)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    chart = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    style_chart(chart)
    plot = chart.plots[0]
    plot.gap_width = 45
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(label_size)
    dl.font.color.rgb = text_color
    va = chart.value_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale = 0
    if maximum is not None:
        va.maximum_scale = maximum
    ca = chart.category_axis
    ca.format.line.fill.background()
    ca.tick_labels.font.size = Pt(13)
    ca.tick_labels.font.color.rgb = text_color
    if horizontal:
        ca.reverse_order = True
    for i, color in enumerate(colors):
        pt = plot.series[0].points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = color
    return chart


def line_chart(slide, x, y, w, h, categories, series, fmt, labels=None, legend=False, axis_min=0,
               axis_max=None, step=None):
    """series: list of (name, values, color, line width)."""
    data = CategoryChartData(number_format=fmt)
    data.categories = categories
    for name, values, _, _ in series:
        data.add_series(name, values)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    style_chart(chart, legend)
    for s, (_, _, color, width) in zip(chart.plots[0].series, series):
        s.smooth = False
        s.format.line.color.rgb = color
        s.format.line.width = Pt(width)
        s.marker.style = XL_MARKER_STYLE.CIRCLE
        s.marker.size = 6
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = color
        s.marker.format.line.color.rgb = color
    va = chart.value_axis
    va.minimum_scale = axis_min
    if axis_max is not None:
        va.maximum_scale = axis_max
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xEC, 0xEC, 0xEC)
    va.format.line.fill.background()
    va.tick_labels.number_format = fmt
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(12)
    ca = chart.category_axis
    ca.format.line.color.rgb = GRAY
    ca.tick_labels.font.size = Pt(12)
    if step:
        skip_labels(chart, step)
    for i_series, i_point, label, pos in labels or []:
        dl = chart.plots[0].series[i_series].points[i_point].data_label
        dl.has_text_frame = True
        dl.text_frame.text = label
        dl.position = pos
        for r in dl.text_frame.paragraphs[0].runs:
            r.font.name = FONT
            r.font.size = Pt(12)
            r.font.bold = True
            r.font.color.rgb = TEXT
    return chart


def heatmap_image(matrix, path):
    """Day x hour heatmap, without a title (the title goes on the slide)."""
    fig, ax = plt.subplots(figsize=(12.3, 3.9), dpi=200)
    ax.imshow(matrix.values, cmap='Blues', aspect='auto')
    threshold = matrix.values.max() * 0.55
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            v = matrix.iat[i, j]
            ax.text(j, i, thousands(v), ha='center', va='center', fontsize=7.5,
                    color='white' if v > threshold else '#191919', family='Calibri')
    ax.set_xticks(range(24), [f'{h}h' for h in range(24)], fontsize=10, color='#666666', family='Calibri')
    ax.set_yticks(range(7), WEEKDAYS, fontsize=11, color='#191919', family='Calibri')
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.tight_layout(pad=0.2)
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------------ slides

def build(n, tmp_dir):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    info = prs.core_properties
    info.author = info.last_modified_by = 'Gabriel Couto Ricardo'
    info.title = 'Olist: do pedido à bolsa'
    info.comments = ''
    blank = prs.slide_layouts[6]
    num = 0

    def new_slide(dark=False):
        nonlocal num
        num += 1
        s = prs.slides.add_slide(blank)
        set_background(s, DARK if dark else WHITE)
        return s

    monthly = n['monthly']
    period = n['period']
    var = period.loc[2018] / period.loc[2017] - 1
    orders_mult = period.loc[2018, 'pedidos'] / period.loc[2017, 'pedidos']
    peak = monthly['receita'].idxmax()
    methods = n['methods']
    inst = n['installments']
    cat = n['cat_revenue']
    levels = n['levels']
    score1 = n['score1']
    funnel = n['funnel']

    # 1. cover
    s = new_slide(dark=True)
    text_box(s, 0.8, 1.9, 11.5, 0.4, 'Olist: do pedido à bolsa', size=16, color=LIGHT_BLUE)
    text_box(s, 0.8, 2.4, 11.5, 2.2, 'A Olist cresceu com clientes novos, mas quase nenhum volta, e o atraso na '
                                     'entrega é o que mais derruba a nota', size=40, color=WHITE, bold=True)
    text_box(s, 0.8, 4.75, 11, 0.4, '97 mil pedidos de um marketplace brasileiro, de janeiro de 2017 a agosto de 2018', size=18, color=LIGHT_BLUE)
    text_box(s, 0.8, 6.4, 8, 0.4, 'Gabriel Couto Ricardo', size=16, color=WHITE, bold=True)
    s.notes_slide.notes_text_frame.text = (
        'Apresentação para a área de negócio e marketing. Em poucos minutos: como as vendas evoluíram, onde estão '
        'os gargalos de entrega, o quanto isso pesa na satisfação e o que os pagamentos dizem sobre o cliente.')

    # 2. summary: four rows, the number on the left and what it means on the right
    s = new_slide()
    header(s, 'Resumo', 'A Olist cresceu com clientes novos; recompra e prazo de entrega são as maiores oportunidades', num)
    lines = [
        (f'{br(orders_mult)}x', BLUE, 'pedidos de janeiro a agosto de 2018 contra o mesmo período de 2017',
         'O ticket médio ficou parado: quem cresceu foi a base de clientes.'),
        (f'{n["repeat"] * 100:.0f}%', ORANGE, 'dos clientes compraram mais de uma vez em 20 meses',
         'Quase toda venda é a primeira e a última daquele cliente.'),
        (f'{score1[True] * 100:.0f}%', ORANGE, f'dos pedidos atrasados levam nota 1, contra {score1[False] * 100:.0f}% '
                                              'dos que chegam no prazo',
         f'Só {n["pct_late"] * 100:.0f}% atrasam, mas é o que mais pesa na avaliação.'),
        (f'{br(levels["Satisfeito"] * 100)}%', BLUE, 'dos clientes satisfeitos, acima da meta de 70%',
         'A meta está batida; a nota cai justamente nos meses de mais atraso.'),
    ]
    top_y, row_h = 2.05, 1.12
    for i, (value, color, what, reading) in enumerate(lines):
        y = top_y + i * row_h
        rule(s, 0.6, y, 12.1, 0.01, GRAY)
        text_box(s, 0.6, y + 0.2, 2.2, 0.7, value, size=32, color=color, bold=True)
        text_box(s, 3.0, y + 0.22, 4.6, 0.8, what, size=15)
        text_box(s, 7.9, y + 0.22, 4.8, 0.8, reading, size=15, color=TEXT_2)
    rule(s, 0.6, top_y + 4 * row_h, 12.1, 0.01, GRAY)
    s.notes_slide.notes_text_frame.text = (
         'Se a reunião acabar aqui, estes são os quatro números que importam. Os próximos slides mostram de onde '
        'cada um vem.')

    # 3. timeline
    s = new_slide()
    header(s, 'Vendas', f'A receita mensal saiu de R$ {monthly["receita"].iloc[0] / 1e3:.0f} mil para a casa '
                        'de R$ 1 milhão e se manteve lá em 2018', num)
    cats = [f'{MONTHS[p.month - 1]}/{p.year % 100}' for p in monthly.index]
    i_peak = list(monthly.index).index(peak)
    line_chart(s, 0.5, 1.9, 9.0, 4.9, cats, [('receita', list(monthly['receita'] / 1e6), BLUE, 3)],
               '"R$ "0.0" mi"', step=2, axis_max=1.4,
               labels=[(0, i_peak, f'Black Friday: R$ {br(monthly.loc[peak, "receita"] / 1e6)} mi',
                        XL_LABEL_POSITION.ABOVE),
                       (0, 0, f'R$ {monthly["receita"].iloc[0] / 1e3:.0f} mil', XL_LABEL_POSITION.RIGHT)])
    side_note(s, 9.9, 2.3, 2.9, [
             '2017 foi de crescimento contínuo, mês a mês.',
        'Novembro (Black Friday) foi o pico; em 2018 a receita ficou perto de R$ 1 milhão por mês.',
        f'De jan a ago, 2018 teve {br(orders_mult)}x os pedidos do mesmo período de 2017.',
    ])
    s.notes_slide.notes_text_frame.text = (
        'O crescimento de 2017 é constante e já vinha antes de novembro. A Black Friday é o pico da série, e o '
        'patamar de 2018 fica perto dele, sem que dê para dizer que um causou o outro.')

    # 4. horizontal metrics
    s = new_slide()
    header(s, 'Vendas', 'O crescimento veio de clientes novos: o ticket médio ficou igual e quase ninguém '
                        'voltou a comprar', num)
    kpis = [
        (f'R$ {br(period.loc[2018, "receita"] / 1e6)} mi', 'receita', var['receita']),
        (thousands(period.loc[2018, 'pedidos']), 'pedidos', var['pedidos']),
        (thousands(period.loc[2018, 'clientes']), 'clientes únicos', var['clientes']),
        (f'R$ {period.loc[2018, "ticket"]:.0f}', 'ticket médio', var['ticket']),
    ]
    for i, (value, name, v) in enumerate(kpis):
        card(s, 0.6 + i * 3.07, 2.1, 2.82, 2.0, value, f'{name}, {v * 100:+.0f}% sobre 2017'.replace('.', ','),
             number_color=BLUE if v > 0.05 else TEXT_2, number_size=34)
    card(s, 0.6, 4.4, 2.82, 2.2, f'{n["repeat"] * 100:.0f}%', 'dos clientes fizeram mais de um pedido em 20 meses',
         number_color=ORANGE, number_size=34)
    side_note(s, 3.8, 4.55, 8.9, [
             'Janeiro a agosto de 2018 comparado com o mesmo período de 2017.',
        'Receita, pedidos e clientes cresceram quase na mesma proporção. Cada cliente novo fez, em média, um pedido. '
        'Programas de recompra (e-mail pós-entrega, cupom para a segunda compra) têm muito espaço para crescer.',
    ], size=15)

    # 5. day x hour matrix (PowerPoint has no native heatmap chart)
    s = new_slide()
    header(s, 'Vendas', 'Os pedidos se concentram entre 10h e 22h nos dias úteis; de madrugada quase ninguém compra',
           num)
    path = tmp_dir / 'matriz.png'
    heatmap_image(n['heatmap'], path)
    s.shapes.add_picture(str(path), Inches(0.5), Inches(1.95), width=Inches(12.3))
    text_box(s, 0.6, 5.95, 12, 0.3, 'Número de pedidos por dia da semana e hora da compra', size=12, color=TEXT_2)
    text_box(s, 0.6, 6.35, 12, 0.4, 'Campanhas e mídia rendem mais de segunda a quarta, à tarde e à noite. Domingo à noite '
                                    'também vende como dia útil.', size=15)

    # 6. weekend share by category
    s = new_slide()
    weekend = n['weekend']
    lowest = weekend.index[0]
    header(s, 'Vendas', f'{lowest} quase some no fim de semana; presentes e casa seguram melhor', num)
    bar_chart(s, 0.5, 1.9, 8.6, 5.0, list(weekend.index[::-1]), list(weekend.values[::-1]),
              [BLUE if v > n['weekend_overall'] else ORANGE if c == lowest else GRAY
               for c, v in zip(weekend.index[::-1], weekend.values[::-1])], '0%')
    card(s, 9.5, 2.1, 3.3, 2.2, f'{n["weekend_overall"] * 100:.0f}%', 'da receita total cai no sábado e no domingo '
                                                                         '(seriam 29% se fosse igual todos os dias)',
         number_size=36)
    text_box(s, 9.5, 4.6, 3.3, 2.0, 'Campanhas de fim de semana fazem mais sentido para presentes e casa do que para '
                                    'informática, que parece ser compra de trabalho.', size=15)
    text_box(s, 0.6, 6.75, 9, 0.25, '% da receita de cada categoria que cai no fim de semana, 10 maiores categorias',
             size=11, color=TEXT_2)

    # 7. categories
    s = new_slide()
    top = n['top_cat_items']
    top10 = top.head(10)
    pct5 = top.head(5).sum() / top.sum()
    header(s, 'Produtos', f'5 das {len(top)} categorias somam {pct5 * 100:.0f}% dos itens vendidos', num)
    bar_chart(s, 0.5, 1.9, 8.6, 5.0, list(top10.index), list(top10.values),
              [BLUE] * 5 + [GRAY] * 5, '#,##0')
    cities = n['top_cities']
    card(s, 9.5, 2.1, 3.3, 2.15, f'{cities.iloc[0] / n["total_orders"] * 100:.0f}%',
         f'dos pedidos vêm da cidade de São Paulo, {br(cities.iloc[0] / cities.iloc[1])}x o Rio de Janeiro', number_size=36)
    card(s, 9.5, 4.5, 3.3, 2.15, f'{cities.head(20).sum() / n["total_orders"] * 100:.0f}%',
         f'dos pedidos estão em 20 cidades, de {thousands(len(cities))} atendidas', number_size=36)

    # 8. revenue by category
    s = new_slide()
    top_rev = cat.head(10)
    jump = (top_rev['rank_itens'] - pd.Series(range(1, 11), index=top_rev.index)).idxmax()
    r = top_rev.loc[jump]
    rev_rank = list(top_rev.index).index(jump) + 1
    header(s, 'Produtos', f'{jump} é só a {int(r.rank_itens)}ª categoria em itens, mas a {rev_rank}ª em faturamento',
           num)
    bar_chart(s, 0.5, 1.9, 8.6, 5.0, list(top_rev.index), list(top_rev['fat'] / 1e6),
              [BLUE if c == jump else GRAY for c in top_rev.index], '"R$ "0.0" mi"')
    card(s, 9.5, 2.1, 3.3, 2.15, f'R$ {r.ticket:.0f}', f'ticket médio em {jump.lower()}', number_size=36)
    text_box(s, 9.5, 4.55, 3.3, 2.0, 'Volume e faturamento contam histórias diferentes: categorias de ticket alto '
                                     'pesam mais na receita do que no número de itens.', size=15)

    # 9. estimated vs actual delivery time
    s = new_slide()
    lead_time = n['lead_time']
    header(s, 'Entrega', f'O prazo informado ao cliente é {br(n["lead_ratio"])}x o tempo real de entrega', num)
    cats = [f'{MONTHS[p.month - 1]}/{p.year % 100}' for p in lead_time.index]
    line_chart(s, 0.5, 1.9, 9.0, 4.9, cats,
               [('prazo informado', list(lead_time['estimado']), GRAY, 3),
                ('entrega real', list(lead_time['real']), BLUE, 3)],
               '0" dias"', legend=True, step=2)
    card(s, 9.9, 2.1, 2.9, 2.15, f'{n["median_estimate"]:.0f} x {n["median_delivery"]:.0f}',
         'dias de prazo informado contra dias reais (medianas)', number_size=36)
    card(s, 9.9, 4.5, 2.9, 2.15, f'{n["pct_late"] * 100:.0f}%', 'dos pedidos chegam depois do prazo',
         number_color=ORANGE, number_size=36)
    s.notes_slide.notes_text_frame.text = (
        'A folga evita atrasos, mas um prazo de três semanas na página do produto pode fazer o cliente desistir. '
        'Os últimos meses podem estar subestimados, porque a base termina pouco depois de agosto.')

    # 10. fastest and slowest categories
    s = new_slide()
    tc = n['time_by_cat']
    fastest, slowest = tc.head(5), tc.tail(5).iloc[::-1]
    header(s, 'Entrega', f'{fastest.index[0]} chega em {tc.iloc[0]:.0f} dias; '
                           f'{slowest.index[0].lower()}, em {slowest.iloc[0]:.0f}', num)
    text_box(s, 0.6, 1.95, 5.8, 0.4, 'Mais rápidas', size=16, bold=True, color=BLUE)
    bar_chart(s, 0.5, 2.35, 5.9, 3.9, list(fastest.index), list(fastest.values),
              [BLUE] + [GRAY] * 4, '0.0" dias"', maximum=slowest.max() * 1.35)
    text_box(s, 6.9, 1.95, 5.8, 0.4, 'Mais lentas', size=16, bold=True, color=ORANGE)
    bar_chart(s, 6.8, 2.35, 5.9, 3.9, list(slowest.index), list(slowest.values),
              [ORANGE] + [GRAY] * 4, '0.0" dias"', maximum=slowest.max() * 1.35)
    text_box(s, 0.6, 6.45, 12, 0.4, f'Mediana de dias entre compra e entrega. Mediana geral: {br(n["median_delivery"])} dias. '
                                    'Só categorias com 100 itens ou mais.', size=13, color=TEXT_2)

    # 11. delay vs review score
    s = new_slide()
    band_scores = n['score_by_band']
    header(s, 'Satisfação', f'Nota média acima de 4 no prazo e de {br(band_scores.iloc[-1], 2)} com 8 dias ou mais '
                            'de atraso', num)
    bar_chart(s, 0.5, 1.9, 8.6, 4.8, list(band_scores.index), list(band_scores.values),
              [BLUE, BLUE, ORANGE, ORANGE, ORANGE], '0.00', horizontal=False, maximum=5)
    card(s, 9.5, 2.1, 3.3, 2.15, f'{n["sat_late"] * 100:.0f}%', 'de satisfeitos entre clientes que tiveram '
                                                                'algum pedido atrasado', number_color=ORANGE, number_size=36)
    card(s, 9.5, 4.5, 3.3, 2.15, f'{n["sat_on_time"] * 100:.0f}%', 'de satisfeitos entre quem recebeu tudo no prazo',
         number_size=36)
    text_box(s, 0.6, 6.75, 9, 0.25, 'Nota média (1 a 5) por situação da entrega em relação ao prazo prometido',
             size=11, color=TEXT_2)
    s.notes_slide.notes_text_frame.text = (
        'Chegar antes do prazo não aumenta a nota: uma semana antes ou no dia dá praticamente o mesmo. '
        f'Passou do prazo, a nota despenca: a nota 1 vai de {score1[False] * 100:.0f}% para {score1[True] * 100:.0f}% '
        'dos pedidos. O atraso é contado em dias de calendário, então entregar no dia prometido conta como no prazo.')

    # 12. review score by month
    s = new_slide()
    nm = n['score_by_month']
    cats = [f'{MONTHS[p.month - 1]}/{p.year % 100}' for p in nm.index]
    worst = nm['nota'].nsmallest(3).index
    header(s, 'Satisfação', 'A nota caiu nos mesmos meses em que mais pedidos atrasaram', num)
    line_chart(s, 0.5, 1.9, 9.0, 4.9, cats, [('nota média', list(nm['nota']), BLUE, 3)], '0.0',
               axis_min=3.5, axis_max=4.5, step=2,
               labels=[(0, list(nm.index).index(p), br(nm.loc[p, 'nota'], 2),
                        XL_LABEL_POSITION.LEFT if p == worst[1] else XL_LABEL_POSITION.BELOW) for p in worst])
    card(s, 9.9, 2.1, 2.9, 2.15, br(nm['nota'].corr(nm['atraso']), 2),
         'correlação entre a nota do mês e o % de pedidos atrasados', number_color=ORANGE, number_size=36)
    bad_months = sorted(worst)
    text_box(s, 9.9, 4.55, 2.9, 2.2, 'Atrasos nos piores meses: ' + ', '.join(
        f'{MONTHS[p.month - 1]}/{p.year % 100} {nm.loc[p, "atraso"] * 100:.0f}%' for p in bad_months)
        + '. A operação não acompanhou o pico de pedidos.', size=15)

    # 13. satisfaction
    s = new_slide()
    header(s, 'Satisfação', f'{br(levels["Satisfeito"] * 100)}% dos clientes estão satisfeitos, acima da meta '
                            'de 70%', num)
    card(s, 0.6, 2.1, 3.9, 2.4, f'{br(levels["Satisfeito"] * 100)}%', 'dos clientes satisfeitos (média das notas '
                                                                      'acima de 3). Meta: 70%', number_size=48)
    bar_chart(s, 5.0, 1.9, 7.8, 3.0, list(levels.index), list(levels.values), [BLUE, GRAY, ORANGE], '0.0%')
    side_note(s, 5.2, 5.1, 7.5, [
             f'{br(levels["Insatisfeito"] * 100)}% dos clientes ficaram insatisfeitos. {n["late_unsat"] * 100:.0f}% '
        f'deles tiveram algum pedido atrasado, contra {n["late_customers"] * 100:.0f}% dos clientes em geral.',
        'Móveis de escritório tem a pior nota (3,6) e a entrega mais lenta. Nos estados, a nota vai de 4,2 em SP a '
        '3,7 em RR.',
    ], size=15)

    # 14. funnel
    s = new_slide()
    loss = (funnel.shift(1) - funnel).iloc[1:]
    header(s, 'Satisfação', f'De cada 100 pedidos, {funnel.iloc[-1] / funnel.iloc[0] * 100:.0f} chegam no prazo '
                            'e recebem nota 4 ou 5', num)
    bar_chart(s, 0.5, 1.9, 8.6, 4.6, list(funnel.index), list(funnel.values),
              [LIGHT_BLUE, LIGHT_BLUE, LIGHT_BLUE, BLUE], '#,##0', maximum=funnel.iloc[0] * 1.15)
    card(s, 9.5, 2.1, 3.3, 2.15, f'-{thousands(loss.iloc[-1])}', 'pedidos entregues no prazo que não tiveram '
                                                       'nota 4 ou 5', number_color=ORANGE, number_size=36)
    text_box(s, 9.5, 4.55, 3.3, 2.0, 'A maior perda do funil está depois da entrega: qualidade do produto e descrição '
                                     'do anúncio também pesam.', size=15)
    text_box(s, 0.6, 6.75, 9, 0.25, 'Pedidos de jan/2017 a ago/2018, incluindo cancelados', size=11, color=TEXT_2)

    # 15. payment methods
    s = new_slide()
    header(s, 'Pagamentos', f'Cartão de crédito responde por {methods.loc["Cartão de crédito", "qtd"] * 100:.0f}% '
                            f'dos pagamentos e {methods.loc["Cartão de crédito", "valor"] * 100:.0f}% do valor', num)
    data = CategoryChartData(number_format='0%')
    data.categories = list(methods.index)
    data.add_series('% dos pagamentos', list(methods['qtd']))
    data.add_series('% do valor pago', list(methods['valor']))
    chart = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.9), Inches(8.6), Inches(4.9),
                               data).chart
    style_chart(chart, legend=True)
    plot = chart.plots[0]
    plot.gap_width = 60
    plot.overlap = -10
    plot.has_data_labels = True
    plot.data_labels.number_format = '0%'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.font.size = Pt(12)
    plot.data_labels.font.color.rgb = TEXT
    for series, color in zip(plot.series, [BLUE, LIGHT_BLUE]):
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = color
    chart.value_axis.visible = False
    chart.value_axis.has_major_gridlines = False
    chart.category_axis.reverse_order = True
    chart.category_axis.format.line.fill.background()
    chart.category_axis.tick_labels.font.size = Pt(13)
    chart.category_axis.tick_labels.font.color.rgb = TEXT
    side_note(s, 9.6, 2.3, 3.2, [
             f'Boleto é o segundo meio, com {methods.loc["Boleto", "qtd"] * 100:.0f}% dos pagamentos.',
        'Voucher aparece em valores pequenos, como complemento de outro meio.',
    ])

    # 16. installments
    s = new_slide()
    mult = inst['compra'].iloc[-1] / inst['compra'].iloc[0]
    header(s, 'Pagamentos', f'Em 10x a compra média é {br(mult)}x a compra à vista, com parcela perto de '
                            f'R$ {inst["parcela"].iloc[-1]:.0f}', num)
    cats = [str(i) for i in inst.index]
    line_chart(s, 0.5, 1.9, 9.0, 4.7, cats,
               [('valor da compra', list(inst['compra']), BLUE, 3),
                ('valor da parcela', list(inst['parcela']), ORANGE, 3)],
               '"R$ "0', legend=True,
               labels=[(0, 9, f'R$ {inst["compra"].iloc[-1]:.0f}', XL_LABEL_POSITION.ABOVE),
                       (1, 9, f'R$ {inst["parcela"].iloc[-1]:.0f}', XL_LABEL_POSITION.ABOVE),
                           (0, 0, f'R$ {inst["compra"].iloc[0]:.0f}', XL_LABEL_POSITION.ABOVE)])
    card(s, 9.9, 2.1, 2.9, 2.15, f'{n["pct_installments"] * 100:.0f}%', 'das compras no cartão são parceladas',
         number_size=36)
    text_box(s, 9.9, 4.55, 2.9, 2.0, 'Nas opções mais usadas acima de 3x (4, 5, 6, 8 e 10) a parcela fica entre R$ 35 e '
                                     'R$ 42: o cliente escolhe o número de parcelas para caber no orçamento.', size=15)
    text_box(s, 0.6, 6.7, 9, 0.25, 'Número de parcelas no cartão de crédito (1 a 10, 99,6% dos pagamentos)', size=11,
             color=TEXT_2)

    # 17. recommendations
    s = new_slide()
    nm = n['score_by_month']
    nov17 = nm.loc[pd.Period('2017-11', 'M'), 'atraso']
    header(s, 'O que fazer com isso', 'Cinco frentes de ação, cada uma com o número que mostra se deu certo', num)
    actions = [
        ('Entrega', f'Atrasados, {score1[True] * 100:.0f}% dos pedidos levam nota 1 (no prazo, {score1[False] * 100:.0f}%)',
         'Reforçar a operação nos meses de pico e nos estados com mais atraso',
         '% de pedidos atrasados, por mês e por estado'),
        ('Recompra', f'{n["repeat"] * 100:.0f}% dos clientes compraram mais de uma vez em 20 meses',
         'E-mail pós-entrega e cupom para a segunda compra',
         '% de clientes com segundo pedido em até 90 dias'),
        ('Black Friday', f'Maior mês da série e um dos que mais atrasaram ({nov17 * 100:.0f}% dos pedidos)',
         'Fechar estoque e transportadoras antes de novembro',
         'atraso em novembro contra a média do ano'),
        ('Parcelamento', f'Em 10x a compra média é {br(inst["compra"].iloc[-1] / inst["compra"].iloc[0])}x a compra '
                         'à vista',
         'Destacar o parcelamento sem juros nas categorias de ticket alto',
         'ticket médio dessas categorias'),
        ('Mídia', 'Pedidos se concentram de segunda a quarta, das 10h às 22h',
         'Verba nesses horários; no fim de semana, presentes e casa',
         'receita por real investido, por dia e hora'),
    ]
    columns = [(0.6, 1.9, 'Frente'), (2.6, 3.9, 'O que os dados mostram'), (6.7, 3.3, 'O que fazer'),
               (10.2, 2.5, 'Como medir')]
    top_y, row_h = 2.0, 0.86
    for x, w, name in columns:
        text_box(s, x, top_y, w, 0.3, name, size=13, color=TEXT_2, bold=True)
    for i, line in enumerate(actions):
        y = top_y + 0.42 + i * row_h
        rule(s, 0.6, y, 12.1, 0.01, GRAY)
        for (x, w, _), value, j in zip(columns, line, range(4)):
            text_box(s, x, y + 0.14, w - 0.2, row_h - 0.2, value, size=16 if j == 0 else 14, bold=j == 0,
                     color=TEXT if j < 3 else TEXT_2)
    rule(s, 0.6, top_y + 0.42 + 5 * row_h, 12.1, 0.01, GRAY)
    s.notes_slide.notes_text_frame.text = (
         'Entrega e recompra são as duas que mais mexem no resultado: uma protege a nota, a outra é onde está o '
        'crescimento que ainda não aconteceu.')


    # 18 to 23. the sector on the stock market (scenes 6 to 8)
    def new_market_slide():
        s = new_slide()
        set_background(s, M_BACKGROUND)
        return s

    def market_header(s, section, title=None):
        text_box(s, 0.6, 0.4, 10, 0.3, section, size=13, color=M_TEXT_2, name='secao')
        if title:
            text_box(s, 0.6, 0.68, 12.1, 1.2, title, size=28, color=M_TEXT, bold=True, name='titulo')
        text_box(s, 0.6, 7.0, 9, 0.25, 'Fonte: B3 (COTAHIST), Yahoo Finance e Banco Central (SGS)', size=10,
                 color=M_TEXT_2, name='fonte')
        text_box(s, 12.0, 7.0, 0.73, 0.25, str(num), size=10, color=M_TEXT_2, align=PP_ALIGN.RIGHT, name='numero')

    def dark_card(s, x, y, w, h, number, legend, number_color, number_size=40):
        card(s, x, y, w, h, number, legend, number_color=number_color, number_size=number_size, legend_color=M_TEXT_2)

    def figure(s, name, x=0.6, y=1.0, w=12.1, h=5.75):
        from PIL import Image
        width_px, height_px = Image.open(FIGURES / f'{name}.png').size
        scale = min(w / width_px, h / height_px)
        lw, lh = width_px * scale, height_px * scale
        s.shapes.add_picture(str(FIGURES / f'{name}.png'), Inches(x + (w - lw) / 2), Inches(y + (h - lh) / 2),
                             Inches(lw), Inches(lh))

    mk = MARKET
    pct_br = lambda v, digits=0: f'{v * 100:.{digits}f}%'.replace('.', ',')

    # opening of the market part
    s = new_market_slide()
    text_box(s, 0.8, 1.9, 11.5, 0.4, 'Parte 2: o setor na bolsa', size=16, color=M_GOLD)
    text_box(s, 0.8, 2.4, 11.5, 2.2, f'A Magazine Luiza subiu junto com a Olist ({br(mk["mglu_mult"])}x contra '
                                     f'{br(mk["olist_mult"])}x); em novembro de 2026 estava {pct_br(-mk["mglu_peak"])} abaixo do pico',
             size=40, color=M_TEXT, bold=True)
    text_box(s, 0.8, 4.75, 11.5, 0.8, 'Ações de e-commerce, uma estratégia de trading com machine learning e 64 ações '
                                  'da B3, de 2012 a novembro de 2026', size=18, color=M_TEXT_2)
    s.notes_slide.notes_text_frame.text = (
        'A segunda parte olha o mesmo setor pelo mercado financeiro: as ações de e-commerce, uma estratégia de '
        'trading com machine learning e um estudo de renda variável com 64 ações da B3.')

    # Olist vs the stock market
    s = new_market_slide()
    market_header(s, 'Cena 6, o e-commerce na bolsa')
    figure(s, 'c6-2-olist-x-bolsa', y=0.85, h=6.0)
    s.notes_slide.notes_text_frame.text = (
        'Enquanto a Olist crescia, a Magazine Luiza foi uma das ações que mais subiram na B3. Mas a correlação mensal '
        'entre receita e ação é fraca: crescer junto não quer dizer andar junto.')

    # the illusion of accuracy
    s = new_market_slide()
    market_header(s, 'Cena 7, estratégia de trading',
                  f'O modelo acerta {pct_br(mk["xgb"])} do sinal de compra, mas repetir o sinal de ontem acerta '
                  f'{pct_br(mk["persistence"])}')
    bar_chart(s, 0.5, 2.0, 8.4, 4.6,
              ['XGBoost, sinal de compra', 'Repetir o sinal de ontem', 'Melhor modelo, direção em 5 pregões',
               'Chute fixo, direção em 5 pregões'],
              [mk['xgb'], mk['persistence'], mk['direction_model'], mk['direction_naive']],
              [M_CYAN, M_TEXT_2, M_CYAN, M_TEXT_2], '0%', maximum=1.1, text_color=M_TEXT, label_size=14)
    text_box(s, 9.4, 2.2, 3.3, 4.2, [
        [('O alvo do notebook original é feito com as mesmas médias móveis que entram no modelo.', {'size': 15, 'color': M_TEXT_2})],
        [('Quando o alvo vira o futuro de verdade, o melhor modelo fica 2,4 pontos acima de um chute fixo, '
          'dentro da margem de erro.', {'size': 15, 'color': M_TEXT_2})],
    ], size=15, color=M_TEXT_2)
    s.notes_slide.notes_text_frame.text = (
        'Reproduzi um notebook popular do Kaggle com MGLU3. O resultado se repete, mas uma referência simples mostra '
        'que o modelo não está prevendo nada. A margem de erro trata cada dia do teste como independente; como os '
        'alvos de 5 pregões se sobrepõem, a margem real é mais larga, o que reforça o empate.')

    # backtest
    s = new_market_slide()
    market_header(s, 'Cena 7, backtest com custos')
    figure(s, 'c7-10-backtest', y=0.85, h=6.0)
    s.notes_slide.notes_text_frame.text = (
        'Seguir a tendência não aumentou o retorno por ter previsto o futuro: ele protegeu na queda. Em Mercado Livre, '
        'Amazon e S&P 500, ficar comprado foi melhor.')

    # portfolios
    s = new_market_slide()
    market_header(s, 'Cena 8, renda variável na B3',
                  'Todas as regras de carteira bateram o BOVA11; a mínima variância caiu menos')
    sh = mk['sharpe']
    colors_sh = [M_UP if k == 'Mínima variância' else M_TEXT_2 if k == 'BOVA11' else M_CYAN for k in sh]
    bar_chart(s, 0.5, 2.0, 8.0, 4.6, list(sh), list(sh.values()), colors_sh, '0.00',
              maximum=0.65, text_color=M_TEXT, label_size=14)
    text_box(s, 0.6, 6.65, 12.1, 0.25, 'Sharpe sobre o CDI, jan/2014 a nov/2026, rebalanceamento mensal com custos. '
             'Só ações listadas hoje, o que cria viés de sobrevivência a favor das regras', size=11, color=M_TEXT_2)
    dark_card(s, 9.0, 2.1, 3.75, 2.1, pct_br(mk['minvar_dd']),
              f'queda máxima da mínima variância; o BOVA11 chegou a cair {pct_br(-mk["bova_dd"])}', M_UP, number_size=34)
    dark_card(s, 9.0, 4.45, 3.75, 2.1, pct_br(mk['bova_annual'], 1),
              f'ao ano do BOVA11, menos de um ponto acima do CDI ({pct_br(mk["cdi_annual"], 1)})', M_GOLD, number_size=34)
    s.notes_slide.notes_text_frame.text = (
        'Máximo Sharpe e momento renderam mais, mas dependem do fator momento, que não é estatisticamente sólido no '
        'período. A mínima variância não precisa prever retorno. O universo deixa de fora quem saiu da bolsa, então '
        'o resultado das regras tende a ser otimista.')

    # tails
    s = new_market_slide()
    market_header(s, 'Cena 8, risco')
    figure(s, 'c8-2-caudas', y=0.95, h=4.9)
    text_box(s, 0.6, 6.05, 12.1, 0.8, 'No backtest do VaR de 99% do Ibovespa em um dia, com janela de 500 pregões, só o '
                                      'método histórico passou no teste de Kupiec. Medir risco com a curva normal '
                                      'subestima os dias ruins.', size=16, color=M_TEXT)
    s.notes_slide.notes_text_frame.text = (
        'Os piores dias do Ibovespa foram em março de 2020 e em 26/10/2026, todos perto de 14% de queda.')

    # methodology
    s = new_slide()
    header(s, 'Sobre a análise', 'Como os números foram calculados', num)
    card(s, 0.6, 2.1, 3.9, 2.5, f'+{n["inflated"] * 100:.0f}%', 'é quanto a receita fica inflada se o dataset for '
                                                                'somado sem tratar as repetições', number_color=ORANGE)
    side_note(s, 5.0, 2.1, 7.7, [
             'Cada linha do dataset é uma combinação de pedido, item e pagamento. Pedidos foram contados por ID único '
        'e a receita somada sem repetir pagamentos. Avaliações contam uma vez por pedido.',
        'Cancelados e indisponíveis ficaram de fora (menos no funil). A série usa os meses completos, '
        'de jan/2017 a ago/2018.',
        'Tempos de entrega e comparações entre categorias usam a mediana, menos sensível a pedidos extremos.',
        'Python (pandas, matplotlib, scikit-learn). Dados de mercado da B3, Yahoo Finance e Banco Central.',
    ], size=15)
    return prs


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        prs = build(compute(), Path(tmp))
        output = HERE / 'olist-storytelling.pptx'
        prs.save(output)
    print('saved to', output)
