import pandas as pd
from src.stock_data import FilingSource, CIKS
from src.lam_filing import lam_periods
from src.valuation_data import historical_valuation


def test_lam_fiscal_dates_and_missing_revenue():
    source = FilingSource()
    source.live_blocked = True
    facts, _ = source.get('LRCX', CIKS['LRCX'])
    prices = pd.DataFrame({'Stock Splits':[10,0], 'Close':[100,100]},
                          index=pd.to_datetime(['2024-10-03','2026-10-23']))
    recent = [{'period':'2026-09-30','operating_profit':3283727000},
              {'period':'2026-06-30','inventory':4276111000}]
    quarters = lam_periods(recent, facts, prices)
    assert len(quarters) == len({row['period'][:7] for row in quarters}) == 20
    assert quarters[0]['period'] == '2026-09-27'
    assert quarters[0]['revenue'] == 8219418000
    assert round(quarters[0]['operating_margin'],1) == 40
    assert quarters[1]['revenue'] == 6722238000
    assert quarters[1]['eps'] == 1.81
    assert quarters[1]['inventory'] == 4276111000
    assert lam_periods(recent[1:], facts, prices, annual=True)[0]['revenue'] == 23232690000
    assert historical_valuation('LRCX',facts,prices)[-1]['eps'] > 0
    assert 'revenue' not in recent[0]


def test_lam_empty_filings_leave_provider_intact():
    rows = [{'period':'2026-12-31','revenue':123}]
    assert lam_periods(rows, {}, None) == rows
