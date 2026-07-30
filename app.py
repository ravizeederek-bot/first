import os

from dotenv import load_dotenv
from flask import Flask

load_dotenv()

from auth import auth_bp  # noqa: E402
from config import Config  # noqa: E402
from extensions import db, login_manager  # noqa: E402
from main import main_bp  # noqa: E402
from models import User  # noqa: E402


def _sync_team_users(app):
    """Create/update user accounts from the TEAM_USERS env var on every boot.

    Format: "email1:password1,email2:password2"
    This is the entire "user management UI" for this app: to add or remove a
    teammate, edit this one environment variable in your hosting dashboard.
    """
    raw = app.config.get("TEAM_USERS", "")
    if not raw:
        return

    for pair in raw.split(","):
        pair = pair.strip()
        if not pair or ":" not in pair:
            continue
        email, password = pair.split(":", 1)
        email = email.strip().lower()
        password = password.strip()
        if not email or not password:
            continue

        user = User.query.filter_by(email=email).first()
        if user is None:
            user = User(email=email)
            db.session.add(user)
        user.set_password(password)

    db.session.commit()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    @app.context_processor
    def inject_issue_labels():
        return {
            "ISSUE_TYPE_LABELS": {
                "typo": "Typo / Grammar",
                "duplicate": "Duplicate Content",
                "keyword_density": "Keyword Density",
                "awkward_phrasing": "Awkward Phrasing",
            }
        }

    with app.app_context():
        db.create_all()
        _sync_team_users(app)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
