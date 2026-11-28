"""Intent and medicine-name detection for the pharmacy chat assistant.

The older keyword matching in routes/medicine.py matched substrings (for example
"hi" inside "which") and mixed up intents. This module matches whole words,
handles typos, Arabic names and several questions in one message.
"""
import re
import time
import difflib
import requests
import unicodedata
from collections import Counter
from typing import Dict, List, Optional

from src.services import eg_drugs_db
from src.services.name_resolver import DICTIONARY as AR_DICTIONARY

MAX_QUESTION_LENGTH = 500

# --------------------------------------------------------------------------
# Text normalisation
# --------------------------------------------------------------------------
_AR_DIACRITICS = re.compile('[\u064b-\u065f\u0670\u0640]')
_WORD = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*|[\u0600-\u06ff]+")


def is_arabic(text: str) -> bool:
    return bool(re.search('[\u0600-\u06ff]', text or ''))


def normalize(text: str) -> str:
    text = unicodedata.normalize('NFKC', str(text or '')).lower()
    text = _AR_DIACRITICS.sub('', text)
    text = re.sub('[أإآ]', 'ا', text)
    text = text.replace('ى', 'ي').replace('ة', 'ه')
    text = text.replace('؟', ' ').replace('،', ' ')
    return text


def words(text: str) -> List[str]:
    return _WORD.findall(normalize(text))


def strip_ar_prefix(word: str) -> List[str]:
    """Candidate forms of an Arabic word without the article / conjunction."""
    forms = [word]
    for prefix in ('وال', 'بال', 'ال', 'و'):
        if word.startswith(prefix) and len(word) - len(prefix) >= 3:
            forms.append(word[len(prefix):])
    return forms


# --------------------------------------------------------------------------
# Vocabulary of known medicine names
# --------------------------------------------------------------------------
COMMON_NAMES = '''panadol lipitor claritin claritine claratyne prozac zoloft augmentin voltaren concor
norvasc zocor crestor plavix zyprexa abilify risperdal seroquel allegra zyrtec benadryl tylenol
advil motrin aspirin ozempic lantus humalog glucophage metformin rivo xarelto cetirizine aleve
naproxen cozaar losartan nexium esomeprazole zantac ranitidine prilosec omeprazole celebrex
celecoxib diovan valsartan protonix pantoprazole levothyroxine synthroid montelukast singulair
atorvastatin simvastatin rosuvastatin amlodipine lisinopril warfarin coumadin digoxin furosemide
lasix metoprolol carvedilol flonase nasacort nasonex sudafed mucinex fluticasone ibuprofen brufen
zithromax azithromycin neurontin gabapentin amoxil amoxicillin keflex cephalexin ventolin
paracetamol acetaminophen loratadine diclofenac cataflam cetal catafast antinal flagyl
cipro ciprofloxacin levofloxacin amaryl januvia'''.split()

# canonical spelling for alternative spellings
ALIASES = {'claritine': 'claritin', 'claratyne': 'claritin', 'ibubrufen': 'ibuprofen',
           'ibuprufen': 'ibuprofen', 'ibuprophen': 'ibuprofen', 'ibufren': 'ibuprofen',
           'ibuprofene': 'ibuprofen', 'brufen': 'ibuprofen', 'tylenol': 'paracetamol', 'acetaminophen': 'paracetamol'}

QUALIFIERS = ('extra', 'advance', 'xl', 'cold', 'flu', 'plus', 'forte', 'junior', 'baby')

AR_QUALIFIERS = {'اكسترا': 'extra', 'ادفانس': 'advance', 'كولد': 'cold', 'بلس': 'plus', 'فورت': 'forte'}

_vocab: Optional[List[str]] = None
_vocab_set = set()
_arabic_map: Dict[str, str] = {}

STOPWORDS = set('''a an the of for to in on at is are was be am do does did can could would should will
what whats which who whom whose why how when where much many about tell me my you your i we it its this that these
those there here and or but vs versus with without from by than then please pls hi hello hey thanks thank
price prices cost costs pricing expensive cheap cheaper cheapest used use uses usage using
indication indications treat treats treatment purpose ingredient ingredients active contains contain
composition side effect effects warning warnings contraindication contraindications dose doses dosage
take taking safe safety pregnant pregnancy breastfeeding children child kids kid baby babies elderly
alternative alternatives substitute substitutes replacement generic difference differ different compare
comparison better best medicine medicines medication drug drugs tablet tablets tabs tab capsule capsules
syrup cream egypt egyptian egp pound pounds give show list all info information details detail know
want need get find search have has any some more other another same like really very just also
yes no ok okay sure help name names brand brands what's it's
headache headaches fever cough coughing migraine diarrhea nausea allergy infection insomnia diabetes cholesterol acidity reflux rash sore throat'''.split())

AR_STOPWORDS = set(normalize(w) for w in '''ما ماذا هو هي هل كم بكام سعر اسعار تكلفه ثمن في من عن علي الي او و بين
الفرق قارن مقارنه يستخدم استخدام لماذا ايه ده دي هذا هذه لي لل مع دوا دواء ادويه أدوية علاج مادة المادة
الفعاله فعاله المكونات مكونات يحتوي جرعه الجرعه اضرار الاثار الجانبيه جانبيه حامل اطفال بديل بدائل ارخص
مرحبا اهلا السلام عليكم شكرا صباح مساء الخير'''.split())


def _build_vocab():
    global _vocab, _vocab_set, _arabic_map
    names = Counter()
    arabic_to_en: Dict[str, Counter] = {}
    if eg_drugs_db.available():
        try:
            with eg_drugs_db._connect() as conn:
                for row in conn.execute('SELECT name, arabic, active FROM eg_drugs'):
                    en = words(row['name'] or '')
                    if en and len(en[0]) >= 4 and en[0].isalpha():
                        names[en[0]] += 1
                    for part in re.split(r'[+,/]', (row['active'] or '').lower()):
                        w = words(part)
                        if w and len(w[0]) >= 5 and w[0].isalpha():
                            names[w[0]] += 1
                    ar = words(row['arabic'] or '')
                    if ar and en and len(ar[0]) >= 3 and is_arabic(ar[0]) and en[0].isalpha():
                        arabic_to_en.setdefault(ar[0], Counter())[en[0]] += 1
        except Exception as e:  # database problems must never break the chat
            print(f'[DEBUG] [chat_nlu] vocab build failed: {e}')
    for name in COMMON_NAMES:
        names[name] += 1
    _vocab = sorted(n for n in names if n not in STOPWORDS and n not in QUALIFIERS)
    _vocab_set = set(_vocab)
    _arabic_map = {ar: c.most_common(1)[0][0] for ar, c in arabic_to_en.items()}
    for ar, en in AR_DICTIONARY.items():
        _arabic_map[normalize(ar)] = en
    for ar, en in {'بروفين': 'ibuprofen', 'بروفن': 'ibuprofen', 'ايبوبروفين': 'ibuprofen',
                   'باراسيتامول': 'paracetamol', 'اسبرين': 'aspirin', 'كلاريتين': 'claritin',
                   'اوجمنتين': 'augmentin', 'فولتارين': 'voltaren', 'ليبيتور': 'lipitor',
                   'كونكور': 'concor', 'كتافلام': 'cataflam', 'انتينال': 'antinal',
                   'فلاجيل': 'flagyl', 'سيتال': 'cetal', 'ريفو': 'rivo', 'بانادول': 'panadol'}.items():
        _arabic_map[normalize(ar)] = en


def _ensure_vocab():
    if _vocab is None:
        _build_vocab()


def resolve_word(word: str) -> Optional[str]:
    """Return a canonical medicine name for one word, or None."""
    _ensure_vocab()
    if is_arabic(word):
        if word in AR_QUALIFIERS:
            return None
        if any(f in AR_STOPWORDS for f in strip_ar_prefix(word)[:1]) or word in AR_STOPWORDS:
            return None
        for form in strip_ar_prefix(word):
            if form in _arabic_map:
                return ALIASES.get(_arabic_map[form], _arabic_map[form])
        return None
    if word in STOPWORDS or word in QUALIFIERS or len(word) < 3 or word.isdigit():
        return None
    if word in _vocab_set:
        return ALIASES.get(word, word)
    if len(word) >= 5:
        # typos of ordinary question words ("activ", "ingridient") are not medicines
        if any(len(w) >= 5 and difflib.SequenceMatcher(None, word, w).ratio() >= 0.8 for w in STOPWORDS):
            return None
        match = difflib.get_close_matches(word, _vocab, n=1, cutoff=0.84 if len(word) >= 6 else 0.9)
        if match:
            return ALIASES.get(match[0], match[0])
    return None


def find_medicines(text: str):
    """Return (medicines, unknown_words).

    medicines: list of {'name': canonical, 'phrase': name plus qualifiers}
    unknown_words: content words that are not medicines (possible unknown drug).
    """
    toks = words(text)
    meds, unknown, seen = [], [], set()
    for i, tok in enumerate(toks):
        canon = resolve_word(tok)
        if canon:
            if canon in seen:
                continue
            seen.add(canon)
            phrase = [tok if (tok.isascii() and tok in _vocab_set) else canon]
            for nxt in toks[i + 1:i + 3]:
                if nxt in AR_QUALIFIERS:
                    phrase.append(AR_QUALIFIERS[nxt])
                elif nxt in QUALIFIERS or nxt.isdigit() or re.fullmatch(r'\d+(mg|gm|g|ml)', nxt):
                    phrase.append(nxt)
                else:
                    break
            meds.append({'name': canon, 'phrase': ' '.join(phrase)})
        elif (tok not in STOPWORDS and tok not in AR_STOPWORDS and len(tok) >= 4
              and not tok.isdigit() and not any(f in AR_STOPWORDS for f in strip_ar_prefix(tok))):
            unknown.append(tok)
    return meds, unknown


# --------------------------------------------------------------------------
# Intents
# --------------------------------------------------------------------------
INTENT_PATTERNS = {
    'compare': r"\b(difference|differences|differ|compare|comparison|versus|vs|better than|same as|similar to|equal to)\b|الفرق|قارن|مقارنه",
    'alternatives': r"\b(alternative|alternatives|substitute|substitutes|replacement|cheaper|cheapest|generic)\b|بديل|بدائل|ارخص",
    'price': r"\b(price|prices|pricing|cost|costs|how much|expensive|egp|pounds?)\b|سعر|اسعار|بكام|كام|تكلفه|ثمن|بكم",
    'ingredients': r"\b(ingredient|ingredients|active|contains?|composition|made of|what is in|what's in)\b|مادة فعاله|الماده الفعاله|ماده فعاله|مكونات|تركيب|يحتوي|فعاله",
    'side_effects': r"\b(side effects?|adverse|warnings?|contraindications?|precautions?|interactions?|risks?)\b|الاثار الجانبيه|اضرار|اعراض جانبيه|موانع|تحذير",
    'dosage': r"\b(dose|doses|dosage|dosing|how often|how many|how to take|how do i take|overdose)\b|جرعه",
    'safety': r"\b(safe|safety|pregnan\w*|breastfeeding|nursing|children|child|kids?|babies|baby|infants?|elderly|allergic|allergy)\b|حامل|رضاعه|اطفال|طفل|امن",
    'company': r"\b(who makes|who manufactures|manufacturer|made by|produced by|company|maker)\b|الشركه|شركه|مصنع",
    'barcode': r"\b(barcode)\b|باركود",
    'usage': r"\b(used for|use for|uses?|usage|indications?|treats?|treatment|purpose|what is it for|for what|good for|help with)\b|يستخدم|استخدم|استخدام|استعمل|لايه|استعمال|يعالج|بتعالج|مؤشرات|الغرض",
}
GREETING = re.compile(r"^(hi|hello|hey|hiya|good (morning|afternoon|evening)|how are you|salam|مرحبا|اهلا|السلام عليكم|صباح الخير|مساء الخير)\b")
THANKS = re.compile(r"\b(thanks|thank you|thx|bye|goodbye|see you)\b|شكرا|مع السلامه|وداعا")
HELP = re.compile(r"\b(help|what can you do|how do you work)\b|مساعده")
FOLLOWUP = re.compile(r"\b(it|its|this|that|this one|that one|the same|same one)\b|ده|دي|هذا|هذه")
YES_NO = {'yes', 'y', 'no', 'n', 'ok', 'okay', 'nope', 'yeah', 'ايوه', 'نعم', 'لا'}

SYMPTOM_WORDS = re.compile(r"\b(headache|headaches|fever|cough|cold|flu|pain|migraine|diarrhea|nausea|allergy|infection|insomnia|"
                           r"diabetes|pressure|cholesterol|acid|reflux|rash|sore throat)\b|صداع|حمى|كحه|مغص|الم|حساسيه|اسهال")


FUZZY_INTENT_WORDS = {'ingredient': 'ingredients', 'ingredients': 'ingredients', 'active': 'ingredients',
                      'alternative': 'alternatives', 'difference': 'compare', 'compare': 'compare',
                      'dosage': 'dosage', 'usage': 'usage', 'price': 'price', 'prices': 'price',
                      'pregnancy': 'safety', 'effects': 'side_effects'}


def detect_intents(text: str) -> List[str]:
    t = normalize(text)
    found = [name for name, pat in INTENT_PATTERNS.items() if re.search(pat, t)]
    # typos such as "ingridient" or "proice"
    for tok in words(text):
        if tok.isascii() and len(tok) >= 5 and tok not in FUZZY_INTENT_WORDS:
            for kw, intent in FUZZY_INTENT_WORDS.items():
                if intent not in found and abs(len(kw) - len(tok)) <= 2 and difflib.SequenceMatcher(None, tok, kw).ratio() >= 0.8:
                    found.append(intent)
    # "how much does it cost" is a price question, not dosage
    if 'dosage' in found and 'price' in found and not re.search(r'dose|dosage|dosing|جرعه', t):
        found.remove('dosage')
    return found


def clean_for_echo(text: str, limit: int = 40) -> str:
    return re.sub(r'[^\w\s.+-]', '', str(text))[:limit].strip()


# --------------------------------------------------------------------------
# Answer builders
# --------------------------------------------------------------------------
LIVE_API = 'https://eg-drugs-api.mahmoudfalous.workers.dev/v1/search'
LIVE_TIMEOUT = 4
CACHE_TTL = 600
_live_cache: Dict[str, tuple] = {}
live_status = {'last_ok': None}


def live_search(query: str, limit: int = 50) -> List[Dict]:
    """Search the live eg-drugs API (fresh prices). Returns [] when it is unreachable."""
    q = (query or '').strip()
    if not q:
        return []
    key = q.lower()
    hit = _live_cache.get(key)
    now = time.time()
    if hit and now - hit[0] < CACHE_TTL:
        return hit[1]
    try:
        resp = requests.get(LIVE_API, params={'q': q, 'limit': limit}, timeout=LIVE_TIMEOUT,
                            headers={'Accept': 'application/json'})
        resp.raise_for_status()
        rows = [r for r in resp.json().get('results', []) if isinstance(r, dict) and r.get('name')]
        live_status['last_ok'] = now
        if len(_live_cache) > 500:
            _live_cache.clear()
        _live_cache[key] = (now, rows)
        return rows
    except Exception as e:
        print(f'[DEBUG] [chat_nlu] live API unavailable: {e}')
        return []


def db_rows(phrase: str, limit: int = 40) -> List[Dict]:
    """Best matches for a name: live eg-drugs API first, local copy as fallback and top-up."""
    p = normalize(phrase).strip()
    if not p:
        return []
    live = live_search(p)
    rows = list(live)
    seen = {r.get('id') for r in rows}
    if len(rows) < 5 and eg_drugs_db.available():
        rows += [r for r in eg_drugs_db.search_drugs(p, limit=400) if r.get('id') not in seen]

    def rank(r):
        name = (r.get('name') or '').lower()
        return (0 if name == p else 1 if name.startswith(p) else 2 if p in name else 3, len(name))
    rows.sort(key=rank)
    return rows[:limit]


def fmt_price(value) -> str:
    v = eg_drugs_db.parse_price(value)
    if v is None:
        return 'price not listed'
    return f'{v:g} EGP'


def price_answer(med: Dict, ar: bool, helpers, show_all: bool = False):
    """Return (text, variants) with up to 5 pack/price options (15 for 'all')."""
    cap = 15 if show_all else 5
    rows = []
    for query in (med['phrase'], med['name']):
        found = [r for r in db_rows(query, cap) if eg_drugs_db.parse_price(r.get('price')) is not None]
        if found:
            rows = [{'name': r['name'], 'price': r['price'], 'oldprice': r.get('oldprice')} for r in found[:cap]]
            break
    if not rows:
        return (f"لم أجد سعر {med['name']}." if ar else f"I couldn't find a price for {med['name'].title()}."), []

    def line(r):
        old = eg_drugs_db.parse_price(r.get('oldprice'))
        was = f" (was {fmt_price(old)})" if old and old != eg_drugs_db.parse_price(r['price']) else ''
        return f"{r['name']}: {fmt_price(r['price'])}{was}"
    if len(rows) == 1:
        return (f"سعر {rows[0]['name']} هو {fmt_price(rows[0]['price'])}." if ar
                else f"The price of {line(rows[0])}."), rows
    label = med['phrase'].split()[0]
    head = f"أسعار {label}:" if ar else f"Prices for {label.title()}:"
    lines = [head] + [f"{i}. {line(r)}" for i, r in enumerate(rows, 1)]
    lines.append('اكتب رقما للتفاصيل.' if ar else f"Type a number (1-{len(rows)}) for one pack.")
    return '\n'.join(lines), rows


def ingredients_answer(med: Dict, ar: bool, helpers) -> str:
    rows = db_rows(med['phrase'], 40) or db_rows(med['name'], 40)
    actives = [(r['active'] or '').strip().lower() for r in rows[:15] if r.get('active')]
    if actives:
        top = Counter(actives).most_common(1)[0][0]
        return (f"المادة الفعالة في {med['name']}: {top}" if ar
                else f"The active ingredient(s) in {med['name'].title()}: {top}")
    try:
        ings = helpers['ingredients'](med['name'])
    except Exception:
        ings = []
    if ings:
        return f"The active ingredient(s) in {med['name'].title()}: {', '.join(ings)}"
    return f"I couldn't find the active ingredients for {med['name'].title()}."


def usage_answer(med: Dict, helpers, ar: bool = False) -> str:
    if not ar:
        try:
            text = helpers['usage'](med['name'])
        except Exception:
            text = ''
        if text and not text.startswith("Sorry, I couldn't"):
            return text
    rows = db_rows(med['phrase'], 40) or db_rows(med['name'], 40)
    for r in rows:
        uses = (r.get('uses') or '').strip()
        if uses and uses.lower() not in ('none', 'null', 'nan'):
            return f"{med['name'].title()} is used for: {uses}"
    return f"Sorry, I couldn't find usage information for {med['name'].title()}."


def company_answer(med: Dict) -> str:
    rows = db_rows(med['phrase'], 40) or db_rows(med['name'], 40)
    companies = Counter((r.get('company') or '').strip() for r in rows[:15] if r.get('company'))
    if not companies:
        return f"I couldn't find the manufacturer of {med['name'].title()}."
    return f"{med['name'].title()} is made by: " + ', '.join(c for c, _ in companies.most_common(3))


def alternatives_answer(med: Dict) -> str:
    rows = db_rows(med['phrase'], 40) or db_rows(med['name'], 40)
    base = next((r for r in rows if r.get('active')), None)
    if not base:
        return f"I couldn't find alternatives for {med['name'].title()}."
    key = base['active'].strip().lower()
    pool = live_search(base['active'], limit=100)
    if len(pool) < 5 and eg_drugs_db.available():
        pool += eg_drugs_db.search_drugs(base['active'], limit=400)
    same = [r for r in pool
            if (r.get('active') or '').strip().lower() == key
            and eg_drugs_db.parse_price(r.get('price')) is not None]
    if not same:
        return f"I couldn't find alternatives for {med['name'].title()}."
    same = list({r.get('id'): r for r in same}.values())
    same.sort(key=lambda r: eg_drugs_db.parse_price(r['price']))
    lines = [f"Medicines with the same active ingredient as {med['name'].title()} ({base['active']}), cheapest first:"]
    for r in same[:5]:
        lines.append(f"• {r['name']}: {fmt_price(r['price'])}")
    lines.append('Ask your pharmacist before switching, as strengths and pack sizes differ.')
    return '\n'.join(lines)


def safety_answer(med: Dict, intent: str) -> str:
    ing = ''
    for r in db_rows(med['phrase'], 10) or db_rows(med['name'], 10):
        if r.get('active'):
            ing = r['active']
            break
    what = {'dosage': 'dosing', 'safety': 'safety for children, pregnancy or other conditions',
            'side_effects': 'side effects and warnings'}.get(intent, 'safety')
    text = f"I can't give reliable advice on {what} for {med['name'].title()}"
    if ing:
        text += f" (active ingredient: {ing})"
    return text + ". Please read the leaflet in the pack and ask your doctor or pharmacist, especially for children, pregnancy, or if you take other medicines."


def overview_answer(med: Dict, helpers, ar: bool = False) -> str:
    rows = db_rows(med['phrase'], 40) or db_rows(med['name'], 40)
    if not rows:
        return usage_answer(med, helpers, ar)
    top = rows[0]
    lines = [f"{top['name']}"]
    if top.get('active'):
        lines.append(f"Active ingredient: {top['active']}")
    if top.get('company'):
        lines.append(f"Company: {top['company']}")
    lines.append(f"Price: {fmt_price(top['price'])}")
    uses = (top.get('uses') or '').strip()
    if uses and ar:
        lines.append(f"الاستخدام: {uses}")
    elif not ar:
        lines.append(f"Ask 'what is {med['name']} used for' for usage.")
    if len(rows) > 1:
        lines.append(f"{len(rows)} matching packs found. Ask 'price of {med['name']}' to see them.")
    return '\n'.join(lines)


HELP_TEXT = ("I can help with Egyptian medicine information. Try:\n"
             "• 'What is the price of Panadol?'\n• 'What is Lipitor used for?'\n"
             "• 'Active ingredient of Augmentin'\n• 'Cheaper alternative to Voltaren'\n"
             "• 'Difference between Panadol and Brufen'\nYou can write in English or Arabic.")
HELP_TEXT_AR = ("أستطيع مساعدتك في معلومات الأدوية المصرية. جرب:\n"
                "• ما هو سعر بانادول؟\n• ما هو استخدام ليبيتور؟\n• ما المادة الفعالة في أوجمنتين؟")


def smart_answer(question, user_id: str, context: Dict, helpers: Dict) -> str:
    """Main entry point. `context` is the per-user conversation dict (mutated)."""
    if not isinstance(question, str):
        question = str(question or '')
    question = question.strip()
    if not question:
        return 'Please enter a message.'
    ar = is_arabic(question)
    if len(question) > MAX_QUESTION_LENGTH:
        return ('الرسالة طويلة جدا. اكتب سؤالا قصيرا عن دواء واحد.' if ar
                else f'That message is too long. Please keep it under {MAX_QUESTION_LENGTH} characters and ask about one or two medicines.')

    t = normalize(question).strip()
    context.pop('pending_medicine_confirmation', None)
    context.pop('pending_question', None)
    variants = context.get('variants') or []

    # pick a pack by number after a price list
    if t.isdigit() and len(t) <= 3 and variants:
        idx = int(t) - 1
        if 0 <= idx < len(variants):
            v = variants[idx]
            context['last_medicine'] = (words(v['name']) or [''])[0]
            return f"{v['name']} costs {fmt_price(v.get('price'))}.\n\nAsk me about its usage, active ingredient or alternatives."
        return f'Please choose a number between 1 and {len(variants)}.'

    # barcode lookup (EAN-13 etc.)
    code = re.search(r'\b\d{8,14}\b', t)
    if code:
        hits = live_search(code.group(0), limit=5) or (eg_drugs_db.search_drugs(code.group(0), limit=5) if eg_drugs_db.available() else [])
        hits = [h for h in hits if str(h.get('barcode')) == code.group(0)] or []
        if hits:
            h = hits[0]
            context['last_medicine'] = (words(h['name']) or [''])[0]
            return f"{h['name']}\nActive ingredient: {h.get('active') or 'n/a'}\nCompany: {h.get('company') or 'n/a'}\nPrice: {fmt_price(h.get('price'))}"
        return f"I couldn't find a medicine with barcode {code.group(0)}."

    meds, unknown = find_medicines(question)
    intents = detect_intents(question)
    words_in = words(question)

    # greetings / thanks / help only when no medicine or question is involved
    if not meds and not intents:
        if THANKS.search(t):
            return ('العفو! اسألني أي وقت عن الأدوية.' if ar
                    else "You're welcome! Ask me anything about medicines any time.")
        if GREETING.search(t) and len(words_in) <= 6:
            return ('مرحبا! ' + HELP_TEXT_AR) if ar else ('Hello! ' + HELP_TEXT)
        if HELP.search(t):
            return HELP_TEXT_AR if ar else HELP_TEXT
        if t in YES_NO:
            return ('أنا لم أطرح سؤالا. اسأل عن دواء.' if ar
                    else "I didn't ask a question. Tell me which medicine you want to know about.")

    # follow-up: no medicine named, but a question and one in context
    if not meds and context.get('last_medicine') and not unknown and (FOLLOWUP.search(t) or (intents and len(words_in) <= 4)):
        last = context['last_medicine']
        meds = [{'name': last, 'phrase': last}]

    if not meds:
        if unknown and (intents or len(words_in) <= 4):
            shown = clean_for_echo(unknown[0])
            if shown:
                hits = live_search(shown, limit=5) or (eg_drugs_db.search_drugs(shown, limit=5) if eg_drugs_db.available() else [])
                if hits and words(hits[0]['name']):
                    meds = [{'name': shown, 'phrase': shown}]
            if not meds:
                return (f"لم أجد دواء باسم '{shown}'. تأكد من الإملاء أو جرب الاسم التجاري." if ar
                        else f"I couldn't find a medicine called '{shown}'. Check the spelling or try the trade name.")
        elif SYMPTOM_WORDS.search(t):
            return ("I can't recommend a treatment for symptoms. A pharmacist or doctor can advise you. "
                    "If you have a medicine in mind, ask me about its usage, ingredients or price.")
        elif intents:
            return {'price': "Which medicine do you want the price of? For example: 'What is the price of Panadol?'",
                    'compare': "Please name two medicines to compare, for example: 'Difference between Panadol and Brufen'.",
                    }.get(intents[0], "Which medicine do you mean? For example: 'What is Lipitor used for?'")
        else:
            return HELP_TEXT_AR if ar else ("I didn't recognise a medicine name in that. " + HELP_TEXT)

    context['last_medicine'] = meds[0]['name']
    ordered = [i for i in ('compare', 'alternatives', 'company', 'ingredients', 'usage', 'side_effects', 'dosage', 'safety', 'price') if i in intents]

    if not ordered and len(meds) >= 2 and re.search(r'\b(or|vs|better)\b|او', t):
        ordered = ['compare']

    if 'compare' in ordered:
        if len(meds) < 2:
            return "Please name two medicines to compare, for example: 'Difference between Panadol and Brufen'."
        return helpers['compare'](meds[0]['name'], meds[1]['name'])

    if not ordered:
        return '\n\n'.join(overview_answer(m, helpers, ar) for m in meds[:2])

    parts = []
    for med in meds[:2]:
        for intent in ordered[:3]:
            if intent == 'price':
                text, rows = price_answer(med, ar, helpers, bool(re.search(r'\ball\b|كل|جميع', t)))
                context['variants'] = rows if len(rows) > 1 else []
                parts.append(text)
            elif intent == 'usage':
                parts.append(usage_answer(med, helpers, ar))
            elif intent == 'ingredients':
                parts.append(ingredients_answer(med, ar, helpers))
            elif intent == 'alternatives':
                parts.append(alternatives_answer(med))
            elif intent == 'company':
                parts.append(company_answer(med))
            else:
                parts.append(safety_answer(med, intent))
    return '\n\n'.join(dict.fromkeys(parts))
