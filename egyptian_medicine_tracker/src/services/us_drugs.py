"""US drug information for the chatbot.

Free, keyless sources (an openFDA key is optional):
  * openFDA drug label API   - FDA label text (uses, dosage, warnings, ...), public domain
  * RxNorm / RxNav (NLM)     - spelling correction of drug names
  * Cost Plus Drugs API      - real cash prices, only for drugs that pharmacy sells
Arabic: label text is machine translated (MyMemory, then an unofficial Google endpoint).
Every function returns None / [] on any network problem so the chat never breaks.
"""
import os
import re
import time
from typing import Dict, List, Optional

import requests

OPENFDA = 'https://api.fda.gov/drug/label.json'
RXNAV = 'https://rxnav.nlm.nih.gov/REST/approximateTerm.json'
COSTPLUS = 'https://api.costplusdrugs.com/pricelist/cpd/search'
MYMEMORY = 'https://api.mymemory.translated.net/get'
GTX = 'https://translate.googleapis.com/translate_a/single'
TIMEOUT = 5
TTL = 3600
_cache: Dict[tuple, tuple] = {}


def _cached(key):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < TTL:
        return True, hit[1]
    return False, None


def _store(key, value):
    if len(_cache) > 800:
        _cache.clear()
    _cache[key] = (time.time(), value)
    return value


def _clean_term(term: str) -> str:
    return re.sub(r'[^A-Za-z0-9 \-]', '', str(term or '')).strip()[:60]


# ---------------------------------------------------------------- openFDA
def _fda(search: str) -> List[Dict]:
    params = {'search': search, 'limit': 25}
    key = os.environ.get('OPENFDA_API_KEY')
    if key:
        params['api_key'] = key
    try:
        r = requests.get(OPENFDA, params=params, timeout=TIMEOUT)
        if r.status_code != 200:
            return []
        return r.json().get('results') or []
    except Exception as e:
        print(f'[DEBUG] [us_drugs] openFDA failed: {e}')
        return []


_PARTS = re.compile(r'\s+and\s+|,|/|\+|;', re.I)


def _first_words(text: str) -> List[str]:
    return sorted(set(w for w in (p.strip().lower().split(' ')[0] for p in _PARTS.split(text or '')) if w))


def _matches(cand: Dict, wanted: str) -> bool:
    """True only when the label really is for this drug (no look-alike or combination products)."""
    o = cand.get('openfda') or {}
    w = wanted.lower().strip()
    if any(b.lower().strip() == w for b in o.get('brand_name', [])):
        return True
    want = _first_words(w)
    for field in ('generic_name', 'substance_name'):
        names = o.get(field) or []
        # judge the whole ingredient list, so a combination product never matches one of its parts
        if want and names and _first_words(' , '.join(names)) == want:
            return True
    return False


def label(term: str) -> Optional[Dict]:
    """FDA label for a brand or generic name, or None."""
    t = _clean_term(term)
    t = {'paracetamol': 'acetaminophen', 'salbutamol': 'albuterol', 'adrenaline': 'epinephrine'}.get(t.lower(), t)
    if len(t) < 3:
        return None
    ok, val = _cached(('label', t.lower()))
    if ok:
        return val
    found = None
    for field in ('openfda.brand_name', 'openfda.generic_name', 'openfda.substance_name'):
        good = [c for c in _fda(f'{field}:"{t}"') if _matches(c, t)]
        if good:
            # the most complete label (full prescribing information) wins
            good.sort(key=lambda x: -len(x))
            found = good[0]
            break
    return _store(('label', t.lower()), found)


def spell_fix(term: str) -> Optional[str]:
    """Closest RxNorm drug name for a misspelt word (score filtered), or None."""
    t = _clean_term(term)
    if len(t) < 4:
        return None
    ok, val = _cached(('rx', t.lower()))
    if ok:
        return val
    best = None
    try:
        r = requests.get(RXNAV, params={'term': t, 'maxEntries': 3}, timeout=TIMEOUT)
        cands = r.json().get('approximateGroup', {}).get('candidate') or []
        for c in cands:
            if c.get('name') and float(c.get('score', 0)) >= 7.5:
                best = re.sub(r'\s+(Pill|Oral|Tablet|Capsule)\b.*$', '', c['name'], flags=re.I)
                break
    except Exception as e:
        print(f'[DEBUG] [us_drugs] RxNav failed: {e}')
    return _store(('rx', t.lower()), best)


def resolve(term: str) -> Optional[Dict]:
    """Label for the term, trying a spelling correction when needed."""
    lab = label(term)
    if lab:
        return lab
    fixed = spell_fix(term)
    if fixed and fixed.lower() != _clean_term(term).lower():
        return label(fixed)
    return None


def _first(lab: Dict, *fields) -> str:
    for f in fields:
        v = lab.get(f)
        if v:
            return v[0] if isinstance(v, list) else str(v)
    return ''


def _tidy(text: str, limit: int = 600) -> str:
    """Drop the leading section heading, collapse spaces, cut at a sentence end."""
    toks = text.split()
    i = 0
    while i < len(toks) and i < 8 and (re.fullmatch(r'\d+(\.\d+)*', toks[i]) or toks[i] in ('&', '-')
                                      or (toks[i].isupper() and len(toks[i]) > 1) or toks[i].endswith(':') and toks[i].isupper()):
        i += 1
    body = ' '.join(toks[i:])
    body = re.sub(r'\[see [^\]]*\]', '', body, flags=re.I)
    if len(body) <= limit:
        return body
    cut = body[:limit]
    end = max(cut.rfind('. '), cut.rfind('; '))
    return (cut[:end + 1] if end > limit // 2 else cut.rsplit(' ', 1)[0]) + ' ...'


def names(lab: Dict) -> Dict:
    o = lab.get('openfda') or {}
    return {
        'brand': (o.get('brand_name') or [''])[0],
        'generic': (o.get('generic_name') or o.get('substance_name') or [''])[0],
        'maker': (o.get('manufacturer_name') or [''])[0],
    }


def section(lab: Dict, intent: str) -> str:
    fields = {
        'usage': ('indications_and_usage', 'purpose'),
        'side_effects': ('adverse_reactions', 'warnings_and_cautions', 'warnings'),
        'dosage': ('dosage_and_administration', 'directions'),
        'safety': ('pregnancy', 'pregnancy_or_breast_feeding', 'pediatric_use', 'ask_doctor', 'warnings'),
        'ingredients': ('active_ingredient', 'description'),
    }[intent]
    return _tidy(_first(lab, *fields))


# ---------------------------------------------------------------- Cost Plus
def costplus(term: str) -> List[Dict]:
    t = _clean_term(term)
    if len(t) < 3:
        return []
    ok, val = _cached(('cp', t.lower()))
    if ok:
        return val
    rows = []
    try:
        r = requests.get(COSTPLUS, params={'term': t}, timeout=TIMEOUT)
        data = r.json() if r.status_code == 200 else []
        rows = [x for x in data if isinstance(x, dict) and (x.get('cpd_channel') or {}).get('price_per_unit') is not None]
    except Exception as e:
        print(f'[DEBUG] [us_drugs] Cost Plus failed: {e}')
        return []
    return _store(('cp', t.lower()), rows)


def price_lines(rows: List[Dict], want: str = '', limit: int = 4) -> List[str]:
    want = (want or '').lower()
    pool = [r for r in rows if want and want in (r.get('medication_name') or '').lower()] or rows
    out = []
    for r in pool[:limit]:
        c = r['cpd_channel']
        unit = float(c['price_per_unit'])
        total = c.get('sample_pack_price_w_shipping_dispensing')
        line = f"{r.get('medication_name')} {r.get('strength') or ''} {r.get('form') or ''}".replace('  ', ' ').strip()
        line += f": ${unit:.2f} per unit" if unit >= 0.1 else f": ${unit:.4f} per unit"
        if total:
            line += f", about ${float(total):.2f} for {r.get('sample_volume') or 'a first pack'} including pharmacy fee and shipping"
        if not c.get('in_stock', True):
            line += ' (out of stock)'
        out.append(line)
    return out


# ---------------------------------------------------------------- translation
def _mymemory(chunk: str) -> Optional[str]:
    params = {'q': chunk, 'langpair': 'en|ar'}
    if os.environ.get('MYMEMORY_EMAIL'):
        params['de'] = os.environ['MYMEMORY_EMAIL']
    try:
        r = requests.get(MYMEMORY, params=params, timeout=TIMEOUT)
        d = r.json()
        txt = (d.get('responseData') or {}).get('translatedText')
        if d.get('quotaFinished') or str(d.get('responseStatus')) != '200' or not txt or 'MYMEMORY' in txt.upper():
            return None
        return txt
    except Exception:
        return None


def _gtx(chunk: str) -> Optional[str]:
    try:
        r = requests.get(GTX, params={'client': 'gtx', 'sl': 'en', 'tl': 'ar', 'dt': 't', 'q': chunk}, timeout=TIMEOUT)
        if r.status_code != 200:
            return None
        return ''.join(seg[0] for seg in r.json()[0] if seg and seg[0])
    except Exception:
        return None


def translate_ar(text: str) -> Optional[str]:
    """English -> Arabic, or None if every free service failed."""
    text = (text or '').strip()
    if not text:
        return None
    ok, val = _cached(('tr', text))
    if ok:
        return val
    sentences = re.split(r'(?<=[.;])\s+', text)
    chunks, cur = [], ''
    for s in sentences:
        if len(cur) + len(s) + 1 > 420 and cur:
            chunks.append(cur)
            cur = s
        else:
            cur = (cur + ' ' + s).strip()
    if cur:
        chunks.append(cur)
    out = []
    for ch in chunks[:3]:
        tr = _mymemory(ch) or _gtx(ch)
        if not tr:
            return _store(('tr', text), None)
        out.append(tr)
    return _store(('tr', text), ' '.join(out))


def to_arabic_name(word_ar: str) -> Optional[str]:
    """Best-effort: Arabic drug name -> English via translation (verified later against openFDA)."""
    ok, val = _cached(('arname', word_ar))
    if ok:
        return val
    try:
        r = requests.get(GTX, params={'client': 'gtx', 'sl': 'ar', 'tl': 'en', 'dt': 't', 'q': word_ar}, timeout=TIMEOUT)
        res = ''.join(seg[0] for seg in r.json()[0] if seg and seg[0]).strip() if r.status_code == 200 else None
    except Exception:
        res = None
    if res and not re.fullmatch(r"[A-Za-z][A-Za-z \-]{2,40}", res):
        res = None
    return _store(('arname', word_ar), res)
