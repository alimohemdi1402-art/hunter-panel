from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from auth import require_api_key
from extensions import db
from models import Client, Panel, ProductMapping, Log
from providers import get_provider

api_bp = Blueprint("api", __name__, url_prefix="/api")


def log_action(bot_id, action, client_email=None, status_code=200, message=None):
    try:
        entry = Log(
            bot_id=bot_id,
            action=action,
            client_email=client_email,
            status_code=status_code,
            message=message,
            ip_address=request.remote_addr,
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()


@api_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"ok": True, "service": "hunter-panel", "time": datetime.now(timezone.utc).isoformat()})


@api_bp.route("/clients", methods=["POST"])
@require_api_key
def create_client():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip()
    traffic_gb = data.get("traffic_gb")
    days = data.get("days", 30)
    product_name = str(data.get("product_name", "")).strip()
    panel_id = data.get("panel_id")

    if not email:
        return jsonify({"ok": False, "error": "email الزامی است."}), 400
    if traffic_gb is None or int(traffic_gb) <= 0:
        return jsonify({"ok": False, "error": "traffic_gb باید عدد مثبت باشد."}), 400
    try:
        traffic_gb = int(traffic_gb)
        days = int(days)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "traffic_gb و days باید عدد باشند."}), 400

    if Client.query.filter_by(email=email).first():
        return jsonify({"ok": False, "error": "این مشتری از قبل وجود دارد."}), 409

    if panel_id:
        panel = db.session.get(Panel, int(panel_id))
    else:
        panel = Panel.query.filter_by(is_active=True).first()

    if not panel:
        log_action(request.bot.id, "create_client", email, 400, "هیچ پنل فعالی وجود ندارد.")
        return jsonify({"ok": False, "error": "هیچ پنل VPN فعالی تنظیم نشده است."}), 400

    inbound_id = None
    if product_name:
        mapping = ProductMapping.query.filter_by(product_name=product_name, is_active=True).first()
        if mapping:
            inbound_id = mapping.inbound_id

    try:
        provider = get_provider(panel)
        kwargs = {}
        if panel.provider_type == "threexui":
            kwargs["inbound_id"] = inbound_id
        result = provider.create_client(email, traffic_gb, days, **kwargs)
    except Exception as e:
        log_action(request.bot.id, "create_client", email, 500, str(e))
        return jsonify({"ok": False, "error": f"خطا در ساخت مشتری: {e}"}), 500

    if not result.get("ok"):
        log_action(request.bot.id, "create_client", email, 400, result.get("message"))
        return jsonify({"ok": False, "error": result.get("message", "خطای نامشخص")}), 400

    expires_at = datetime.now(timezone.utc) + __import__("datetime").timedelta(days=days)
    client = Client(
        email=email,
        panel_id=panel.id,
        bot_id=request.bot.id,
        traffic_gb=traffic_gb,
        days=days,
        expires_at=expires_at,
        config_link=result.get("config_link"),
        status="active",
    )
    db.session.add(client)
    db.session.commit()

    log_action(request.bot.id, "create_client", email, 200, result.get("message"))

    return jsonify({
        "ok": True,
        "client": {
            "email": email,
            "traffic_gb": traffic_gb,
            "days": days,
            "expires_at": expires_at.isoformat(),
            "config_link": result.get("config_link"),
            "panel_id": panel.id,
            "product_name": product_name,
        },
    }), 201


@api_bp.route("/clients/<email>", methods=["GET"])
@require_api_key
def get_client(email):
    client = Client.query.filter_by(email=email).first()
    if not client:
        return jsonify({"ok": False, "error": "مشتری پیدا نشد."}), 404

    return jsonify({
        "ok": True,
        "client": {
            "email": client.email,
            "traffic_gb": client.traffic_gb,
            "days": client.days,
            "expires_at": client.expires_at.isoformat() if client.expires_at else None,
            "config_link": client.config_link,
            "status": client.status,
            "panel_id": client.panel_id,
        },
    })


@api_bp.route("/clients/<email>/config", methods=["GET"])
@require_api_key
def get_client_config(email):
    client = Client.query.filter_by(email=email).first()
    if not client:
        return jsonify({"ok": False, "error": "مشتری پیدا نشد."}), 404

    link = client.config_link
    if not link and client.panel:
        try:
            provider = get_provider(client.panel)
            link = provider.get_config_link(email)
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    if not link:
        return jsonify({"ok": False, "error": "لینک کانفیگ موجود نیست."}), 404

    return jsonify({"ok": True, "config_link": link})


@api_bp.route("/clients/<email>/renew", methods=["POST"])
@require_api_key
def renew_client(email):
    data = request.get_json(silent=True) or {}
    traffic_gb = data.get("traffic_gb")
    days = data.get("days", 30)

    client = Client.query.filter_by(email=email).first()
    if not client:
        return jsonify({"ok": False, "error": "مشتری پیدا نشد."}), 404
    if not client.panel:
        return jsonify({"ok": False, "error": "پنل مربوط به این مشتری تنظیم نشده."}), 400
    if traffic_gb is None:
        traffic_gb = client.traffic_gb
    try:
        traffic_gb = int(traffic_gb)
        days = int(days)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "traffic_gb و days باید عدد باشند."}), 400

    try:
        provider = get_provider(client.panel)
        result = provider.renew_client(email, traffic_gb, days)
    except Exception as e:
        log_action(request.bot.id, "renew_client", email, 500, str(e))
        return jsonify({"ok": False, "error": str(e)}), 500

    if not result.get("ok"):
        return jsonify({"ok": False, "error": result.get("message", "خطای نامشخص")}), 400

    expires_at = datetime.now(timezone.utc) + __import__("datetime").timedelta(days=days)
    client.traffic_gb = traffic_gb
    client.days = days
    client.expires_at = expires_at
    client.status = "active"
    db.session.commit()

    log_action(request.bot.id, "renew_client", email, 200, result.get("message"))
    return jsonify({"ok": True, "message": "تمدید شد.", "expires_at": expires_at.isoformat()})


@api_bp.route("/clients/<email>", methods=["DELETE"])
@require_api_key
def delete_client(email):
    client = Client.query.filter_by(email=email).first()
    if not client:
        return jsonify({"ok": False, "error": "مشتری پیدا نشد."}), 404

    if client.panel:
        try:
            provider = get_provider(client.panel)
            provider.delete_client(email)
        except Exception as e:
            log_action(request.bot.id, "delete_client", email, 500, str(e))
            return jsonify({"ok": False, "error": str(e)}), 500

    client.status = "deleted"
    db.session.commit()
    log_action(request.bot.id, "delete_client", email, 200, "حذف شد")
    return jsonify({"ok": True, "message": "مشتری حذف شد."})
