import os
from flask import Flask, redirect, url_for
from config import Config
from extensions import db, login_manager
from models import Admin
from routes.api import api_bp
from routes.admin import admin_bp
from routes.subscription import subscription_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(subscription_bp)

    @app.route("/")
    def index():
        return redirect(url_for("admin.dashboard"))

    with app.app_context():
        db.create_all()
        # ساخت ادمین اولیه اگه وجود نداشت
        if not Admin.query.first():
            admin = Admin(username=app.config["ADMIN_USERNAME"])
            admin.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(admin)
            db.session.commit()
            print(f"✅ ادمین اولیه ساخته شد: {app.config['ADMIN_USERNAME']}")

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
