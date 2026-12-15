"""Monta a apresentação do projeto a partir dos dados.

Uso: python gerar_slides.py   (gera olist-storytelling.pptx nesta pasta)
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

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / 'notebooks'))
import preparo  # noqa: E402

preparo.DADOS = AQUI.parent / 'dados'

AZUL = RGBColor(0x25, 0x7D, 0xE0)
AZUL_CLARO = RGBColor(0x9C, 0xC3, 0xF0)
LARANJA = RGBColor(0xF4, 0x72, 0x30)
CINZA = RGBColor(0xC4, 0xC4, 0xC4)
TEXTO = RGBColor(0x19, 0x19, 0x19)
TEXTO_2 = RGBColor(0x66, 0x66, 0x66)
ESCURO = RGBColor(0x14, 0x23, 0x3C)
BRANCO = RGBColor(0xFF, 0xFF, 0xFF)
FUNDO_CARD = RGBColor(0xF1, 0xF5, 0xFB)
FONTE = 'Calibri'

# tema escuro das cenas de mercado (mesmas cores dos notebooks)
M_FUNDO = RGBColor(0x0D, 0x11, 0x17)
M_PAINEL = RGBColor(0x16, 0x1B, 0x22)
M_TEXTO = RGBColor(0xE6, 0xED, 0xF3)
M_TEXTO_2 = RGBColor(0x8B, 0x94, 0x9E)
M_ALTA = RGBColor(0x16, 0xC7, 0x84)
M_BAIXA = RGBColor(0xEA, 0x39, 0x43)
M_OURO = RGBColor(0xF5, 0xB7, 0x00)
M_CIANO = RGBColor(0x3F, 0xA7, 0xFF)
M_ROXO = RGBColor(0xA3, 0x71, 0xF7)
M_ROSA = RGBColor(0xFF, 0x6B, 0x9D)
M_NEUTRO = RGBColor(0x4B, 0x55, 0x63)
FIGURAS = AQUI.parent / 'figuras'

# números das cenas 6 a 8, tirados dos notebooks de mercado
MERCADO = {
    'olist_mult': 7.3, 'mglu_mult': 8.1, 'mglu_pico': -0.95,
    'xgb': 0.883, 'persistencia': 0.972, 'direcao_modelo': 0.562, 'direcao_chute': 0.539,
    'bova_aa': 0.110, 'cdi_aa': 0.101, 'bova_dd': -0.47, 'minvar_dd': -0.35,
    'sharpe': {'Máximo Sharpe': 0.54, 'Momento': 0.43, 'Mínima variância': 0.30, 'Igual peso': 0.29,
               'Inverso da volatilidade': 0.23, 'BOVA11': 0.16},
}

MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
DIAS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']


def br(v, casas=1):
    return f'{v:,.{casas}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def mil(v):
    return br(v, 0)


# ------------------------------------------------------------------ números

def calcular():
    df = preparo.carregar()
    ped = preparo.tabela_pedidos(df)
    itens = preparo.tabela_itens(df)
    pag = preparo.carregar_pagamentos()
    pag = pag[pag['meio'] != 'Não definido']

    ped['nota'] = df.drop_duplicates('order_id').set_index('order_id')['review_score']
    comp = ped[(ped['mes'] >= preparo.INICIO) & (ped['mes'] <= preparo.FIM)].copy()
    comp['atrasado'] = comp['folga'] < 0
    itens_comp = itens[(itens['mes'] >= preparo.INICIO) & (itens['mes'] <= preparo.FIM)].copy()
    entregues = comp[comp['order_delivered_customer_date'].notna()]
    n = {}

    mensal = comp.groupby('mes').agg(pedidos=('receita', 'size'), receita=('receita', 'sum'))
    n['mensal'] = mensal
    jan_ago = ped[(ped['mes'].dt.month <= 8) & ped['mes'].dt.year.isin([2017, 2018])]
    n['periodo'] = jan_ago.groupby(jan_ago['mes'].dt.year).agg(
        pedidos=('receita', 'size'), receita=('receita', 'sum'), clientes=('customer_unique_id', 'nunique'),
        ticket=('receita', 'mean'))
    n['recompra'] = (comp.groupby('customer_unique_id').size() > 1).mean()

    hora = comp['order_purchase_timestamp']
    n['matriz'] = (pd.crosstab(hora.dt.day_of_week, hora.dt.hour)
                   .reindex(index=range(7), columns=range(24), fill_value=0))

    n['top_cat_itens'] = itens['categoria'].value_counts()
    n['top_cidades'] = ped['cidade'].value_counts()
    n['total_pedidos'] = len(ped)

    prazo = entregues.groupby('mes').agg(real=('dias_entrega', 'median'), estimado=('dias_estimados', 'median'))
    n['prazo'] = prazo
    n['razao_prazo'] = entregues['dias_estimados'].median() / entregues['dias_entrega'].median()
    n['pct_atraso'] = (entregues['folga'] < 0).mean()
    n['mediana_entrega'] = entregues['dias_entrega'].median()
    n['mediana_estimado'] = entregues['dias_estimados'].median()

    t = (itens.merge(entregues[['dias_entrega']], left_on='order_id', right_index=True)
         .groupby('categoria')['dias_entrega'].agg(['median', 'size']))
    n['tempo_cat'] = t.loc[t['size'] >= 100, 'median'].sort_values()

    # satisfação
    faixas = pd.cut(-comp['folga'], [-np.inf, -7, 0, 3, 7, np.inf],
                    labels=['7+ dias antes', 'até 7 dias antes', '1 a 3 dias de atraso',
                            '4 a 7 dias de atraso', '8+ dias de atraso'])
    n['nota_faixa'] = comp.groupby(faixas, observed=True)['nota'].mean()
    n['nota1'] = comp.groupby('atrasado')['nota'].apply(lambda s: (s == 1).mean())
    n['nota_mes'] = comp.groupby('mes').agg(nota=('nota', 'mean'), atraso=('atrasado', 'mean'))
    por_cliente = comp.groupby('customer_unique_id')['nota'].mean()
    nivel = pd.Series(np.select([por_cliente > 3, por_cliente < 3], ['Satisfeito', 'Insatisfeito'], 'Neutro'),
                      index=por_cliente.index)
    n['niveis'] = nivel.value_counts(normalize=True).reindex(['Satisfeito', 'Neutro', 'Insatisfeito'])
    cli_atraso = comp.groupby('customer_unique_id')['atrasado'].any()
    n['sat_atraso'] = (nivel[cli_atraso] == 'Satisfeito').mean()
    n['sat_prazo'] = (nivel[~cli_atraso] == 'Satisfeito').mean()
    n['atraso_insat'] = cli_atraso[nivel == 'Insatisfeito'].mean()
    n['atraso_cli'] = cli_atraso.mean()

    # marketing
    itens_comp['fds'] = itens_comp['order_purchase_timestamp'].dt.day_of_week >= 5
    top10 = itens_comp[itens_comp['mes'].dt.year == 2018].groupby('categoria')['receita'].sum().nlargest(10).index
    fds = itens_comp[itens_comp['categoria'].isin(top10)].groupby('categoria').apply(
        lambda g: g.loc[g['fds'], 'receita'].sum() / g['receita'].sum(), include_groups=False)
    n['fds'] = fds.sort_values()
    n['fds_geral'] = itens_comp.loc[itens_comp['fds'], 'receita'].sum() / itens_comp['receita'].sum()

    todos = pd.read_csv(preparo.DADOS / 'dataset1.csv',
                        usecols=['order_id', 'order_status', 'order_purchase_timestamp', 'review_score',
                                 'order_delivered_customer_date', 'order_estimated_delivery_date'],
                        parse_dates=['order_purchase_timestamp', 'order_delivered_customer_date',
                                     'order_estimated_delivery_date']).drop_duplicates('order_id')
    mes = todos['order_purchase_timestamp'].dt.to_period('M')
    todos = todos[(mes >= preparo.INICIO) & (mes <= preparo.FIM)]
    entregue = todos['order_status'] == 'delivered'
    no_prazo = entregue & (todos['order_delivered_customer_date'] <= todos['order_estimated_delivery_date'])
    n['funil'] = pd.Series({'Pedidos feitos': len(todos), 'Entregues': entregue.sum(),
                            'Entregues no prazo': no_prazo.sum(),
                            'No prazo e nota 4 ou 5': (no_prazo & (todos['review_score'] >= 4)).sum()})

    # pagamentos
    qtd = pag['meio'].value_counts(normalize=True)
    valor = pag.groupby('meio')['payment_value'].sum() / pag['payment_value'].sum()
    ordem = ['Cartão de crédito', 'Boleto', 'Voucher', 'Cartão de débito']
    n['meios'] = pd.DataFrame({'qtd': qtd, 'valor': valor}).reindex(ordem)

    cartao = pag[(pag['meio'] == 'Cartão de crédito') & (pag['payment_installments'].between(1, 10))].copy()
    cartao['parcela'] = cartao['payment_value'] / cartao['payment_installments']
    parc = cartao.groupby('payment_installments').agg(qtd=('payment_value', 'size'), compra=('payment_value', 'mean'),
                                                      parcela=('parcela', 'mean'))
    n['parcelas'] = parc
    n['pct_parcelado'] = 1 - parc['qtd'].iloc[0] / parc['qtd'].sum()

    cat = itens.groupby('categoria').agg(fat=('receita', 'sum'), itens=('receita', 'size'), ticket=('price', 'mean'))
    cat = cat.sort_values('fat', ascending=False)
    cat['rank_itens'] = cat['itens'].rank(ascending=False, method='min').astype(int)
    n['cat_fat'] = cat
    n['fat_total'] = comp['receita'].sum()
    n['inflado'] = (df[(df['order_purchase_timestamp'].dt.to_period('M') >= preparo.INICIO)
                       & (df['order_purchase_timestamp'].dt.to_period('M') <= preparo.FIM)]['payment_value'].sum()
                    / n['fat_total'] - 1)
    return n


# ------------------------------------------------------------------ peças visuais

def texto(slide, x, y, w, h, conteudo, tam=16, cor=TEXTO, negrito=False, alinhar=PP_ALIGN.LEFT,
          ancora=MSO_ANCHOR.TOP, nome=None):
    caixa = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if nome:
        caixa.name = nome
    tf = caixa.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = ancora
    linhas = conteudo if isinstance(conteudo, list) else [conteudo]
    for i, linha in enumerate(linhas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = alinhar
        partes = linha if isinstance(linha, list) else [(linha, {})]
        for parte, fmt in partes:
            r = p.add_run()
            r.text = parte
            r.font.name = FONTE
            r.font.size = Pt(fmt.get('tam', tam))
            r.font.bold = fmt.get('negrito', negrito)
            r.font.color.rgb = fmt.get('cor', cor)
        if i < len(linhas) - 1:
            p.space_after = Pt(12)
    return caixa


def fundo(slide, cor):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = cor


def cabecalho(slide, secao, titulo, n_slide):
    texto(slide, 0.6, 0.38, 10, 0.3, secao.upper(), tam=12, cor=AZUL, negrito=True, nome='secao')
    texto(slide, 0.6, 0.68, 12.1, 1.2, titulo, tam=30, negrito=True, nome='titulo')
    texto(slide, 0.6, 7.0, 8, 0.25, 'Fonte: Olist, pedidos de jan/2017 a ago/2018', tam=10, cor=TEXTO_2, nome='fonte')
    texto(slide, 12.0, 7.0, 0.73, 0.25, str(n_slide), tam=10, cor=TEXTO_2, alinhar=PP_ALIGN.RIGHT, nome='numero')


def card(slide, x, y, w, h, numero, legenda, cor_num=AZUL, tam_num=40):
    forma = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    forma.adjustments[0] = 0.08
    forma.fill.solid()
    forma.fill.fore_color.rgb = FUNDO_CARD
    forma.line.fill.background()
    forma.shadow.inherit = False
    topo = y + 0.25
    texto(slide, x + 0.3, topo, w - 0.6, tam_num / 72 + 0.1, numero, tam=tam_num, cor=cor_num, negrito=True)
    texto(slide, x + 0.3, topo + tam_num / 72 + 0.25, w - 0.6, h - tam_num / 72 - 0.6, legenda, tam=14)


def nota(slide, x, y, w, linhas, tam=16):
    return texto(slide, x, y, w, 4, [[(l, {'tam': tam})] for l in linhas], tam=tam)


def estilo_grafico(chart, legenda=False):
    chart.has_title = False
    chart.font.name = FONTE
    chart.font.size = Pt(12)
    chart.font.color.rgb = TEXTO_2
    chart.has_legend = legenda
    if legenda:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(12)


def pular_rotulos(chart, passo):
    """Mostra um rótulo a cada `passo` categorias, na horizontal."""
    cat_ax = chart._chartSpace.find('.//' + qn('c:catAx'))
    skip = etree.SubElement(cat_ax, qn('c:tickLblSkip'))
    skip.set('val', str(passo))
    ancora = cat_ax.find(qn('c:noMultiLvlLbl'))
    if ancora is not None:
        ancora.addprevious(skip)
    body = cat_ax.find('.//' + qn('a:bodyPr'))
    if body is not None:
        body.set('rot', '0')
        body.set('vert', 'horz')


def grafico_barras(slide, x, y, w, h, categorias, valores, cores, fmt, horizontal=True, tam_rotulo=12, maximo=None,
                   cor_texto=TEXTO):
    dados = CategoryChartData(number_format=fmt)
    dados.categories = categorias
    dados.add_series('valor', valores)
    tipo = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    chart = slide.shapes.add_chart(tipo, Inches(x), Inches(y), Inches(w), Inches(h), dados).chart
    estilo_grafico(chart)
    plot = chart.plots[0]
    plot.gap_width = 45
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(tam_rotulo)
    dl.font.color.rgb = cor_texto
    va = chart.value_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale = 0
    if maximo is not None:
        va.maximum_scale = maximo
    ca = chart.category_axis
    ca.format.line.fill.background()
    ca.tick_labels.font.size = Pt(13)
    ca.tick_labels.font.color.rgb = cor_texto
    if horizontal:
        ca.reverse_order = True
    for i, cor in enumerate(cores):
        pt = plot.series[0].points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = cor
    return chart


def grafico_linhas(slide, x, y, w, h, categorias, series, fmt, rotulos=None, legenda=False, eixo_min=0,
                   eixo_max=None, passo=None):
    """series: lista de (nome, valores, cor, espessura)."""
    dados = CategoryChartData(number_format=fmt)
    dados.categories = categorias
    for nome, valores, _, _ in series:
        dados.add_series(nome, valores)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), dados).chart
    estilo_grafico(chart, legenda)
    for s, (_, _, cor, esp) in zip(chart.plots[0].series, series):
        s.smooth = False
        s.format.line.color.rgb = cor
        s.format.line.width = Pt(esp)
        s.marker.style = XL_MARKER_STYLE.CIRCLE
        s.marker.size = 6
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = cor
        s.marker.format.line.color.rgb = cor
    va = chart.value_axis
    va.minimum_scale = eixo_min
    if eixo_max is not None:
        va.maximum_scale = eixo_max
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xEC, 0xEC, 0xEC)
    va.format.line.fill.background()
    va.tick_labels.number_format = fmt
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(12)
    ca = chart.category_axis
    ca.format.line.color.rgb = CINZA
    ca.tick_labels.font.size = Pt(12)
    if passo:
        pular_rotulos(chart, passo)
    for i_serie, i_ponto, rotulo, pos in rotulos or []:
        dl = chart.plots[0].series[i_serie].points[i_ponto].data_label
        dl.has_text_frame = True
        dl.text_frame.text = rotulo
        dl.position = pos
        for r in dl.text_frame.paragraphs[0].runs:
            r.font.name = FONTE
            r.font.size = Pt(12)
            r.font.bold = True
            r.font.color.rgb = TEXTO
    return chart


def imagem_matriz(matriz, caminho):
    """Mapa de calor dia x hora, sem título (o título fica no slide)."""
    fig, ax = plt.subplots(figsize=(12.3, 3.9), dpi=200)
    ax.imshow(matriz.values, cmap='Blues', aspect='auto')
    limite = matriz.values.max() * 0.55
    for i in range(matriz.shape[0]):
        for j in range(matriz.shape[1]):
            v = matriz.iat[i, j]
            ax.text(j, i, mil(v), ha='center', va='center', fontsize=7.5,
                    color='white' if v > limite else '#191919', family='Calibri')
    ax.set_xticks(range(24), [f'{h}h' for h in range(24)], fontsize=10, color='#666666', family='Calibri')
    ax.set_yticks(range(7), DIAS, fontsize=11, color='#191919', family='Calibri')
    ax.tick_params(length=0)
    for lado in ax.spines.values():
        lado.set_visible(False)
    fig.tight_layout(pad=0.2)
    fig.savefig(caminho)
    plt.close(fig)


# ------------------------------------------------------------------ slides

def montar(n, pasta_tmp):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    info = prs.core_properties
    info.author = info.last_modified_by = 'Gabriel Couto Ricardo'
    info.title = 'Olist: do pedido à bolsa'
    info.comments = ''
    vazio = prs.slide_layouts[6]
    num = 0

    def novo(escuro=False):
        nonlocal num
        num += 1
        s = prs.slides.add_slide(vazio)
        fundo(s, ESCURO if escuro else BRANCO)
        return s

    mensal = n['mensal']
    periodo = n['periodo']
    var = periodo.loc[2018] / periodo.loc[2017] - 1
    mult_pedidos = periodo.loc[2018, 'pedidos'] / periodo.loc[2017, 'pedidos']
    pico = mensal['receita'].idxmax()
    meios = n['meios']
    parc = n['parcelas']
    cat = n['cat_fat']
    niveis = n['niveis']
    nota1 = n['nota1']
    funil = n['funil']

    # 1. capa
    s = novo(escuro=True)
    texto(s, 0.8, 1.9, 11.5, 0.4, 'PROJETO DE STORYTELLING COM DADOS', tam=14, cor=AZUL_CLARO, negrito=True)
    texto(s, 0.8, 2.4, 11.5, 2.2, 'O que 97 mil pedidos dizem sobre vendas, entregas, pagamentos e satisfação '
                                  'dos clientes da Olist', tam=40, cor=BRANCO, negrito=True)
    texto(s, 0.8, 4.75, 11, 0.4, 'E-commerce brasileiro, janeiro de 2017 a agosto de 2018', tam=18, cor=AZUL_CLARO)
    texto(s, 0.8, 6.4, 8, 0.4, 'Gabriel Couto Ricardo', tam=16, cor=BRANCO, negrito=True)
    s.notes_slide.notes_text_frame.text = (
        'Apresentação para a área de negócio e marketing. Em poucos minutos: como as vendas evoluíram, onde estão '
        'os gargalos de entrega, o quanto isso pesa na satisfação e o que os pagamentos dizem sobre o cliente.')

    # 2. resumo
    s = novo()
    cabecalho(s, 'Resumo', 'Quatro números para guardar', num)
    cards = [
        (f'{br(mult_pedidos)}x', 'pedidos de jan a ago de 2018 em relação ao mesmo período de 2017', AZUL),
        (f'{n["recompra"] * 100:.0f}%', 'dos clientes compraram mais de uma vez em 20 meses', LARANJA),
        (f'{nota1[True] * 100:.0f}%', f'dos pedidos atrasados levam nota 1, contra {nota1[False] * 100:.0f}% '
                                       'dos que chegam no prazo', LARANJA),
        (f'{niveis["Satisfeito"] * 100:.0f}%', 'dos clientes estão satisfeitos, acima da meta de 70%', AZUL),
    ]
    for i, (num_card, leg, cor) in enumerate(cards):
        card(s, 0.6 + i * 3.07, 2.2, 2.82, 2.7, num_card, leg, cor_num=cor)
    texto(s, 0.6, 5.5, 12, 1.0, 'As vendas cresceram trazendo clientes novos, mas quase nenhum volta. Entregar no '
                               'prazo e fazer o cliente comprar de novo são as duas maiores oportunidades.',
          tam=18, cor=TEXTO_2)
    s.notes_slide.notes_text_frame.text = (
        'Se a reunião acabar aqui, estes são os quatro números que importam. Os próximos slides mostram de onde '
        'cada um vem.')

    # 3. linha do tempo
    s = novo()
    cabecalho(s, 'Vendas', f'A receita mensal saiu de R$ {mensal["receita"].iloc[0] / 1e3:.0f} mil para a casa '
                           'de R$ 1 milhão e se manteve lá em 2018', num)
    cats = [f'{MESES[p.month - 1]}/{p.year % 100}' for p in mensal.index]
    i_pico = list(mensal.index).index(pico)
    grafico_linhas(s, 0.5, 1.9, 9.0, 4.9, cats, [('receita', list(mensal['receita'] / 1e6), AZUL, 3)],
                   '"R$ "0.0" mi"', passo=2, eixo_max=1.4,
                   rotulos=[(0, i_pico, f'Black Friday: R$ {br(mensal.loc[pico, "receita"] / 1e6)} mi',
                             XL_LABEL_POSITION.ABOVE),
                            (0, 0, f'R$ {mensal["receita"].iloc[0] / 1e3:.0f} mil', XL_LABEL_POSITION.RIGHT)])
    nota(s, 9.9, 2.3, 2.9, [
        '2017 foi de crescimento contínuo, mês a mês.',
        'Depois da Black Friday o volume não voltou ao nível anterior.',
        f'De jan a ago, 2018 teve {br(mult_pedidos)}x os pedidos do mesmo período de 2017.',
    ])
    s.notes_slide.notes_text_frame.text = (
        'O crescimento de 2017 é constante e a Black Friday funciona como um degrau: '
        'o patamar de 2018 fica perto do pico de novembro.')

    # 4. métricas horizontais
    s = novo()
    cabecalho(s, 'Vendas', 'O crescimento veio de clientes novos: o ticket médio ficou igual e quase ninguém '
                           'voltou a comprar', num)
    kpis = [
        (f'R$ {br(periodo.loc[2018, "receita"] / 1e6)} mi', 'receita', var['receita']),
        (mil(periodo.loc[2018, 'pedidos']), 'pedidos', var['pedidos']),
        (mil(periodo.loc[2018, 'clientes']), 'clientes únicos', var['clientes']),
        (f'R$ {periodo.loc[2018, "ticket"]:.0f}', 'ticket médio', var['ticket']),
    ]
    for i, (valor, nome, v) in enumerate(kpis):
        card(s, 0.6 + i * 3.07, 2.1, 2.82, 2.0, valor, f'{nome}, {v * 100:+.0f}% sobre 2017'.replace('.', ','),
             cor_num=AZUL if v > 0.05 else TEXTO_2, tam_num=34)
    card(s, 0.6, 4.4, 2.82, 2.2, f'{br(n["recompra"] * 100)}%', 'dos clientes fizeram mais de um pedido em 20 meses',
         cor_num=LARANJA, tam_num=34)
    nota(s, 3.8, 4.55, 8.9, [
        'Janeiro a agosto de 2018 comparado com o mesmo período de 2017.',
        'Receita, pedidos e clientes cresceram quase na mesma proporção. Cada cliente novo fez, em média, um pedido. '
        'Programas de recompra (e-mail pós-entrega, cupom para a segunda compra) têm muito espaço para crescer.',
    ], tam=15)

    # 5. matriz dia x hora (mapa de calor não existe como gráfico nativo do PowerPoint)
    s = novo()
    cabecalho(s, 'Vendas', 'Os pedidos se concentram entre 10h e 22h nos dias úteis; de madrugada quase ninguém compra',
              num)
    caminho = pasta_tmp / 'matriz.png'
    imagem_matriz(n['matriz'], caminho)
    s.shapes.add_picture(str(caminho), Inches(0.5), Inches(1.95), width=Inches(12.3))
    texto(s, 0.6, 5.95, 12, 0.3, 'Número de pedidos por dia da semana e hora da compra', tam=12, cor=TEXTO_2)
    texto(s, 0.6, 6.35, 12, 0.4, 'Campanhas e mídia rendem mais de segunda a quarta, à tarde e à noite. Domingo à noite '
                                 'também vende como dia útil.', tam=15)

    # 6. fim de semana por categoria
    s = novo()
    fds = n['fds']
    menor = fds.index[0]
    cabecalho(s, 'Vendas', f'{menor} quase some no fim de semana; presentes e casa seguram melhor', num)
    grafico_barras(s, 0.5, 1.9, 8.6, 5.0, list(fds.index[::-1]), list(fds.values[::-1]),
                   [AZUL if v > n['fds_geral'] else LARANJA if c == menor else CINZA
                    for c, v in zip(fds.index[::-1], fds.values[::-1])], '0%')
    card(s, 9.5, 2.1, 3.3, 2.2, f'{n["fds_geral"] * 100:.0f}%', 'da receita total cai no sábado e no domingo '
                                                                 '(seriam 29% se fosse igual todos os dias)',
         tam_num=36)
    texto(s, 9.5, 4.6, 3.3, 2.0, 'Campanhas de fim de semana fazem mais sentido para presentes e casa do que para '
                                 'informática, que parece ser compra de trabalho.', tam=15)
    texto(s, 0.6, 6.75, 9, 0.25, '% da receita de cada categoria que cai no fim de semana, 10 maiores categorias',
          tam=11, cor=TEXTO_2)

    # 7. categorias
    s = novo()
    top = n['top_cat_itens']
    top10 = top.head(10)
    pct5 = top.head(5).sum() / top.sum()
    cabecalho(s, 'Produtos', f'5 das {len(top)} categorias somam {pct5 * 100:.0f}% dos itens vendidos', num)
    grafico_barras(s, 0.5, 1.9, 8.6, 5.0, list(top10.index), list(top10.values),
                   [AZUL] * 5 + [CINZA] * 5, '#,##0')
    cid = n['top_cidades']
    card(s, 9.5, 2.1, 3.3, 2.15, f'{cid.iloc[0] / n["total_pedidos"] * 100:.0f}%',
         f'dos pedidos vêm da cidade de São Paulo, {br(cid.iloc[0] / cid.iloc[1])}x o Rio de Janeiro', tam_num=36)
    card(s, 9.5, 4.5, 3.3, 2.15, f'{cid.head(20).sum() / n["total_pedidos"] * 100:.0f}%',
         f'dos pedidos estão em 20 cidades, de {mil(len(cid))} atendidas', tam_num=36)

    # 8. faturamento por categoria
    s = novo()
    top_fat = cat.head(10)
    salto = (top_fat['rank_itens'] - pd.Series(range(1, 11), index=top_fat.index)).idxmax()
    r = top_fat.loc[salto]
    pos_fat = list(top_fat.index).index(salto) + 1
    cabecalho(s, 'Produtos', f'{salto} é só a {int(r.rank_itens)}ª categoria em itens, mas a {pos_fat}ª em faturamento',
              num)
    grafico_barras(s, 0.5, 1.9, 8.6, 5.0, list(top_fat.index), list(top_fat['fat'] / 1e6),
                   [AZUL if c == salto else CINZA for c in top_fat.index], '"R$ "0.0" mi"')
    card(s, 9.5, 2.1, 3.3, 2.15, f'R$ {r.ticket:.0f}', f'ticket médio em {salto.lower()}', tam_num=36)
    texto(s, 9.5, 4.55, 3.3, 2.0, 'Volume e faturamento contam histórias diferentes: categorias de ticket alto '
                                  'pesam mais na receita do que no número de itens.', tam=15)

    # 9. prazo estimado x real
    s = novo()
    prazo = n['prazo']
    cabecalho(s, 'Entrega', f'O prazo informado ao cliente é {br(n["razao_prazo"])}x o tempo real de entrega', num)
    cats = [f'{MESES[p.month - 1]}/{p.year % 100}' for p in prazo.index]
    grafico_linhas(s, 0.5, 1.9, 9.0, 4.9, cats,
                   [('prazo informado', list(prazo['estimado']), CINZA, 3),
                    ('entrega real', list(prazo['real']), AZUL, 3)],
                   '0" dias"', legenda=True, passo=2)
    card(s, 9.9, 2.1, 2.9, 2.15, f'{n["mediana_estimado"]:.0f} x {n["mediana_entrega"]:.0f}',
         'dias de prazo informado contra dias reais (medianas)', tam_num=36)
    card(s, 9.9, 4.5, 2.9, 2.15, f'{n["pct_atraso"] * 100:.0f}%', 'dos pedidos chegam depois do prazo',
         cor_num=LARANJA, tam_num=36)
    s.notes_slide.notes_text_frame.text = (
        'A folga evita atrasos, mas um prazo de três semanas na página do produto pode fazer o cliente desistir. '
        'Os últimos meses podem estar subestimados, porque a base termina pouco depois de agosto.')

    # 10. categorias rápidas e lentas
    s = novo()
    tc = n['tempo_cat']
    rapidas, lentas = tc.head(5), tc.tail(5).iloc[::-1]
    cabecalho(s, 'Entrega', f'{rapidas.index[0]} chega em {tc.iloc[0]:.0f} dias; '
                           f'{lentas.index[0].lower()}, em {lentas.iloc[0]:.0f}', num)
    texto(s, 0.6, 1.95, 5.8, 0.4, 'Mais rápidas', tam=16, negrito=True, cor=AZUL)
    grafico_barras(s, 0.5, 2.35, 5.9, 3.9, list(rapidas.index), list(rapidas.values),
                   [AZUL] + [CINZA] * 4, '0.0" dias"', maximo=lentas.max() * 1.35)
    texto(s, 6.9, 1.95, 5.8, 0.4, 'Mais lentas', tam=16, negrito=True, cor=LARANJA)
    grafico_barras(s, 6.8, 2.35, 5.9, 3.9, list(lentas.index), list(lentas.values),
                   [LARANJA] + [CINZA] * 4, '0.0" dias"', maximo=lentas.max() * 1.35)
    texto(s, 0.6, 6.45, 12, 0.4, f'Mediana de dias entre compra e entrega. Mediana geral: {br(n["mediana_entrega"])} dias. '
                                 'Só categorias com 100 itens ou mais.', tam=13, cor=TEXTO_2)

    # 11. atraso x nota
    s = novo()
    faixa = n['nota_faixa']
    cabecalho(s, 'Satisfação', f'Com atraso, a nota 1 passa de {nota1[False] * 100:.0f}% para '
                               f'{nota1[True] * 100:.0f}% dos pedidos', num)
    grafico_barras(s, 0.5, 1.9, 8.6, 4.8, list(faixa.index), list(faixa.values),
                   [AZUL, AZUL, LARANJA, LARANJA, LARANJA], '0.00', horizontal=False, maximo=5)
    card(s, 9.5, 2.1, 3.3, 2.15, f'{n["sat_atraso"] * 100:.0f}%', 'de satisfeitos entre clientes que tiveram '
                                                                  'algum pedido atrasado', cor_num=LARANJA, tam_num=36)
    card(s, 9.5, 4.5, 3.3, 2.15, f'{n["sat_prazo"] * 100:.0f}%', 'de satisfeitos entre quem recebeu tudo no prazo',
         tam_num=36)
    texto(s, 0.6, 6.75, 9, 0.25, 'Nota média (1 a 5) por situação da entrega em relação ao prazo prometido',
          tam=11, cor=TEXTO_2)
    s.notes_slide.notes_text_frame.text = (
        'Chegar antes do prazo não aumenta a nota: uma semana antes ou no dia dá praticamente o mesmo. '
        'Passou do prazo, a nota despenca.')

    # 12. nota por mês
    s = novo()
    nm = n['nota_mes']
    cats = [f'{MESES[p.month - 1]}/{p.year % 100}' for p in nm.index]
    piores = nm['nota'].nsmallest(3).index
    cabecalho(s, 'Satisfação', 'A nota caiu nos mesmos meses em que mais pedidos atrasaram', num)
    grafico_linhas(s, 0.5, 1.9, 9.0, 4.9, cats, [('nota média', list(nm['nota']), AZUL, 3)], '0.0',
                   eixo_min=3.5, eixo_max=4.5, passo=2,
                   rotulos=[(0, list(nm.index).index(p), br(nm.loc[p, 'nota'], 2),
                             XL_LABEL_POSITION.LEFT if p == piores[1] else XL_LABEL_POSITION.BELOW) for p in piores])
    card(s, 9.9, 2.1, 2.9, 2.15, br(nm['nota'].corr(nm['atraso']), 2),
         'correlação entre a nota do mês e o % de pedidos atrasados', cor_num=LARANJA, tam_num=36)
    meses_ruins = sorted(piores)
    texto(s, 9.9, 4.55, 2.9, 2.2, 'Atrasos nos piores meses: ' + ', '.join(
        f'{MESES[p.month - 1]}/{p.year % 100} {nm.loc[p, "atraso"] * 100:.0f}%' for p in meses_ruins)
        + '. A operação não acompanhou o pico de pedidos.', tam=15)

    # 13. satisfação
    s = novo()
    cabecalho(s, 'Satisfação', f'{niveis["Satisfeito"] * 100:.0f}% dos clientes estão satisfeitos, acima da meta '
                               'de 70%', num)
    card(s, 0.6, 2.1, 3.9, 2.4, f'{br(niveis["Satisfeito"] * 100)}%', 'dos clientes satisfeitos (média das notas '
                                                                     'acima de 3). Meta: 70%', tam_num=48)
    grafico_barras(s, 5.0, 1.9, 7.8, 3.0, list(niveis.index), list(niveis.values), [AZUL, CINZA, LARANJA], '0.0%')
    nota(s, 5.2, 5.1, 7.5, [
        f'{br(niveis["Insatisfeito"] * 100)}% dos clientes ficaram insatisfeitos. {n["atraso_insat"] * 100:.0f}% '
        f'deles tiveram algum pedido atrasado, contra {n["atraso_cli"] * 100:.0f}% dos clientes em geral.',
        'Móveis de escritório tem a pior nota (3,6) e a entrega mais lenta. Nos estados, a nota vai de 4,2 em SP a '
        '3,7 em RR.',
    ], tam=15)

    # 14. funil
    s = novo()
    perda = (funil.shift(1) - funil).iloc[1:]
    cabecalho(s, 'Satisfação', f'De cada 100 pedidos, {funil.iloc[-1] / funil.iloc[0] * 100:.0f} chegam no prazo '
                               'e recebem nota 4 ou 5', num)
    grafico_barras(s, 0.5, 1.9, 8.6, 4.6, list(funil.index), list(funil.values),
                   [AZUL_CLARO, AZUL_CLARO, AZUL_CLARO, AZUL], '#,##0', maximo=funil.iloc[0] * 1.15)
    card(s, 9.5, 2.1, 3.3, 2.15, f'-{mil(perda.iloc[-1])}', 'pedidos entregues no prazo que ainda não receberam '
                                                           'nota 4 ou 5', cor_num=LARANJA, tam_num=36)
    texto(s, 9.5, 4.55, 3.3, 2.0, 'A maior perda do funil está depois da entrega: qualidade do produto e descrição '
                                  'do anúncio também pesam.', tam=15)
    texto(s, 0.6, 6.75, 9, 0.25, 'Pedidos de jan/2017 a ago/2018, incluindo cancelados', tam=11, cor=TEXTO_2)

    # 15. meios de pagamento
    s = novo()
    cabecalho(s, 'Pagamentos', f'Cartão de crédito responde por {meios.loc["Cartão de crédito", "qtd"] * 100:.0f}% '
                               f'dos pagamentos e {meios.loc["Cartão de crédito", "valor"] * 100:.0f}% do valor', num)
    dados = CategoryChartData(number_format='0%')
    dados.categories = list(meios.index)
    dados.add_series('% dos pagamentos', list(meios['qtd']))
    dados.add_series('% do valor pago', list(meios['valor']))
    chart = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.9), Inches(8.6), Inches(4.9),
                               dados).chart
    estilo_grafico(chart, legenda=True)
    plot = chart.plots[0]
    plot.gap_width = 60
    plot.overlap = -10
    plot.has_data_labels = True
    plot.data_labels.number_format = '0%'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.font.size = Pt(12)
    plot.data_labels.font.color.rgb = TEXTO
    for serie, cor in zip(plot.series, [AZUL, AZUL_CLARO]):
        serie.format.fill.solid()
        serie.format.fill.fore_color.rgb = cor
    chart.value_axis.visible = False
    chart.value_axis.has_major_gridlines = False
    chart.category_axis.reverse_order = True
    chart.category_axis.format.line.fill.background()
    chart.category_axis.tick_labels.font.size = Pt(13)
    chart.category_axis.tick_labels.font.color.rgb = TEXTO
    nota(s, 9.6, 2.3, 3.2, [
        f'Boleto é o segundo meio, com {meios.loc["Boleto", "qtd"] * 100:.0f}% dos pagamentos.',
        'Voucher aparece em valores pequenos, como complemento de outro meio.',
    ])

    # 16. parcelas
    s = novo()
    mult = parc['compra'].iloc[-1] / parc['compra'].iloc[0]
    cabecalho(s, 'Pagamentos', f'Em 10x a compra média é {br(mult)}x a compra à vista, com parcela perto de '
                               f'R$ {parc["parcela"].iloc[-1]:.0f}', num)
    cats = [str(i) for i in parc.index]
    grafico_linhas(s, 0.5, 1.9, 9.0, 4.7, cats,
                   [('valor da compra', list(parc['compra']), AZUL, 3),
                    ('valor da parcela', list(parc['parcela']), LARANJA, 3)],
                   '"R$ "0', legenda=True,
                   rotulos=[(0, 9, f'R$ {parc["compra"].iloc[-1]:.0f}', XL_LABEL_POSITION.ABOVE),
                            (1, 9, f'R$ {parc["parcela"].iloc[-1]:.0f}', XL_LABEL_POSITION.ABOVE),
                            (0, 0, f'R$ {parc["compra"].iloc[0]:.0f}', XL_LABEL_POSITION.ABOVE)])
    card(s, 9.9, 2.1, 2.9, 2.15, f'{n["pct_parcelado"] * 100:.0f}%', 'das compras no cartão são parceladas',
         tam_num=36)
    texto(s, 9.9, 4.55, 2.9, 2.0, 'Nas opções mais usadas acima de 3x (4, 5, 6, 8 e 10) a parcela fica entre R$ 35 e '
                                  'R$ 42: o cliente escolhe o número de parcelas para caber no orçamento.', tam=15)
    texto(s, 0.6, 6.7, 9, 0.25, 'Número de parcelas no cartão de crédito (1 a 10, 99,6% dos pagamentos)', tam=11,
          cor=TEXTO_2)

    # 17. recomendações
    s = novo(escuro=True)
    texto(s, 0.6, 0.38, 10, 0.3, 'O QUE FAZER COM ISSO', tam=12, cor=AZUL_CLARO, negrito=True)
    texto(s, 0.6, 0.68, 12.1, 1.0, 'Cinco frentes de ação', tam=30, cor=BRANCO, negrito=True)
    acoes = [
        ('Entrega', 'Atraso é o que mais derruba a nota. Reforçar a operação nos picos e nas regiões mais distantes.'),
        ('Recompra', f'Só {n["recompra"] * 100:.0f}% dos clientes voltam. Cupom e e-mail pós-entrega para a '
                     'segunda compra.'),
        ('Black Friday', 'Planejar estoque e logística com antecedência: é o maior mês do ano e um dos '
                         'que mais atrasaram.'),
        ('Parcelamento', 'Destacar parcelamento sem juros em categorias de ticket alto, como relógios e móveis.'),
        ('Mídia', 'Dias úteis das 10h às 22h. No fim de semana, focar em presentes e casa.'),
    ]
    larg, gap = 2.26, 0.2
    for i, (tit, desc) in enumerate(acoes):
        x = 0.6 + i * (larg + gap)
        forma = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.1), Inches(larg), Inches(3.3))
        forma.adjustments[0] = 0.06
        forma.fill.solid()
        forma.fill.fore_color.rgb = RGBColor(0x1F, 0x33, 0x55)
        forma.line.fill.background()
        texto(s, x + 0.25, 2.35, larg - 0.5, 0.4, f'0{i + 1}', tam=26, cor=AZUL_CLARO, negrito=True)
        texto(s, x + 0.25, 3.0, larg - 0.5, 0.4, tit, tam=18, cor=BRANCO, negrito=True)
        texto(s, x + 0.25, 3.55, larg - 0.5, 2.3, desc, tam=14, cor=RGBColor(0xDD, 0xE6, 0xF3))


    # 18 a 23. o setor na bolsa (cenas 6 a 8)
    def novo_mercado():
        s = novo()
        fundo(s, M_FUNDO)
        return s

    def cabecalho_mercado(s, secao, titulo=None):
        texto(s, 0.6, 0.38, 10, 0.3, secao.upper(), tam=12, cor=M_OURO, negrito=True, nome='secao')
        if titulo:
            texto(s, 0.6, 0.68, 12.1, 1.2, titulo, tam=28, cor=M_TEXTO, negrito=True, nome='titulo')
        texto(s, 0.6, 7.0, 9, 0.25, 'Fonte: B3 (COTAHIST), Yahoo Finance e Banco Central (SGS)', tam=10,
              cor=M_TEXTO_2, nome='fonte')
        texto(s, 12.0, 7.0, 0.73, 0.25, str(num), tam=10, cor=M_TEXTO_2, alinhar=PP_ALIGN.RIGHT, nome='numero')

    def card_escuro(s, x, y, w, h, numero, legenda, cor_num, tam_num=40):
        forma = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        forma.adjustments[0] = 0.08
        forma.fill.solid()
        forma.fill.fore_color.rgb = M_PAINEL
        forma.line.color.rgb = RGBColor(0x26, 0x2D, 0x38)
        forma.shadow.inherit = False
        topo = y + 0.25
        texto(s, x + 0.3, topo, w - 0.6, tam_num / 72 + 0.1, numero, tam=tam_num, cor=cor_num, negrito=True)
        texto(s, x + 0.3, topo + tam_num / 72 + 0.25, w - 0.6, h - tam_num / 72 - 0.6, legenda, tam=14, cor=M_TEXTO_2)

    def figura(s, nome, x=0.6, y=1.0, w=12.1, h=5.75):
        from PIL import Image
        largura, altura = Image.open(FIGURAS / f'{nome}.png').size
        escala = min(w / largura, h / altura)
        lw, lh = largura * escala, altura * escala
        s.shapes.add_picture(str(FIGURAS / f'{nome}.png'), Inches(x + (w - lw) / 2), Inches(y + (h - lh) / 2),
                             Inches(lw), Inches(lh))

    mk = MERCADO
    pct_br = lambda v, casas=0: f'{v * 100:.{casas}f}%'.replace('.', ',')

    # abertura da parte de mercado
    s = novo_mercado()
    texto(s, 0.8, 1.3, 11.5, 0.4, 'PARTE 2: O SETOR NA BOLSA', tam=14, cor=M_OURO, negrito=True)
    texto(s, 0.8, 1.8, 11.5, 1.4, 'E-commerce, ações e risco na B3', tam=40, cor=M_TEXTO, negrito=True)
    texto(s, 0.8, 2.75, 11.5, 0.8, 'Dados oficiais da B3, preços do Yahoo Finance e CDI do Banco Central, de 2012 a '
                                  'novembro de 2026', tam=18, cor=M_TEXTO_2)
    for i, (numero, legenda, cor) in enumerate([
        (f'{br(mk["mglu_mult"])}x', f'MGLU3 de jan/2017 a ago/2018, contra {br(mk["olist_mult"])}x da receita da Olist', M_ALTA),
        (pct_br(mk['mglu_pico']), 'é quanto a MGLU3 estava abaixo do pico em novembro de 2026', M_BAIXA),
        (pct_br(mk['bova_aa'], 1), f'ao ano do BOVA11 de 2014 a 2026, contra {pct_br(mk["cdi_aa"], 1)} do CDI', M_OURO),
    ]):
        card_escuro(s, 0.8 + i * 3.95, 4.0, 3.65, 2.4, numero, legenda, cor)
    s.notes_slide.notes_text_frame.text = (
        'A segunda parte olha o mesmo setor pelo mercado financeiro: as ações de e-commerce, uma estratégia de '
        'trading com machine learning e um estudo de renda variável com 64 ações da B3.')

    # Olist contra a bolsa
    s = novo_mercado()
    cabecalho_mercado(s, 'Cena 6, o e-commerce na bolsa')
    figura(s, 'c6-2-olist-x-bolsa', y=0.85, h=6.0)
    s.notes_slide.notes_text_frame.text = (
        'Enquanto a Olist crescia, a Magazine Luiza foi uma das ações que mais subiram na B3. Mas a correlação mensal '
        'entre receita e ação é fraca: crescer junto não quer dizer andar junto.')

    # a ilusão do acerto
    s = novo_mercado()
    cabecalho_mercado(s, 'Cena 7, estratégia de trading',
                      f'O modelo acerta {pct_br(mk["xgb"])} do sinal de compra, mas repetir o sinal de ontem acerta '
                      f'{pct_br(mk["persistencia"])}')
    grafico_barras(s, 0.5, 2.0, 8.4, 4.6,
                   ['XGBoost, sinal de compra', 'Repetir o sinal de ontem', 'Melhor modelo, direção em 5 pregões',
                    'Chute fixo, direção em 5 pregões'],
                   [mk['xgb'], mk['persistencia'], mk['direcao_modelo'], mk['direcao_chute']],
                   [M_CIANO, M_TEXTO, M_CIANO, M_NEUTRO], '0%', maximo=1.1, cor_texto=M_TEXTO, tam_rotulo=14)
    texto(s, 9.4, 2.2, 3.3, 4.2, [
        [('O alvo do notebook original é feito com as mesmas médias móveis que entram no modelo.', {'tam': 15, 'cor': M_TEXTO_2})],
        [('Quando o alvo vira o futuro de verdade, o melhor modelo fica 2,4 pontos acima de um chute fixo, '
          'dentro da margem de erro.', {'tam': 15, 'cor': M_TEXTO_2})],
    ], tam=15, cor=M_TEXTO_2)
    s.notes_slide.notes_text_frame.text = (
        'Reproduzi um notebook popular do Kaggle com MGLU3. O resultado se repete, mas uma referência simples mostra '
        'que o modelo não está prevendo nada.')

    # backtest
    s = novo_mercado()
    cabecalho_mercado(s, 'Cena 7, backtest com custos')
    figura(s, 'c7-10-backtest', y=0.85, h=6.0)
    s.notes_slide.notes_text_frame.text = (
        'Seguir a tendência não aumentou o retorno por ter previsto o futuro: ele protegeu na queda. Em Mercado Livre, '
        'Amazon e S&P 500, ficar comprado foi melhor.')

    # carteiras
    s = novo_mercado()
    cabecalho_mercado(s, 'Cena 8, renda variável na B3',
                      'Todas as regras de carteira bateram o BOVA11; a mínima variância caiu menos')
    sh = mk['sharpe']
    cores_sh = {'Máximo Sharpe': M_ROSA, 'Momento': M_OURO, 'Mínima variância': M_ALTA, 'Igual peso': M_CIANO,
                'Inverso da volatilidade': M_ROXO, 'BOVA11': M_TEXTO}
    grafico_barras(s, 0.5, 2.0, 8.0, 4.6, list(sh), list(sh.values()), [cores_sh[k] for k in sh], '0.00',
                   maximo=0.65, cor_texto=M_TEXTO, tam_rotulo=14)
    texto(s, 0.6, 6.65, 8, 0.25, 'Sharpe sobre o CDI, jan/2014 a nov/2026, rebalanceamento mensal com custos',
          tam=11, cor=M_TEXTO_2)
    card_escuro(s, 9.0, 2.1, 3.75, 2.1, pct_br(mk['minvar_dd']),
                f'queda máxima da mínima variância, contra {pct_br(mk["bova_dd"])} do BOVA11', M_ALTA, tam_num=34)
    card_escuro(s, 9.0, 4.45, 3.75, 2.1, pct_br(mk['bova_aa'], 1),
                f'ao ano do BOVA11, menos de um ponto acima do CDI ({pct_br(mk["cdi_aa"], 1)})', M_OURO, tam_num=34)
    s.notes_slide.notes_text_frame.text = (
        'Máximo Sharpe e momento renderam mais, mas dependem do fator momento, que não é estatisticamente sólido no '
        'período. A mínima variância não precisa prever retorno.')

    # caudas
    s = novo_mercado()
    cabecalho_mercado(s, 'Cena 8, risco')
    figura(s, 'c8-2-caudas', y=0.95, h=4.9)
    texto(s, 0.6, 6.05, 12.1, 0.8, 'No backtest do VaR de 99% em um dia, só o método histórico passou no teste de '
                                   'Kupiec. Medir risco com a curva normal subestima os dias ruins.', tam=16, cor=M_TEXTO)
    s.notes_slide.notes_text_frame.text = (
        'Os piores dias do Ibovespa foram em março de 2020 e em 26/10/2026, todos perto de 14% de queda.')

    # método
    s = novo()
    cabecalho(s, 'Sobre a análise', 'Como os números foram calculados', num)
    card(s, 0.6, 2.1, 3.9, 2.5, f'+{n["inflado"] * 100:.0f}%', 'é quanto a receita fica inflada se o dataset for '
                                                               'somado sem tratar as repetições', cor_num=LARANJA)
    nota(s, 5.0, 2.1, 7.7, [
        'Cada linha do dataset é uma combinação de pedido, item e pagamento. Pedidos foram contados por ID único '
        'e a receita somada sem repetir pagamentos. Avaliações contam uma vez por pedido.',
        'Cancelados e indisponíveis ficaram de fora (menos no funil). A série usa os meses completos, '
        'de jan/2017 a ago/2018.',
        'Tempos de entrega e comparações entre categorias usam a mediana, menos sensível a pedidos extremos.',
        'Python (pandas, matplotlib, scikit-learn). Dados de mercado da B3, Yahoo Finance e Banco Central.',
    ], tam=15)
    return prs


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        prs = montar(calcular(), Path(tmp))
        saida = AQUI / 'olist-storytelling.pptx'
        prs.save(saida)
    print('salvo em', saida)
