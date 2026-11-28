import re
from flask import Blueprint, jsonify, request
from src.services import eg_drugs_db
from src.services import chat_nlu

alternatives_bp = Blueprint('alternatives', __name__)

_STRENGTH = re.compile(r'(\d+(?:\.\d+)?)\s*(mg|mcg|g|iu|ml|%)(?![a-z])', re.I)


def _strengths(name):
    """Set of strength tokens in a trade name, e.g. {'20mg'}."""
    return {f'{float(n):g}{u.lower()}' for n, u in _STRENGTH.findall(name or '')}


_COUNT = re.compile(r'(\d+)\s*(?:[a-z.]+\s+){0,2}?(tab|cap)', re.I)


def _pack(name):
    """(count, form) such as (28, 'tab') read from the name, or None."""
    m = _COUNT.search(name or '')
    if not m:
        return None
    return int(m.group(1)), m.group(2).lower()


def _units(row):
    pack = _pack(row.get('name'))
    return pack[0] if pack else None


def _entry(row):
    price = eg_drugs_db.parse_price(row.get('price'))
    units = _units(row)
    return {
        'name': row.get('name'),
        'company': row.get('company'),
        'price': price,
        'units': units,
        'price_per_unit': round(price / units, 2) if price is not None and units else None,
    }


@alternatives_bp.route('/medicines/alternatives')
def cheaper_alternatives():
    """Same active ingredient and same strength, cheapest first."""
    name = (request.args.get('name') or '').strip()
    if not name:
        return jsonify({'success': False, 'error': 'name is required'}), 400
    base = eg_drugs_db.find_by_name(name)
    if not base:
        return jsonify({'success': True, 'found': False, 'alternatives': []})
    active = (base.get('active') or '').strip().lower()
    strength = _strengths(base.get('name'))
    if not active or not strength:
        return jsonify({'success': True, 'found': True, 'active': active,
                        'reason': 'Strength could not be read from the name, so no safe comparison.',
                        'alternatives': []})
    with eg_drugs_db._connect() as conn:
        rows = [dict(r) for r in conn.execute(
            'SELECT * FROM eg_drugs WHERE lower(active) = ?', (active,)).fetchall()]
    me = _entry(base)
    form = (_pack(base.get('name')) or (None, None))[1]
    if me['price_per_unit'] is None:
        return jsonify({'success': True, 'found': True, 'active': active,
                        'reason': 'Pack size could not be read (tablets and capsules only), so no safe comparison.',
                        'alternatives': []})
    out = []
    for r in rows:
        if r['id'] == base['id'] or _strengths(r.get('name')) != strength or (_pack(r.get('name')) or (0, None))[1] != form:
            continue
        e = _entry(r)
        if e['price_per_unit'] is None:
            continue
        out.append(e)
    out.sort(key=lambda e: e['price_per_unit'])
    cheaper = [e for e in out if me['price_per_unit'] is not None and e['price_per_unit'] < me['price_per_unit']]
    for e in cheaper:
        e['saving_per_unit'] = round(me['price_per_unit'] - e['price_per_unit'], 2)
        e['saving_percent'] = round(100 * e['saving_per_unit'] / me['price_per_unit'])
    return jsonify({'success': True, 'found': True, 'active': active,
                    'strength': sorted(strength), 'searched': me,
                    'alternatives': cheaper[:10], 'total_same_ingredient': len(out),
                    'note': 'Same active ingredient and same strength. Prices per tablet or capsule. Check the pack size and ask the doctor or pharmacist before switching.'})


@alternatives_bp.route('/medicines/suggest')
def suggest():
    """"Did you mean" for a badly misspelt single word. Never searches by itself."""
    q = (request.args.get('q') or '').strip()
    if not q or ' ' in q or len(q) > 40:
        return jsonify({'success': True, 'suggestion': None})
    return jsonify({'success': True, 'suggestion': chat_nlu.suggest_name(q)})


@alternatives_bp.route('/medicines/stats')
def stats():
    """Start-page numbers from the Egyptian price database (not the 5 sample rows)."""
    if not eg_drugs_db.available():
        return jsonify({'success': False})
    with eg_drugs_db._connect() as conn:
        total = conn.execute('SELECT COUNT(*) FROM eg_drugs').fetchone()[0]
        prices = [eg_drugs_db.parse_price(r[0]) for r in conn.execute('SELECT price FROM eg_drugs')]
    prices = [p for p in prices if p and p > 0]
    prices.sort()
    median = prices[len(prices) // 2] if prices else None
    return jsonify({'success': True, 'total': total, 'priced': len(prices), 'median_price': median})
