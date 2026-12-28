from datetime import datetime, timezone
from flask import Blueprint, render_template, abort
from extensions import db
from models import Client

subscription_bp = Blueprint("subscription", __name__, url_prefix="/sub")


@subscription_bp.route("/<token>")
def view(token):
    # توکن = email مشتری (فعلاً)
    client = Client.query.filter_by(email=token).first()
    if not client:
        abort(404)

    # محاسبه زمان باقی‌مانده
    now = datetime.now(timezone.utc)
    remaining_days = 0
    if client.expires_at:
        if client.expires_at.tzinfo is None:
            expires = client.expires_at.replace(tzinfo=timezone.utc)
        else:
            expires = client.expires_at
        delta = expires - now
        remaining_days = max(0, delta.days)

    # محاسبه حجم
    total_gb = client.traffic_gb or 0
    used_gb = 0  # mock فعلاً مصرف نداره

    return render_template(
        "subscription/view.html",
        client=client,
        remaining_days=remaining_days,
        total_gb=total_gb,
        used_gb=used_gb,
        remaining_gb=max(0, total_gb - used_gb),
    )
