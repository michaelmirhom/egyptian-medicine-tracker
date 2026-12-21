"""Isolated offers app, mounted at /pharmacy, with its own secret and storage."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from io import BytesIO
import os
import ssl
import re
import secrets
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import click
from jinja2 import DictLoader
from flask import (Flask, Response, abort, flash, jsonify, redirect, render_template,
                   request, send_file, session, url_for)
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener
from sqlalchemy import (Boolean, Column, Date, Integer, LargeBinary, MetaData,
                        String, Table, create_engine, func, insert, select, update)
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.security import check_password_hash, generate_password_hash

from src.services import eg_drugs_db

# iPhone gallery images can be HEIF; the public copy is always a re-encoded JPEG.
register_heif_opener()
meta = MetaData()
account = Table('offers_admin', meta, Column('id', Integer, primary_key=True),
                Column('name', String(64), nullable=False), Column('hash', String(255), nullable=False),
                Column('version', String(64), nullable=False), Column('failures', Integer, nullable=False),
                Column('window', Integer, nullable=False))
settings = Table('offers_settings', meta, Column('id', Integer, primary_key=True),
                 Column('whatsapp', String(16), nullable=False), Column('announcement', String(240), nullable=False),
                 Column('announcement_end', Date))
offers = Table('pharmacy_offers', meta, Column('id', Integer, primary_key=True),
               Column('name', String(150), nullable=False), Column('catalog_id', Integer),
               Column('kind', String(16), nullable=False), Column('price_minor', Integer),
               Column('copy', String(220), nullable=False), Column('end', Date, nullable=False),
               Column('published', Boolean, nullable=False), Column('review_ref', String(100), nullable=False),
               Column('photo', LargeBinary), Column('views', Integer, nullable=False))
activity = Table('harby_activity_daily', meta,
                 Column('day', Date, primary_key=True),
                 Column('metric', String(12), primary_key=True),
                 Column('catalog_id', Integer, primary_key=True),
                Column('total', Integer, nullable=False))
# Separate one-dimensional tallies. No common visit key, no raw device or IP,
# no URL/path, and no simultaneous tool/page/device dimensions on any row.
breakdown = Table('harby_breakdown_daily', meta,
                  Column('day', Date, primary_key=True),
                  Column('dimension', String(10), primary_key=True),
                  Column('bucket', String(12), primary_key=True),
                  Column('total', Integer, nullable=False))
PAGE_LABELS = {'catalog': 'دليل الأدوية', 'offers': 'قائمة العروض', 'detail': 'صفحات تفاصيل العروض'}
DEVICE_LABELS = {'mobile': 'موبايل', 'desktop': 'كمبيوتر', 'tablet': 'تابلت', 'unknown': 'غير معروف'}
TOOL_LABELS = {'bmi': 'مؤشر كتلة الجسم', 'glucose': 'قراءة السكر', 'bp': 'قراءة ضغط الدم',
               'hb': 'قراءة الهيموجلوبين', 'lipids': 'الكوليسترول والدهون', 'due': 'موعد الولادة المتوقع',
               'fever': 'السخونية عند الأطفال', 'a1c': 'تحويل السكر التراكمي', 'tsh': 'تحليل الغدة الدرقية (TSH)'}
TOOL_DISPLAY_MIN = 5
NON_VISITOR = re.compile(r'uptimerobot|headlesschrome|googlebot|bingbot|crawler|spider', re.I)
CAIRO = ZoneInfo('Africa/Cairo')
DEFAULT_WA = '+201229801802'
KINDS = {'accessory': 'إكسسوارات', 'medicine': 'دواء'}
DETAILS = [c for c in offers.c if c.name != 'photo'] + [offers.c.photo.is_not(None).label('has_photo')]


def device_type(ua, mobile_hint):
    ua = ua[:1024].lower()
    if 'ipad' in ua or 'tablet' in ua or 'kindle' in ua or 'silk/' in ua or ('android' in ua and 'mobile' not in ua):
        return 'tablet'
    if mobile_hint == '?1' or any(x in ua for x in ('iphone', 'ipod', 'mobile', 'windows phone')):
        return 'mobile'
    if any(x in ua for x in ('windows nt', 'macintosh', 'x11', 'cros')):
        return 'desktop'
    return 'unknown'


def cairo_today():
    return datetime.now(CAIRO).date()


def _clean(v, limit, label):
    v = v.strip()
    if len(v) > limit or any(ord(c) < 32 for c in v.replace('\n', '').replace('\r', '').replace('\t', '')):
        raise ValueError(f'{label}: النص طويل أو غير صالح.')
    return v


def _expiry(raw, required):
    if not raw and not required:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValueError('اكتب تاريخ انتهاء صالح.') from None


def _price(raw):
    if not raw:
        return None
    if not re.fullmatch(r'[0-9]{1,7}(?:\.[0-9]{1,2})?', raw):
        raise ValueError('اكتب السعر بالأرقام وبحد أقصى خانتين بعد العلامة العشرية.')
    try:
        p = Decimal(raw)
    except InvalidOperation:
        raise ValueError('السعر غير صالح.') from None
    if p <= 0:
        raise ValueError('سعر العرض لازم يكون أكبر من صفر.')
    return int(p * 100)


def _photo(upload):
    raw = upload.read(12_000_001)
    if len(raw) > 12_000_000:
        raise ValueError('حجم الصورة لازم يكون ١٢ ميجابايت أو أقل.')
    try:
        with Image.open(BytesIO(raw)) as im:
            if im.format not in {'JPEG', 'PNG', 'WEBP', 'HEIF'} or im.width * im.height > 30_000_000 or getattr(im, 'is_animated', False):
                raise ValueError('اختار صورة ثابتة أصغر، بصيغة JPG أو PNG أو WebP أو HEIC.')
            im = ImageOps.exif_transpose(im)
            im.thumbnail((1000, 1000))
            buf = BytesIO()
            im.convert('RGB').save(buf, format='JPEG', quality=80, optimize=True)
            if buf.tell() > 400_000:
                raise ValueError('الصورة الناتجة كبيرة؛ استخدم صورة أصغر.')
            return buf.getvalue()
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
        raise ValueError('الصورة تالفة أو غير مدعومة.') from None


def _credentials(name, password):
    if not re.fullmatch(r'[A-Za-z0-9._-]{3,64}', name):
        raise ValueError('اسم المستخدم من ٣ إلى ٦٤ حرف إنجليزي أو رقم أو نقطة أو شرطة.')
    if not 12 <= len(password) <= 128:
        raise ValueError('كلمة المرور من ١٢ إلى ١٢٨ حرف.')


def create_app(database_url, secret, *, preview=False, hosted_staging=False, setup_token=''):
    url = make_url(database_url)
    if not preview or hosted_staging:
        if url.drivername in {'postgresql', 'postgres'}:
            url = url.set(drivername='postgresql+psycopg')
        if url.drivername != 'postgresql+psycopg' or len(secret) < 32:
            raise RuntimeError('Offers need their own PostgreSQL connection and an independent signing secret.')
        url = url.update_query_dict({'sslmode': 'verify-full'})
        if 'sslrootcert' not in url.query:
            ca_path = ssl.get_default_verify_paths().cafile
            if not ca_path or not os.path.isfile(ca_path):
                raise RuntimeError('Host CA bundle unavailable; offers require certificate verification.')
            url = url.update_query_dict({'sslrootcert': ca_path})
    if not secret or (setup_token and (len(setup_token) < 32 or (preview and not hosted_staging))):
        raise RuntimeError('Invalid offers or staging bootstrap configuration.')
    app = Flask(__name__, static_folder=None)
    app.jinja_loader = DictLoader(_TEMPLATES)
    app.config.update(SECRET_KEY=secret, SESSION_COOKIE_NAME='harby_offers_session', SESSION_COOKIE_PATH='/pharmacy',
                      SESSION_COOKIE_SECURE=not preview or hosted_staging, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict',
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=2), SESSION_REFRESH_EACH_REQUEST=False,
                      MAX_CONTENT_LENGTH=12_300_000, MAX_FORM_MEMORY_SIZE=256_000, MAX_FORM_PARTS=30)
    opts = {'connect_timeout': 7} if url.drivername.startswith('postgresql') else {}
    engine = create_engine(url, pool_pre_ping=True, hide_parameters=True, pool_recycle=300, connect_args=opts)
    app.extensions['offers_engine'] = engine
    dummy_hash = generate_password_hash(secrets.token_urlsafe(32), method='scrypt')

    def active():
        if hosted_staging:
            return offers.c.id < 0  # never expose user uploads in public staging
        # Both current labels follow the same publish rules. Do not automatically
        # expose legacy regulated records saved under the old publishing policy.
        return offers.c.published.is_(True) & (offers.c.end >= cairo_today()) & offers.c.kind.in_(tuple(KINDS))

    def config(conn):
        return conn.execute(select(settings).where(settings.c.id == 1)).mappings().one()

    def payload(row):
        return dict(id=row.id, name=row.name, blurb=row.copy, end=row.end.isoformat(),
                    price=None if row.price_minor is None else f'{Decimal(row.price_minor)/100:.2f}',
                    photo=url_for('public_photo', oid=row.id) if row.has_photo else None,
                    detail=url_for('detail', oid=row.id))

    def admin_row(conn, lock=False):
        q = select(account).where(account.c.id == 1)
        return conn.execute(q.with_for_update() if lock else q).mappings().first()

    @app.cli.command('offers-init')
    def init_db():
        """Initialize schema and settings. Run once before starting production."""
        meta.create_all(engine)
        with engine.begin() as conn:
            if conn.execute(select(settings.c.id).where(settings.c.id == 1)).first() is None:
                conn.execute(insert(settings).values(id=1, whatsapp=DEFAULT_WA, announcement=''))

    @app.cli.command('offers-owner')
    def create_owner():
        """Create the initial owner without passing a password on the command line."""
        name = click.prompt('Admin username').strip()
        pw = click.prompt('Admin password', hide_input=True, confirmation_prompt=True)
        try:
            _credentials(name, pw)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from None
        with engine.begin() as conn:
            if admin_row(conn):
                raise click.ClickException('An owner already exists. Change credentials from the admin page.')
            conn.execute(insert(account).values(id=1, name=name, hash=generate_password_hash(pw, method='scrypt'),
                                                version=secrets.token_hex(24), failures=0, window=0))

    @app.after_request
    def headers(resp):
        resp.headers['Cache-Control'] = 'no-store'
        if hosted_staging or request.path.startswith('/admin') or request.path in ('/activity', '/owner-setup'):
            resp.headers['X-Robots-Tag'] = 'noindex, nofollow'
        # CacheStorage rejects Vary:* even in browsers still running the old shell service worker.
        resp.headers['Vary'] = '*'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        resp.headers['X-Frame-Options'] = 'DENY'
        resp.headers['Referrer-Policy'] = 'no-referrer'
        resp.headers['Content-Security-Policy'] = "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data: blob:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
        if request.endpoint == 'edit_offer':
            resp.headers['Content-Security-Policy'] += "; media-src blob:"
        return resp

    @app.before_request
    def admin_guard():
        if not request.path.startswith('/admin'):
            return None
        if request.method == 'POST':
            provided = request.form.get('csrf', '')
            expected = session.get('csrf', '')
            if not expected or not secrets.compare_digest(expected.encode(), provided.encode()):
                abort(400, 'Invalid form token.')
        if request.endpoint == 'login':
            return None
        with engine.connect() as conn:
            user = admin_row(conn) if session.get('version') else None
            if user is None or session.get('version') != user.version:
                session.clear()
                return redirect(url_for('login'))
        return None

    @app.get('/static/<filename>')
    def static(filename):
        if filename not in _STATIC:
            abort(404)
        content_type = 'text/css' if filename.endswith('.css') else 'text/javascript'
        return Response(_STATIC[filename], mimetype=content_type)

    @app.errorhandler(413)
    def too_large(_error):
        return render_template('upload_limit.html'), 413

    @app.context_processor
    def ui():
        def csrf():
            if 'csrf' not in session:
                session['csrf'] = secrets.token_urlsafe(32)
            return session['csrf']
        return dict(csrf=csrf, kinds=KINDS, preview=preview, hosted_staging=hosted_staging)

    @app.route('/')
    def listing():
        with engine.connect() as conn:
            rows = conn.execute(select(*DETAILS).where(active()).order_by(offers.c.id.desc())).all()
            cfg = config(conn)
            notice = cfg.announcement if cfg.announcement_end is None or cfg.announcement_end >= cairo_today() else ''
            return render_template('public.html', cards=[payload(r) for r in rows], notice=notice, whatsapp=cfg.whatsapp)

    @app.get('/feed')
    def feed():
        with engine.connect() as conn:
            cfg = config(conn)
            notice = cfg.announcement if cfg.announcement_end is None or cfg.announcement_end >= cairo_today() else ''
            if request.args.get('cards') == '1':
                fields = (offers.c.id, offers.c.name, offers.c.copy, offers.c.end,
                          offers.c.price_minor, offers.c.photo.is_not(None).label('has_photo'))
                rows = conn.execute(select(*fields).where(active()).order_by(offers.c.id.desc())).all()
                cards = [payload(row) for row in rows]
                return jsonify(announcement=notice, count=len(cards), href=url_for('listing'), cards=cards)
            count = conn.execute(select(func.count()).select_from(offers).where(active())).scalar_one()
            return jsonify(announcement=notice, count=count, href=url_for('listing'))

    @app.post('/activity')
    def record_activity():
        # Anonymous, coarse first-party counters. Never persist a query, IP, UA,
        # cookie, or per-request record. A monitor GET does not call this route.
        ua = request.headers.get('User-Agent', '')
        if not ua or NON_VISITOR.search(ua):
            return '', 204
        origin = request.headers.get('Origin', '')
        fetch_site = request.headers.get('Sec-Fetch-Site', '')
        try:
            if fetch_site and fetch_site != 'same-origin':
                return '', 204
            if origin and (urlsplit(origin).netloc.lower() != request.host.lower()):
                return '', 204
        except ValueError:
            return '', 204
        if not request.is_json or not 0 < (request.content_length or 0) <= 100:
            return '', 204
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or len(data) != 1:
            return '', 204
        catalog_id, metrics, bins = 0, [], []
        page, tool = data.get('page'), data.get('tool')
        if isinstance(page, str) and page in PAGE_LABELS:
            metrics = ['visit', 'detail'] if page == 'detail' else ['visit']
            bins = [('page', page), ('device', device_type(ua, request.headers.get('Sec-CH-UA-Mobile', '')))]
        elif isinstance(tool, str) and tool in TOOL_LABELS:
            bins = [('tool', tool)]
        elif type(data.get('search')) is int and 0 < data['search'] <= 2147483647:
            catalog_id = data['search']
            try:
                with eg_drugs_db._connect() as conn:
                    valid = conn.execute('SELECT 1 FROM eg_drugs WHERE id=?', (catalog_id,)).fetchone()
            except Exception:
                return '', 204
            if valid:
                metrics = ['search']
        if not (metrics or bins):
            return '', 204
        try:
            today = cairo_today()
            db_insert = postgres_insert if engine.dialect.name == 'postgresql' else sqlite_insert
            with engine.begin() as conn:
                for metric in metrics:
                    cmd = db_insert(activity).values(day=today, metric=metric, catalog_id=catalog_id, total=1)
                    conn.execute(cmd.on_conflict_do_update(index_elements=['day', 'metric', 'catalog_id'],
                                                          set_={'total': activity.c.total + 1}))
                for dimension, bucket in bins:
                    cmd = db_insert(breakdown).values(day=today, dimension=dimension, bucket=bucket, total=1)
                    conn.execute(cmd.on_conflict_do_update(index_elements=['day', 'dimension', 'bucket'],
                                                          set_={'total': breakdown.c.total + 1}))
        except SQLAlchemyError:
            pass  # Analytics must not interfere with the app.
        return '', 204

    def activity_summary():
        today = cairo_today()
        first = today - timedelta(days=6)
        t = activity.c
        total = func.coalesce(func.sum(t.total), 0)
        interval = t.day.between(first, today)
        try:
            with engine.connect() as conn:
                current = conn.execute(select(total).where(t.day == today, t.metric == 'visit')).scalar_one()
                week = conn.execute(select(total).where(interval, t.metric == 'visit')).scalar_one()
                detail = conn.execute(select(total).where(interval, t.metric == 'detail')).scalar_one()
                count = func.sum(t.total)
                top = conn.execute(select(t.catalog_id, count).where(interval, t.metric == 'search')
                                   .group_by(t.catalog_id).having(count >= 3)
                                   .order_by(count.desc(), t.catalog_id).limit(5)).all()
                b = breakdown.c
                rollup = dict(((dim, bucket), n) for dim, bucket, n in conn.execute(
                    select(b.dimension, b.bucket, func.sum(b.total))
                    .where(b.day.between(first, today)).group_by(b.dimension, b.bucket)))
        except SQLAlchemyError:
            return None
        names = []
        if top:
            try:
                with eg_drugs_db._connect() as conn:
                    for catalog_id, n in top:
                        row = conn.execute('SELECT name, arabic FROM eg_drugs WHERE id=?', (catalog_id,)).fetchone()
                        if row:
                            names.append(dict(name=row['arabic'] or row['name'], count=n))
            except Exception:
                pass
        def bins(dim, labels):
            return [(label, rollup.get((dim, key), 0)) for key, label in labels.items()]

        return dict(today=current, week=week, detail=detail, top=names,
                    pages=bins('page', PAGE_LABELS), devices=bins('device', DEVICE_LABELS),
                    tools=[(name, n) for name, n in bins('tool', TOOL_LABELS) if n >= TOOL_DISPLAY_MIN],
                    tool_min=TOOL_DISPLAY_MIN)

    @app.route('/offer/<int:oid>')
    def detail(oid):
        with engine.begin() as conn:
            row = conn.execute(select(*DETAILS).where(offers.c.id == oid, active())).first()
            if row is None:
                abort(404)
            if request.method == 'GET':
                conn.execute(update(offers).where(offers.c.id == oid, active()).values(views=offers.c.views+1))
            cfg = config(conn)
        return render_template('public.html', cards=[payload(row)], detail=True, whatsapp=cfg.whatsapp)

    @app.get('/photo/<int:oid>.jpg')
    def public_photo(oid):
        return read_photo(oid, public=True)

    @app.get('/admin/photo/<int:oid>.jpg')
    def admin_photo(oid):
        return read_photo(oid, public=False)

    def read_photo(oid, *, public):
        with engine.connect() as conn:
            q = select(offers.c.photo).where(offers.c.id == oid)
            raw = conn.execute(q.where(active()) if public else q).scalar_one_or_none()
        if not raw:
            abort(404)
        return send_file(BytesIO(raw), mimetype='image/jpeg', download_name='offer.jpg')

    @app.route('/owner-setup', methods=['GET', 'POST'])
    def owner_setup():
        if not setup_token:
            abort(404)
        if request.method == 'GET':
            with engine.connect() as conn:
                if admin_row(conn):
                    abort(404)
            return render_template('setup.html')
        expected = session.get('csrf', '')
        token = request.form.get('token', '')
        provided = request.form.get('csrf', '')
        if not expected or not secrets.compare_digest(expected.encode(), provided.encode()):
            abort(400)
        if not secrets.compare_digest(setup_token.encode(), token.encode()):
            abort(403)
        name, pw = ('mic' if not hosted_staging else request.form.get('username', '').strip()), request.form.get('password', '')
        try:
            _credentials(name, pw)
            if pw != request.form.get('confirm', ''):
                raise ValueError('كلمتا المرور مش متطابقتين.')
        except ValueError as exc:
            return render_template('setup.html', error=str(exc)), 400
        with engine.begin() as conn:
            conn.execute(select(settings.c.id).where(settings.c.id == 1).with_for_update()).scalar_one()
            if admin_row(conn):
                abort(404)
            conn.execute(insert(account).values(id=1, name=name, hash=generate_password_hash(pw, method='scrypt'),
                                                version=secrets.token_hex(24), failures=0, window=0))
        session.clear()
        return redirect(url_for('login'))

    @app.route('/admin/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            name, pw = request.form.get('username', ''), request.form.get('password', '')
            now = int(datetime.now(timezone.utc).timestamp())
            with engine.begin() as conn:
                who = admin_row(conn, True)
                failures = who.failures if who and now - who.window < 900 else 0
                if failures >= 10:
                    return render_template('login.html', error='محاولات كتير. جرّب تاني بعد شوية.'), 429
                if len(pw) <= 128 and len(name) <= 64 and check_password_hash(who.hash if who else dummy_hash, pw) and who and name == who.name:
                    conn.execute(update(account).where(account.c.id == 1).values(failures=0, window=0))
                    session.clear()
                    session['version'] = who.version
                    session.permanent = True
                    return redirect(url_for('dashboard'))
                if who:
                    conn.execute(update(account).where(account.c.id == 1).values(failures=failures+1, window=who.window if failures else now))
            return render_template('login.html', error='اسم المستخدم أو كلمة المرور مش صحيحين.'), 401
        return render_template('login.html')

    @app.post('/admin/logout')
    def logout():
        session.clear()
        return redirect(url_for('login'))

    @app.get('/admin')
    def dashboard():
        with engine.connect() as conn:
            cfg = config(conn)
            rows = conn.execute(select(*DETAILS).order_by(offers.c.id.desc())).all()
            live = set(conn.execute(select(offers.c.id).where(active())).scalars())
            who = admin_row(conn)
        cards = [dict(payload(r), live=r.id in live, expired=r.end < cairo_today(), published=r.published, views=r.views,
                      photo=url_for('admin_photo', oid=r.id) if r.has_photo else None) for r in rows]
        return render_template('admin.html', cards=cards, cfg=cfg, username=who.name, metrics=activity_summary())

    @app.get('/admin/catalog')
    def catalog():
        q = request.args.get('q', '').strip()
        if not 2 <= len(q) <= 100:
            return jsonify([])
        return jsonify([{'id': r['id'], 'name': (r.get('arabic') or r.get('name') or '')[:150],
                         'english': (r.get('name') or '')[:150]} for r in eg_drugs_db.search_drugs(q, 12)])

    @app.route('/admin/offer', methods=['GET', 'POST'], defaults={'oid': None})
    @app.route('/admin/offer/<int:oid>', methods=['GET', 'POST'])
    def edit_offer(oid):
        with engine.connect() as conn:
            row = conn.execute(select(*DETAILS).where(offers.c.id == oid)).mappings().first() if oid is not None else None
            if oid is not None and row is None:
                abort(404)
        if request.method == 'GET':
            return render_template('edit.html', row=row, oid=oid)
        f = request.form
        try:
            name = _clean(f.get('name', ''), 150, 'اسم المنتج')
            kind = f.get('kind')
            if kind not in KINDS:
                raise ValueError('اختار نوع المنتج.')
            catalog_id = None
            if f.get('catalog_id', '').strip():
                catalog_raw = f['catalog_id']
                if not re.fullmatch(r'[0-9]{1,9}', catalog_raw):
                    raise ValueError('اختار صنف من نتائج الدليل.')
                catalog_id = int(catalog_raw)
                with eg_drugs_db._connect() as conn:
                    match = conn.execute('SELECT name, arabic FROM eg_drugs WHERE id=?', (catalog_id,)).fetchone()
                if not match:
                    raise ValueError('الصنف مش موجود في الدليل.')
                name = (match['arabic'] or match['name'] or '').strip()[:150]
            if not name:
                raise ValueError('اكتب اسم المنتج أو اختاره من الدليل.')
            copy = _clean(f.get('copy', ''), 220, 'نص العرض')
            price = _price(f.get('price', '').strip())
            if price is None and not copy:
                raise ValueError('اكتب سعر أو نص للعرض.')
            end = _expiry(f.get('end', ''), True)
            pub = f.get('published') == 'yes'
            if pub and hosted_staging:
                raise ValueError('دي نسخة اختبار خاصة. النشر العام غير متاح هنا.')
            if pub and end < cairo_today():
                raise ValueError('تاريخ العرض انتهى. اختار تاريخ جديد أو احفظ كمسودة.')
            values = dict(name=name, kind=kind, catalog_id=catalog_id, price_minor=price, copy=copy, end=end,
                          published=pub)
            uploads = [part for key in ('photo', 'camera_photo', 'inline_photo') for part in request.files.getlist(key) if part.filename]
            if len(uploads) > 1:
                raise ValueError('اختار صورة واحدة، من المعرض أو الكاميرا.')
            if uploads:
                values['photo'] = _photo(uploads[0])
            elif f.get('remove_photo') == 'yes':
                values['photo'] = None
            with engine.begin() as conn:
                if oid is None:
                    conn.execute(insert(offers).values(**values, views=0, review_ref=''))
                else:
                    conn.execute(update(offers).where(offers.c.id == oid).values(**values))
        except ValueError as exc:
            return render_template('edit.html', row=row, oid=oid, form=f, error=str(exc)), 400
        flash('اتحفظ العرض.')
        return redirect(url_for('dashboard'))

    @app.post('/admin/offer/<int:oid>/hide')
    def hide_offer(oid):
        with engine.begin() as conn:
            result = conn.execute(update(offers).where(offers.c.id == oid).values(published=False))
            if result.rowcount != 1:
                abort(404)
        flash('اتخفى العرض من الموقع. البيانات والصورة لسه محفوظة في الإدارة.')
        return redirect(url_for('dashboard'))

    @app.post('/admin/offer/<int:oid>/remove')
    def remove_offer(oid):
        with engine.begin() as conn:
            conn.execute(offers.delete().where(offers.c.id == oid))
        flash('اتحذف العرض.')
        return redirect(url_for('dashboard'))

    @app.post('/admin/settings')
    def save_settings():
        whatsapp = request.form.get('whatsapp', '').strip()
        if not re.fullmatch(r'\+[1-9][0-9]{7,14}', whatsapp):
            flash('اكتب رقم واتساب بالصيغة الدولية زي +20.')
        else:
            with engine.begin() as conn:
                conn.execute(update(settings).where(settings.c.id == 1).values(whatsapp=whatsapp))
            flash('اتحفظ الرقم.')
        return redirect(url_for('dashboard'))

    @app.post('/admin/announcement')
    def announcement():
        try:
            remove = request.form.get('mode') == 'remove'
            text = '' if remove else _clean(request.form.get('announcement', ''), 240, 'الإعلان')
            end = None if remove else _expiry(request.form.get('end', ''), False)
            if not remove and (not text or end is not None and end < cairo_today()):
                raise ValueError('اكتب نص إعلان وتاريخ غير منتهي، أو شيل التاريخ.')
            with engine.begin() as conn:
                conn.execute(update(settings).where(settings.c.id == 1).values(announcement=text, announcement_end=end))
            flash('اتشال الإعلان.' if remove else 'اتنشر الإعلان.')
        except ValueError as exc:
            flash(str(exc))
        return redirect(url_for('dashboard'))

    @app.post('/admin/credentials')
    def change_credentials():
        f = request.form
        name, old, new = f.get('username', '').strip(), f.get('current', ''), f.get('new', '')
        try:
            if new and new != f.get('repeat'):
                raise ValueError('كلمتا المرور الجديدتان مش متطابقتين.')
            with engine.begin() as conn:
                who = admin_row(conn, True)
                if len(old) > 128 or not check_password_hash(who.hash, old):
                    raise ValueError('كلمة المرور الحالية مش صحيحة.')
                _credentials(name, new or old)
                conn.execute(update(account).where(account.c.id == 1).values(name=name, version=secrets.token_hex(24),
                    hash=generate_password_hash(new, method='scrypt') if new else who.hash, failures=0, window=0))
        except ValueError as exc:
            flash(str(exc))
            return redirect(url_for('dashboard'))
        session.clear()
        flash('اتغيرت البيانات. سجل دخول من جديد.')
        return redirect(url_for('login'))

    return app


def create_from_environment():
    """Flask CLI factory; bootstrap before attaching the sub-app to production."""
    return create_app(os.environ['OFFERS_DATABASE_URL'], os.environ['OFFERS_SECRET_KEY'],
                      setup_token=os.getenv('OFFERS_BOOTSTRAP_TOKEN', ''))


def mount_if_configured(host):
    dsn, secret = os.getenv('OFFERS_DATABASE_URL'), os.getenv('OFFERS_SECRET_KEY')
    if not dsn and not secret:
        return
    if not dsn or not secret:
        raise RuntimeError('Both offers settings are required.')
    sub = create_from_environment()
    res = sub.test_cli_runner().invoke(args=['offers-init'])
    if res.exit_code:
        if res.exception:
            raise RuntimeError('Offers database initialization failed: ' + type(res.exception).__name__)
        raise RuntimeError('Offers database initialization failed')
    host.wsgi_app = DispatcherMiddleware(host.wsgi_app, {'/pharmacy': sub})

# Bundled assets, shaped and browser-tested in the modular staging build.
_TEMPLATES = {
    'admin.html': '{% extends \'base.html\' %}{% block title %}إدارة صيدلية حربي{% endblock %}{% block nav %}<a href="{{ url_for(\'listing\') }}">صفحة الزوار</a>{% endblock %}\n{% block body %}\n<div class="hero adminhead"><div><p class="eyebrow">لوحة الإدارة</p><h1>إدارة العروض</h1><p>انشر عروض الصيدلية وعدّل إعلان الصفحة الرئيسية.</p></div><div class="actions"><a class="button" href="{{ url_for(\'edit_offer\', oid=None) }}">إضافة عرض</a><form method="post" action="{{url_for(\'logout\')}}"><input type="hidden" name="csrf" value="{{ csrf() }}"><button class="secondary">خروج</button></form></div></div>\n<section class="panel"><h2>إحصائيات الزيارات</h2>{% if metrics %}<div class="grid"><div><strong>{{metrics.today}}</strong><p>زيارات اليوم</p></div><div><strong>{{metrics.week}}</strong><p>زيارات آخر ٧ أيام</p></div><div><strong>{{metrics.detail}}</strong><p>فتح تفاصيل العروض آخر ٧ أيام</p></div></div><p class="muted">بتوقيت مصر. الأرقام بتحسب فتح الصفحات مش عدد أشخاص مختلفين، ومراقبة UptimeRobot مش داخلة في العدّ.</p><h3>أكثر الأدوية ظهورًا في البحث آخر ٧ أيام</h3><p class="muted">نحسب أول نتيجة مطابقة من الدليل لكل بحث ناجح، ونعرض الأسماء المتكررة ٣ مرات على الأقل.</p>{% if metrics.top %}<ol>{% for item in metrics.top %}<li><bdi>{{item.name}}</bdi> <strong>{{item.count}}</strong></li>{% endfor %}</ol>{% else %}<p>لسه مفيش عمليات بحث كفاية للعرض.</p>{% endif %}\n<h3>تفاصيل الزيارات آخر ٧ أيام</h3><p class="muted">العدّ التفصيلي بيبدأ من تشغيل الميزة، ومش بيحسب زيارات قبل كده.</p>\n<div class="grid stats-breakdown"><section><h4>فتح الصفحات</h4><dl>{% for label, count in metrics.pages %}<div><dt>{{label}}</dt><dd>{{count}}</dd></div>{% endfor %}</dl></section>\n<section><h4>نوع الجهاز (تقريبي)</h4><dl>{% for label, count in metrics.devices %}<div><dt>{{label}}</dt><dd>{{count}}</dd></div>{% endfor %}</dl></section>\n<section><h4>فتح أدوات الصحة</h4><p class="muted">بنعدّ فتح الأداة بس، من غير المدخلات أو النتائج. بنعرض الأداة بعد ما تتفتح {{metrics.tool_min}} مرات أو أكتر.</p>{% if metrics.tools %}<dl>{% for label, count in metrics.tools %}<div><dt>{{label}}</dt><dd>{{count}}</dd></div>{% endfor %}</dl>{% else %}<p>لسه مفيش استخدام كفاية للعرض.</p>{% endif %}</section></div>\n<p class="muted">الموقع ما بيجمعش بلد أو مدينة أو عمر أو جنس في الإحصائيات دي، ومفيش أداة تتبّع من جهة خارجية.</p>\n{% else %}<p>الإحصائيات مش متاحة دلوقتي.</p>{% endif %}</section>\n<h2>العروض</h2><p class="muted">المشاهدات بتعدّ فتح صفحة تفاصيل العرض، مش عدد الأشخاص المختلفين.</p><div class="grid admin-grid">\n{% for card in cards %}<article class="card"><div class="card-body"><p class="chip {{ \'live\' if card.live else \'\' }}">{{ \'منشور\' if card.live else (\'منتهي\' if card.expired else \'مسودة\') }}</p><h3>{{card.name}}</h3><p>مرات فتح التفاصيل: <strong>{{card.views}}</strong></p><p class="muted">لحد <bdi>{{card.end}}</bdi></p><div class="actions"><a href="{{url_for(\'edit_offer\', oid=card.id)}}">تعديل</a>{% if card.live %}<button class="secondary make-share" data-name="{{card.name}}" data-price="{{card.price or \'\'}}" data-copy="{{card.blurb}}" data-end="{{card.end}}" data-photo="{{card.photo or \'\'}}" data-id="{{card.id}}">معاينة صورة المشاركة</button>{% endif %}{% if card.published %}<form method="post" action="{{url_for(\'hide_offer\',oid=card.id)}}"><input type="hidden" name="csrf" value="{{csrf()}}"><button class="secondary">إخفاء العرض</button></form>{% endif %}<form method="post" class="confirm-remove" action="{{url_for(\'remove_offer\',oid=card.id)}}"><input type="hidden" name="csrf" value="{{csrf()}}"><button class="danger">حذف</button></form></div></div></article>{% else %}<p>لسه مفيش عروض.</p>{% endfor %}</div>\n<section class="panel" id="share-panel" hidden><h2>معاينة صورة المشاركة</h2><p>احفظ الصورة وبعدها انشرها بنفسك لو مناسبة. حفظ الصورة مش نشر على فيسبوك.</p><canvas class="share-preview" width="1080" height="1080" aria-label="معاينة صورة العرض"></canvas><p id="share-error" role="status"></p><a class="button" id="share-download" hidden download>تنزيل الصورة PNG</a></section>\n<div class="grid controls"><section class="panel"><h2>إعلان الصفحة الرئيسية</h2><p class="muted">استخدم الإعلان للتنبيهات العامة للصيدلية، مش للإعلان عن أدوية أو ادعاءات علاجية.</p><form method="post" action="{{url_for(\'announcement\')}}"><input type="hidden" name="csrf" value="{{csrf()}}"><label>نص الإعلان<textarea name="announcement" maxlength="240" rows="2">{{cfg.announcement}}</textarea></label><label>ينتهي في (اختياري)<input type="date" name="end" value="{{cfg.announcement_end or \'\'}}"></label><div class="actions"><button class="button" name="mode" value="publish">نشر الإعلان</button><button class="secondary" name="mode" value="remove" formnovalidate>إزالة الإعلان</button></div></form></section>\n<section class="panel"><h2>رقم واتساب الصيدلية</h2><p class="muted">الرقم ده بيتعرض للزوار من خلال زر السؤال عن العرض.</p><form method="post" action="{{url_for(\'save_settings\')}}"><input type="hidden" name="csrf" value="{{csrf()}}"><label>الرقم بالصيغة الدولية<input dir="ltr" name="whatsapp" type="tel" maxlength="16" value="{{cfg.whatsapp}}" required></label><button class="button">حفظ الرقم</button></form></section></div>\n<details class="panel"><summary>تغيير اسم المستخدم أو كلمة المرور</summary><form method="post" action="{{url_for(\'change_credentials\')}}"><input type="hidden" name="csrf" value="{{csrf()}}"><label>اسم المستخدم<input name="username" dir="ltr" value="{{username}}" autocomplete="username" required maxlength="64"></label><label>كلمة المرور الحالية<input name="current" type="password" autocomplete="current-password" required maxlength="128"></label><label>كلمة المرور الجديدة (سيبها فاضية لو هتغيّر الاسم بس)<input name="new" type="password" autocomplete="new-password" minlength="12" maxlength="128"></label><label>تأكيد كلمة المرور الجديدة<input name="repeat" type="password" autocomplete="new-password" minlength="12" maxlength="128"></label><button class="button">حفظ بيانات الدخول</button></form></details>\n{% endblock %}\n',
    'base.html': '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{% block title %}صيدلية حربي{% endblock %}</title><link rel="stylesheet" href="{{ url_for(\'static\',filename=\'offers.css\') }}">{% if request.endpoint in (\'listing\', \'detail\') %}<link rel="stylesheet" href="/harby-whatsapp.css?v=1">{% endif %}<script defer src="{{ url_for(\'static\',filename=\'offers.js\') }}"></script>{% if request.endpoint == \'edit_offer\' %}<script defer src="{{ url_for(\'static\',filename=\'inline-camera.js\') }}"></script>{% endif %}</head><body{% if request.endpoint in (\'listing\', \'detail\') %} data-harby-page="{{ \'detail\' if request.endpoint == \'detail\' else \'offers\' }}"{% endif %}>\n<header class="site"><div class="shell nav"><a class="brand" href="{{ url_for(\'listing\') }}"><span class="mark" aria-hidden="true">✚</span> صيدلية حربي</a><nav><a href="/">دليل الأدوية</a>{% block nav %}{% endblock %}</nav></div></header><main class="shell">\n{% if preview %}<p class="preview">نسخة تجريبية للمراجعة • بيانات الأمثلة مش عروض حقيقية</p>{% endif %}\n{% for msg in (get_flashed_messages() if request.path.startswith(\'/admin\') else []) %}<p class="notice" role="status">{{ msg }}</p>{% endfor %}\n{% block body %}{% endblock %}\n<footer>صيدلية حربي <span>·</span> العروض تخص الصيدلية، مش أسعار دليل الأدوية.</footer></main>{% if request.endpoint in (\'listing\', \'detail\') %}<a class="harby-wa-float" href="https://wa.me/201229801802" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="M20.5 11.5a8.5 8.5 0 0 1-8.5 8.5 8.7 8.7 0 0 1-3.7-.8L4 20.5l1.3-4.2a8.5 8.5 0 1 1 15.2-4.8Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M9.3 8.2c.3-.3.5 0 .7.4l.7 1.4c.1.3-.1.5-.5.9.4.9 1.3 1.8 2.3 2.2.4-.4.7-.7 1-.5l1.5.7c.4.2.5.4.3.7-.4 1-1.2 1.4-2.3 1.1-2.8-.8-4.9-2.9-5-5 0-.8.4-1.5 1.3-1.9Z" fill="currentColor"/></svg><span>واتساب الصيدلية</span></a>{% endif %}</body></html>\n',
    'edit.html': '{% extends \'base.html\' %}{% block title %}بيانات العرض | صيدلية حربي{% endblock %}{% block nav %}<a href="{{url_for(\'dashboard\')}}">إدارة العروض</a>{% endblock %}\n{% block body %}<section class="panel editor"><p class="eyebrow">لوحة الإدارة</p><h1>{{\'تعديل العرض\' if oid else \'إضافة عرض\'}}</h1>\n{% if error %}<p role="alert" class="error">{{error}}</p>{% endif %}\n<form method="post" enctype="multipart/form-data"><input type="hidden" name="csrf" value="{{csrf()}}"><input type="hidden" name="catalog_id" id="catalog-id" value="{{form.get(\'catalog_id\',\'\') if form is defined else (row.catalog_id or \'\' if row else \'\')}}">\n<fieldset><legend>المنتج</legend><label>ابحث في دليل الأدوية (اختياري)<input id="catalog-query" type="search" autocomplete="off" maxlength="100" data-url="{{url_for(\'catalog\')}}" placeholder="اكتب حرفين أو أكتر"></label><p id="catalog-status" role="status"></p><div id="catalog-results"></div><button type="button" class="secondary" id="clear-catalog">استخدم اسم يدوي بدل الدليل</button><label>اسم المنتج<input id="offer-name" name="name" maxlength="150" value="{{form.get(\'name\',\'\') if form is defined else (row.name if row else \'\')}}" required></label><label>نوع المنتج<select name="kind" id="offer-kind">{% set selected = form.get(\'kind\') if form is defined else ((\'accessory\' if row.kind == \'accessory\' else \'medicine\') if row else \'accessory\') %}{% for key,value in kinds.items() %}<option value="{{key}}" {{\'selected\' if key == selected else \'\'}}>{{value}}</option>{% endfor %}</select></label><p class="muted">انشر بس العروض المسموح بإعلانها للجمهور. أدوية الروشتة ما ينفعش الإعلان عنها للجمهور.</p></fieldset>\n<fieldset><legend>تفاصيل العرض</legend><p class="muted">اكتب سعر أو نص، أو الاتنين. سعر العرض هو سعر الصيدلية، مش سعر دليل الأدوية.</p><label>سعر العرض بالجنيه<input dir="ltr" name="price" inputmode="decimal" maxlength="10" placeholder="0.00" value="{{form.get(\'price\',\'\') if form is defined else (\'%.2f\'|format(row.price_minor/100) if row and row.price_minor is not none else \'\')}}"></label><label>نص العرض<textarea name="copy" maxlength="220" rows="2">{{form.get(\'copy\',\'\') if form is defined else (row[\'copy\'] if row else \'\')}}</textarea></label><label>آخر يوم للعرض بتوقيت مصر<input name="end" type="date" value="{{form.get(\'end\',\'\') if form is defined else (row.end if row else \'\')}}" required></label><div class="photo-pick"><h3>صورة المنتج (اختياري)</h3><p class="muted" id="photo-hint">اختار صورة واحدة، لحد ١٢ ميجابايت. لو زر الكاميرا فتح اختيار ملفات بدل التصوير، صوّر بكاميرا الموبايل وبعدين اختار الصورة من المعرض.</p><div class="photo-inputs"><label>اختار من المعرض<input id="offer-gallery" name="photo" type="file" accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif" aria-describedby="photo-hint"></label><label>صوّر بالكاميرا<input id="offer-camera" name="camera_photo" type="file" accept="image/*" capture="environment" aria-describedby="photo-hint"></label></div><p class="muted" id="photo-status" role="status"></p><section class="harby-inline-camera" id="harby-inline-camera" hidden><h3>صوّر جوه الصفحة (اختياري)</h3><p>لو صور الكاميرا العادية بتتأخر، تقدر تفتح الكاميرا هنا. المعرض والكاميرا العادية لسه موجودين.</p><input id="inline-photo" type="file" name="inline_photo" hidden><div class="actions"><button class="secondary" type="button" id="inline-camera-start">شغّل الكاميرا هنا</button><button type="button" id="inline-camera-shutter" hidden>التقط الصورة</button><button class="secondary" type="button" id="inline-camera-stop" hidden>إلغاء التصوير</button></div><video id="inline-camera-video" aria-label="معاينة الكاميرا" playsinline autoplay muted hidden></video><p id="inline-camera-status" role="status" tabindex="-1"></p><img id="inline-camera-img" alt="معاينة الصورة الجديدة" hidden><button class="secondary" type="button" id="inline-camera-clear" hidden>شيل الصورة الجديدة</button></section></div>{% if row and row.has_photo %}<img class="edit-photo" src="{{url_for(\'admin_photo\',oid=oid)}}" alt="الصورة الحالية"><label class="check"><input name="remove_photo" value="yes" type="checkbox">شيل الصورة الحالية</label>{% endif %}</fieldset>\n<div class="actions">{% if hosted_staging %}<button class="button" name="published" value="no">حفظ للاختبار</button>{% else %}<button class="button" name="published" value="yes">حفظ ونشر</button>{% endif %}<a href="{{url_for(\'dashboard\')}}">رجوع</a></div></form></section>{% endblock %}\n',
    'login.html': '{% extends \'base.html\' %}{% block title %}دخول إدارة صيدلية حربي{% endblock %}{% block body %}\n<section class="panel auth"><p class="eyebrow">حساب صاحب الصيدلية</p><h1>تسجيل الدخول</h1>{% if error %}<p role="alert" class="error">{{ error }}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{ csrf() }}"><label>اسم المستخدم<input name="username" dir="ltr" maxlength="64" autocomplete="username" required></label><label>كلمة المرور<input name="password" dir="ltr" type="password" maxlength="128" autocomplete="current-password" required></label><button class="button" type="submit">دخول الإدارة</button></form></section>{% endblock %}\n',
    'public.html': '{% extends \'base.html\' %}\n{% block title %}عروض صيدلية حربي{% endblock %}\n{% block body %}\n<div class="hero"><p class="eyebrow">عروض الصيدلية</p><h1>{% if detail %}تفاصيل العرض{% else %}عروض صيدلية حربي{% endif %}</h1><p>شوف العروض المتاحة واسأل الصيدلية عن التفاصيل على واتساب.</p>{% if detail %}<a href="{{ url_for(\'listing\') }}">كل العروض</a>{% endif %}</div>\n{% if notice %}<aside class="notice"><strong>تنبيه من الصيدلية</strong><p>{{ notice }}</p></aside>{% endif %}\n<div class="grid">{% for card in cards %}<article class="card">\n{% if card.photo %}<img class="product" src="{{ card.photo }}" alt="{{ card.name }}">{% endif %}<div class="card-body">\n<p class="chip">عرض من الصيدلية</p><h2>{{ card.name }}</h2>{% if card.price %}<div class="price"><strong><bdi>{{ card.price }}</bdi> جنيه</strong><span>سعر العرض في صيدلية حربي</span></div>{% endif %}\n{% if card.blurb %}<p class="offer-copy">{{ card.blurb }}</p>{% endif %}<p class="expiry">لحد <bdi>{{ card.end }}</bdi> بتوقيت مصر</p>\n<div class="actions"><a class="button wa" href="{{ card.detail if not detail else url_for(\'listing\') }}" data-wa="{{ whatsapp }}" data-product="{{ card.name }}">اسأل عن العرض على واتساب</a>{% if not detail %}<a href="{{ card.detail }}">تفاصيل العرض</a>{% endif %}</div>\n</div></article>{% else %}<p class="card empty">مفيش عروض متاحة دلوقتي.</p>{% endfor %}</div>\n{% endblock %}\n',
    'setup.html': '{% extends \'base.html\' %}{% block title %}تجهيز مدير صفحة العروض{% endblock %}{% block body %}<section class="panel auth"><h1>تجهيز حساب إدارة العروض</h1>{% if hosted_staging %}<p>دي نسخة اختبار منفصلة عن الموقع.</p>{% else %}<p>الحساب الرئيسي للمدير: <bdi>mic</bdi>.</p>{% endif %}{% if error %}<p class="error" role="alert">{{error}}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{csrf()}}"><label>مفتاح التجهيز<input type="password" name="token" autocomplete="off" maxlength="128" required></label>{% if hosted_staging %}<label>اسم المستخدم<input name="username" dir="ltr" autocomplete="username" maxlength="64" required></label>{% endif %}<label>كلمة مرور الإدارة<input name="password" type="password" minlength="12" maxlength="128" autocomplete="new-password" required></label><label>تأكيد كلمة المرور<input name="confirm" type="password" minlength="12" maxlength="128" autocomplete="new-password" required></label><button class="button">تجهيز الحساب</button></form></section>{% endblock %}',
    'upload_limit.html': '{% extends \'base.html\' %}{% block body %}<div class="panel"><h1>الصورة أكبر من الحد المسموح</h1><p>ارجع لنموذج العرض واختار صورة واحدة بحجم ١٢ ميجابايت أو أقل.</p><a href="{{ url_for(\'dashboard\') }}">إدارة العروض</a></div>{% endblock %}\n',
}
_STATIC = {
    'offers.css': '.stats-breakdown{margin:12px 0;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr))}.stats-breakdown section{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:#fff}.stats-breakdown h4{margin:0 0 8px}.stats-breakdown dl,.stats-breakdown dd{margin:0}.stats-breakdown dl div{display:flex;justify-content:space-between;gap:8px;padding:4px 0;border-bottom:1px solid var(--line)}.stats-breakdown dd{font-variant-numeric:tabular-nums;font-weight:700}:root{--ink:#251f21;--secondary:#585254;--page:#fff;--sand:#f4efec;--line:#eae9ea;--teal:#305f55;--light:#e4f0ec;--purple:#52347d}*{box-sizing:border-box}body{margin:0;background:var(--sand);color:var(--ink);font:16px/1.65 system-ui,"Arial",sans-serif}.site{background:#fff;border-bottom:1px solid var(--line)}.shell{width:min(100% - 32px,1060px);margin:auto}.nav,.actions,.adminhead{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.nav,.adminhead{justify-content:space-between}.nav{min-height:70px}.nav nav{display:flex;flex-wrap:wrap;gap:16px}.brand{font-size:1.25rem;text-decoration:none;color:var(--ink);font-weight:800}.mark{display:inline-grid;place-items:center;background:var(--teal);color:white;border-radius:10px;width:34px;height:34px;font-size:16px;margin-inline-end:5px}.preview,.chip{display:inline-block;background:var(--light);color:var(--teal);border-radius:50px;padding:3px 12px;font-weight:700;font-size:.86rem}.hero{padding:20px 0 22px}.eyebrow{color:var(--teal);font-weight:750;margin-bottom:3px}.hero h1,h1,h2,h3,p{margin:0 0 8px}.hero h1,h1{font-size:clamp(1.9rem,5vw,2.65rem);line-height:1.22}h2{font-size:1.25rem}h3{font-size:1.15rem}.muted,.expiry,footer{color:var(--secondary)}a{color:var(--teal);font-weight:700;text-underline-offset:4px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px;align-items:start}.card,.panel{background:var(--page);border:1px solid var(--line);border-radius:18px;overflow:hidden}.panel,.card-body,.empty{padding:20px}.notice,.error{padding:12px 16px;border-radius:12px;margin:0 0 14px;background:var(--light);color:var(--ink);overflow-wrap:anywhere}.notice p{margin:2px 0 0;white-space:pre-wrap}.error{background:#fce9e9;color:#7c222c}.product{width:100%;aspect-ratio:1.7;object-fit:contain;background:#e6eff0;display:block}.offer-copy{white-space:pre-wrap;overflow-wrap:anywhere}.price{background:#eee6f8;color:#3f285b;border-inline-start:4px solid var(--purple);padding:7px 12px;margin:9px 0;border-radius:8px}.price strong{font-size:1.35rem;display:block}.price span{font-size:.88rem;font-weight:700}.button,.secondary,.danger{font:inherit;font-weight:750;cursor:pointer;border:1px solid transparent;border-radius:10px;padding:8px 14px;min-height:44px;display:inline-flex;align-items:center;justify-content:center;text-decoration:none}.button{background:var(--teal);color:white}.secondary{background:white;color:var(--teal);border-color:#bdcfc8}.danger{color:#8b2730;background:#fff2f2}.controls{margin-top:17px}.auth,.editor{max-width:690px;margin:15px auto}.auth{max-width:460px;margin:30px auto}details.panel{margin-top:15px}summary{font-weight:700;cursor:pointer}.panel form label{display:block;font-weight:700;margin:11px 0}.panel input:not([type=hidden]):not([type=checkbox]),.panel textarea,.panel select{display:block;width:100%;font:inherit;background:white;color:var(--ink);border:1px solid #bbb3b7;border-radius:8px;min-height:42px;padding:7px 10px}.panel input[type=file]{padding:5px}.panel label.check{display:flex;align-items:center;gap:8px}.panel fieldset{border:1px solid var(--line);border-radius:12px;margin:15px 0;min-width:0}.panel legend{font-weight:800}.edit-photo{max-width:150px}.admin-grid .card-body h3{overflow-wrap:anywhere}.live{background:#d6ebe1}footer{margin:26px 0;border-top:1px solid #d6cdce;padding:14px 0;font-size:.9rem}footer span{margin:0 6px}.share-preview{display:block;width:min(100%,460px);height:auto;margin:10px 0;border-radius:12px}#share-panel{margin-top:16px}#catalog-results button{margin:4px 0;display:block;width:100%;justify-content:flex-start}button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid #b886d4;outline-offset:3px}[hidden]{display:none!important}\n\n.harby-inline-camera{margin-top:12px;border-top:1px solid var(--line);padding-top:10px}.harby-inline-camera [hidden],.harby-inline-camera[hidden]{display:none!important}.harby-inline-camera video,.harby-inline-camera img{display:block;max-width:100%;width:100%;max-height:54vh;object-fit:contain;margin:10px 0;border-radius:8px}.harby-inline-camera button{margin-bottom:4px}.harby-inline-camera #inline-camera-status:empty{display:none}.photo-pick{background:#f4efec;border-radius:10px;padding:12px}.photo-inputs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,205px),1fr));gap:0 12px}.photo-inputs input{min-width:0;max-width:100%}.photo-inputs input::file-selector-button{font:inherit;white-space:normal}.panel textarea{resize:vertical}@media(max-width:430px){.shell{width:calc(100% - 24px)}.panel,.card-body{padding:14px}.panel fieldset{padding:8px}.adminhead .actions{width:100%}.photo-inputs{grid-template-columns:1fr}}\n',
    'inline-camera.js': "'use strict';\n(() => {\n  const byId = id => document.getElementById(id);\n  const box = byId('harby-inline-camera'), input = byId('inline-photo');\n  const existingCamera = byId('offer-camera'), gallery = byId('offer-gallery');\n  const android = navigator.userAgentData?.platform === 'Android' || /Android/i.test(navigator.userAgent);\n  // Preserve the existing iPhone and unsupported-browser form exactly as they use it today.\n  if (!box || !input || !existingCamera || !gallery || !android || !isSecureContext ||\n      !navigator.mediaDevices?.getUserMedia || typeof HTMLCanvasElement.prototype.toBlob !== 'function') return;\n  try {\n    const probe = document.createElement('input'); probe.type = 'file';\n    const transfer = new DataTransfer(); transfer.items.add(new File(['test'], 'test.jpg', {type:'image/jpeg'}));\n    probe.files = transfer.files;\n    if (probe.files.length !== 1) return;\n  } catch (_) { return; }\n\n  const start = byId('inline-camera-start'), shutter = byId('inline-camera-shutter');\n  const stop = byId('inline-camera-stop'), clear = byId('inline-camera-clear');\n  const video = byId('inline-camera-video'), img = byId('inline-camera-img'), status = byId('inline-camera-status');\n  const form = input.form;\n  let stream = null, cycle = 0, phase = 'idle', objectURL = null, timer = null;\n  const say = text => { status.textContent = text; };\n  function state(next) {\n    phase = next; start.hidden = next !== 'idle'; stop.hidden = next === 'idle'; shutter.hidden = next !== 'live';\n  }\n  function stopMedia() {\n    clearTimeout(timer); video.onloadeddata = null;\n    if (stream) stream.getTracks().forEach(track => track.stop());\n    stream = null;\n    video.pause(); video.srcObject = null; video.hidden = true;\n  }\n  function resetAttempt() { cycle++; stopMedia(); state('idle'); }\n  function removeSelection() {\n    input.value = ''; img.hidden = true; clear.hidden = true; img.removeAttribute('src');\n    if (objectURL) URL.revokeObjectURL(objectURL);\n    objectURL = null;\n  }\n  function selectionText() {\n    return input.files.length ? 'الصورة اللي اخترتها قبل كده لسه موجودة.' : 'تقدر تختار صورة من الكاميرا العادية أو المعرض.';\n  }\n  async function openCamera() {\n    resetAttempt(); const mine = cycle; state('opening');\n    say('بنفتح الكاميرا. لو ظهرت رسالة إذن، اختار السماح أو استخدم المعرض.');\n    try {\n      const next = await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1440}}});\n      if (mine !== cycle || document.hidden) { next.getTracks().forEach(track => track.stop()); if (mine === cycle) resetAttempt(); return; }\n      stream = next;\n      function ready() {\n        if (mine !== cycle || !video.videoWidth || video.readyState < 2) return;\n        clearTimeout(timer); state('live'); say('الكاميرا شغالة. اضغط «التقط الصورة» لما تبقى جاهز.');\n      }\n      next.getVideoTracks().forEach(track => track.addEventListener('ended', () => {\n        if (mine !== cycle) return;\n        resetAttempt(); say(`الكاميرا وقفت. ${selectionText()}`);\n      },{once:true}));\n      timer = setTimeout(() => { if (mine === cycle) { resetAttempt(); say(`الكاميرا ما فتحتش. ${selectionText()}`); } },10000);\n      video.onloadeddata = ready; video.srcObject = next; video.hidden = false;\n      await video.play(); ready();\n    } catch (error) {\n      if (mine !== cycle) return;\n      resetAttempt();\n      const message = error.name === 'NotAllowedError' ? 'إذن الكاميرا مش متاح للصفحة.' : 'ما قدرناش نفتح الكاميرا جوه الصفحة.';\n      say(`${message} ${selectionText()}`);\n    }\n  }\n  function capture() {\n    if (phase !== 'live' || !stream || video.readyState < 2 || !video.videoWidth || !video.videoHeight) return;\n    const canvas = document.createElement('canvas');\n    const scale = Math.min(1, 1600 / Math.max(video.videoWidth, video.videoHeight));\n    canvas.width = Math.round(video.videoWidth * scale); canvas.height = Math.round(video.videoHeight * scale);\n    try { canvas.getContext('2d').drawImage(video,0,0,canvas.width,canvas.height); }\n    catch (_) { resetAttempt(); say(`الصورة ما اتلقطتش. ${selectionText()}`); return; }\n    stopMedia(); state('encoding'); const mine = cycle;\n    say('بنجهز الصورة على جهازك. استنى لحد ما تظهر المعاينة.');\n    const failure = () => { resetAttempt(); say(`الصورة ما اتجهزتش. ${selectionText()}`); };\n    timer = setTimeout(() => { if (mine === cycle) failure(); },10000);\n    try {\n      canvas.toBlob(async blob => {\n        canvas.width=0; canvas.height=0;\n        if (mine !== cycle) return;\n        if (!blob || !blob.size || blob.type !== 'image/jpeg') { failure(); return; }\n        const selected = URL.createObjectURL(blob);\n        try {\n          const probe = new Image(); probe.src = selected; await probe.decode();\n          if (mine !== cycle) { URL.revokeObjectURL(selected); return; }\n          const transfer = new DataTransfer();\n          transfer.items.add(new File([blob],'harby-camera.jpg',{type:'image/jpeg'}));\n          input.files = transfer.files;\n          if (input.files.length !== 1) throw new Error('No selected file');\n          if (objectURL) URL.revokeObjectURL(objectURL);\n          objectURL = selected; img.src = selected; img.hidden = false; clear.hidden = false;\n          gallery.value = ''; existingCamera.value = ''; byId('photo-status').textContent = '';\n          resetAttempt(); say('الصورة جاهزة للرفع. اضغط زر الحفظ لما تخلص بيانات العرض.');\n        } catch (_) {\n          URL.revokeObjectURL(selected);\n          if (mine === cycle) failure();\n        }\n      },'image/jpeg',.86);\n    } catch (_) { failure(); }\n  }\n  start.addEventListener('click',openCamera);\n  shutter.addEventListener('click',capture);\n  stop.addEventListener('click', () => { resetAttempt(); say(`الكاميرا اتقفلت. ${selectionText()}`); start.focus(); });\n  clear.addEventListener('click', () => { resetAttempt(); removeSelection(); say('شيلنا الصورة الجديدة. لو فيه صورة محفوظة قبل كده، هي لسه موجودة.'); start.focus(); });\n  for (const picker of [gallery,existingCamera]) {\n    picker.addEventListener('click',() => {\n      if (phase !== 'idle') { resetAttempt(); say(selectionText()); }\n    });\n    picker.addEventListener('change',() => {\n      if (picker.files.length) { resetAttempt(); removeSelection(); say(''); }\n    });\n  }\n  function blockBusy(event) {\n    if (phase === 'idle') return;\n    event.preventDefault(); say('التصوير لسه ما خلصش. التقط الصورة أو اضغط «إلغاء التصوير» الأول.'); status.focus();\n  }\n  form.addEventListener('submit',blockBusy);\n  form.querySelectorAll('button:not([type]), button[type=submit]').forEach(button => button.addEventListener('click',blockBusy));\n  document.addEventListener('visibilitychange',() => {\n    if (document.hidden && phase !== 'idle') { resetAttempt(); say(`الكاميرا اتقفلت لما الصفحة بقت في الخلفية. ${selectionText()}`); }\n  });\n  window.addEventListener('pagehide',() => { resetAttempt(); removeSelection(); });\n  box.hidden = false;\n})();\n",
    'offers.js': "'use strict';\nconst publicPage = document.body.dataset.harbyPage;\nif (publicPage) fetch('/pharmacy/activity', {method:'POST', credentials:'omit', keepalive:true, referrerPolicy:'no-referrer', headers:{'Content-Type':'application/json'}, body:JSON.stringify({page:publicPage})}).catch(() => {});\n// Build the visitor-chosen WhatsApp click-to-chat destination at runtime. The link\n// only opens a draft in WhatsApp. The site does not send a message or collect a reply.\nfor (const node of document.querySelectorAll('[data-wa]')) {\n  if (!/^\\+[1-9][0-9]{7,14}$/.test(node.dataset.wa)) continue;\n  const dst = new URL(node.dataset.wa.slice(1), 'https://wa.me/');\n  dst.searchParams.set('text', `السلام عليكم، ممكن أعرف تفاصيل عرض ${node.dataset.product} في صيدلية حربي؟`);\n  node.href = dst.href;\n  node.target = '_blank';\n  node.rel = 'noopener noreferrer';\n}\nfor (const form of document.querySelectorAll('.confirm-remove')) {\n  form.addEventListener('submit', (event) => { if (!window.confirm('تحب تحذف العرض نهائي؟')) event.preventDefault(); });\n}\nconst q = document.getElementById('catalog-query');\nif (q) {\n  const results = document.getElementById('catalog-results');\n  const status = document.getElementById('catalog-status');\n  const id = document.getElementById('catalog-id');\n  const name = document.getElementById('offer-name');\n  const kind = document.getElementById('offer-kind');\n  name.readOnly = !!id.value;\n  document.getElementById('clear-catalog').addEventListener('click', () => {\n    id.value = ''; name.readOnly = false; status.textContent = 'الاسم دلوقتي قابل للتعديل.'; name.focus();\n  });\n  let timer, pending;\n  q.addEventListener('input', () => {\n    clearTimeout(timer); if (pending) pending.abort(); results.replaceChildren();\n    const text = q.value.trim(); if (text.length < 2) { status.textContent = ''; return; }\n    timer = setTimeout(async () => {\n      pending = new AbortController();\n      try {\n        const href = new URL(q.dataset.url, location.origin); href.searchParams.set('q', text);\n        const res = await fetch(href, {signal: pending.signal}); if (!res.ok) throw Error();\n        const rows = await res.json(); if (q.value.trim() !== text) return;\n        status.textContent = rows.length ? 'اختار المنتج المطابق من النتائج:' : 'مفيش نتيجة مطابقة.';\n        for (const row of rows) {\n          const b = document.createElement('button'); b.type = 'button'; b.className = 'secondary';\n          b.textContent = `${row.name} (${row.english})`;\n          b.addEventListener('click', () => {\n            id.value = String(row.id); name.value = row.name; name.readOnly = true;\n            kind.value = 'medicine'; results.replaceChildren(); status.textContent = 'تم اختيار الصنف من الدليل.';\n          }); results.append(b);\n        }\n      } catch (e) { if (e.name !== 'AbortError') status.textContent = 'البحث مش متاح دلوقتي.'; }\n    }, 250);\n  });\n}\nconst gallery = document.getElementById('offer-gallery');\nconst camera = document.getElementById('offer-camera');\nif (gallery && camera) {\n  const status = document.getElementById('photo-status');\n  for (const [input, other, chosen] of [[gallery,camera,'المعرض'],[camera,gallery,'الكاميرا']]) {\n    input.addEventListener('change', () => {\n      if (input.files.length) {\n        other.value = '';\n        status.textContent = `اتختارت صورة من ${chosen}.`;\n      } else if (!other.files.length) status.textContent = '';\n    });\n  }\n}\nfunction linesFor(ctx, input, width) {\n  const out = []; let line = '';\n  for (const word of input.trim().split(/\\s+/u)) {\n    const candidate = line ? `${line} ${word}` : word;\n    if (ctx.measureText(candidate).width <= width) { line = candidate; continue; }\n    if (line) { out.push(line); line = ''; }\n    for (const c of Array.from(word)) {\n      if (ctx.measureText(line+c).width > width && line) {out.push(line); line = c;}\n      else line += c;\n    }\n  }\n  if (line) out.push(line);\n  return out;\n}\nfunction artText(ctx, text, maxWidth, top, maxLines, maxFont, minFont, color, align='right') {\n  let lines = [], size = maxFont;\n  ctx.textAlign = align; ctx.direction = 'rtl'; ctx.fillStyle = color;\n  for (; size >= minFont; size -= 2) {\n    ctx.font = `700 ${size}px system-ui, Arial`;\n    lines = linesFor(ctx, text, maxWidth);\n    if (lines.length <= maxLines) break;\n  }\n  if (lines.length > maxLines) throw new Error('النص محتاج يتقصّر عشان يناسب الصورة.');\n  lines.forEach((line, i) => ctx.fillText(line, align === 'right' ? 980 : 540, top + i*(size+10)));\n}\nlet shareSeq = 0;\nfor (const button of document.querySelectorAll('.make-share')) {\n  button.addEventListener('click', async () => {\n    const seq = ++shareSeq;\n    const panel = document.getElementById('share-panel'); panel.hidden = false;\n    const canvas = panel.querySelector('canvas'); canvas.hidden = true;\n    const link = document.getElementById('share-download'); link.hidden = true;\n    if (link.getAttribute('href')) URL.revokeObjectURL(link.href);\n    const error = document.getElementById('share-error'); error.textContent = '';\n    panel.scrollIntoView({block:'start'});\n    try {\n      const data = button.dataset;\n      let image;\n      if (data.photo) { image = new Image(); image.src = data.photo; await image.decode(); }\n      if (seq !== shareSeq) return;\n      const ctx = canvas.getContext('2d');\n      ctx.fillStyle='#f4efec'; ctx.fillRect(0,0,1080,1080);\n      ctx.fillStyle='#305f55'; ctx.fillRect(0,0,1080,168);\n      artText(ctx,'صيدلية حربي',850,109,1,62,42,'#ffffff');\n      ctx.fillStyle='#fff'; ctx.fillRect(47,207,986,754);\n      if (image) {\n        const scale = Math.min(730/image.width, 340/image.height);\n        const w=image.width*scale, h=image.height*scale;\n        ctx.drawImage(image, (1080-w)/2, 230+(340-h)/2, w,h);\n      } else {\n        ctx.fillStyle='#e4f0ec'; ctx.fillRect(95,240,890,295);\n        artText(ctx,'عرض من الصيدلية',850,411,1,62,44,'#305f55','center');\n      }\n      artText(ctx,data.name,890,630,2,54,26,'#251f21');\n      if (data.price) artText(ctx,`سعر عرض الصيدلية: \u2066${data.price}\u2069 جنيه`,890,765,1,51,32,'#52347d');\n      if (data.copy) artText(ctx,data.copy,890,data.price?825:768,data.price?3:4,34,20,'#305f55');\n      const endDate = new Intl.DateTimeFormat('ar-EG', {dateStyle:'long', timeZone:'UTC'}).format(new Date(`${data.end}T00:00:00Z`));\n      artText(ctx,`العرض لحد ${endDate} بتوقيت مصر`,890,1028,1,38,26,'#251f21');\n      if (document.querySelector('.preview')) artText(ctx,'مثال تجريبي • مش عرض حقيقي',890,940,1,29,24,'#7c222c');\n      canvas.hidden = false;\n      canvas.toBlob(blob => {\n        if (seq !== shareSeq) return;\n        if (!blob) { error.textContent='الصورة ما اتحفظتش.'; return; }\n        link.href=URL.createObjectURL(blob); link.download=`harby-offer-${data.id}.png`; link.hidden=false;\n      }, 'image/png');\n    } catch (e) { error.textContent = e instanceof Error && e.message.includes('النص') ? e.message : 'الصورة ما اتحمّلتش. جرّب مرة تانية.'; }\n  });\n}\n",
}
