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
