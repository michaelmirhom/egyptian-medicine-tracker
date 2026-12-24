"""Read-only, cached index for the bundled eg-drugs snapshot.

Only catalog data is cached, never incoming searches. Approximate unreviewed
spellings yield suggestions, not medicine records. The reviewed aliases below
resolve the observed variants without fuzzy brand substitution.
"""
from contextlib import closing
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re
import sqlite3
from threading import Lock
import unicodedata

from src.services import eg_drugs_db

DATASET = 'https://github.com/mahmoudfalous/eg-drugs'
LICENSE = 'https://creativecommons.org/licenses/by/4.0/legalcode'
MAX_QUERY_LENGTH = 100
RESULT_LIMIT = 20
_ALIASES = {
    'كتافلام': 'cataflam', 'كاتافلام': 'cataflam', 'كتلافلام': 'cataflam',
    'كاتلافالتم': 'cataflam', 'كاتلافام': 'cataflam', 'كاتلافلم': 'cataflam',
    'كاتلافلام': 'cataflam', 'cataflam': 'cataflam',
    'مالتيريلاكس': 'multirelax', 'ملتيريلاكس': 'multirelax', 'multirelax': 'multirelax',
}
_AR = str.maketrans('أإآٱىیئؤک', 'اااايييوك', '\u0640')
# General descriptions reviewed for these exact brand and ingredient pairs.
# Do not carry over raw snapshot uses/description or upstream safety text.
_REVIEWED_USAGE = {
    ('cataflam', 'diclofenac potassium'): (
        'Diclofenac potassium is a nonsteroidal anti-inflammatory medicine used to relieve pain and inflammation.',
        'https://medlineplus.gov/druginfo/meds/a689002.html',
    ),
    ('multirelax', 'cyclobenzaprine'): (
        'Cyclobenzaprine is a muscle relaxant used to relieve muscle spasms.',
        'https://medlineplus.gov/druginfo/meds/a682514.html',
    ),
}


class CatalogueUnavailable(Exception):
    """The local snapshot cannot be read. No outbound fallback."""


def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold().translate(_AR)
    chars = []
    for char in text:
        cat = unicodedata.category(char)
        if cat in ('Cf', 'Mn', 'Me'):
            continue
        digit = unicodedata.decimal(char, None)
        chars.append(str(digit) if digit is not None else char if char.isalnum() else ' ')
    return ' '.join(''.join(chars).split())


def compact(normal):
    return normal.replace(' ', '')


def brand(name):
    # Catalog labels have strength/form after the first numeric component.
    return re.split(r'(?<!\S)\d', name, maxsplit=1)[0].strip()


@dataclass(frozen=True)
class Entry:
    pk: int
    name: str
    arabic: str
    active: str
    english_brand: str
    english_key: str
    arabic_key: str

    def rank(self, normalized, key):
        if key in (compact(self.name), compact(self.arabic)):
            return 0
        if key in (self.english_key, self.arabic_key):
            return 1
        if self.name.startswith(normalized + ' ') or self.arabic.startswith(normalized + ' '):
            return 2
        if self.active == normalized or self.active.startswith(normalized + ' '):
            return 3
        if len(key) >= 4 and any(' ' + normalized + ' ' in ' ' + field + ' '
                                 for field in (self.name, self.arabic, self.active)):
            return 4
        return None


def _connect(path):
    conn = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=1.0)
    conn.row_factory = sqlite3.Row
    return conn


@lru_cache(maxsize=1)
def _index(path, inode, mtime_ns, size):
    with closing(_connect(path)) as conn:
        rows = conn.execute('SELECT id, name, arabic, active FROM eg_drugs ORDER BY id').fetchall()
    entries = []
    brands = {}
    for row in rows:
        name = normalize(row['name'] or '')
        arabic = normalize(row['arabic'] or '')
        en_brand = brand(name)
        ar_brand = brand(arabic)
        entry = Entry(row['id'], name, arabic, normalize(row['active'] or ''), en_brand,
                      compact(en_brand), compact(ar_brand))
        entries.append(entry)
        if entry.english_key:
            brands.setdefault(entry.english_key, en_brand)
        if entry.arabic_key:
            brands.setdefault(entry.arabic_key, ar_brand)
    return tuple(entries), brands


_load_lock = Lock()


def _catalogue(path):
    stat = path.stat()
    with _load_lock:
        return _index(path, stat.st_ino, stat.st_mtime_ns, stat.st_size)


def _one_edit(a, b):
    """One insertion/deletion/substitution/adjacent transposition."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        delta = [i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]]
        return (len(delta) == 1 or
                (len(delta) == 2 and delta[1] == delta[0] + 1 and
                 a[delta[0]] == b[delta[1]] and a[delta[1]] == b[delta[0]]))
    short, long = (a, b) if len(a) < len(b) else (b, a)
    i = next((i for i, pair in enumerate(zip(short, long)) if pair[0] != pair[1]), len(short))
    return short[i:] == long[i + 1:]


def _suggest(key, brands):
    # Suggestions are explicitly marked, never serialized as medicine records.
    if len(key) < 6 or len(key) > 24 or not key.isalpha():
        return []
    return sorted({label for candidate, label in brands.items()
                   if candidate and candidate[0] == key[0] and candidate.isalpha() and _one_edit(candidate, key)})[:5]


def _record(row):
    name = row['name'] or ''
    active = row['active'] or ''
    components = [ingredient.strip() for ingredient in active.split('+') if ingredient.strip()]
    usage, reference = _REVIEWED_USAGE.get((compact(brand(normalize(name))), normalize(active)), ('', None))
    return {
        'id': row['id'], 'trade_name': name, 'arabic_name': row['arabic'],
        'components': components, 'company': row['company'] or '',
        'price': eg_drugs_db.parse_price(row['price']), 'currency': 'EGP',
        'image': None, 'description': row['arabic'] or '',
        'usage': usage, 'usage_reference': reference,
        'source': 'Egyptian Drug Database (eg-drugs)', 'last_updated': None,
        'medical_info': {
            'active_ingredients': components, 'generic_name': active, 'usage': usage,
            'contraindications': '', 'warnings': '', 'side_effects': '', 'dosage': '',
            'drug_interactions': '', 'drug_class': '', 'pregnancy_category': '',
            'breastfeeding': '', 'pediatric_use': '', 'geriatric_use': '',
        },
    }


def search(query):
    normalized = normalize(query)
    key = compact(normalized)
    if len(key) < 2:
        return [], []
    try:
        path = Path(eg_drugs_db.DB_PATH).resolve()
        rows, brands = _catalogue(path)
        if key in _ALIASES:
            ids = [row.pk for row in rows if row.english_key == _ALIASES[key]][:RESULT_LIMIT]
            suggestions = []
        else:
            found = [(rank, row.pk) for row in rows if (rank := row.rank(normalized, key)) is not None]
            ids = [pk for _, pk in sorted(found)[:RESULT_LIMIT]]
            suggestions = [] if ids else _suggest(key, brands)
        if not ids:
            return [], suggestions
        # Only static placeholders are generated. SQL receives numeric catalog IDs as values.
        placeholders = ','.join('?' for _ in ids)
        with closing(_connect(path)) as conn:
            matches = conn.execute(f'SELECT * FROM eg_drugs WHERE id IN ({placeholders})', ids).fetchall()
        by_id = {row['id']: _record(row) for row in matches}
        return [by_id[pk] for pk in ids if pk in by_id], suggestions
    except (sqlite3.Error, OSError) as exc:
        raise CatalogueUnavailable from exc
