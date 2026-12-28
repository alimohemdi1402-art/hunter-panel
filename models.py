import secrets
import time
from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager


def utcnow():
    return datetime.now(timezone.utc)


class Admin(UserMixin, db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


class Panel(db.Model):
    __tablename__ = "panels"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    provider_type = db.Column(db.String(50), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    username = db.Column(db.String(120), nullable=True)
    password = db.Column(db.String(255), nullable=True)
    api_token = db.Column(db.String(500), nullable=True)
    extra = db.Column(db.JSON, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    last_check_at = db.Column(db.DateTime, nullable=True)
    last_check_status = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)


class Bot(db.Model):
    __tablename__ = "bots"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    api_key = db.Column(db.String(128), unique=True, nullable=False, index=True)
    is_active = db.Column(db.Boolean, default=True)
    last_request_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    @staticmethod
    def generate_api_key():
        return "hb_" + secrets.token_urlsafe(32)


class ProductMapping(db.Model):
    """نقشه محصولات: هر محصول ربات → یه Inbound توی 3x-ui"""
    __tablename__ = "product_mappings"

    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(200), unique=True, nullable=False)
    panel_id = db.Column(db.Integer, db.ForeignKey("panels.id"), nullable=True)
    inbound_id = db.Column(db.Integer, nullable=True)
    protocol = db.Column(db.String(50), nullable=True)  # wireguard / vless / vmess
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    panel = db.relationship("Panel", backref="product_mappings")


class Client(db.Model):
    __tablename__ = "clients"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False, index=True)
    panel_id = db.Column(db.Integer, db.ForeignKey("panels.id"), nullable=True)
    bot_id = db.Column(db.Integer, db.ForeignKey("bots.id"), nullable=True)
    traffic_gb = db.Column(db.Integer, default=0)
    days = db.Column(db.Integer, default=30)
    expires_at = db.Column(db.DateTime, nullable=True)
    config_link = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="active")
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    panel = db.relationship("Panel", backref="clients")
    bot = db.relationship("Bot", backref="clients")


class Log(db.Model):
    __tablename__ = "logs"

    id = db.Column(db.Integer, primary_key=True)
    bot_id = db.Column(db.Integer, db.ForeignKey("bots.id"), nullable=True)
    action = db.Column(db.String(80), nullable=False)
    client_email = db.Column(db.String(200), nullable=True)
    status_code = db.Column(db.Integer, nullable=True)
    message = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
