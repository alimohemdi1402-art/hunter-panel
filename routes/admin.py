from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import Admin, Panel, Bot, Client, Log, ProductMapping, ProductMapping
from providers import get_provider

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            login_user(admin)
            return redirect(url_for("admin.dashboard"))
        flash("نام کاربری یا رمز عبور اشتباه است.", "error")

    return render_template("login.html")


@admin_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("admin.login"))


@admin_bp.route("/")
@login_required
def dashboard():
    stats = {
        "panels": Panel.query.count(),
        "active_panels": Panel.query.filter_by(is_active=True).count(),
        "bots": Bot.query.count(),
        "clients": Client.query.count(),
        "active_clients": Client.query.filter_by(status="active").count(),
    }
    return render_template("dashboard.html", stats=stats)


@admin_bp.route("/panels")
@login_required
def panels_list():
    panels = Panel.query.order_by(Panel.id.desc()).all()
    return render_template("panels/list.html", panels=panels)


@admin_bp.route("/panels/new", methods=["GET", "POST"])
@login_required
def panel_new():
    if request.method == "POST":
        panel = Panel(
            name=request.form["name"].strip(),
            provider_type=request.form["provider_type"].strip(),
            url=request.form["url"].strip(),
            username=request.form.get("username", "").strip() or None,
            password=request.form.get("password", "").strip() or None,
            api_token=request.form.get("api_token", "").strip() or None,
            is_active=request.form.get("is_active") == "on",
        )
        db.session.add(panel)
        db.session.commit()
        flash("پنل با موفقیت اضافه شد.", "success")
        return redirect(url_for("admin.panels_list"))

    return render_template("panels/add.html")


@admin_bp.route("/panels/<int:panel_id>/edit", methods=["GET", "POST"])
@login_required
def panel_edit(panel_id):
    panel = Panel.query.get_or_404(panel_id)
    if request.method == "POST":
        panel.name = request.form["name"].strip()
        panel.provider_type = request.form["provider_type"].strip()
        panel.url = request.form["url"].strip()
        panel.username = request.form.get("username", "").strip() or None
        panel.password = request.form.get("password", "").strip() or None
        panel.api_token = request.form.get("api_token", "").strip() or None
        panel.is_active = request.form.get("is_active") == "on"
        db.session.commit()
        flash("پنل به‌روزرسانی شد.", "success")
        return redirect(url_for("admin.panels_list"))

    return render_template("panels/edit.html", panel=panel)


@admin_bp.route("/panels/<int:panel_id>/test", methods=["POST"])
@login_required
def panel_test(panel_id):
    panel = Panel.query.get_or_404(panel_id)
    try:
        provider = get_provider(panel)
        ok = provider.test_connection()
        panel.last_check_at = datetime.now(timezone.utc)
        panel.last_check_status = "ok" if ok else "failed"
        db.session.commit()
        return jsonify({"ok": ok, "message": "اتصال موفق" if ok else "اتصال ناموفق"})
    except Exception as e:
        panel.last_check_at = datetime.now(timezone.utc)
        panel.last_check_status = "error"
        db.session.commit()
        return jsonify({"ok": False, "message": str(e)}), 500


@admin_bp.route("/panels/<int:panel_id>/delete", methods=["POST"])
@login_required
def panel_delete(panel_id):
    panel = Panel.query.get_or_404(panel_id)
    db.session.delete(panel)
    db.session.commit()
    flash("پنل حذف شد.", "success")
    return redirect(url_for("admin.panels_list"))


@admin_bp.route("/bots")
@login_required
def bots_list():
    bots = Bot.query.order_by(Bot.id.desc()).all()
    return render_template("bots/list.html", bots=bots)


@admin_bp.route("/bots/new", methods=["GET", "POST"])
@login_required
def bot_new():
    if request.method == "POST":
        bot = Bot(
            name=request.form["name"].strip(),
            api_key=Bot.generate_api_key(),
            is_active=True,
        )
        db.session.add(bot)
        db.session.commit()
        flash(f"ربات اضافه شد. API Key: {bot.api_key}", "success")
        return redirect(url_for("admin.bots_list"))

    return render_template("bots/add.html")


@admin_bp.route("/bots/<int:bot_id>/delete", methods=["POST"])
@login_required
def bot_delete(bot_id):
    bot = Bot.query.get_or_404(bot_id)
    db.session.delete(bot)
    db.session.commit()
    flash("ربات حذف شد.", "success")
    return redirect(url_for("admin.bots_list"))


@admin_bp.route("/clients")
@login_required
def clients_list():
    clients = Client.query.order_by(Client.id.desc()).all()
    return render_template("clients/list.html", clients=clients)


# ---------- نقشه محصولات ----------

@admin_bp.route("/products")
@login_required
def products_list():
    mappings = ProductMapping.query.order_by(ProductMapping.id.desc()).all()
    panels = Panel.query.filter_by(is_active=True).all()
    return render_template("products/list.html", mappings=mappings, panels=panels)


@admin_bp.route("/products/new", methods=["POST"])
@login_required
def product_new():
    name = request.form["product_name"].strip()
    if ProductMapping.query.filter_by(product_name=name).first():
        flash("این محصول از قبل ثبت شده.", "error")
        return redirect(url_for("admin.products_list"))

    mapping = ProductMapping(
        product_name=name,
        panel_id=int(request.form["panel_id"]) if request.form.get("panel_id") else None,
        inbound_id=int(request.form["inbound_id"]) if request.form.get("inbound_id") else None,
        protocol=request.form.get("protocol", "").strip() or None,
        is_active=True,
    )
    db.session.add(mapping)
    db.session.commit()
    flash("محصول اضافه شد.", "success")
    return redirect(url_for("admin.products_list"))


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@login_required
def product_delete(product_id):
    mapping = ProductMapping.query.get_or_404(product_id)
    db.session.delete(mapping)
    db.session.commit()
    flash("محصول حذف شد.", "success")
    return redirect(url_for("admin.products_list"))
