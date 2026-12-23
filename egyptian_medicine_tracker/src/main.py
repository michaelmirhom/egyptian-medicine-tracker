import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))

from flask import Flask, send_from_directory
from src.models.user import db
from src.models.medicine import Medicine
from src.models.chat_memory import ChatMessage
from src.models.dailymed import DailyMedLabel
from src.routes.user import user_bp
from src.routes.medicine import medicine_bp
from src.routes.label import label_bp
from src.routes.alternatives import alternatives_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'

app.register_blueprint(user_bp, url_prefix='/api')
app.register_blueprint(medicine_bp, url_prefix='/api')
app.register_blueprint(label_bp, url_prefix='/api')
app.register_blueprint(alternatives_bp, url_prefix='/api')

# Database configuration - use the committed deployment database when present.
# A relative "sqlite:///app.db" resolves to the Flask instance folder, which is
# empty on a fresh deploy, so the app started with zero medicines.
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEPLOYMENT_DB = os.path.join(BASE_DIR, 'deployment_database.db')
if os.path.exists(DEPLOYMENT_DB):
    DEFAULT_DB = DEPLOYMENT_DB
else:
    os.makedirs(app.instance_path, exist_ok=True)
    DEFAULT_DB = os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///' + DEFAULT_DB)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)


def ensure_medicine_schema():
    """Add medicine columns introduced after deployment_database.db was created."""
    medicine_columns = {
        'api_id': 'VARCHAR(200)',
        'api_image': 'VARCHAR(500)',
        'api_description': 'TEXT',
        'api_components': 'TEXT',
        'api_company': 'VARCHAR(200)',
        'api_usage': 'TEXT',
    }
    existing = {row[1] for row in db.session.execute(db.text('PRAGMA table_info(medicine)'))}
    for name, col_type in medicine_columns.items():
        if name not in existing:
            db.session.execute(db.text(f'ALTER TABLE medicine ADD COLUMN {name} {col_type}'))
    db.session.commit()


with app.app_context():
    db.create_all()
    ensure_medicine_schema()

# Standalone notice for the private WhatsApp pilot. No scripts or form.
@app.route('/privacy/whatsapp/')
def whatsapp_privacy():
    from html import escape

    operator = os.environ.get('HARBY_WHATSAPP_PRIVACY_OPERATOR', '').strip()
    contact = os.environ.get('HARBY_WHATSAPP_PRIVACY_CONTACT', '').strip()
    if not operator or not contact:
        return 'Privacy notice temporarily unavailable.', 503
    notice = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>إشعار خصوصية واتساب | Harby Pharmacy</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f7f5;color:#172923;font-family:system-ui,Arial,sans-serif}main{max-width:850px;margin:auto;padding:clamp(16px,4vw,42px)}article{padding:clamp(20px,5vw,47px);margin-block-end:22px;background:#fff;border:1px solid #d7e3dd;border-block-start:5px solid #246047;border-radius:16px}h1{font-size:clamp(25px,5vw,36px);line-height:1.35;margin:0 0 26px;color:#153d2d}h2{font-size:18px;line-height:1.55;margin:24px 0 5px}p{font-size:16px;line-height:1.85;margin:0 0 12px;overflow-wrap:anywhere}
</style>
</head>
<body><main>
<article lang="ar" dir="rtl">
<h1>إشعار الخصوصية لتجربة واتساب الخاصة بصيدلية حربي</h1>
<section><h2>من يدير التجربة؟</h2><p>يدير هذه التجربة <bdi>@@OPERATOR@@</bdi>. للاستفسارات أو طلبات الخصوصية، تواصل معنا على <bdi>@@CONTACT@@</bdi>.</p></section>
<section><h2>لمن هذه التجربة؟</h2><p>هذه تجربة خاصة بمالك الصيدلية لاختبار الردود الآلية على واتساب. ليست متاحة للعملاء ولا تُستخدم للاستشارات الطبية أو الطلبات. يُسمح فقط برسائل اختبار مُختلقة لا تتضمن بيانات حقيقية عن أشخاص. لا ترسل وصفات أو صور مستندات أو بيانات صحية أو مالية.</p></section>
<section><h2>ما البيانات التي تُستخدم ولماذا؟</h2><p>عند تشغيل الاختبار، يرسل واتساب رقم المرسل أو معرّف حسابه، ونص رسالة الاختبار، وبيانات مرتبطة بالتوصيل، مثل وقت الرسالة وحالتها. تُستخدم هذه البيانات للتأكد من وصول رسائل الاختبار وعمل الردود المحددة مسبقًا، مثل مواعيد العمل أو الموقع أو رابط التواصل مع الصيدلي. لا يُعاد توجيه نص الرسالة للصيدلي تلقائيًا. فتح رابط الصيدلي يبدأ محادثة منفصلة لا يغطيها هذا الإشعار.</p></section>
<section><h2>من يعالج البيانات وكم تبقى؟</h2><p>تنقل Meta الرسائل عبر WhatsApp Cloud API، وتستضيف Cloudflare خدمة الرد التجريبية. قد تجري المعالجة على خوادم خارج مصر. خدمة الرد لا تحفظ نص المحادثة في قاعدة بيانات أو في سجل المحادثات. تستخدم التجربة إعداد التخزين الافتراضي لدى Meta، وليس إعداد No Storage. بحسب Meta، قد يبقى محتوى الرسالة لديها لمدة تصل إلى ٣٠ يومًا لتشغيل الخدمة، مثل إعادة محاولة التوصيل. هذه المدة لا تحدد مدة بقاء نسخ المحادثة على الأجهزة أو في النسخ الاحتياطية.</p></section>
<section><h2>كيف أقدّم طلبًا بشأن بياناتي؟</h2><p>للاستفسار عن البيانات التي يحتفظ بها المشغّل أو لطلب الوصول إليها أو تصحيحها أو حذفها، تواصل معنا على وسيلة الخصوصية المذكورة أعلاه. لا ترسل معلومات حساسة للتحقق من هويتك. لا يحذف الطلب المرسل إلينا تلقائيًا النسخ التي تحتفظ بها Meta أو النسخ على الأجهزة.</p></section>
<p>إذا تغير نطاق التجربة، سنراجع هذا الإشعار قبل فتح الخدمة للعملاء.</p>
</article>
<article lang="en" dir="ltr">
<h1>Harby Pharmacy private WhatsApp pilot privacy notice</h1>
<section><h2>Who runs this pilot?</h2><p>The pilot is operated by <bdi>@@OPERATOR@@</bdi>. For privacy questions or requests, contact <bdi>@@CONTACT@@</bdi>.</p></section>
<section><h2>Who can use the pilot?</h2><p>This is a private trial for the pharmacy owner to test automated WhatsApp replies. It is not available to customers and is not used for medical consultations or orders. Only made-up test messages containing no real information about people are permitted. Do not send prescriptions, photos of documents, or health or financial information.</p></section>
<section><h2>What information is used, and why?</h2><p>When testing is enabled, WhatsApp sends the sender&#x27;s number or account identifier, the test message text, and delivery information such as message time and status. These are used to check that test messages arrive and that preset replies work, such as replies with opening hours, the location, or a link to contact the pharmacist. The pilot does not automatically forward message text to the pharmacist. Opening the pharmacist link starts a separate chat that this notice does not cover.</p></section>
<section><h2>Who processes the information, and how long is it kept?</h2><p>Meta routes messages through the WhatsApp Cloud API. Cloudflare hosts the pilot reply service. Processing may take place on servers outside Egypt. The reply service does not keep the conversation text in a database or conversation log. This pilot uses Meta&#x27;s default storage setting, not No Storage. Meta says it may retain message content for up to 30 days to operate the service, for example to retry delivery. That period does not govern chat copies on devices or in backups.</p></section>
<section><h2>How do I make a privacy request?</h2><p>To ask about information the operator holds or request access, correction, or deletion, use the privacy contact above. Do not send sensitive information to prove your identity. A request to us does not automatically delete copies held by Meta or on devices.</p></section>
<p>If the scope changes, we will review this notice before opening the service to customers.</p>
</article>
</main></body>
</html>
"""
    return notice.replace('@@OPERATOR@@', escape(operator)).replace('@@CONTACT@@', escape(contact))


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404


# The offers app uses a separate signing key and PostgreSQL database.
if os.environ.get('OFFERS_DATABASE_URL') or os.environ.get('OFFERS_SECRET_KEY'):
    try:
        from src.harby_offers import mount_if_configured
        mount_if_configured(app)
    except Exception as exc:
        # Keep the medicine catalog up if the optional offers system cannot start.
        app.logger.error('Harby offers unavailable (%s).', type(exc).__name__)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
