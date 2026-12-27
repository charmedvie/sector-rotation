"""Reconcile Lam's Sunday fiscal closes with month-end provider labels."""
from datetime import date
from .valuation_data import _records, _adjust
from .filing_quarters import filing_quarters, FLOWS


def lam_periods(rows, facts, history, annual=False):
    if not facts:
        return rows
    lo, hi = (350, 380) if annual else (75, 103)
    splits = None
    if history is not None and 'Stock Splits' in history:
        splits = [(d.date(), float(v)) for d, v in history['Stock Splits'].items() if v > 0]
    values = {}
    for key, unit in [('revenue','USD'), ('eps','USD/shares'), ('shares','shares')]:
        if key != 'revenue' and splits is None:
            continue
        for record in _records(facts, FLOWS[key], unit, True):
            _, end, start, *_ = record
            if lo <= (end-start).days <= hi:
                values.setdefault(end, {})[key] = _adjust(record, key, splits or [])
    if not annual:
        # Q4 is the fiscal year less nine months for revenue only. EPS and
        # weighted shares come directly from the October 2026 earnings release.
        for rec in _records(facts, FLOWS['revenue'], 'USD', True):
            if 350 <= (rec[1]-rec[2]).days <= 380:
                values.setdefault(rec[1], {})
        if splits is not None and date(2026,6,28) in values:
            factor = 1
            for day, ratio in splits:
                if day > date(2026,10,21):
                    factor *= ratio
            values[date(2026,6,28)].setdefault('eps', 1.81/factor)
            values[date(2026,6,28)].setdefault('shares', 1256032000*factor)
    merged = {}
    for row in rows:
        day = date.fromisoformat(row['period'])
        match = next((end for end in values if abs((end-day).days) <= 7), day)
        out = merged.setdefault(match, {'period':match.isoformat()})
        out.update({k:v for k,v in row.items() if k != 'period' and v is not None})
    for end, row in merged.items():
        for key, value in values.get(end, {}).items():
            row.setdefault(key, value)
    result = [merged[k] for k in sorted(merged, reverse=True)]
    if not annual and result and result[0].get('revenue'):
        result = filing_quarters(result, facts, history)
    for row in result:
        if row.get('revenue',0)>0:
            for field, margin in [('gross_profit','gross_margin'),('operating_profit','operating_margin'),('pretax','pretax_margin'),('net_income','net_margin')]:
                if field in row:
                    row.setdefault(margin, 100*row[field]/row['revenue'])
    return result
