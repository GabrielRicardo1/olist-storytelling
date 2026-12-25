"""Loading and preparation of the Olist data used in the notebooks.

dataset1.csv has one row per combination of order, item and payment (see scene 1).
The functions below build tables without that duplication: one row per order or one row per item.
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path('../data')

DATE_COLUMNS = ['order_purchase_timestamp', 'order_approved_at', 'order_delivered_carrier_date',
                'order_delivered_customer_date', 'order_estimated_delivery_date']

START, END = pd.Period('2017-01', 'M'), pd.Period('2018-08', 'M')

PAYMENT_NAMES = {
    'credit_card': 'Cartão de crédito', 'Credit Card': 'Cartão de crédito',
    'boleto': 'Boleto', 'Boleto': 'Boleto',
    'voucher': 'Voucher', 'Voucher': 'Voucher',
    'debit_card': 'Cartão de débito', 'Debit Card': 'Cartão de débito',
    'not_defined': 'Não definido',
}

_ACCENTS = {
    'Saude': 'Saúde', 'Relogios': 'Relógios', 'Moveis': 'Móveis', 'Decoracao': 'Decoração',
    'Informatica': 'Informática', 'Acessorios': 'Acessórios', 'Domesticas': 'Domésticas',
    'Eletronicos': 'Eletrônicos', 'Eletrodomesticos': 'Eletrodomésticos', 'Eletroportateis': 'Eletroportáteis',
    'Bebes': 'Bebês', 'Construcao': 'Construção', 'Iluminacao': 'Iluminação', 'Escritorio': 'Escritório',
    'Climatizacao': 'Climatização', 'Calcados': 'Calçados', 'Audio': 'Áudio', 'Musica': 'Música',
    'Tecnicos': 'Técnicos', 'Seguranca': 'Segurança', 'Servicos': 'Serviços', 'Sinalizacao': 'Sinalização',
    'Area': 'Área', 'Servico': 'Serviço', 'Cafe': 'Café', 'Portateis': 'Portáteis', 'Colchao': 'Colchão',
    'Industria': 'Indústria', 'Comercio': 'Comércio', 'Negocios': 'Negócios', 'Impressao': 'Impressão',
    'Sao': 'São', 'Brasilia': 'Brasília', 'Goiania': 'Goiânia', 'Niteroi': 'Niterói',
    'Florianopolis': 'Florianópolis', 'Jundiai': 'Jundiaí', 'Ribeirao': 'Ribeirão', 'Andre': 'André',
    'Jose': 'José', 'Joao': 'João', 'Vitoria': 'Vitória', 'Maceio': 'Maceió', 'Belem': 'Belém',
    'Uberlandia': 'Uberlândia', 'Cuiaba': 'Cuiabá', 'Petropolis': 'Petrópolis', 'Macapa': 'Macapá',
    'Taubate': 'Taubaté', 'Sumare': 'Sumaré', 'Marilia': 'Marília', 'Maringa': 'Maringá',
}

_CATEGORIES = {
    'Cama Mesa Banho': 'Cama, mesa e banho',
    'Beleza Saude': 'Beleza e saúde',
    'Esporte Lazer': 'Esporte e lazer',
    'Moveis Decoracao': 'Móveis e decoração',
    'Informatica Acessorios': 'Informática e acessórios',
    'Relogios Presentes': 'Relógios e presentes',
    'Ferramentas Jardim': 'Ferramentas e jardim',
    'Alimentos Bebidas': 'Alimentos e bebidas',
    'Fashion Calcados': 'Calçados',
    'Fashion Bolsas E Acessorios': 'Bolsas e acessórios',
    'Fashion Roupa Masculina': 'Roupa masculina',
    'Fashion Roupa Feminina': 'Roupa feminina',
    'Fashion Underwear E Moda Praia': 'Underwear e moda praia',
    'Moveis Cozinha Area De Servico Jantar E Jardim': 'Móveis de cozinha, jantar e jardim',
    'Construcao Ferramentas Construcao': 'Ferramentas de construção',
    'Construcao Ferramentas Iluminacao': 'Iluminação',
    'Construcao Ferramentas Seguranca': 'Segurança (construção)',
    'Construcao Ferramentas Jardim': 'Ferramentas de jardim',
    'Construcao Ferramentas Ferramentas': 'Ferramentas',
    'Portateis Casa Forno E Cafe': 'Fornos e cafeteiras',
    'Tablets Impressao Imagem': 'Tablets e impressão',
    'Cds Dvds Musicais': 'CDs e DVDs musicais',
    'Dvds Blu Ray': 'DVDs e Blu-ray',
    'Pcs': 'PCs',
    'Moveis Escritorio': 'Móveis de escritório',
    'Moveis Sala': 'Móveis de sala',
    'Moveis Quarto': 'Móveis de quarto',
    'Moveis Colchao E Estofado': 'Colchões e estofados',
    'Malas Acessorios': 'Malas e acessórios',
    'Industria Comercio E Negocios': 'Indústria, comércio e negócios',
    'Agro Industria E Comercio': 'Agroindústria e comércio',
    'Casa Construcao': 'Casa e construção',
    'Casa Conforto': 'Casa e conforto',
    'Casa Conforto 2': 'Casa e conforto 2',
    'Consoles Games': 'Consoles e games',
    'Artigos De Natal': 'Artigos de Natal',
    'Artigos De Festas': 'Artigos de festa',
    'Fraldas Higiene': 'Fraldas e higiene',
    'Cine Foto': 'Cinema e foto',
    'Livros Interesse Geral': 'Livros de interesse geral',
    'Fashion Esporte': 'Moda esportiva',
    'Fashion Roupa Infanto Juvenil': 'Roupa infantojuvenil',
}


def _add_accents(text):
    return ' '.join(_ACCENTS.get(w, w) for w in text.split())


def category_name(cat):
    if pd.isna(cat):
        return 'Sem categoria'
    if cat in _CATEGORIES:
        return _CATEGORIES[cat]
    name = _add_accents(cat)
    return name[0] + name[1:].lower()


def city_name(city, state=None):
    words = _add_accents(city).split()
    minor = {'De', 'Do', 'Dos', 'Da', 'Das', 'E'}
    name = ' '.join(w.lower() if i > 0 and w in minor else w for i, w in enumerate(words))
    return f'{name} ({state})' if state else name


def load():
    df = pd.read_csv(DATA_DIR / 'dataset1.csv', parse_dates=DATE_COLUMNS)
    return df[~df['order_status'].isin(['canceled', 'unavailable'])]


def orders_table(df):
    """One row per order, with deduplicated revenue and lead times in days.

    Column names stay in Portuguese because the notebooks use them as they are.
    """
    revenue = (df.drop_duplicates(['order_id', 'payment_sequential'])
               .groupby('order_id')['payment_value'].sum().rename('receita'))
    cols = DATE_COLUMNS + ['order_status', 'customer_unique_id', 'customer_city', 'customer_state']
    orders = df.drop_duplicates('order_id').set_index('order_id')[cols].join(revenue)

    purchase = orders['order_purchase_timestamp']
    day = pd.Timedelta(days=1)
    orders['mes'] = purchase.dt.to_period('M')
    orders['dias_entrega'] = (orders['order_delivered_customer_date'] - purchase) / day
    orders['dias_estimados'] = (orders['order_estimated_delivery_date'] - purchase) / day
    # slack in calendar days: the estimate is a date (always 00:00), so comparing it with the delivery timestamp
    # would count an order delivered in the afternoon of the promised day as late
    orders['folga'] = (orders['order_estimated_delivery_date'].dt.normalize()
                       - orders['order_delivered_customer_date'].dt.normalize()) / day
    orders['cidade'] = [city_name(c, st) for c, st in zip(orders['customer_city'], orders['customer_state'])]
    return orders


def items_table(df):
    """One row per item sold, with the item revenue (price + freight)."""
    items = df.drop_duplicates(['order_id', 'order_item_id']).copy()
    items['categoria'] = items['product_category_name'].map(category_name)
    items['receita'] = items['price'] + items['freight_value']
    items['mes'] = items['order_purchase_timestamp'].dt.to_period('M')
    return items[['order_id', 'order_item_id', 'categoria', 'price', 'freight_value', 'receita',
                  'order_purchase_timestamp', 'mes']]


def load_payments():
    payments = pd.read_csv(DATA_DIR / 'dataset2.csv')
    payments['meio'] = payments['payment_type'].map(PAYMENT_NAMES)
    return payments
