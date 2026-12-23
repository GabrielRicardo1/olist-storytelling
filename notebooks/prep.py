"""Leitura e preparação dos dados do Olist usados nos notebooks.

O dataset1.csv tem uma linha por combinação de pedido, item e pagamento (ver cena 1).
As funções abaixo montam tabelas sem repetição: uma linha por pedido ou uma linha por item.
"""
from pathlib import Path

import pandas as pd

DADOS = Path('../dados')

DATAS = ['order_purchase_timestamp', 'order_approved_at', 'order_delivered_carrier_date',
         'order_delivered_customer_date', 'order_estimated_delivery_date']

INICIO, FIM = pd.Period('2017-01', 'M'), pd.Period('2018-08', 'M')

NOMES_PAGAMENTO = {
    'credit_card': 'Cartão de crédito', 'Credit Card': 'Cartão de crédito',
    'boleto': 'Boleto', 'Boleto': 'Boleto',
    'voucher': 'Voucher', 'Voucher': 'Voucher',
    'debit_card': 'Cartão de débito', 'Debit Card': 'Cartão de débito',
    'not_defined': 'Não definido',
}

_ACENTOS = {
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

_CATEGORIAS = {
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


def _acentuar(texto):
    return ' '.join(_ACENTOS.get(p, p) for p in texto.split())


def nome_categoria(cat):
    if pd.isna(cat):
        return 'Sem categoria'
    if cat in _CATEGORIAS:
        return _CATEGORIAS[cat]
    nome = _acentuar(cat)
    return nome[0] + nome[1:].lower()


def nome_cidade(cidade, uf=None):
    palavras = _acentuar(cidade).split()
    menores = {'De', 'Do', 'Dos', 'Da', 'Das', 'E'}
    nome = ' '.join(p.lower() if i > 0 and p in menores else p for i, p in enumerate(palavras))
    return f'{nome} ({uf})' if uf else nome


def carregar():
    df = pd.read_csv(DADOS / 'dataset1.csv', parse_dates=DATAS)
    return df[~df['order_status'].isin(['canceled', 'unavailable'])]


def tabela_pedidos(df):
    """Uma linha por pedido, com receita sem repetição e prazos em dias."""
    receita = (df.drop_duplicates(['order_id', 'payment_sequential'])
               .groupby('order_id')['payment_value'].sum().rename('receita'))
    cols = DATAS + ['order_status', 'customer_unique_id', 'customer_city', 'customer_state']
    ped = df.drop_duplicates('order_id').set_index('order_id')[cols].join(receita)

    compra = ped['order_purchase_timestamp']
    dia = pd.Timedelta(days=1)
    ped['mes'] = compra.dt.to_period('M')
    ped['dias_entrega'] = (ped['order_delivered_customer_date'] - compra) / dia
    ped['dias_estimados'] = (ped['order_estimated_delivery_date'] - compra) / dia
    ped['folga'] = (ped['order_estimated_delivery_date'] - ped['order_delivered_customer_date']) / dia
    ped['cidade'] = [nome_cidade(c, uf) for c, uf in zip(ped['customer_city'], ped['customer_state'])]
    return ped


def tabela_itens(df):
    """Uma linha por item vendido, com receita do item (preço + frete)."""
    itens = df.drop_duplicates(['order_id', 'order_item_id']).copy()
    itens['categoria'] = itens['product_category_name'].map(nome_categoria)
    itens['receita'] = itens['price'] + itens['freight_value']
    itens['mes'] = itens['order_purchase_timestamp'].dt.to_period('M')
    return itens[['order_id', 'order_item_id', 'categoria', 'price', 'freight_value', 'receita',
                  'order_purchase_timestamp', 'mes']]


def carregar_pagamentos():
    pag = pd.read_csv(DADOS / 'dataset2.csv')
    pag['meio'] = pag['payment_type'].map(NOMES_PAGAMENTO)
    return pag
