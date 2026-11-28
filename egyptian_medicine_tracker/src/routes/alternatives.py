import re
import difflib
from flask import Blueprint, jsonify, request
from src.services import eg_drugs_db
from src.services import chat_nlu

alternatives_bp = Blueprint('alternatives', __name__)

_STRENGTH = re.compile(r'(\d+(?:\.\d+)?)\s*(mg|mcg|gm|g|iu|ml|%)(?![a-z])', re.I)


def _strengths(name):
    """Set of strength tokens in a trade name, e.g. {'20mg'}. 1 g, 1 gm and 1000 mg all read as 1000mg."""
    out = set()
    for n, u in _STRENGTH.findall(name or ''):
        u = u.lower()
        v = float(n)
        if u in ('g', 'gm'):
            v, u = v * 1000, 'mg'
        out.add(f'{v:g}{u}')
    return out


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


_LIQ_CLASS = re.compile(r'\b(susp(?:ension)?|syrup|syp)\b', re.I)
_LIQ_BAD = re.compile(r'syringe|drops|eye|ophth|inj|sachet|vial|amp', re.I)
_CONC = re.compile(r'(\d+(?:\.\d+)?)\s*(mg|mcg|gm|g)\s*/\s*(\d+(?:\.\d+)?)?\s*ml', re.I)
_VOL = re.compile(r'(\d+(?:\.\d+)?)\s*ml', re.I)


def _liquid(name):
    """For an oral liquid read (class, concentrations in mg/ml, label list, volume in ml), else None."""
    n = name or ''
    m = _LIQ_CLASS.search(n)
    if not m or _LIQ_BAD.search(n) or _pack(n):
        return None
    cls = 'susp' if m.group(1).lower().startswith('susp') else 'syrup'
    conc, labels = [], []
    for num, unit, per in _CONC.findall(n):
        mg = float(num) * (1000 if unit.lower() in ('g', 'gm') else (0.001 if unit.lower() == 'mcg' else 1))
        conc.append(mg / float(per or 1))
        labels.append(f"{float(num):g}{unit.lower()}/{float(per):g}ml" if per else f"{float(num):g}{unit.lower()}/ml")
    volume = None
    for v in _VOL.finditer(n):
        if n[:v.start()].rstrip().endswith('/'):
            continue  # the "5ml" in "457mg/5ml" is part of the strength
        volume = float(v.group(1))
    return {'cls': cls, 'conc': sorted(conc), 'labels': labels, 'volume': volume}


def _same_conc(a, b):
    return len(a) == len(b) and all(abs(x - y) <= 0.005 * max(x, y) for x, y in zip(a, b))


def _liquid_entry(row, liq):
    price = eg_drugs_db.parse_price(row.get('price'))
    vol = liq['volume']
    return {'name': row.get('name'), 'company': row.get('company'), 'price': price, 'units': vol,
            'price_per_unit': round(price / vol, 3) if price is not None and vol else None}


def _no_size(active):
    return jsonify({'success': True, 'found': True, 'active': active,
                    'reason': 'Pack size could not be read (tablets, capsules and syrups only), so no safe comparison.',
                    'alternatives': []})


def _fallback(base, active, why):
    """Strength not readable or no match: same active ingredient and same form, priced per unit or per ml.
    The reply says strength is not verified, so the pharmacist checks the box."""
    liq = _liquid(base.get('name'))
    if liq:
        if not liq['volume']:
            return _no_size(active)
        me = _liquid_entry(base, liq)
        unit, nd = 'ml', 3
    else:
        pack = _pack(base.get('name'))
        if not pack:
            return _no_size(active)
        me = _entry(base)
        unit, nd = None, 2
    if me['price_per_unit'] is None:
        return _no_size(active)
    with eg_drugs_db._connect() as conn:
        rows = [dict(r) for r in conn.execute(
            'SELECT * FROM eg_drugs WHERE lower(active) = ?', (active,)).fetchall()]
    out = []
    for r in rows:
        if r['id'] == base['id'] or re.search(r'\d\s*x\s*\d', r.get('name') or '', re.I):
            continue
        if liq:
            l2 = _liquid(r.get('name'))
            if not l2 or l2['cls'] != liq['cls'] or not l2['volume']:
                continue
            e = _liquid_entry(r, l2)
        else:
            if (_pack(r.get('name')) or (0, None))[1] != pack[1]:
                continue
            e = _entry(r)
        if e['price_per_unit'] is not None:
            out.append(e)
    out.sort(key=lambda e: e['price_per_unit'])
    cheaper = [e for e in out if e['price_per_unit'] < me['price_per_unit']]
    for e in cheaper:
        e['saving_per_unit'] = round(me['price_per_unit'] - e['price_per_unit'], nd)
        e['saving_percent'] = round(100 * e['saving_per_unit'] / me['price_per_unit'])
    cheaper = [e for e in cheaper if e['saving_percent'] >= 1]
    res = {'success': True, 'found': True, 'active': active, 'fallback': why,
           'strength': [], 'searched': me, 'alternatives': cheaper[:10], 'total_same_ingredient': len(out)}
    if unit:
        res['unit'] = unit
    return jsonify(res)


def _liquid_alternatives(base, active, liq):
    if not liq['volume']:
        return _no_size(active)
    if not liq['conc']:
        return _fallback(base, active, 'strength_unknown')
    me = _liquid_entry(base, liq)
    if me['price_per_unit'] is None:
        return _no_size(active)
    with eg_drugs_db._connect() as conn:
        rows = [dict(r) for r in conn.execute(
            'SELECT * FROM eg_drugs WHERE lower(active) = ?', (active,)).fetchall()]
    out = []
    for r in rows:
        if r['id'] == base['id']:
            continue
        l2 = _liquid(r.get('name'))
        if not l2 or l2['cls'] != liq['cls'] or not l2['volume'] or not _same_conc(l2['conc'], liq['conc']):
            continue
        e = _liquid_entry(r, l2)
        if e['price_per_unit'] is not None:
            out.append(e)
    if not out:
        return _fallback(base, active, 'no_match')
    out.sort(key=lambda e: e['price_per_unit'])
    cheaper = [e for e in out if e['price_per_unit'] < me['price_per_unit']]
    for e in cheaper:
        e['saving_per_unit'] = round(me['price_per_unit'] - e['price_per_unit'], 3)
        e['saving_percent'] = round(100 * e['saving_per_unit'] / me['price_per_unit'])
    cheaper = [e for e in cheaper if e['saving_percent'] >= 1]
    return jsonify({'success': True, 'found': True, 'active': active, 'unit': 'ml',
                    'strength': liq['labels'], 'searched': me,
                    'alternatives': cheaper[:10], 'total_same_ingredient': len(out),
                    'note': 'Same active ingredient, same strength and same form (suspension or syrup). Prices per ml. Check the bottle size and ask the doctor or pharmacist before switching.'})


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
    liq = _liquid(base.get('name'))
    if active and liq:
        return _liquid_alternatives(base, active, liq)
    strength = _strengths(base.get('name'))
    if not active:
        return jsonify({'success': True, 'found': True, 'active': active,
                        'reason': 'Strength could not be read from the name, so no safe comparison.',
                        'alternatives': []})
    if not strength:
        return _fallback(base, active, 'strength_unknown')
    with eg_drugs_db._connect() as conn:
        rows = [dict(r) for r in conn.execute(
            'SELECT * FROM eg_drugs WHERE lower(active) = ?', (active,)).fetchall()]
    me = _entry(base)
    form = (_pack(base.get('name')) or (None, None))[1]
    if me['price_per_unit'] is None:
        return _no_size(active)
    out = []
    for r in rows:
        if re.search(r'\d\s*x\s*\d', r.get('name') or '', re.I):
            continue  # multi-pack names such as "2x 1gm": not comparable
        if r['id'] == base['id'] or _strengths(r.get('name')) != strength or (_pack(r.get('name')) or (0, None))[1] != form:
            continue
        e = _entry(r)
        if e['price_per_unit'] is None:
            continue
        out.append(e)
    if not out:
        return _fallback(base, active, 'no_match')
    out.sort(key=lambda e: e['price_per_unit'])
    cheaper = [e for e in out if me['price_per_unit'] is not None and e['price_per_unit'] < me['price_per_unit']]
    for e in cheaper:
        e['saving_per_unit'] = round(me['price_per_unit'] - e['price_per_unit'], 2)
        e['saving_percent'] = round(100 * e['saving_per_unit'] / me['price_per_unit'])
    cheaper = [e for e in cheaper if e['saving_percent'] >= 1]
    return jsonify({'success': True, 'found': True, 'active': active,
                    'strength': sorted(strength), 'searched': me,
                    'alternatives': cheaper[:10], 'total_same_ingredient': len(out),
                    'note': 'Same active ingredient and same strength. Prices per tablet or capsule. Check the pack size and ask the doctor or pharmacist before switching.'})


_AR_KEYS = None


def _ar_keys():
    """Arabic brand keys (first word, and first two words) from the price database."""
    global _AR_KEYS
    if _AR_KEYS is None:
        keys = {}
        try:
            with eg_drugs_db._connect() as conn:
                for (ar,) in conn.execute('SELECT arabic FROM eg_drugs'):
                    w = chat_nlu.words(ar or '')
                    if not w or not chat_nlu.is_arabic(w[0]) or len(w[0]) < 3:
                        continue
                    keys[w[0]] = keys.get(w[0], 0) + 1
                    if len(w) > 1 and chat_nlu.is_arabic(w[1]) and len(w[1]) >= 3:
                        k = w[0] + ' ' + w[1]
                        keys[k] = keys.get(k, 0) + 1
        except Exception:
            keys = {}
        _AR_KEYS = keys
    return _AR_KEYS


def _has_results(q):
    try:
        return bool(eg_drugs_db.search_drugs(q, limit=1))
    except Exception:
        return False


_UNIT_SPACE = re.compile(r'(\d)\s*(mg|mcg|gm|g|iu|ml)\b', re.I)


def _spacing_variants(q):
    return [_UNIT_SPACE.sub(r'\1 \2', q), _UNIT_SPACE.sub(r'\1\2', q)]


def _fix_arabic(q):
    keys = _ar_keys()
    toks = chat_nlu.words(q)
    if not toks or not chat_nlu.is_arabic(toks[0]):
        return None
    best = None
    for k in (1, 2):
        if len(toks) < k:
            continue
        head = ''.join(toks[:k])
        if len(head) < 4:
            continue
        for key, n in keys.items():
            kk = key.replace(' ', '')
            if abs(len(kk) - len(head)) > 2:
                continue
            from collections import Counter
            m = max(len(head), len(kk))
            r = (0.4 * (1 - _osa(head, kk) / m) + 0.5 * sum((Counter(head) & Counter(kk)).values()) / m
                 + 0.1 * (head[0] == kk[0]) + 0.05 * (head[-1] == kk[-1]))
            if r >= 0.8 and (best is None or (r, n) > (best[0], best[1])):
                best = (r, n, key, k)
    if not best:
        return None
    for cand in (' '.join([best[2]] + toks[best[3]:]), best[2]):
        if cand != ' '.join(toks) and _has_results(cand):
            return cand
    return None


def _osa(a, b):
    """Edit distance where swapping two neighbouring letters counts as one change."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


def _name_candidates(word, vocab, limit=3):
    """Closest known names for a misspelt word, also when letters are swapped or scrambled."""
    from collections import Counter
    scored = []
    wc = Counter(word)
    for n in vocab:
        if abs(len(n) - len(word)) > 3:
            continue
        m = max(len(word), len(n))
        sim = 1 - _osa(word, n) / m
        overlap = sum((wc & Counter(n)).values()) / m
        sc = 0.4 * sim + 0.5 * overlap + 0.1 * (word[0] == n[0]) + 0.05 * (word[-1] == n[-1])
        if sc >= 0.78:
            scored.append((sc, difflib.SequenceMatcher(None, word, n).ratio(), n))
    scored.sort(reverse=True)
    return [n for _, _, n in scored[:limit]]


def _fix_english(q):
    chat_nlu._ensure_vocab()
    vocab = chat_nlu._vocab or []
    vset = chat_nlu._vocab_set
    toks = q.lower().split()
    out, changed = [], False
    for t in toks:
        if (t.isalpha() and t.isascii() and len(t) >= 4 and t not in vset
                and t not in chat_nlu.STOPWORDS and t not in chat_nlu.QUALIFIERS and t not in ('tabs', 'caps')):
            m = _name_candidates(t, vocab)
            if m:
                t, changed = m[0], True
        out.append(t)
    if not changed:
        return None
    cand = ' '.join(out)
    for c in [cand] + _spacing_variants(cand):
        if _has_results(c):
            return c
    return None


@alternatives_bp.route('/medicines/suggest')
def suggest():
    """"Did you mean" for a search that found nothing: a wrong spelling (English or Arabic)
    or a different spacing such as "1gm" vs "1 gm". Never searches by itself, the user confirms."""
    q = (request.args.get('q') or '').strip()
    if not q or len(q) > 60:
        return jsonify({'success': True, 'suggestion': None})
    cand = None
    for v in _spacing_variants(q):
        if v != q and _has_results(v):
            cand = v
            break
    if cand is None:
        cand = _fix_arabic(q) if chat_nlu.is_arabic(q) else _fix_english(q)
    if cand and cand.strip().lower() == q.lower():
        cand = None
    return jsonify({'success': True, 'suggestion': cand})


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
