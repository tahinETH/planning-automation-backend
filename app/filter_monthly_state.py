"""Validate saved monthly source evidence; no scheduling or production mutation."""
import calendar
import json
import math
import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo
from .filter_monthly_import import RULES, DIRECT, label_key, MAX, consecutive_months
from .order_import import FILTER_DAILY_PRODUCTS


def _month_range(start_date, end_date, year):
    if start_date > end_date or start_date < f'{year}-01-01' or end_date > f'{year + 1}-12-31':
        return None
    sy, sm = int(start_date[:4]), int(start_date[5:7])
    ey, em = int(end_date[:4]), int(end_date[5:7])
    count = (ey - sy) * 12 + (em - sm) + 1
    if not 1 <= count <= 12:
        return None
    months = []
    y, m = sy, sm
    for _ in range(count):
        months.append(f'{y}-{m:02d}')
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def resolve_filter_monthly_months(data: dict) -> list[str]:
    year = data.get('year')
    if type(year) is not int or not 2000 <= year <= 2100:
        raise ValueError('Aylık müşteri yılı geçersiz.')
    raw_months = data.get('months')
    if raw_months is None:
        return [f'{year:04d}-{m:02d}' for m in range(1, 13)]
    if not isinstance(raw_months, list) or len(raw_months) != 12:
        raise ValueError('Aylık müşteri ay listesi 12 ay olmalıdır.')
    for item in raw_months:
        if not isinstance(item, str) or not re.fullmatch(r'(20\d{2})-(0[1-9]|1[0-2])', item):
            raise ValueError('Aylık müşteri ay biçimi geçersiz.')
        if not 2000 <= int(item[:4]) <= 2100:
            raise ValueError('Aylık müşteri ay yılı geçersiz.')
    if int(raw_months[0][:4]) != year or raw_months != consecutive_months(raw_months[0]):
        raise ValueError('Aylık müşteri ayları ardışık 12 ay olmalıdır.')
    return raw_months


def filter_monthly_date_bounds(months: list[str]) -> tuple[str, str]:
    first = f'{months[0]}-01'
    end_y, end_m = int(months[-1][:4]), int(months[-1][5:7])
    last = date(end_y, end_m, calendar.monthrange(end_y, end_m)[1]).isoformat()
    return first, last

def validate_filter_initial_stock_setup(seed):
    audit=seed.get('filterInitialStockSetup')
    if audit is None: return
    def fail(): raise ValueError('Başlangıç sayım kaydı geçersiz.')
    def integer(n): return type(n) is int and 0<=n<=MAX
    if seed.get('productionArea')!='cubuk-filtre' or not isinstance(audit,dict): fail()
    try:
        if date.fromisoformat(audit['cutoffDate']).isoformat()!=audit['cutoffDate']: fail()
        recorded=datetime.fromisoformat(audit['recordedAt'].replace('Z','+00:00'))
        if recorded.tzinfo is None: fail()
    except (KeyError,TypeError,ValueError,AttributeError): fail()
    source=audit.get('sourceRows')
    rows=audit.get('rows')
    known={p.get('product') for p in seed.get('products',[])}
    if not isinstance(source,list) or not 0<len(source)<=100 or not isinstance(rows,list) or len(rows)!=len(source): fail()
    seen=set()
    for row in source:
        if not isinstance(row,dict) or row.get('product') not in known or row['product'] in seen: fail()
        seen.add(row['product'])
        if any(key not in row or row[key] is not None and not integer(row[key]) for key in ('delivered','visual','heat','milling','grinding')): fail()
    reviewed=set()
    for row in rows:
        if not isinstance(row,dict) or row.get('product') not in seen or row['product'] in reviewed or any(not integer(row.get(k)) for k in ('visual','heat','milling','grinding')): fail()
        if row['visual']+row['heat']>MAX or 'delivered' in row and not integer(row['delivered']): fail()
        reviewed.add(row['product'])
    key=json.dumps([audit['cutoffDate'],sorted([[r['product'],r['visual'],r['heat'],r['milling'],r['grinding']] for r in source])],ensure_ascii=False,separators=(',',':'))
    if audit.get('sourceKey')!=key: fail()
    validate_filter_delivery_baseline(audit.get('deliveryBaseline'),known)

def validate_filter_delivery_baseline(baseline,known):
    def fail(): raise ValueError('Teslimat kesim kaydı geçersiz.')
    def integer(n): return type(n) is int and 0<=n<=MAX
    if baseline is not None:
        if not isinstance(baseline,dict) or type(baseline.get('year')) is not int or not 2000<=baseline['year']<=2100: fail()
        try:
            snapshot=date.fromisoformat(baseline['snapshotDate'])
            imported=datetime.fromisoformat(baseline['importedAt'].replace('Z','+00:00'))
            cutoff=datetime.fromisoformat(baseline['shipmentsThrough'].replace('Z','+00:00'))
            if imported.tzinfo is None or cutoff.tzinfo is None or snapshot>imported.astimezone(ZoneInfo('Europe/Istanbul')).date(): fail()
            if cutoff!=min(imported,datetime.combine(snapshot,time(23,59,59,999000),tzinfo=ZoneInfo('Europe/Istanbul'))): fail()
        except (KeyError,ValueError,AttributeError,TypeError): fail()
        handovers=baseline.get('handovers')
        if not isinstance(handovers,list) or len(handovers)>720: fail()
        keys=set()
        allowed_baseline_years = {str(baseline['year']), str(baseline['year'] + 1)}
        for row in handovers:
            if (not isinstance(row,dict) or row.get('product') not in known or not isinstance(row.get('month'),str)
                    or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', row['month'])
                    or row['month'][:4] not in allowed_baseline_years
                    or not integer(row.get('quantity'))):
                fail()
            key=(row['product'],row['month'])
            if key in keys: fail()
            keys.add(key)

def validate_filter_monthly_state(seed):
    validate_filter_initial_stock_setup(seed)
    baselines=seed.get('filterMonthlyDeliveryBaselines')
    if baselines is not None:
        if seed.get('productionArea')!='cubuk-filtre' or not isinstance(baselines,list) or len(baselines)>101: raise ValueError('Teslimat kesim listesi geçersiz.')
        seen_years=set()
        for baseline in baselines:
            validate_filter_delivery_baseline(baseline,{p.get('product') for p in seed.get('products',[])})
            if not isinstance(baseline,dict) or baseline['year'] in seen_years: raise ValueError('Teslimat kesim yılı tekrarlı.')
            seen_years.add(baseline['year'])
    data = seed.get('monthlyCustomerDemand')
    if data is None: return
    def fail(): raise ValueError('Aylık müşteri kaynağı, adetleri veya tarihleri geçersiz.')
    def integer(n): return type(n) is int and 0 <= n <= MAX
    def valid_date(s):
        try: return isinstance(s,str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}',s)) and date.fromisoformat(s).isoformat()==s
        except ValueError: return False
    def twelve(xs): return isinstance(xs,list) and len(xs)==12 and all(integer(n) for n in xs)
    def instant(s):
        if not isinstance(s,str): fail()
        try: value=datetime.fromisoformat(s.replace('Z','+00:00'))
        except ValueError: fail()
        if value.tzinfo is None: fail()
        return value
    if seed.get('productionArea') != 'cubuk-filtre' or not isinstance(data,dict) or data.get('format') != 'filter-monthly' or seed.get('dailyCustomerDemand') or seed.get('customerDemand'): fail()
    year=data.get('year'); days=data.get('workingDays')
    if type(year) is not int or not 2000<=year<=2100 or not isinstance(days,list) or len(days)!=12 or any(type(n) not in (int,float) or not math.isfinite(n) or not 0<=n<=31 or n*2%1 for n in days): fail()
    try:
        months = resolve_filter_monthly_months(data)
    except ValueError:
        fail()
    calendar_rollover = months[0] == f'{year:04d}-01' and months[-1] == f'{year:04d}-12'
    if not all(valid_date(data.get(k)) for k in ('startDate','endDate','snapshotDate')): fail()
    if calendar_rollover:
        active_months = _month_range(data['startDate'], data['endDate'], year)
        if active_months is None: fail()
        allowed_years = {str(year), str(year + 1)}
    else:
        first_day, last_day = filter_monthly_date_bounds(months)
        if data['startDate']>data['endDate'] or data['startDate']<first_day or data['endDate']>last_day: fail()
        active_months = [m for m in months if data['startDate'][:7]<=m<=data['endDate'][:7]]
        allowed_years = {m[:4] for m in months}
    manual_delivery = data.get('manualDeliveryMode')
    if manual_delivery is not None and type(manual_delivery) is not bool: fail()
    manual_delivery = bool(manual_delivery)
    imported=instant(data.get('importedAt')); metadata=seed.get('orderImport') or {}
    if not isinstance(metadata,dict): fail()
    if data['snapshotDate']>imported.astimezone(ZoneInfo('Europe/Istanbul')).date().isoformat(): fail()
    cutoff=instant(metadata.get('shipmentsThrough'))
    baseline=data.get('deliveryBaseline')
    baseline_imported=imported; baseline_snapshot=data['snapshotDate']
    if baseline is not None:
        if not isinstance(baseline,dict) or baseline.get('year')!=year or not valid_date(baseline.get('snapshotDate')): fail()
        baseline_imported=instant(baseline.get('importedAt')); baseline_snapshot=baseline['snapshotDate']
        if baseline_imported>imported or baseline_snapshot>data['snapshotDate']: fail()
        if instant(baseline.get('shipmentsThrough'))!=cutoff: fail()
        baseline_handovers=baseline.get('handovers')
        if not isinstance(baseline_handovers,list) or len(baseline_handovers)>720: fail()
        baseline_keys=set()
        for h in baseline_handovers:
            if (not isinstance(h,dict) or not isinstance(h.get('product'),str) or not isinstance(h.get('month'),str)
                    or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', h['month'])
                    or h['month'][:4] not in allowed_years
                    or not integer(h.get('quantity'))):
                fail()
            key=(h['product'],h['month'])
            if key in baseline_keys: fail()
            baseline_keys.add(key)
    expected=min(baseline_imported,datetime.combine(date.fromisoformat(baseline_snapshot),time(23,59,59,999000),tzinfo=ZoneInfo('Europe/Istanbul')))
    if instant(metadata.get('importedAt')) != imported: fail()
    if baseline is None:
        if cutoff > expected or cutoff.astimezone(ZoneInfo('Europe/Istanbul')).date().isoformat() != baseline_snapshot: fail()
    elif cutoff != expected: fail()
    rows=data.get('rows'); known={p.get('product') for p in seed.get('products',[])}
    if not isinstance(rows,list) or not 0<len(rows)<=60: fail()
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('product'),str) or row.get('product') not in known or row.get('product') in seen or row.get('kind') not in ('internal','external') or not twelve(row.get('quantities')): fail()
        seen.add(row['product'])
        key=next((k for k in DIRECT+list(RULES) if FILTER_DAILY_PRODUCTS[k]==row['product']),None)
        if key is None: fail()
        inputs=row.get('inputs')
        expected_labels=RULES[key][0] if key in RULES else [key]
        if not isinstance(inputs,list) or len(inputs)!=len(expected_labels): fail()
        labels=[]
        for item in inputs:
            if not isinstance(item,dict) or not isinstance(item.get('label'),str) or not twelve(item.get('quantities')) or not integer(item.get('sourceRow')) or item['sourceRow']==0 and data.get('sourceKind')!='manual': fail()
            labels.append(label_key(item['label']))
        if sorted(labels)!=sorted(expected_labels): fail()
        if key in RULES:
            _, factor, unit, output = RULES[key]
            custom_formula = row.get('formula')
            if custom_formula is not None:
                if (not isinstance(custom_formula, dict)
                        or not set(custom_formula) == {'percent', 'unit', 'output'}
                        or not integer(custom_formula.get('percent')) or not 1 <= custom_formula['percent'] <= 1000
                        or not integer(custom_formula.get('unit')) or custom_formula['unit'] < 1
                        or not integer(custom_formula.get('output')) or custom_formula['output'] < 1):
                    fail()
                factor = custom_formula['percent']
                unit = custom_formula['unit']
                output = custom_formula['output']
            overrides = row.get('manualOverrides')
            if overrides is not None:
                if not isinstance(overrides, list) or len(overrides) != 12 or any(v is not None and not integer(v) for v in overrides):
                    fail()
            formula_quantities = [((sum(item['quantities'][m] for item in inputs) * factor + 100 * unit - 1) // (100 * unit)) * output for m in range(12)]
            expected_quantities = [overrides[m] if overrides is not None and overrides[m] is not None else formula_quantities[m] for m in range(12)]
        else:
            if row.get('formula') is not None or row.get('manualOverrides') is not None:
                fail()
            expected_quantities = inputs[0]['quantities']
        if row['quantities'] != expected_quantities: fail()
    if data.get('sourceKind') not in (None,'manual','upload'): fail()
    originals=data.get('originalRows')
    if originals is not None:
        if not isinstance(originals,list) or len(originals)!=len(rows): fail()
        # Reuse the same source/formula validator without recursive provenance.
        original_data={**data,'rows':originals,'exceptions':[]}
        original_data.pop('originalRows',None)
        validate_filter_monthly_state({**seed,'monthlyCustomerDemand':original_data})
    handovers=data.get('handovers'); exceptions=data.get('exceptions')
    if not isinstance(handovers,list) or len(handovers)>720 or not isinstance(exceptions,list) or len(exceptions)>1000: fail()
    start_month, end_month = data['startDate'][:7], data['endDate'][:7]
    hseen={}
    for row in handovers:
        if (not isinstance(row,dict) or not isinstance(row.get('product'),str) or row.get('product') not in seen
                or not isinstance(row.get('month'),str) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', row['month'])
                or row['month'][:4] not in allowed_years or not integer(row.get('quantity'))):
            fail()
        key=(row['product'],row['month'])
        future_disallowed = row['quantity']>0 and row['month']>data['snapshotDate'][:7] and not (manual_delivery and start_month<=row['month']<=end_month)
        if key in hseen or future_disallowed: fail()
        hseen[key]=row['quantity']
    eseen=set(); allocated={}
    for row in exceptions:
        if not isinstance(row,dict) or not isinstance(row.get('product'),str) or row.get('product') not in seen or not valid_date(row.get('date')) or not data['startDate']<=row['date']<=data['endDate'] or not integer(row.get('quantity')): fail()
        key=(row['product'],row['date'])
        if key in eseen: fail()
        eseen.add(key); month_key=(row['product'],row['date'][:7])
        allocated[month_key]=allocated.get(month_key,0)+row['quantity']
    for row in rows:
        for month in active_months:
            m = int(month[5:7]) - 1 if calendar_rollover else months.index(month)
            ordered = row['quantities'][m]
            key = (row['product'], month)
            if ordered>0 and month<=data['snapshotDate'][:7] and key not in hseen: fail()
            if allocated.get(key,0)>max(0,ordered-hseen.get(key,0)): fail()
    opening=data.get('openingStock')
    if opening is not None:
        if not isinstance(opening,dict) or not valid_date(opening.get('cutoffDate')) or not isinstance(opening.get('rows'),list) or len(opening['rows'])>100: fail()
        stockseen=set()
        for row in opening['rows']:
            if not isinstance(row,dict) or not isinstance(row.get('product'),str) or row.get('product') not in known or row['product'] in stockseen or not all(k in row for k in ('delivered','visual','heat','milling','grinding')) or any(row.get(k) is not None and not integer(row[k]) for k in ('delivered','visual','heat','milling','grinding')): fail()
            stockseen.add(row['product'])

    reconciliation=data.get('stockReconciliation') if not seed.get('filterInitialStockSetup') else None
    if reconciliation is not None:
        if not opening or not isinstance(reconciliation,dict) or reconciliation.get('cutoffDate')!=opening['cutoffDate']: fail()
        instant(reconciliation.get('recordedAt'))
        source_rows=sorted([[r['product'],r['visual'],r['heat'],r['milling'],r['grinding']] for r in reconciliation.get('sourceRows',opening['rows'])])
        source_key=json.dumps([opening['cutoffDate'],source_rows],ensure_ascii=False,separators=(',',':'))
        if reconciliation.get('sourceKey')!=source_key: fail()
        reviewed=reconciliation.get('rows')
        if not isinstance(reviewed,list) or len(reviewed)!=len(opening['rows']): fail()
        reviewed_seen=set()
        for row in reviewed:
            if not isinstance(row,dict) or not isinstance(row.get('product'),str) or row['product'] in reviewed_seen: fail()
            reviewed_seen.add(row['product'])
            original=next((r for r in opening['rows'] if r['product']==row['product']),None)
            if original is None: fail()
            for key in ('visual','heat','milling','grinding'):
                if not integer(row.get(key)): fail()
            if row['visual']+row['heat']>MAX or 'delivered' in row and not integer(row['delivered']): fail()
