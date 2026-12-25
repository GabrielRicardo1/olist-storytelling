"""Tests for notebooks/prep.py on a small synthetic sample shaped like the Olist dataset.

dataset1.csv has one row per (order, item, payment) combination, so the sample repeats orders on purpose:
the prep functions must count each order, payment and item once.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'notebooks'))
import prep  # noqa: E402


def _row(order, item, seq, ptype, value, status='delivered', bought='2017-03-01 10:00:00',
         delivered='2017-03-06 10:00:00', estimated='2017-03-21 00:00:00', price=50.0, freight=10.0,
         category='Cama Mesa Banho', customer='c1', city='Sao Paulo', state='SP'):
    return {
        'order_id': order, 'order_status': status, 'order_purchase_timestamp': bought,
        'order_approved_at': bought, 'order_delivered_carrier_date': bought,
        'order_delivered_customer_date': delivered, 'order_estimated_delivery_date': estimated,
        'order_item_id': float(item), 'price': price, 'freight_value': freight, 'payment_sequential': seq,
        'payment_type': ptype, 'payment_value': value, 'product_category_name': category,
        'customer_unique_id': customer, 'customer_city': city, 'customer_state': state,
    }


def _sample():
    rows = []
    # o1: 2 items x 2 payments = 4 rows; real revenue 100 + 20 = 120
    for item in (1, 2):
        rows.append(_row('o1', item, 1, 'Credit Card', 100.0))
        rows.append(_row('o1', item, 2, 'Voucher', 20.0))
    # o2: delivered 2 days after the estimate
    rows.append(_row('o2', 1, 1, 'Boleto', 80.0, delivered='2017-04-12 12:00:00', estimated='2017-04-10 12:00:00',
                     bought='2017-04-01 12:00:00', price=70.0, freight=10.0, category='Moveis Decoracao',
                     customer='c2', city='Rio De Janeiro', state='RJ'))
    # o3 and o4: excluded statuses
    rows.append(_row('o3', 1, 1, 'Credit Card', 30.0, status='canceled', customer='c3'))
    rows.append(_row('o4', 1, 1, 'Credit Card', 40.0, status='unavailable', customer='c4'))
    # o5: not delivered yet, unknown category, three payments on one item
    for seq in (1, 2, 3):
        rows.append(_row('o5', 1, seq, 'Debit Card', 10.0, status='shipped', delivered='', category=None,
                         customer='c1', bought='2018-08-15 09:30:00', estimated='2018-09-01 00:00:00'))
    # repeat customers and noise rows to make a few dozen lines
    for i in range(6, 36):
        bought = pd.Timestamp('2018-01-03 08:00:00') + pd.Timedelta(days=7 * i)
        rows.append(_row(f'o{i}', 1, 1, 'Credit Card', 25.0 + i, customer=f'c{i % 7}', bought=str(bought),
                         delivered=str(bought + pd.Timedelta(days=4 + i % 9)),
                         estimated=str((bought + pd.Timedelta(days=20)).normalize()), category='Utilidades Domesticas'))
    return pd.DataFrame(rows)


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    _sample().to_csv(tmp_path / 'dataset1.csv', index=False)
    pd.DataFrame({
        'order_id': ['o1', 'o1', 'o2', 'o6', 'o7'],
        'payment_sequential': [1, 2, 1, 1, 1],
        'payment_type': ['credit_card', 'voucher', 'boleto', 'debit_card', 'not_defined'],
        'payment_installments': [3, 1, 1, 1, 1],
        'payment_value': [100.0, 20.0, 80.0, 31.0, 32.0],
    }).to_csv(tmp_path / 'dataset2.csv', index=False)
    monkeypatch.setattr(prep, 'DATA_DIR', tmp_path)
    return tmp_path


def test_load_drops_canceled_and_unavailable_and_parses_dates(data_dir):
    df = prep.load()
    assert len(_sample()) == 40
    assert len(df) == 38
    assert not df['order_status'].isin(['canceled', 'unavailable']).any()
    for col in prep.DATE_COLUMNS:
        assert pd.api.types.is_datetime64_any_dtype(df[col]), col


def test_orders_table_has_one_row_per_order_and_deduplicated_revenue(data_dir):
    df = prep.load()
    orders = prep.orders_table(df)
    assert orders.index.is_unique
    assert len(orders) == df['order_id'].nunique() == 33
    # o1 appears in 4 rows; summing payment_value directly would double its revenue
    assert df.loc[df['order_id'] == 'o1', 'payment_value'].sum() == 240.0
    assert orders.loc['o1', 'receita'] == pytest.approx(120.0)
    assert orders.loc['o5', 'receita'] == pytest.approx(30.0)
    assert orders['receita'].sum() == pytest.approx(
        df.drop_duplicates(['order_id', 'payment_sequential'])['payment_value'].sum())


def test_orders_table_lead_times_in_fractional_days(data_dir):
    orders = prep.orders_table(prep.load())
    o1, o2 = orders.loc['o1'], orders.loc['o2']
    assert o1['dias_entrega'] == pytest.approx(5.0)
    assert o1['dias_estimados'] == pytest.approx(19 + 14 / 24)
    assert o1['folga'] > 0
    assert o2['folga'] == pytest.approx(-2.0)  # late
    assert pd.isna(orders.loc['o5', 'dias_entrega'])  # not delivered yet
    assert o1['mes'] == pd.Period('2017-03', 'M')
    assert o2['cidade'] == 'Rio de Janeiro (RJ)'


def test_slack_compares_calendar_dates_not_timestamps(data_dir):
    # the estimate comes as a date at 00:00; delivering at 3 pm on that day is on time, not 0.6 day late
    rows = [_row('d0', 1, 1, 'Boleto', 50.0, delivered='2017-05-10 15:00:00', estimated='2017-05-10 00:00:00'),
            _row('d1', 1, 1, 'Boleto', 50.0, delivered='2017-05-11 15:00:00', estimated='2017-05-10 00:00:00'),
            _row('e1', 1, 1, 'Boleto', 50.0, delivered='2017-05-09 23:59:00', estimated='2017-05-10 00:00:00')]
    pd.DataFrame(rows).to_csv(data_dir / 'dataset1.csv', index=False)
    orders = prep.orders_table(prep.load())
    assert orders.loc['d0', 'folga'] == 0
    assert not orders.loc['d0', 'folga'] < 0  # on the promised day: on time
    assert orders.loc['d1', 'folga'] == -1  # one day after: 1 day late
    assert orders.loc['e1', 'folga'] == 1  # the evening before: 1 day early


def test_items_table_has_one_row_per_item_with_price_plus_freight(data_dir):
    items = prep.items_table(prep.load())
    assert not items.duplicated(['order_id', 'order_item_id']).any()
    assert len(items[items['order_id'] == 'o1']) == 2
    assert (items['receita'] == items['price'] + items['freight_value']).all()
    by_order = items.set_index(['order_id', 'order_item_id'])
    assert by_order.loc[('o1', 1.0), 'categoria'] == 'Cama, mesa e banho'
    assert by_order.loc[('o2', 1.0), 'categoria'] == 'Móveis e decoração'
    assert by_order.loc[('o5', 1.0), 'categoria'] == 'Sem categoria'


@pytest.mark.parametrize('raw, expected', [
    ('Cama Mesa Banho', 'Cama, mesa e banho'),
    ('Utilidades Domesticas', 'Utilidades domésticas'),
    ('Eletronicos', 'Eletrônicos'),
    ('Pcs', 'PCs'),
    (None, 'Sem categoria'),
])
def test_category_name(raw, expected):
    assert prep.category_name(raw) == expected


@pytest.mark.parametrize('city, state, expected', [
    ('Sao Paulo', 'SP', 'São Paulo (SP)'),
    ('Rio De Janeiro', None, 'Rio de Janeiro'),
    ('Santo Andre', 'SP', 'Santo André (SP)'),
    ('Sao Jose Dos Campos', 'SP', 'São José dos Campos (SP)'),
])
def test_city_name(city, state, expected):
    assert prep.city_name(city, state) == expected


def test_load_payments_maps_payment_types(data_dir):
    payments = prep.load_payments()
    assert payments['meio'].tolist() == ['Cartão de crédito', 'Voucher', 'Boleto', 'Cartão de débito', 'Não definido']


def test_analysis_window_covers_full_months():
    assert prep.START == pd.Period('2017-01', 'M')
    assert prep.END == pd.Period('2018-08', 'M')
    assert len(pd.period_range(prep.START, prep.END, freq='M')) == 20
