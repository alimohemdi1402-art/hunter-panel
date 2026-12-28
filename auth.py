from functools import wraps
from datetime import datetime, timezone
from flask import request, jsonify
from models import Bot, db


def require_api_key(f):
    """Decorator: بررسی API Key در هدر X-API-Key"""
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get("X-API-Key", "").strip()
        if not api_key:
            return jsonify({"ok": False, "error": "API Key ارسال نشده."}), 401

        bot = Bot.query.filter_by(api_key=api_key, is_active=True).first()
        if not bot:
            return jsonify({"ok": False, "error": "API Key نامعتبر یا غیرفعال."}), 401

        bot.last_request_at = datetime.now(timezone.utc)
        db.session.commit()

        request.bot = bot
        return f(*args, **kwargs)
    return decorated
