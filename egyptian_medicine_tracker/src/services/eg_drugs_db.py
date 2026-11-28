import os
import sqlite3
from typing import Dict, List, Optional

# Local copy of the eg-drugs Egyptian drug database (27k+ medicines with EGP prices).
# Source: https://github.com/mahmoudfalous/eg-drugs (data licensed CC-BY-4.0)
DB_PATH = os.environ.get(
    'EG_DRUGS_DB',
    os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, 'eg_drugs.sqlite'))
)

# Offset applied to eg-drugs ids in API responses so they never collide with
# ids of medicines tracked in the app's own database.
ID_OFFSET = 1000000


def _connect():
    conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def available() -> bool:
    return os.path.exists(DB_PATH)


def search_drugs(query: str, limit: int = 20) -> List[Dict]:
    """Search the local Egyptian drug database by English name, Arabic name,
    active ingredient or barcode."""
    if not query or not available():
        return []
    like = f'%{query.strip().lower()}%'
    with _connect() as conn:
        rows = conn.execute(
            '''SELECT * FROM eg_drugs
               WHERE lower(name) LIKE ? OR arabic LIKE ? OR lower(active) LIKE ? OR barcode = ?
               LIMIT ?''',
            (like, like, like, query.strip(), limit),
        ).fetchall()
    return [dict(row) for row in rows]


def find_by_name(name: str) -> Optional[Dict]:
    """Best match for a trade name, used for price lookups."""
    if not name or not available():
        return None
    with _connect() as conn:
        row = conn.execute(
            'SELECT * FROM eg_drugs WHERE lower(name) = ? LIMIT 1',
            (name.strip().lower(),),
        ).fetchone()
        if row is None:
            row = conn.execute(
                'SELECT * FROM eg_drugs WHERE lower(name) LIKE ? ORDER BY length(name) LIMIT 1',
                (f'{name.strip().lower()}%',),
            ).fetchone()
    return dict(row) if row else None


def parse_price(value) -> Optional[float]:
    try:
        return float(value) if value not in (None, '') else None
    except (TypeError, ValueError):
        return None


def to_tracker_dict(row: Dict) -> Dict:
    """Map an eg_drugs record to the same shape Medicine.to_dict() returns."""
    return {
        'id': row['id'] + ID_OFFSET,
        'trade_name': row.get('name'),
        'generic_name': row.get('active'),
        'reg_no': None,
        'applicant': row.get('company'),
        'price': parse_price(row.get('price')),
        'currency': 'EGP',
        'last_updated': None,
        'source': 'Egyptian Drug Database',
        'api_id': str(row.get('id')),
        'api_image': None,
        'api_description': row.get('description'),
        'api_components': row.get('active'),
        'api_company': row.get('company'),
        'api_usage': row.get('uses'),
        'arabic_name': row.get('arabic'),
        'barcode': row.get('barcode'),
    }
