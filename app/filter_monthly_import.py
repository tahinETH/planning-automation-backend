"""Read the approved monthly customer format without executing workbook code."""
from calendar import monthrange
import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from xml.etree import ElementTree as ET

from .order_import import (OrderImportError, MAIN_NS, MONTH_HEADERS,
    FILTER_DAILY_PRODUCTS, _sheet_paths, _sheet_values, _month_header, _parse_integer)

RULES = {
    'C100-DRS': (['501-RBTR', '003-RBCD'], 103, 15000, 15000),
    '002-DRS': (['001-RBCD', '001-NAP', '001-CTP'], 104, 1000, 1000),
    '081-DRS': (['481-HOP', '481-CTP/NAP', '424-HOP/CTP'], 104, 1000, 1100),
}
DIRECT = ['309-RBTR', '315-BAP', '002-CTP', '245-CTP']
MAX = 9007199254740991
_ZERO_TOKENS = {'-', '--', '—', '–', 'NULL', 'N/A', '#N/A', 'NA', 'NONE', 'YOK'}
_BUILTIN_DATE_NUMFMTS = {14, 15, 16, 17, 18, 19, 20, 21, 22, 45, 46, 47}
_MONTH_TOKENS = {
    'ocak': 1, 'oca': 1, 'january': 1, 'jan': 1,
    'subat': 2, 'sub': 2, 'february': 2, 'feb': 2,
    'mart': 3, 'mar': 3, 'march': 3,
    'nisan': 4, 'nis': 4, 'april': 4, 'apr': 4,
    'mayis': 5, 'may': 5,
    'haziran': 6, 'haz': 6, 'june': 6, 'jun': 6,
    'temmuz': 7, 'tem': 7, 'july': 7, 'jul': 7,
    'agustos': 8, 'agu': 8, 'august': 8, 'aug': 8,
    'eylul': 9, 'eyl': 9, 'september': 9, 'sep': 9,
    'ekim': 10, 'eki': 10, 'october': 10, 'oct': 10,
    'kasim': 11, 'kas': 11, 'november': 11, 'nov': 11,
    'aralik': 12, 'ara': 12, 'december': 12, 'dec': 12,
}
_MIN_DATE_SERIAL = (date(2000, 1, 1) - date(1899, 12, 30)).days
_MAX_DATE_SERIAL = (date(2100, 12, 31) - date(1899, 12, 30)).days


def consecutive_months(start_ym: str) -> list[str]:
    year, month = int(start_ym[:4]), int(start_ym[5:7])
    out = []
    for offset in range(12):
        yy, mm = divmod((year * 12 + (month - 1)) + offset, 12)
        out.append(f'{yy:04d}-{mm + 1:02d}')
    return out


def _is_date_format_code(code: str) -> bool:
    stripped = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', '', code).lower()
    return bool(re.search(r'(?:y{2,4}|m{2,4}|d{1,4})', stripped)) and '#' not in stripped


def _date_style_indices(archive) -> tuple[bool, set[int]]:
    if 'xl/styles.xml' not in archive.namelist():
        return False, set()
    styles = ET.fromstring(archive.read('xl/styles.xml'))
    custom_date_ids = set()
    for nf in styles.findall(f'{{{MAIN_NS}}}numFmts/{{{MAIN_NS}}}numFmt'):
        fmt_id = nf.attrib.get('numFmtId')
        fmt_code = nf.attrib.get('formatCode', '')
        if fmt_id and fmt_id.isdigit() and _is_date_format_code(fmt_code):
            custom_date_ids.add(int(fmt_id))
    date_xfs = set()
    for idx, xf in enumerate(styles.findall(f'{{{MAIN_NS}}}cellXfs/{{{MAIN_NS}}}xf')):
        fmt_id = int(xf.attrib.get('numFmtId', '0'))
        if fmt_id in _BUILTIN_DATE_NUMFMTS or fmt_id in custom_date_ids:
            date_xfs.add(idx)
    return True, date_xfs


def _cell_style_map(sheet) -> dict[tuple[int, str], int]:
    styles = {}
    for cell in sheet.iter(f'{{{MAIN_NS}}}c'):
        ref = cell.attrib.get('r', '')
        match = re.fullmatch(r'([A-Z]+)(\d+)', ref)
        if match:
            styles[(int(match[2]), match[1])] = int(cell.attrib.get('s', '0'))
    return styles


def _workbook_uses_1904(archive) -> bool:
    workbook = ET.fromstring(archive.read('xl/workbook.xml'))
    props = workbook.find(f'{{{MAIN_NS}}}workbookPr')
    return props is not None and props.attrib.get('date1904') in {'1', 'true'}


def _parse_month_header_cell(raw: str, is_numeric: bool, is_date_style: bool, has_styles: bool):
    text_val = raw.strip()
    if not text_val:
        return None
    if is_numeric:
        if has_styles and not is_date_style:
            return None
        try:
            dec = Decimal(text_val)
            serial = int(dec)
            if dec != serial or not _MIN_DATE_SERIAL <= serial <= _MAX_DATE_SERIAL:
                return None
            parsed = date(1899, 12, 30) + timedelta(days=serial)
            if not has_styles and parsed.day != 1:
                return None
            return ('ym', f'{parsed.year:04d}-{parsed.month:02d}', True)
        except (ValueError, InvalidOperation, OverflowError):
            return None
    norm = normalized(text_val)
    if norm in MONTH_HEADERS:
        return ('month_only', norm, False)
    if m := re.fullmatch(r'(20\d{2})[-./](0?[1-9]|1[0-2])(?:[-./]\d{1,2})?', text_val):
        return ('ym', f'{int(m[1]):04d}-{int(m[2]):02d}', False)
    if m := re.fullmatch(r'(0?[1-9]|1[0-2])[-./](20\d{2})', text_val):
        return ('ym', f'{int(m[2]):04d}-{int(m[1]):02d}', False)
    if m := re.fullmatch(r'\d{1,2}[-./](0?[1-9]|1[0-2])[-./](20\d{2})', text_val):
        return ('ym', f'{int(m[2]):04d}-{int(m[1]):02d}', False)
    if m := re.fullmatch(r'([a-z]+)[\s\-./]+(\d{2}|\d{4})', norm):
        month_num = _MONTH_TOKENS.get(m[1])
        if month_num is not None:
            yr = int(m[2])
            if len(m[2]) == 2:
                yr += 2000
            if 2000 <= yr <= 2100:
                return ('ym', f'{yr:04d}-{month_num:02d}', False)
    if m := re.fullmatch(r'(20\d{2})[\s\-./]+([a-z]+)', norm):
        month_num = _MONTH_TOKENS.get(m[2])
        if month_num is not None:
            return ('ym', f'{int(m[1]):04d}-{month_num:02d}', False)
    return None


def _find_monthly_headers(values, cell_styles, date_xfs, has_styles, first_total=None, *, strict=True):
    headers = []
    for r, cells in values.items():
        if first_total is not None and r >= first_total:
            continue
        ym_cells = []
        month_only_cells = []
        used_serial = False
        for column, (raw, is_numeric) in cells.items():
            if column == 'A':
                continue
            style_idx = cell_styles.get((r, column), 0)
            parsed = _parse_month_header_cell(raw, is_numeric, style_idx in date_xfs, has_styles)
            if parsed is None:
                continue
            kind, key, is_serial = parsed
            if kind == 'ym':
                ym_cells.append((key, column))
                used_serial = used_serial or is_serial
            else:
                month_only_cells.append((key, column))
        if ym_cells and not month_only_cells:
            if len({k for k, _ in ym_cells}) != len(ym_cells):
                if strict:
                    raise OrderImportError('Aylık sipariş ay başlığı tekrarlı.')
                continue
            if len(ym_cells) == 12:
                sorted_pairs = sorted(ym_cells, key=lambda item: item[0])
                ordered_months = [ym for ym, _ in sorted_pairs]
                if ordered_months != consecutive_months(ordered_months[0]):
                    if strict:
                        raise OrderImportError('Aylık sipariş başlıkları ardışık 12 ay olmalıdır.')
                    continue
                headers.append((r, [col for _, col in sorted_pairs], ordered_months, used_serial))
        elif month_only_cells:
            combined_month_cells = list(month_only_cells)
            for ym_key, col in ym_cells:
                month_idx = int(ym_key[5:7]) - 1
                combined_month_cells.append((MONTH_HEADERS[month_idx], col))
            if len({k for k, _ in combined_month_cells}) != len(combined_month_cells):
                if strict:
                    raise OrderImportError('Aylık sipariş ay başlığı tekrarlı.')
                continue
            months_map = dict(combined_month_cells)
            if len(months_map) == 12:
                headers.append((r, [months_map[m] for m in MONTH_HEADERS], None, False))
    return headers

def normalized(value):
    return _month_header(unicodedata.normalize('NFC', value)).replace('i\u0307', 'i')


def _month_header_parts(value):
    norm = normalized(value)
    years = [int(y) for y in re.findall(r'\b(20\d{2})\b', norm)]
    stripped = re.sub(r'\b20\d{2}\b', '', norm).strip(' \t\r\n-/.')
    stripped = re.sub(r'\s+', ' ', stripped)
    if stripped in MONTH_HEADERS:
        return stripped, years
    return None, []


def label_key(value):
    return re.sub(r'\s+', '', value).upper().replace('İ', 'I')


def _parse_monthly_quantity(value: str, numeric_cell: bool) -> int:
    """Parse a monthly integer quantity tolerantly: '-' / blank / NULL / invalid -> 0,
    and accept Turkish or English dot/comma thousands separators cleanly."""
    cleaned = re.sub(r'[\s\u00a0]+', '', value.strip())
    if not cleaned or cleaned.upper() in _ZERO_TOKENS:
        return 0
    if numeric_cell:
        try:
            number = Decimal(cleaned)
        except InvalidOperation:
            return 0
    else:
        # Handle Turkish (1.054.900 or 1.054.900,00) and English (1,054,900 or 1,054,900.00)
        # thousands separators without choking on dots or commas.
        if re.fullmatch(r'\d+(?:\.\d{3})+(?:,\d+)?', cleaned):
            normalized_num = cleaned.replace('.', '').replace(',', '.')
        elif re.fullmatch(r'\d+(?:,\d{3})+(?:\.\d+)?', cleaned):
            normalized_num = cleaned.replace(',', '')
        else:
            normalized_num = cleaned.replace(',', '.')
        try:
            number = Decimal(normalized_num)
        except InvalidOperation:
            return 0
    if not number.is_finite():
        return 0
    if number < 0:
        return 0
    if number > MAX:
        raise OrderImportError('Aylık kaynak adet güvenli sınırı aşıyor.')
    return int(number.quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _extract_year(values, header):
    years = set()
    for r, cells in values.items():
        if r >= header:
            continue
        for raw, _ in cells.values():
            text_val = raw.strip().upper()
            if 'YILI' in text_val:
                for y in re.findall(r'\b(20\d{2})\b', text_val):
                    years.add(int(y))
    header_years = set()
    for raw, _ in values.get(header, {}).values():
        month_key, cell_years = _month_header_parts(raw)
        if month_key is not None:
            header_years.update(cell_years)
    detected = years | header_years
    if detected:
        return min(detected)
    # Fallback: read year from the header date cell (e.g. 2.11.2026 or Excel date serial) in column A.
    header_a, header_numeric = values.get(header, {}).get('A', ('', False))
    header_a = header_a.strip()
    if m := re.fullmatch(r'\d{1,2}[./-]\d{1,2}[./-](20\d{2})', header_a):
        return int(m[1])
    if m := re.fullmatch(r'(20\d{2})[./-]\d{1,2}[./-]\d{1,2}', header_a):
        return int(m[1])
    if header_numeric and header_a:
        try:
            serial = int(Decimal(header_a))
            parsed = date(1899, 12, 30) + timedelta(days=serial)
            if 2000 <= parsed.year <= 2100:
                return parsed.year
        except (ValueError, InvalidOperation, OverflowError):
            pass
    return date.today().year


def _has_monthly_table(sheet, values, date_xfs, has_styles):
    first_total = next((r for r in sorted(values) if normalized(values.get(r, {}).get('A', ('', False))[0]) == 'cf total'), None)
    if first_total is None:
        return False
    cell_styles = _cell_style_map(sheet)
    return len(_find_monthly_headers(values, cell_styles, date_xfs, has_styles, first_total=first_total, strict=False)) == 1


TEMPLATE_NAME = 'Üretim planlama şablonu'
TEMPLATE_SHEETS = ('uretim planlama sablonu', 'uretim talebi sablonu', 'siparis sablonu')


def parse_filter_monthly(archive, shared):
    has_styles, date_xfs = _date_style_indices(archive)
    uses_1904 = _workbook_uses_1904(archive)
    paths = {}
    for name, path in _sheet_paths(archive):
        key = normalized(name)
        if key in paths: raise OrderImportError('Sayfa adı tekrarlı veya belirsiz.')
        paths[key] = (name, path)
    # A stock-only legacy template is not a monthly source.
    template = next((paths[key] for key in TEMPLATE_SHEETS if key in paths), None)
    if template:
        template_sheet = ET.fromstring(archive.read(template[1]))
        template_values = _sheet_values(template_sheet, shared)
        template_styles = _cell_style_map(template_sheet)
        has_headers = bool(_find_monthly_headers(template_values, template_styles, date_xfs, has_styles, strict=False))
        if not has_headers:
            template = None
    chosen = template or next((paths[key] for key in ('siparis', 'calisma gunler', 'calisma gunleri') if key in paths), None)
    if not chosen:
        fallback = []
        for name, path in paths.values():
            candidate_sheet = ET.fromstring(archive.read(path))
            sheet_values = _sheet_values(candidate_sheet, shared)
            if _has_monthly_table(candidate_sheet, sheet_values, date_xfs, has_styles):
                fallback.append((name, path))
        if len(fallback) == 1:
            chosen = fallback[0]
        elif len(fallback) > 1:
            raise OrderImportError('Aylık müşteri dosyasında birden fazla Ocak–Aralık tablosu bulundu; sayfa adını Üretim planlama şablonu yapın.')
    if not chosen:
        raise OrderImportError('Aylık müşteri dosyasında Üretim planlama şablonu, SİPARİŞ veya Çalışma Günler sayfası bulunamadı.')
    name, path = chosen
    sheet = ET.fromstring(archive.read(path))
    values = _sheet_values(sheet, shared)
    cell_styles = _cell_style_map(sheet)
    uncached_cells = {cell.attrib.get('r') for cell in sheet.iter(f'{{{MAIN_NS}}}c')
                      if cell.find(f'{{{MAIN_NS}}}f') is not None and not cell.findtext(f'{{{MAIN_NS}}}v')}
    text = lambda r,c: values.get(r, {}).get(c, ('', False))[0].strip()
    first_total = next((r for r in sorted(values) if normalized(text(r,'A')) == 'cf total'), None)
    headers = _find_monthly_headers(values, cell_styles, date_xfs, has_styles, first_total=first_total, strict=True)
    if len(headers) != 1:
        raise OrderImportError('Aylık sipariş: tek bir 12 aylık başlık satırı gerekir.')
    header, columns, explicit_months, used_serial = headers[0]
    if used_serial and uses_1904:
        raise OrderImportError('Aylık sipariş tarih başlıkları için 1904 tarih sistemi desteklenmiyor.')
    if explicit_months is not None:
        months = explicit_months
        year = int(months[0][:4])
    else:
        year = _extract_year(values, header)
        months = [f'{year:04d}-{m:02d}' for m in range(1, 13)]
    day_rows = [r for r in values if r < header and normalized(text(r,'A')) == 'day']
    if len(day_rows) > 1:
        raise OrderImportError('Aylık iş günü (Day) satırı tekrarlı.')
    if len(day_rows) == 1:
        try:
            days = []
            for c in columns:
                raw_day = text(day_rows[0], c).replace(',', '.')
                n = 0.0 if not raw_day or raw_day in _ZERO_TOKENS else float(raw_day)
                if not 0 <= n <= 31 or n * 2 % 1:
                    raise ValueError()
                days.append(n)
        except ValueError:
            raise OrderImportError('Aylık iş günü 0–31 arasında tam veya yarım gün olmalıdır.') from None
    else:
        days = [0.0] * 12
    end = next((r for r in sorted(values) if r > header and normalized(text(r,'A')) == 'cf total'), None)
    if end is None:
        raise OrderImportError('ÇF Total sınırı bulunamadı.')
    labels = {}
    for r in range(header + 1, end):
        key = label_key(text(r,'A'))
        if not key: continue
        if key in labels: raise OrderImportError(f'Aylık sipariş etiketi tekrarlı: {text(r,"A")}')
        labels[key] = r
    def quantities(key):
        if key not in labels: raise OrderImportError(f'Aylık sipariş kaynak satırı eksik: {key}')
        r = labels[key]
        out = []
        for c in columns:
            if f'{c}{r}' in uncached_cells:
                raise OrderImportError(f'{name}!{c}{r}: formülün hesaplanmış değeri yok; Excel’de kaydedin.')
            raw, is_numeric = values.get(r, {}).get(c, ('', False))
            out.append(_parse_monthly_quantity(raw, is_numeric))
        return out
    rows = []
    for key in DIRECT + list(RULES):
        if key not in labels: raise OrderImportError(f'Aylık sipariş ürün satırı eksik: {key}')
        input_keys = RULES[key][0] if key in RULES else [key]
        inputs = [{'label': text(labels[k], 'A') if k in labels else k, 'sourceRow': labels.get(k, 0), 'quantities': quantities(k)} for k in input_keys]
        if key in RULES:
            _, percent, unit, output = RULES[key]
            amounts = []
            for i in range(12):
                total = sum(x['quantities'][i] for x in inputs)
                count = (total * percent + 100 * unit - 1) // (100 * unit)
                amounts.append(count * output)
            rule = f'ceil(sum × {percent}/100 ÷ {unit}) × {output}'
        else:
            amounts, rule = inputs[0]['quantities'], 'direct'
        if any(n > MAX for n in amounts): raise OrderImportError('Aylık hesaplanan adet güvenli sınırı aşıyor.')
        rows.append({'label': text(labels[key],'A'), 'product': FILTER_DAILY_PRODUCTS[key],
            'kind': 'internal' if key in RULES else 'external', 'sourceRow': labels[key],
            'quantities': amounts, 'rule': rule, 'inputs': inputs})
    result = {'format': 'filter-monthly', 'sheetName': name, 'sourceKind': 'upload', 'year': year, 'months': months, 'workingDays': days, 'rows': rows}
    stock_source = next((paths[key] for key in TEMPLATE_SHEETS if key in paths), None)
    if stock_source:
        stock_name, stock_path = stock_source
        stock_sheet = ET.fromstring(archive.read(stock_path))
        stock_values = _sheet_values(stock_sheet, shared)
        uncached = {cell.attrib.get('r') for cell in stock_sheet.iter(f'{{{MAIN_NS}}}c')
                    if cell.find(f'{{{MAIN_NS}}}f') is not None and not cell.findtext(f'{{{MAIN_NS}}}v')}
        stages = {'teslimati gerceklesen': 'delivered', 'gkm onu': 'visual', 'isil islem': 'heat', 'freze onu': 'milling', 'taslama onu': 'grinding'}
        found = {}
        for r, cells in stock_values.items():
            key = normalized(cells.get('A', ('',False))[0])
            if key in stages:
                if stages[key] in found: raise OrderImportError('Stok satırı tekrarlı.')
                found[stages[key]] = r
        if found:
            if set(found) != set(stages.values()): raise OrderImportError('Stok tablosunun proses satırları eksik.')
            candidates = [r for r, cells in stock_values.items() if r < min(found.values()) and any(re.fullmatch(r'(?:F\.[A-Z0-9.]+|2\.433\.084\.\d{3}|2433084\d{3})', value[0].strip().upper()) for col,value in cells.items() if col != 'A')]
            if len(candidates) != 1: raise OrderImportError('Stok tarih / ürün başlığı eksik veya belirsiz.')
            top = candidates[0]
            try:
                raw_date = stock_values[top]['A'][0]
                serial = int(Decimal(raw_date))
                if Decimal(raw_date) != serial: raise ValueError()
                cutoff = date(1899,12,30) + timedelta(days=serial)
                if not 2000 <= cutoff.year <= 2100: raise ValueError()
            except (KeyError, ValueError, ArithmeticError, OverflowError):
                raise OrderImportError('Stok sayım tarihi geçersiz.') from None
            if uses_1904:
                raise OrderImportError('Stok için 1904 tarih sistemi desteklenmiyor.')
            stock_rows, seen = [], set()
            for col, (raw, numeric) in stock_values[top].items():
                if col == 'A' or not raw.strip(): continue
                product = raw.strip().upper()
                if re.fullmatch(r'2433084\d{3}', product): product = f'2.433.084.{product[-3:]}'
                if not re.fullmatch(r'(?:F\.[A-Z0-9.]+|2\.433\.084\.\d{3})', product):
                    raise OrderImportError(f'Stok ürün kodu geçersiz: {raw}')
                if product in seen: raise OrderImportError(f'Stok ürünü tekrarlı: {product}')
                seen.add(product)
                row = {'product': product}
                for stage, r in found.items():
                    if f'{col}{r}' in uncached:
                        raise OrderImportError(f'{stock_name}!{col}{r}: formülün hesaplanmış değeri yok.')
                    cell = stock_values[r].get(col, ('',False))
                    row[stage] = _parse_integer(*cell, r, stage) if cell[0].strip() else 0
                stock_rows.append(row)
            result['openingStock'] = {'cutoffDate': cutoff.isoformat(), 'rows': stock_rows}
    return result


def build_filter_monthly_template(year, reference_date: date | None = None, working_days: list[int] | None = None):
    """Build the approved monthly Çubuk Filtre order sheet matching the operational layout."""
    from io import BytesIO
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
    from openpyxl.utils import get_column_letter
    if type(year) is not int or not 2000 <= year <= 2100:
        raise OrderImportError('Sipariş yılı 2000–2100 arasında olmalıdır.')
    if reference_date is not None:
        if not isinstance(reference_date, date) or not 2000 <= reference_date.year <= 2100:
            raise OrderImportError('Referans tarihi geçersiz.')
        if reference_date.month > 1 and reference_date.year >= 2100:
            raise OrderImportError('Sipariş yılı 2000–2100 arasında olmalıdır.')
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = TEMPLATE_NAME
    sheet.protection.sheet = True
    editable = Protection(locked=False)
    thin = Side(style='thin', color='000000')
    grid_border = Border(left=thin, right=thin, top=thin, bottom=thin)

    sheet['A1'] = 'Day'
    sheet['A1'].font = Font(bold=True, size=10, color='595959')

    header_row = 3
    anchor_date = reference_date if reference_date is not None else date(year, 1, 1)
    sheet.cell(header_row, 1, anchor_date)
    sheet.cell(header_row, 1).number_format = 'd.mm.yyyy'
    sheet.cell(header_row, 1).fill = PatternFill('solid', fgColor='FFFF00')
    sheet.cell(header_row, 1).font = Font(bold=True, color='000000')
    sheet.cell(header_row, 1).alignment = Alignment(horizontal='center', vertical='center')
    sheet.cell(header_row, 1).border = grid_border

    # Columns B..M stay aligned to Jan..Dec; each header cell carries an explicit month-year date
    # (built-in mmm-yy) so December-to-January rollover stays seamless in one sheet.
    if working_days is not None and len(working_days) != 12:
        raise OrderImportError('Çalışma günü için 12 aylık değer gerekli.')
    for column, month_num in enumerate(range(1, 13), 2):
        if reference_date is not None:
            col_year = reference_date.year + 1 if month_num < reference_date.month else reference_date.year
        else:
            col_year = year
        first_weekday, days_in_month = monthrange(col_year, month_num)
        if working_days is None:
            days = sum((first_weekday + day) % 7 != 6 for day in range(days_in_month))
        else:
            days = working_days[column - 2]
            if type(days) is not int or not 0 <= days <= days_in_month:
                raise OrderImportError('Çalışma günü adedi ayın gün sayısını aşamaz ve negatif olamaz.')
        day_cell = sheet.cell(1, column, days)
        day_cell.protection = editable
        day_cell.font = Font(size=10, color='595959')
        day_cell.alignment = Alignment(horizontal='right', vertical='center')
        head_cell = sheet.cell(header_row, column, date(col_year, month_num, 1))
        head_cell.number_format = 'mmm-yy'
        head_cell.fill = PatternFill('solid', fgColor='FFFFFF')
        head_cell.font = Font(bold=True, color='000000')
        head_cell.alignment = Alignment(horizontal='center', vertical='center')
        head_cell.border = grid_border

    # Exact row layout matching the approved Çubuk Filtre monthly sheet (without HDEV 410-RBTR row).
    row_specs = [
        ('501-RBTR', 'B6F1A1', '000000', False, None),
        ('481-HoP', 'B6F1A1', '000000', False, None),
        ('481-CtP/NaP', 'B6F1A1', '000000', False, None),
        ('003-RBCD', 'B6F1A1', '000000', False, None),
        ('001-RBCD', 'B6F1A1', '000000', False, None),
        ('001-NaP', 'B6F1A1', '000000', False, None),
        ('001-CtP', 'B6F1A1', '000000', False, None),
        ('424-HoP/CtP', 'B6F1A1', '000000', False, None),
        ('DRS Total', '215968', 'FFFFFF', True, lambda c: f'=SUM({c}4:{c}11)'),
        ('309-RBTR', 'FAC090', '000000', False, None),
        ('315-BaP', 'FAC090', '000000', False, None),
        ('002-CtP', 'FAC090', '000000', False, None),
        ('245-CtP', 'FAC090', '000000', False, None),
        ('C100 - DRS', '666666', 'FFE699', False, lambda c: f'=ROUNDUP((({c}4+{c}7)*1.03)/15000,0)*15000'),
        ('002 - DRS', '666666', 'FFE699', False, lambda c: f'=ROUNDUP(SUM({c}8:{c}10)*1.04/1000,0)*1000'),
        ('081 - DRS', '666666', 'FFE699', False, lambda c: f'=ROUNDUP((({c}5+{c}6+{c}11)*1.04)/1000,0)*1100'),
        ('ÇF Total', '215968', 'FFFFFF', True, lambda c: f'=SUM({c}13:{c}19)'),
        ('Günlük Adet', '215968', 'FFFFFF', True, lambda c: f'=IF({c}1>0,ROUND({c}20/{c}1,0),0)'),
    ]

    for row, (label, bg, fg, bold_row, formula_fn) in enumerate(row_specs, header_row + 1):
        label_cell = sheet.cell(row, 1, label)
        label_cell.fill = PatternFill('solid', fgColor=bg)
        label_cell.font = Font(bold=True, color=fg)
        label_cell.alignment = Alignment(horizontal='left', vertical='center')
        label_cell.border = grid_border
        for column in range(2, 14):
            c = get_column_letter(column)
            value = formula_fn(c) if formula_fn else 0
            cell = sheet.cell(row, column, value)
            if formula_fn is None:
                cell.protection = editable
            cell.fill = PatternFill('solid', fgColor=bg)
            cell.font = Font(bold=bold_row, color=fg)
            cell.number_format = '#,##0'
            cell.alignment = Alignment(horizontal='right', vertical='center')
            cell.border = grid_border

    sheet['A23'] = 'Yeşil: DRS kaynak adetleri. Turuncu: doğrudan ÇF ürünleri. Gri: hesaplanan DRS ürünleri.'
    sheet['A24'] = 'Day: çalışma günü adedi. Gerekiyorsa bu değerleri düzenleyin.'
    sheet['A23'].font = Font(italic=True, size=9, color='595959')
    sheet.column_dimensions['A'].width = 20
    for column in range(2, 14):
        sheet.column_dimensions[get_column_letter(column)].width = 13
    sheet.freeze_panes = 'B4'
    output = BytesIO(); workbook.save(output)
    return output.getvalue()
