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

# Standalone notice for the customer WhatsApp service. No scripts or form.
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
<h1>إشعار الخصوصية لخدمة واتساب لصيدلية حربي</h1>
<section><h2>من يدير الخدمة؟</h2><p>يدير خدمة واتساب الآلية لصيدلية حربي <bdi>@@OPERATOR@@</bdi>. للاستفسارات أو طلبات الخصوصية، تواصل معنا على <bdi>@@CONTACT@@</bdi>.</p></section>
<section><h2>ما الذي تفعله الخدمة؟</h2><p>عند الإطلاق، يشارك البوت موقع الصيدلية ورابطًا للتواصل مع الصيدلي. إذا سألت عن المواعيد ولم يستطع البوت تأكيدها، يوجّهك إلى الصيدلي. معلومات الأدوية غير مفعّلة عند الإطلاق. لا يعرض البوت أسعارًا، ولا يؤكد توافر الأدوية، ولا يستقبل طلبات شراء، ولا يقدم نصيحة طبية أو يحدد جرعة. يرجى عدم إرسال وصفات أو صور مستندات أو تفاصيل صحية أو مالية. لا يرسل البوت رسالتك إلى الصيدلي تلقائيًا، وفتح الرابط يبدأ محادثة منفصلة.</p></section>
<section><h2>ما البيانات التي تُستخدم للرد؟</h2><p>إذا أرسلت رسالة إلى رقم واتساب المخصص للبوت، تنقلها Meta عبر WhatsApp Cloud API إلى البوت المستضاف لدى Cloudflare. يستخدم البوت رقم المرسل أو معرّف حساب واتساب، ومحتوى الرسالة، وبيانات تشغيلية مثل معرّف الرسالة ووقتها لمعالجة الطلب وإرسال الرد إلى المحادثة نفسها وتشغيل الخدمة بأمان. وقد تتضمن البيانات الواردة أيضًا حالة توصيل الرسالة.</p></section>
<section><h2>ما الذي يصل إلى موقع الصيدلية وGoogle؟</h2><p>لا يبحث البوت في موقع الصيدلية عند الإطلاق. إذا حصلت ميزة معلومات الأدوية على الموافقات اللازمة وفُعّلت لاحقًا، يرسل البوت في عمليات البحث المدعومة اسم الدواء المعتمد فقط إلى واجهة البحث بموقع الصيدلية، دون نص سؤالك أو رقمك أو معرّف حسابك أو رسالتك أو سجل المحادثة أو تفاصيلك الشخصية.</p><p>قد يستخدم البوت خدمة Google Gemini المدفوعة لصياغة جملة قصيرة قبل رابط الخريطة أو التواصل مع الصيدلي. تتلقى Google في كل طلب الحزمة الثابتة نفسها: اسم صيدلية حربي وتعليمات وأمثلة عامة مكتوبة مسبقًا لصياغة الردود، بالإضافة إلى بيانات مصادقة الخدمة وبيانات تقنية مثل توقيت الطلب واتصال الخادم. لا يرسل البوت إلى Google نص رسالتك أو ملخصها، أو رقمك، أو معرّف حسابك أو رسالتك، أو سجل المحادثة، أو اسم الدواء أو أي تفاصيل طبية من سؤالك. ولا يرسل نوع السؤال الذي اختاره محليًا. تُضاف الروابط داخل البوت، وليس بواسطة Google.</p></section>
<section><h2>هل تُحفظ البيانات؟</h2><p>لا يحفظ البوت نص المحادثة في قاعدة بياناته أو في سجل محادثات يديره. لمنع الردود المكررة والحد من تكرار الردود، يستخدم البوت رموزًا مشتقة من معرّف المرسل ومعرّف الرسالة لمدة تصل إلى ١٠ دقائق. يحذف الرموز المنتهية من قاعدة البيانات النشطة عند معالجة الرسالة التالية التي تتطلب التحقق لمنع تكرار الردود أو الحد من عددها. وإذا لم تصل رسالة تتطلب هذا التحقق، فقد تبقى الرموز المنتهية في قاعدة البيانات النشطة حتى تصل مثل هذه الرسالة. هذه الرموز ليست مجهولة الهوية. قد تظل هذه الرموز في نسخ الاستعادة لدى Cloudflare بعد حذفها من قاعدة البيانات النشطة. وتتيح خاصية Time Travel في قاعدة بيانات D1 على خطة Cloudflare المجانية استعادة نسخة من البيانات من آخر ٧ أيام. يحتفظ بعدّاد مجمّع لاستخدام خدمة الصياغة يضم اليوم والعدد فقط، دون أرقام أو معرّفات أو رسائل. ولا يشمل ذلك النسخ التي تحتفظ بها المنصات أو الأجهزة. إذا استُخدم إعداد التخزين الافتراضي لدى Meta، فقد تحتفظ بمحتوى الرسالة لتشغيل الخدمة، مثل إعادة محاولة التوصيل، لمدة تصل إلى ٣٠ يومًا وفقًا لوثائقها. لا تحدد هذه المدة بقاء النسخ على الأجهزة أو في النسخ الاحتياطية. قد تتم معالجة بعض البيانات على خوادم خارج مصر. تخضع البيانات التقنية لدى مزوّدي الخدمة لشروطهم وسياساتهم.</p></section>
<section><h2>كيف أقدّم طلبًا بشأن بياناتي؟</h2><p>لطلب الوصول إلى بيانات تحتفظ بها الصيدلية أو تصحيحها أو حذفها، أو لأي استفسار عن الخصوصية، استخدم وسيلة التواصل المذكورة أعلاه. لا ترسل بيانات حساسة لإثبات هويتك. لا يحذف طلبك تلقائيًا نسخ الرسائل لدى Meta أو النسخ الموجودة على الأجهزة.</p></section>
</article>
<article lang="en" dir="ltr">
<h1>Harby Pharmacy WhatsApp privacy notice</h1>
<section><h2>Who operates the service?</h2><p><bdi>@@OPERATOR@@</bdi> operates Harby Pharmacy&#x27;s automated WhatsApp service. For privacy questions or requests, contact <bdi>@@CONTACT@@</bdi>.</p></section>
<section><h2>What does the service do?</h2><p>At launch, the bot shares the pharmacy location and a link to contact a pharmacist. If you ask about hours, the bot explains when it cannot confirm them and directs you to the pharmacist. Medicine facts are off at launch. The bot does not quote prices, check stock, take orders, give medical advice, or recommend a dose. Please do not send prescriptions, document photos, or health or financial details. It does not automatically forward your message; opening the pharmacist link starts a separate chat.</p></section>
<section><h2>What information is used to reply?</h2><p>If you message the dedicated bot number, Meta routes your WhatsApp message through the WhatsApp Cloud API to the bot hosted by Cloudflare. The bot uses your phone number or account identifier, your message content, and operational details such as the message ID and time to process the request, reply in the same chat, and operate the service safely. The data received can also include delivery status.</p></section>
<section><h2>What is sent to the pharmacy website and Google?</h2><p>The bot does not search the pharmacy website at launch. If medicine facts are approved and enabled later, supported lookups would send only the approved medicine name to the pharmacy&#x27;s website search, not your question, phone number, account or message ID, chat history, or personal details.</p><p>The bot may use paid Google Gemini to phrase a short reply before the map or pharmacist contact link. Google receives the same fixed packet every time: the Harby Pharmacy name and prewritten general reply instructions and examples, along with API authentication and technical request data such as request timing and server connection metadata. The bot never sends Google your message or a summary, your phone number, account or message ID, chat history, the medicine name or medical details from your question, or the intent selected by the bot. The bot adds the links itself.</p></section>
<section><h2>Is information kept?</h2><p>The bot does not save conversation text in its database or a conversation log it operates. To prevent duplicate replies and limit how often the bot replies, the bot uses coded versions of sender and message IDs for up to 10 minutes. It deletes expired codes from the active database when it next processes a message that needs these reply checks. If no such message arrives, expired codes may remain in the active database until one does. These codes are not anonymous. These codes may remain in Cloudflare recovery copies after they are deleted from the active database. On the Cloudflare Free plan, D1 Time Travel can restore data from the previous 7 days. It keeps an aggregate wording-use counter containing only the day and count, with no numbers identifying people, account IDs, or messages. This does not cover copies kept by platforms or on devices. If Meta&#x27;s default storage setting is in use, its documentation says it may keep message content to operate the service, such as retrying delivery, for up to 30 days. That does not determine how long copies remain on devices or in backups. Some processing may take place outside Egypt. Providers&#x27; technical records are subject to their own terms and policies.</p></section>
<section><h2>How do I make a privacy request?</h2><p>Use the privacy contact above to ask about information the pharmacy holds or to request access, correction or deletion. Please do not send sensitive information to prove your identity. A request does not automatically delete message copies held by Meta or on devices.</p></section>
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
