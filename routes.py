"""Complete Flask routes covering every requirement in the MarketMate AI brief."""
from __future__ import annotations

import json
import secrets
from functools import wraps
from flask import (
    Blueprint,
    flash,
    g,
    jsonify,
    redirect,
    render_template_string,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .ai_service import (
    format_business_context,
    generate_audit_recommendations,
    generate_campaign_plan,
    generate_customer_segments,
    generate_doctor_reply,
    generate_marketing_content,
    generate_promotional_offers,
)
from .db import get_db, seed_demo_workspace
from .templates import APP_SHELL_TPL, BASE_CSS, SHARED_JS

bp = Blueprint("main", __name__)


def get_csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(24)
    return session["csrf_token"]


def verify_csrf() -> bool:
    token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    return bool(token and secrets.compare_digest(token, session.get("csrf_token", "")))


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        uid = session.get("user_id")
        if not uid:
            return redirect(url_for("main.login"))
        db = get_db()
        user = db.execute("SELECT id, full_name, email FROM users WHERE id = ?", (uid,)).fetchone()
        if not user:
            session.clear()
            return redirect(url_for("main.login"))
        g.current_user = dict(user)
        prof = db.execute("SELECT * FROM business_profiles WHERE user_id = ?", (uid,)).fetchone()
        g.business_profile = dict(prof) if prof else None
        return fn(*args, **kwargs)

    return wrapper


def render_page(active_nav: str, page_title: str, body_html: str, extra_js: str = "", **ctx):
    csrf = get_csrf_token()
    rendered_body = render_template_string(body_html, csrf_token=csrf, **ctx)
    rendered_js = render_template_string(extra_js, **ctx) if extra_js else ""
    return render_template_string(
        APP_SHELL_TPL,
        active_nav=active_nav,
        page_title=page_title,
        body_html=rendered_body,
        extra_js=rendered_js,
        base_css=BASE_CSS,
        shared_js=SHARED_JS,
        csrf_token=csrf,
    )


def _user_context(db, uid: int) -> str:
    prof = db.execute("SELECT * FROM business_profiles WHERE user_id = ?", (uid,)).fetchone()
    prods = [dict(r) for r in db.execute("SELECT * FROM products WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()]
    camps = [dict(r) for r in db.execute("SELECT * FROM campaigns WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()]
    mets = [dict(r) for r in db.execute("SELECT * FROM campaign_metrics WHERE user_id = ? ORDER BY recorded_date DESC", (uid,)).fetchall()]
    return format_business_context(dict(prof) if prof else None, prods, camps, mets)


# ------------------------------------------------------------------------------
# LANDING & AUTHENTICATION
# ------------------------------------------------------------------------------
@bp.route("/")
def landing():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    csrf = get_csrf_token()
    return render_template_string(
        """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
        <title>MarketMate AI — Smart Marketing Assistant for Small Businesses</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet"/>
        <style>{{ base_css }}</style></head><body>
        <a href="#main-landing" class="skip-link">Skip to main content</a>
        <header style="background:#fff;border-bottom:1px solid var(--border);padding:0.95rem 1.5rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;">
          <strong style="font-size:1.15rem;display:flex;align-items:center;gap:0.55rem;"><span class="brand-mark" aria-hidden="true">M</span>MarketMate AI</strong>
          <nav aria-label="Authentication Navigation" style="display:flex;gap:0.6rem;">
            <a href="/login" class="btn btn-outline btn-sm">Login</a>
            <a href="/signup" class="btn btn-primary btn-sm">Create Free Account</a>
          </nav>
        </header>
        <main id="main-landing" style="max-width:1080px;margin:2.5rem auto;padding:0 1.25rem;">
          <span class="badge badge-live" style="margin-bottom:0.75rem;">Business + AI Marketing Platform</span>
          <h1 style="font-size:2.3rem;line-height:1.15;margin-bottom:0.85rem;">Agency-Grade AI Marketing Assistant Built for Local & Small Businesses</h1>
          <p style="color:var(--text-muted);font-size:1.05rem;max-width:740px;margin-bottom:1.4rem;">
            Create your shop profile, generate 7-format promotional copy, plan campaigns, segment target customers, design margin-safe offers, track analytics, and get AI performance audits—without hiring an expensive agency.
          </p>
          <div style="display:flex;gap:0.8rem;flex-wrap:wrap;margin-bottom:2.2rem;">
            <a href="/signup" class="btn btn-primary">Start Free Workspace</a>
            <form method="POST" action="/demo-login">
              <input type="hidden" name="csrf_token" value="{{ csrf_token }}"/>
              <button class="btn btn-outline" type="submit">Launch Instant Judge Demo (Pre-Loaded Café)</button>
            </form>
          </div>
          <div class="grid-3">
            <section class="card"><h2>1. Business & Catalog Profile</h2><p style="color:var(--text-muted);margin-top:0.35rem;">Store shop details, products, pricing, and margins to ground every AI output.</p></section>
            <section class="card"><h2>2. 7-Format AI Copy Studio</h2><p style="color:var(--text-muted);margin-top:0.35rem;">Instant Instagram captions, Facebook posts, WhatsApp promos, ad copy, hashtags & CTAs.</p></section>
            <section class="card"><h2>3. Campaigns & Segmentation</h2><p style="color:var(--text-muted);margin-top:0.35rem;">AI campaign plans, 4 buyer personas, and margin-protecting discount offers.</p></section>
          </div>
        </main></body></html>""",
        base_css=BASE_CSS,
        csrf_token=csrf,
    )


@bp.route("/demo-login", methods=["POST"])
def demo_login():
    db = get_db()
    uid = seed_demo_workspace(db)
    session["user_id"] = uid
    get_csrf_token()
    return redirect(url_for("main.dashboard"))


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        if not verify_csrf():
            flash("Invalid security token. Please try again.", "error")
            return redirect(url_for("main.signup"))
        name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        pw = request.form.get("password") or ""
        cpw = request.form.get("confirm_password") or ""
        if not name or not email or len(pw) < 8 or pw != cpw:
            flash("Please provide your name, valid email, and matching passwords (minimum 8 characters).", "error")
        else:
            db = get_db()
            existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                flash("An account with this email already exists. Please log in.", "error")
            else:
                cur = db.execute(
                    "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(pw)),
                )
                db.commit()
                session["user_id"] = cur.lastrowid
                get_csrf_token()
                return redirect(url_for("main.dashboard"))

    csrf = get_csrf_token()
    return render_template_string(
        """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
        <title>Sign Up — MarketMate AI</title><style>{{ base_css }}</style></head><body>
        <main class="auth-wrap"><div class="card auth-card">
          <h1 style="font-size:1.5rem;margin-bottom:0.35rem;">Create Your MarketMate Account</h1>
          <p style="color:var(--text-muted);margin-bottom:1rem;">Set up your small business marketing workspace in seconds.</p>
          {% with messages = get_flashed_messages(with_categories=true) %}
            {% for cat, msg in messages %}<div class="alert alert-error" role="alert">{{ msg }}</div>{% endfor %}
          {% endwith %}
          <form method="POST">
            <input type="hidden" name="csrf_token" value="{{ csrf_token }}"/>
            <div class="form-group"><label class="form-label" for="full_name">Full Name</label><input id="full_name" name="full_name" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="email">Business Email</label><input id="email" name="email" type="email" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="password">Password (min 8 chars)</label><input id="password" name="password" type="password" minlength="8" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="confirm_password">Confirm Password</label><input id="confirm_password" name="confirm_password" type="password" minlength="8" class="form-control" required/></div>
            <button class="btn btn-primary" style="width:100%;" type="submit">Create Free Account</button>
          </form>
          <p style="margin-top:1rem;text-align:center;font-size:0.85rem;">Already have an account? <a href="/login">Sign in</a></p>
        </div></main></body></html>""",
        base_css=BASE_CSS,
        csrf_token=csrf,
    )


@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        if not verify_csrf():
            flash("Invalid security token. Please try again.", "error")
            return redirect(url_for("main.login"))
        email = (request.form.get("email") or "").strip().lower()
        pw = request.form.get("password") or ""
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], pw):
            session["user_id"] = user["id"]
            get_csrf_token()
            return redirect(url_for("main.dashboard"))
        flash("Invalid email or password.", "error")

    csrf = get_csrf_token()
    return render_template_string(
        """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
        <title>Login — MarketMate AI</title><style>{{ base_css }}</style></head><body>
        <main class="auth-wrap"><div class="card auth-card">
          <h1 style="font-size:1.5rem;margin-bottom:0.35rem;">Welcome Back</h1>
          <p style="color:var(--text-muted);margin-bottom:1rem;">Sign in to manage your campaigns and AI copy.</p>
          {% with messages = get_flashed_messages(with_categories=true) %}
            {% for cat, msg in messages %}<div class="alert alert-error" role="alert">{{ msg }}</div>{% endfor %}
          {% endwith %}
          <form method="POST">
            <input type="hidden" name="csrf_token" value="{{ csrf_token }}"/>
            <div class="form-group"><label class="form-label" for="email">Email</label><input id="email" name="email" type="email" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="password">Password</label><input id="password" name="password" type="password" class="form-control" required/></div>
            <button class="btn btn-primary" style="width:100%;" type="submit">Sign In</button>
          </form>
          <form method="POST" action="/demo-login" style="margin-top:0.65rem;">
            <input type="hidden" name="csrf_token" value="{{ csrf_token }}"/>
            <button class="btn btn-outline" style="width:100%;" type="submit">One-Click Judge Demo Login</button>
          </form>
          <p style="margin-top:1rem;text-align:center;font-size:0.85rem;">New here? <a href="/signup">Create an account</a></p>
        </div></main></body></html>""",
        base_css=BASE_CSS,
        csrf_token=csrf,
    )


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.landing"))


# ------------------------------------------------------------------------------
# 1. EXECUTIVE DASHBOARD (ALL 7 CORE FEATURES AT A GLANCE)
# ------------------------------------------------------------------------------
@bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    uid = g.current_user["id"]
    agg = db.execute(
        """
        SELECT
          COALESCE(SUM(impressions), 0) AS imp,
          COALESCE(SUM(clicks), 0) AS clicks,
          COALESCE(SUM(conversions), 0) AS conv,
          COALESCE(SUM(spend), 0) AS spend,
          COALESCE(SUM(revenue_generated), 0) AS rev
        FROM campaign_metrics WHERE user_id = ?
        """,
        (uid,),
    ).fetchone()

    counts = {
        "products": db.execute("SELECT COUNT(*) FROM products WHERE user_id = ?", (uid,)).fetchone()[0],
        "content": db.execute("SELECT COUNT(*) FROM generated_content WHERE user_id = ?", (uid,)).fetchone()[0],
        "campaigns": db.execute("SELECT COUNT(*) FROM campaigns WHERE user_id = ?", (uid,)).fetchone()[0],
        "segments": db.execute("SELECT COUNT(*) FROM customer_segments WHERE user_id = ?", (uid,)).fetchone()[0],
        "offers": db.execute("SELECT COUNT(*) FROM promotional_offers WHERE user_id = ?", (uid,)).fetchone()[0],
    }
    ctr = round((agg["clicks"] / agg["imp"] * 100), 2) if agg["imp"] > 0 else 0.0
    roas = round((agg["rev"] / agg["spend"]), 2) if agg["spend"] > 0 else 0.0
    cur = g.business_profile["currency"] if g.business_profile else "₹"

    body = """
    <section aria-label="Key Performance Metrics" class="grid-4" style="margin-bottom:1.25rem;">
      <div class="card"><div class="kpi-label">Total Impressions</div><div class="kpi-value tabular-nums">{{ "{:,}".format(agg.imp) }}</div><span class="badge badge-live">CTR: {{ ctr }}%</span></div>
      <div class="card"><div class="kpi-label">Total Conversions</div><div class="kpi-value tabular-nums">{{ "{:,}".format(agg.conv) }}</div><span style="color:var(--text-muted);font-size:0.8rem;">From {{ "{:,}".format(agg.clicks) }} clicks</span></div>
      <div class="card"><div class="kpi-label">Attributed Revenue</div><div class="kpi-value tabular-nums">{{ cur }}{{ "{:,.0f}".format(agg.rev) }}</div><span class="badge badge-live">ROAS: {{ roas }}x</span></div>
      <div class="card"><div class="kpi-label">Catalog & Campaigns</div><div class="kpi-value tabular-nums">{{ counts.products }} / {{ counts.campaigns }}</div><span style="color:var(--text-muted);font-size:0.8rem;">{{ counts.segments }} segments · {{ counts.offers }} offers</span></div>
    </section>

    <section class="card" style="margin-bottom:1.25rem;">
      <h2 style="font-size:1.1rem;margin-bottom:0.75rem;">Complete Marketing Workflow (7 Core Capabilities)</h2>
      <div class="grid-3">
        <div class="card"><h3>1. Business & Product Profile</h3><p style="color:var(--text-muted);margin:0.3rem 0 0.75rem;">Define your store, audience, goals, and product prices/margins.</p><a href="/profile" class="btn btn-outline btn-sm">Open Profile</a></div>
        <div class="card"><h3>2. AI Content Studio</h3><p style="color:var(--text-muted);margin:0.3rem 0 0.75rem;">Generate Instagram, Facebook, Ad, WhatsApp, and CTA copy.</p><a href="/content-studio" class="btn btn-outline btn-sm">Open Studio</a></div>
        <div class="card"><h3>3. Campaign Planner</h3><p style="color:var(--text-muted);margin:0.3rem 0 0.75rem;">Build multi-day product campaigns with KPI forecasts.</p><a href="/campaigns" class="btn btn-outline btn-sm">Plan Campaign</a></div>
        <div class="card"><h3>4. Customer Segmentation</h3><p style="color:var(--text-muted);margin:0.3rem 0 0.75rem;">Discover 4 target buyer personas with tailored hooks.</p><a href="/segments" class="btn btn-outline btn-sm">View Segments</a></div>
        <div class="card"><h3>5. Margin-Safe Offers</h3><p style="color:var(--text-muted);margin:0.3rem 0 0.75rem;">Create bundles and loyalty perks that protect gross profit.</p><a href="/offers" class="btn btn-outline btn-sm">Create Offers</a></div>
        <div class="card"><h3>6 & 7. Analytics & AI Audit</h3><p style="color:var(--text-muted);margin:0.3rem 0 0.75rem;">Log campaign results and get AI improvement actions.</p><a href="/analytics" class="btn btn-primary btn-sm">Track & Audit</a></div>
      </div>
    </section>
    """
    return render_page("dashboard", "Marketing Command Center", body, agg=agg, ctr=ctr, roas=roas, counts=counts, cur=cur)


# ------------------------------------------------------------------------------
# 2. BUSINESS PROFILE & PRODUCT CATALOG
# ------------------------------------------------------------------------------
@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()
    uid = g.current_user["id"]
    if request.method == "POST":
        if not verify_csrf():
            flash("Invalid CSRF token.", "error")
            return redirect(url_for("main.profile"))
        action = request.form.get("action")
        if action == "save_profile":
            db.execute(
                """
                INSERT INTO business_profiles (user_id, business_name, category, description, location, currency, target_audience, marketing_goals, preferred_platforms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                  business_name=excluded.business_name,
                  category=excluded.category,
                  description=excluded.description,
                  location=excluded.location,
                  currency=excluded.currency,
                  target_audience=excluded.target_audience,
                  marketing_goals=excluded.marketing_goals,
                  preferred_platforms=excluded.preferred_platforms,
                  updated_at=datetime('now')
                """,
                (
                    uid,
                    request.form.get("business_name", "").strip() or "My Local Business",
                    request.form.get("category", "Retail"),
                    request.form.get("description", "").strip(),
                    request.form.get("location", "").strip(),
                    request.form.get("currency", "₹").strip() or "₹",
                    request.form.get("target_audience", "").strip(),
                    request.form.get("marketing_goals", "").strip(),
                    request.form.get("preferred_platforms", "").strip(),
                ),
            )
            db.commit()
            flash("Business profile saved!", "success")
        elif action == "add_product":
            name = request.form.get("name", "").strip()
            if name:
                price = float(request.form.get("price") or 0)
                cost_raw = request.form.get("cost_price", "").strip()
                cost = float(cost_raw) if cost_raw else None
                db.execute(
                    "INSERT INTO products (user_id, name, description, price, cost_price, category_tag) VALUES (?, ?, ?, ?, ?, ?)",
                    (uid, name, request.form.get("description", "").strip(), price, cost, request.form.get("category_tag", "General").strip()),
                )
                db.commit()
                flash(f"Added '{name}' to product catalog.", "success")
        return redirect(url_for("main.profile"))

    prof = db.execute("SELECT * FROM business_profiles WHERE user_id = ?", (uid,)).fetchone()
    products = db.execute("SELECT * FROM products WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()
    body = """
    <div class="grid-2">
      <section class="card">
        <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">Business Profile Setup</h2>
        <form method="POST">
          <input type="hidden" name="csrf_token" value="{{ csrf_token }}"/>
          <input type="hidden" name="action" value="save_profile"/>
          <div class="form-group"><label class="form-label" for="bname">Business Name</label><input id="bname" name="business_name" class="form-control" value="{{ prof.business_name if prof else '' }}" required/></div>
          <div class="grid-2">
            <div class="form-group"><label class="form-label" for="bcat">Category</label><input id="bcat" name="category" class="form-control" value="{{ prof.category if prof else 'Café & Bakery' }}" required/></div>
            <div class="form-group"><label class="form-label" for="bloc">Location / Neighborhood</label><input id="bloc" name="location" class="form-control" value="{{ prof.location if prof else '' }}"/></div>
          </div>
          <div class="form-group"><label class="form-label" for="bdesc">What makes your business unique?</label><textarea id="bdesc" name="description" class="form-control">{{ prof.description if prof else '' }}</textarea></div>
          <div class="form-group"><label class="form-label" for="baud">Primary Target Audience</label><input id="baud" name="target_audience" class="form-control" value="{{ prof.target_audience if prof else '' }}"/></div>
          <div class="form-group"><label class="form-label" for="bgoal">Marketing Goals</label><input id="bgoal" name="marketing_goals" class="form-control" value="{{ prof.marketing_goals if prof else '' }}"/></div>
          <div class="grid-2">
            <div class="form-group"><label class="form-label" for="bplat">Preferred Platforms</label><input id="bplat" name="preferred_platforms" class="form-control" value="{{ prof.preferred_platforms if prof else 'Instagram, WhatsApp' }}"/></div>
            <div class="form-group"><label class="form-label" for="bcur">Currency Symbol</label><input id="bcur" name="currency" class="form-control" value="{{ prof.currency if prof else '₹' }}"/></div>
          </div>
          <button class="btn btn-primary" type="submit">Save Business Profile</button>
        </form>
      </section>

      <section class="card">
        <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">Add Product / Service</h2>
        <form method="POST" style="margin-bottom:1.2rem;">
          <input type="hidden" name="csrf_token" value="{{ csrf_token }}"/>
          <input type="hidden" name="action" value="add_product"/>
          <div class="form-group"><label class="form-label" for="pname">Product or Service Name</label><input id="pname" name="name" class="form-control" required/></div>
          <div class="grid-3">
            <div class="form-group"><label class="form-label" for="pprice">Selling Price</label><input id="pprice" name="price" type="number" step="0.01" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="pcost">Unit Cost (for Margin AI)</label><input id="pcost" name="cost_price" type="number" step="0.01" class="form-control"/></div>
            <div class="form-group"><label class="form-label" for="ptag">Tag</label><input id="ptag" name="category_tag" class="form-control" value="Bestseller"/></div>
          </div>
          <div class="form-group"><label class="form-label" for="pdesc">Short Description</label><input id="pdesc" name="description" class="form-control"/></div>
          <button class="btn btn-primary" type="submit">Add to Catalog</button>
        </form>
        <h3 style="font-size:0.95rem;margin-bottom:0.5rem;">Catalog Items ({{ products|length }})</h3>
        <table><thead><tr><th>Product</th><th>Price</th><th>Margin</th></tr></thead><tbody>
          {% for p in products %}
            <tr>
              <td><strong>{{ p.name }}</strong><br/><span style="color:var(--text-muted);font-size:0.78rem;">{{ p.description }}</span></td>
              <td class="tabular-nums">{{ prof.currency if prof else '₹' }}{{ "%.0f"|format(p.price) }}</td>
              <td class="tabular-nums">{% if p.cost_price is not none and p.price > 0 %}{{ "%.0f"|format(((p.price - p.cost_price)/p.price)*100) }}%{% else %}—{% endif %}</td>
            </tr>
          {% else %}
            <tr><td colspan="3">No products yet. Add one above or click "Load Sample Café Data".</td></tr>
          {% endfor %}
        </tbody></table>
      </section>
    </div>
    """
    return render_page("profile", "Business Profile & Product Catalog", body, prof=prof, products=products)


# ------------------------------------------------------------------------------
# 3. AI CONTENT & CAPTION GENERATOR
# ------------------------------------------------------------------------------
@bp.route("/content-studio")
@login_required
def content_studio():
    db = get_db()
    uid = g.current_user["id"]
    products = db.execute("SELECT name FROM products WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()
    history = db.execute("SELECT * FROM generated_content WHERE user_id = ? ORDER BY id DESC LIMIT 6", (uid,)).fetchall()
    body = """
    <div class="grid-2">
      <section class="card">
        <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">Generate 7-Format Promotional Copy</h2>
        <form id="contentForm">
          <div class="form-group">
            <label class="form-label" for="c_product">Product / Service Focus</label>
            <input id="c_product" name="product_name" list="prodList" class="form-control" placeholder="e.g. Cardamom Cortado & Sourdough Toast" required/>
            <datalist id="prodList">{% for p in products %}<option value="{{ p.name }}"></option>{% endfor %}</datalist>
          </div>
          <div class="grid-2">
            <div class="form-group"><label class="form-label" for="c_platform">Primary Platform</label>
              <select id="c_platform" name="platform" class="form-control"><option>Instagram</option><option>WhatsApp Business</option><option>Facebook</option><option>Google Business</option></select>
            </div>
            <div class="form-group"><label class="form-label" for="c_type">Content Angle</label>
              <select id="c_type" name="content_type" class="form-control"><option>Product Launch / Daily Special</option><option>Limited-Time Offer</option><option>Customer Testimonial / Story</option><option>Weekend Combo</option></select>
            </div>
          </div>
          <div class="grid-2">
            <div class="form-group"><label class="form-label" for="c_tone">Brand Tone</label>
              <select id="c_tone" name="tone" class="form-control"><option>Warm & Inviting</option><option>Energetic & Bold</option><option>Premium & Artisanal</option><option>Friendly & Local</option></select>
            </div>
            <div class="form-group"><label class="form-label" for="c_lang">Language Style</label>
              <select id="c_lang" name="language_style" class="form-control"><option>English</option><option>Hinglish (Conversational Indian English)</option><option>Simple & Direct</option></select>
            </div>
          </div>
          <button id="genCopyBtn" class="btn btn-primary" type="submit">Generate All 7 Formats</button>
        </form>
      </section>

      <section class="card" aria-live="polite">
        <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">Generated Output</h2>
        <div id="copyResult">
          {% if history %}
            {% set item = history[0] %}
            <div style="margin-bottom:0.75rem;"><span class="badge badge-live">Latest: {{ item.product_name }} ({{ item.platform }})</span></div>
            <div class="form-group"><label class="form-label">Instagram Caption</label><textarea class="form-control" readonly>{{ item.instagram_caption }}</textarea></div>
            <div class="form-group"><label class="form-label">WhatsApp Promo Broadcast</label><textarea class="form-control" readonly>{{ item.whatsapp_promo }}</textarea></div>
            <div class="form-group"><label class="form-label">Ad Copy & Hashtags</label><textarea class="form-control" readonly>{{ item.ad_copy }} {{ item.hashtags }}</textarea></div>
          {% else %}
            <p style="color:var(--text-muted);">Submit the form to generate Instagram, Facebook, WhatsApp, Ad Copy, Product Description, Hashtags, and 3 CTAs.</p>
          {% endif %}
        </div>
      </section>
    </div>
    """
    extra_js = """<script>
    document.getElementById("contentForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("genCopyBtn");
      setLoading(btn, true, "Generating with AI...");
      const fd = new FormData(e.target);
      try {
        const res = await apiRequest("/api/generate-content", { method: "POST", body: JSON.stringify(Object.fromEntries(fd)) });
        const d = res.data;
        document.getElementById("copyResult").innerHTML = `
          <div style="margin-bottom:0.65rem;"><span class="badge badge-live">Engine: ${res.engine}</span></div>
          <div class="form-group"><label class="form-label">Instagram Caption</label><textarea class="form-control" readonly>${d.instagram_caption}</textarea></div>
          <div class="form-group"><label class="form-label">Facebook Post</label><textarea class="form-control" readonly>${d.facebook_post}</textarea></div>
          <div class="form-group"><label class="form-label">WhatsApp Promo</label><textarea class="form-control" readonly>${d.whatsapp_promo}</textarea></div>
          <div class="form-group"><label class="form-label">Paid Ad Copy</label><textarea class="form-control" readonly>${d.ad_copy}</textarea></div>
          <div class="form-group"><label class="form-label">Hashtags</label><input class="form-control" readonly value="${d.hashtags}"/></div>
        `;
        showToast("7-format marketing copy generated!");
      } catch (err) { showToast(err.message, true); }
      finally { setLoading(btn, false); }
    });
    </script>"""
    return render_page("content", "AI Content & Caption Studio", body, extra_js=extra_js, products=products, history=history)


# ------------------------------------------------------------------------------
# 4. CAMPAIGN PLANNER
# ------------------------------------------------------------------------------
@bp.route("/campaigns")
@login_required
def campaigns():
    db = get_db()
    uid = g.current_user["id"]
    rows = db.execute("SELECT * FROM campaigns WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()
    cur = g.business_profile["currency"] if g.business_profile else "₹"
    body = """
    <div class="grid-2" style="margin-bottom:1.25rem;">
      <section class="card">
        <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">AI Campaign Architect</h2>
        <form id="campForm">
          <div class="form-group"><label class="form-label" for="cp_prod">Product / Offer to Promote</label><input id="cp_prod" name="product_focus" class="form-control" placeholder="e.g. Weekend Cold Brew Take-Home Bundle" required/></div>
          <div class="form-group"><label class="form-label" for="cp_obj">Campaign Objective</label><input id="cp_obj" name="objective" class="form-control" placeholder="e.g. Increase repeat local orders by 25%" required/></div>
          <div class="grid-3">
            <div class="form-group"><label class="form-label" for="cp_plat">Channel</label><select id="cp_plat" name="platform" class="form-control"><option>Instagram & WhatsApp</option><option>Instagram Reels</option><option>Facebook Local Ads</option><option>Google Business</option></select></div>
            <div class="form-group"><label class="form-label" for="cp_days">Duration (Days)</label><input id="cp_days" name="duration_days" type="number" value="14" min="3" max="90" class="form-control"/></div>
            <div class="form-group"><label class="form-label" for="cp_bud">Budget ({{ cur }})</label><input id="cp_bud" name="budget" type="number" value="3500" min="100" class="form-control"/></div>
          </div>
          <button id="genCampBtn" class="btn btn-primary" type="submit">Generate Campaign Plan</button>
        </form>
      </section>
      <section class="card">
        <h2 style="font-size:1.1rem;margin-bottom:0.6rem;">How AI Plans Your Campaign</h2>
        <p style="color:var(--text-muted);margin-bottom:0.75rem;">MarketMate AI synthesizes your shop category, product unit costs, and local neighborhood radius to produce:</p>
        <ul style="padding-left:1.2rem;color:var(--text-main);">
          <li>Channel-specific content cadence (Reels, Stories, WhatsApp drops)</li>
          <li>Margin-safe promotional hook instead of heavy discounting</li>
          <li>Realistic reach, click, and order conversion benchmarks</li>
        </ul>
      </section>
    </div>

    <section class="card">
      <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">Saved Marketing Campaigns ({{ rows|length }})</h2>
      <div class="grid-2">
        {% for c in rows %}
          <article class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
              <h3 style="font-size:1rem;">{{ c.campaign_name }}</h3>
              <span class="badge badge-live">{{ c.status }} · {{ c.duration_days }}d</span>
            </div>
            <p style="color:var(--text-muted);font-size:0.83rem;margin-bottom:0.5rem;"><strong>Objective:</strong> {{ c.objective }}</p>
            <p style="font-size:0.83rem;margin-bottom:0.4rem;"><strong>Content Strategy:</strong> {{ c.content_strategy }}</p>
            <p style="font-size:0.83rem;margin-bottom:0.5rem;"><strong>Promo Hook:</strong> {{ c.promotional_strategy }}</p>
            <div style="font-size:0.8rem;color:var(--text-muted);">Platform: {{ c.platform }} · Budget: <strong>{{ cur }}{{ "%.0f"|format(c.suggested_budget) }}</strong></div>
          </article>
        {% else %}
          <p style="color:var(--text-muted);">No campaigns yet. Generate your first AI campaign above!</p>
        {% endfor %}
      </div>
    </section>
    """
    extra_js = """<script>
    document.getElementById("campForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("genCampBtn");
      setLoading(btn, true, "Planning Campaign...");
      const fd = new FormData(e.target);
      try {
        await apiRequest("/api/generate-campaign", { method: "POST", body: JSON.stringify(Object.fromEntries(fd)) });
        showToast("Campaign plan created!"); location.reload();
      } catch (err) { showToast(err.message, true); setLoading(btn, false); }
    });
    </script>"""
    return render_page("campaigns", "AI Campaign Planner", body, extra_js=extra_js, rows=rows, cur=cur)


# ------------------------------------------------------------------------------
# 5. CUSTOMER SEGMENTATION DASHBOARD
# ------------------------------------------------------------------------------
@bp.route("/segments")
@login_required
def segments():
    db = get_db()
    uid = g.current_user["id"]
    rows = db.execute("SELECT * FROM customer_segments WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()
    body = """
    <section class="card" style="margin-bottom:1.25rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;">
      <div>
        <h2 style="font-size:1.1rem;">Target Customer Groups & Buyer Personas</h2>
        <p style="color:var(--text-muted);">AI identifies high-intent local customer segments, their pain points, and exact messaging angles.</p>
      </div>
      <button id="genSegBtn" class="btn btn-primary" type="button">Identify Customer Segments with AI</button>
    </section>
    <div class="grid-2">
      {% for s in rows %}
        <article class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.45rem;">
            <h3 style="font-size:1.02rem;">{{ s.segment_name }}</h3>
            <span class="badge badge-live">{{ s.best_platform }}</span>
          </div>
          <p style="margin-bottom:0.45rem;">{{ s.description }}</p>
          <p style="font-size:0.83rem;color:var(--text-muted);margin-bottom:0.35rem;"><strong>Demographics:</strong> {{ s.demographics_interests }}</p>
          <p style="font-size:0.83rem;color:var(--text-muted);margin-bottom:0.5rem;"><strong>Pain Points:</strong> {{ s.pain_points_needs }}</p>
          <div style="background:#F1F5F9;padding:0.6rem 0.75rem;border-radius:8px;font-size:0.84rem;"><strong>Winning Hook:</strong> "{{ s.recommended_message }}"</div>
        </article>
      {% else %}
        <div class="card"><p style="color:var(--text-muted);">Click "Identify Customer Segments with AI" to generate 4 buyer personas tailored to your shop.</p></div>
      {% endfor %}
    </div>
    """
    extra_js = """<script>
    document.getElementById("genSegBtn")?.addEventListener("click", async (e) => {
      setLoading(e.currentTarget, true, "Analyzing Audience...");
      try { await apiRequest("/api/generate-segments", { method: "POST" }); showToast("Customer segments generated!"); location.reload(); }
      catch (err) { showToast(err.message, true); setLoading(e.currentTarget, false); }
    });
    </script>"""
    return render_page("segments", "Customer Segmentation Dashboard", body, extra_js=extra_js, rows=rows)


# ------------------------------------------------------------------------------
# 6. PROMOTIONAL OFFERS & DISCOUNTS ENGINE
# ------------------------------------------------------------------------------
@bp.route("/offers")
@login_required
def offers():
    db = get_db()
    uid = g.current_user["id"]
    rows = db.execute("SELECT * FROM promotional_offers WHERE user_id = ? ORDER BY id DESC", (uid,)).fetchall()
    body = """
    <section class="card" style="margin-bottom:1.25rem;">
      <form id="offerForm" style="display:flex;gap:0.75rem;align-items:flex-end;flex-wrap:wrap;">
        <div style="flex:1;min-width:240px;">
          <label class="form-label" for="off_goal">Promotional Goal</label>
          <input id="off_goal" name="goal" class="form-control" value="Increase repeat orders and average basket size without hurting profit margins"/>
        </div>
        <button id="genOffBtn" class="btn btn-primary" type="submit">Generate Margin-Safe Offers</button>
      </form>
    </section>
    <div class="grid-2">
      {% for o in rows %}
        <article class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
            <span class="badge badge-live">{{ o.offer_type }}</span>
            <span style="font-size:0.78rem;color:var(--text-muted);">{{ o.validity_suggestion }}</span>
          </div>
          <h3 style="font-size:1.02rem;margin-bottom:0.35rem;">{{ o.headline }}</h3>
          <p style="font-size:0.85rem;margin-bottom:0.5rem;">{{ o.offer_details }}</p>
          <p style="font-size:0.82rem;color:#14532D;background:#DCFCE7;padding:0.45rem 0.65rem;border-radius:6px;margin-bottom:0.4rem;">
            <strong>Margin Guardrail:</strong> {{ o.margin_protection_note }}
          </p>
          <p style="font-size:0.82rem;color:var(--text-muted);"><strong>Why it works:</strong> {{ o.why_it_works }}</p>
        </article>
      {% else %}
        <div class="card"><p style="color:var(--text-muted);">No offers generated yet. Click above to generate margin-protected promotions.</p></div>
      {% endfor %}
    </div>
    """
    extra_js = """<script>
    document.getElementById("offerForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("genOffBtn");
      setLoading(btn, true, "Designing Offers...");
      const fd = new FormData(e.target);
      try { await apiRequest("/api/generate-offers", { method: "POST", body: JSON.stringify(Object.fromEntries(fd)) }); showToast("Offers generated!"); location.reload(); }
      catch (err) { showToast(err.message, true); setLoading(btn, false); }
    });
    </script>"""
    return render_page("offers", "Promotional Offers & Discounts", body, extra_js=extra_js, rows=rows)


# ------------------------------------------------------------------------------
# 7. MARKETING PERFORMANCE ANALYTICS (CHART.JS + METRIC LOGGER)
# ------------------------------------------------------------------------------
@bp.route("/analytics", methods=["GET", "POST"])
@login_required
def analytics():
    db = get_db()
    uid = g.current_user["id"]
    if request.method == "POST":
        if not verify_csrf():
            flash("Invalid CSRF token.", "error")
            return redirect(url_for("main.analytics"))
        db.execute(
            """
            INSERT INTO campaign_metrics (user_id, impressions, clicks, engagement, conversions, spend, revenue_generated, recorded_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                int(request.form.get("impressions") or 0),
                int(request.form.get("clicks") or 0),
                int(request.form.get("engagement") or 0),
                int(request.form.get("conversions") or 0),
                float(request.form.get("spend") or 0),
                float(request.form.get("revenue_generated") or 0),
                request.form.get("recorded_date") or "2026-12-08",
            ),
        )
        db.commit()
        flash("Campaign performance entry logged!", "success")
        return redirect(url_for("main.analytics"))

    metrics = [dict(r) for r in db.execute("SELECT * FROM campaign_metrics WHERE user_id = ? ORDER BY recorded_date ASC", (uid,)).fetchall()]
    cur = g.business_profile["currency"] if g.business_profile else "₹"
    body = """
    <div class="grid-2" style="margin-bottom:1.25rem;">
      <section class="card">
        <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">Revenue vs. Ad Spend Trend</h2>
        <canvas id="perfChart" height="190" aria-label="Revenue versus Ad Spend line chart"></canvas>
      </section>
      <section class="card">
        <h2 style="font-size:1.1rem;margin-bottom:0.8rem;">Log Campaign Performance Metrics</h2>
        <form method="POST">
          <input type="hidden" name="csrf_token" value="{{ csrf_token }}"/>
          <div class="grid-3">
            <div class="form-group"><label class="form-label" for="m_imp">Impressions</label><input id="m_imp" name="impressions" type="number" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="m_clk">Clicks</label><input id="m_clk" name="clicks" type="number" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="m_eng">Engagements</label><input id="m_eng" name="engagement" type="number" class="form-control" value="0"/></div>
          </div>
          <div class="grid-3">
            <div class="form-group"><label class="form-label" for="m_conv">Conversions</label><input id="m_conv" name="conversions" type="number" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="m_sp">Ad Spend ({{ cur }})</label><input id="m_sp" name="spend" type="number" step="0.01" class="form-control" required/></div>
            <div class="form-group"><label class="form-label" for="m_rev">Revenue ({{ cur }})</label><input id="m_rev" name="revenue_generated" type="number" step="0.01" class="form-control" required/></div>
          </div>
          <div class="form-group"><label class="form-label" for="m_dt">Date</label><input id="m_dt" name="recorded_date" type="date" value="2026-12-08" class="form-control"/></div>
          <button class="btn btn-primary" type="submit">Add Analytics Record</button>
        </form>
      </section>
    </div>

    <section class="card">
      <h2 style="font-size:1.1rem;margin-bottom:0.75rem;">Performance Log</h2>
      <table><thead><tr><th>Date</th><th>Impressions</th><th>Clicks</th><th>Conversions</th><th>Spend</th><th>Revenue</th></tr></thead><tbody>
        {% for m in metrics|reverse %}
          <tr>
            <td>{{ m.recorded_date }}</td>
            <td class="tabular-nums">{{ "{:,}".format(m.impressions) }}</td>
            <td class="tabular-nums">{{ "{:,}".format(m.clicks) }}</td>
            <td class="tabular-nums">{{ "{:,}".format(m.conversions) }}</td>
            <td class="tabular-nums">{{ cur }}{{ "{:,.0f}".format(m.spend) }}</td>
            <td class="tabular-nums"><strong>{{ cur }}{{ "{:,.0f}".format(m.revenue_generated) }}</strong></td>
          </tr>
        {% else %}
          <tr><td colspan="6">No analytics rows recorded yet.</td></tr>
        {% endfor %}
      </tbody></table>
    </section>
    """
    extra_js = """
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script>
      const rows = {{ metrics | tojson }};
      const ctx = document.getElementById("perfChart");
      if (ctx && window.Chart) {
        new Chart(ctx, {
          type: "line",
          data: {
            labels: rows.map(r => r.recorded_date),
            datasets: [
              { label: "Revenue", data: rows.map(r => r.revenue_generated), borderColor: "#047857", backgroundColor: "rgba(4,120,87,0.12)", tension: 0.3, fill: true },
              { label: "Ad Spend", data: rows.map(r => r.spend), borderColor: "#D97706", tension: 0.3 }
            ]
          },
          options: { responsive: true, plugins: { legend: { position: "bottom" } } }
        });
      }
    </script>"""
    return render_page("analytics", "Marketing Performance Analytics", body, extra_js=extra_js, metrics=metrics, cur=cur)


# ------------------------------------------------------------------------------
# 8. AI IMPROVEMENT AUDIT & AI MARKETING DOCTOR
# ------------------------------------------------------------------------------
@bp.route("/recommendations")
@login_required
def recommendations():
    db = get_db()
    uid = g.current_user["id"]
    row = db.execute("SELECT * FROM ai_recommendations WHERE user_id = ? ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
    audit = None
    if row:
        audit = {
            "summary": row["performance_summary"],
            "weaknesses": json.loads(row["weaknesses_json"]),
            "content": json.loads(row["content_improvements_json"]),
            "audience": json.loads(row["audience_improvements_json"]),
            "promo": json.loads(row["promo_improvements_json"]),
            "actions": json.loads(row["next_actions_json"]),
        }
    body = """
    <section class="card" style="margin-bottom:1.25rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;">
      <div>
        <h2 style="font-size:1.1rem;">Post-Campaign AI Improvement Recommendations</h2>
        <p style="color:var(--text-muted);">Diagnoses bottlenecks in your funnel and recommends concrete next moves.</p>
      </div>
      <button id="runAuditBtn" class="btn btn-primary" type="button">Run Fresh AI Performance Audit</button>
    </section>
    {% if audit %}
      <section class="card" style="margin-bottom:1rem;">
        <h3 style="font-size:1rem;margin-bottom:0.35rem;">Executive Summary</h3>
        <p>{{ audit.summary }}</p>
      </section>
      <div class="grid-2">
        <section class="card"><h3 style="font-size:0.98rem;margin-bottom:0.5rem;">Detected Weaknesses</h3><ul style="padding-left:1.2rem;">{% for w in audit.weaknesses %}<li>{{ w }}</li>{% endfor %}</ul></section>
        <section class="card"><h3 style="font-size:0.98rem;margin-bottom:0.5rem;">Priority Next Actions</h3><ol style="padding-left:1.2rem;">{% for a in audit.actions %}<li><strong>{{ a }}</strong></li>{% endfor %}</ol></section>
        <section class="card"><h3 style="font-size:0.98rem;margin-bottom:0.5rem;">Content & Creative Fixes</h3><ul style="padding-left:1.2rem;">{% for c in audit.content %}<li>{{ c }}</li>{% endfor %}</ul></section>
        <section class="card"><h3 style="font-size:0.98rem;margin-bottom:0.5rem;">Audience & Promo Fixes</h3><ul style="padding-left:1.2rem;">{% for p in audit.promo %}<li>{{ p }}</li>{% endfor %}</ul></section>
      </div>
    {% else %}
      <div class="card"><p style="color:var(--text-muted);">Click "Run Fresh AI Performance Audit" to evaluate your campaigns and metrics.</p></div>
    {% endif %}
    """
    extra_js = """<script>
    document.getElementById("runAuditBtn")?.addEventListener("click", async (e) => {
      setLoading(e.currentTarget, true, "Auditing Funnel...");
      try { await apiRequest("/api/generate-audit", { method: "POST" }); showToast("AI audit complete!"); location.reload(); }
      catch (err) { showToast(err.message, true); setLoading(e.currentTarget, false); }
    });
    </script>"""
    return render_page("audit", "AI Campaign Audit & Improvements", body, extra_js=extra_js, audit=audit)


@bp.route("/ai-doctor")
@login_required
def ai_doctor():
    db = get_db()
    uid = g.current_user["id"]
    msgs = db.execute("SELECT role, message FROM chat_history WHERE user_id = ? ORDER BY id ASC LIMIT 30", (uid,)).fetchall()
    body = """
    <section class="card" style="max-width:860px;margin:0 auto;">
      <h2 style="font-size:1.1rem;margin-bottom:0.35rem;">AI Marketing Doctor (Context-Aware Advisor)</h2>
      <p style="color:var(--text-muted);margin-bottom:1rem;">Ask any question about pricing, local ads, WhatsApp retention, or slow sales days.</p>
      <div id="chatBox" aria-live="polite" style="display:flex;flex-direction:column;gap:0.75rem;max-height:380px;overflow-y:auto;padding:0.75rem;background:#F8FAFC;border:1px solid var(--border);border-radius:8px;margin-bottom:1rem;">
        {% for m in msgs %}
          <div style="padding:0.65rem 0.85rem;border-radius:8px;background:{{ '#DCFCE7' if m.role == 'user' else '#FFFFFF' }};border:1px solid var(--border);">
            <strong>{{ 'You' if m.role == 'user' else 'MarketMate AI Doctor' }}:</strong>
            <div style="white-space:pre-line;margin-top:0.2rem;">{{ m.message }}</div>
          </div>
        {% else %}
          <p style="color:var(--text-muted);">Ask a question below to start a consultation.</p>
        {% endfor %}
      </div>
      <form id="docForm" style="display:flex;gap:0.6rem;">
        <label for="doc_q" class="skip-link">Ask AI Marketing Doctor</label>
        <input id="doc_q" name="question" class="form-control" placeholder="e.g. How do I get 30 repeat orders on WhatsApp this week?" required/>
        <button id="docBtn" class="btn btn-primary" type="submit">Ask AI</button>
      </form>
    </section>
    """
    extra_js = """<script>
    document.getElementById("docForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const inp = document.getElementById("doc_q");
      const btn = document.getElementById("docBtn");
      const q = inp.value.trim();
      if (!q) return;
      setLoading(btn, true, "Thinking...");
      try {
        await apiRequest("/api/doctor-chat", { method: "POST", body: JSON.stringify({ question: q }) });
        location.reload();
      } catch (err) { showToast(err.message, true); setLoading(btn, false); }
    });
    </script>"""
    return render_page("doctor", "AI Marketing Doctor", body, extra_js=extra_js, msgs=msgs)


# ------------------------------------------------------------------------------
# 9. BUSINESS REQUIREMENTS & REVENUE STRATEGY (BRIEF SECTION 4)
# ------------------------------------------------------------------------------
@bp.route("/business-model")
@login_required
def business_model():
    body = """
    <section class="card" style="margin-bottom:1.25rem;">
      <span class="badge badge-live" style="margin-bottom:0.5rem;">Problem Statement Brief — Section 4 Alignment</span>
      <h2 style="font-size:1.2rem;margin-bottom:0.4rem;">MarketMate AI Business Strategy, Monetization & Competitive Advantage</h2>
      <p style="color:var(--text-muted);">Complete strategic blueprint demonstrating commercial viability for small businesses.</p>
    </section>

    <div class="grid-2" style="margin-bottom:1.25rem;">
      <section class="card">
        <h3 style="font-size:1.02rem;margin-bottom:0.45rem;">1. Target Customers (ICP)</h3>
        <ul style="padding-left:1.2rem;">
          <li><strong>Local Food & Hospitality:</strong> Independent cafés, cloud kitchens, bakeries, and neighborhood restaurants.</li>
          <li><strong>Hyperlocal Retail & Services:</strong> Boutiques, salons, fitness studios, clinics, and home-based D2C brands.</li>
          <li><strong>Profile:</strong> 1–25 employees, monthly marketing budget under ₹25,000 ($300), zero in-house marketing staff.</li>
        </ul>
      </section>

      <section class="card">
        <h3 style="font-size:1.02rem;margin-bottom:0.45rem;">2. Revenue & Monetization Model</h3>
        <ul style="padding-left:1.2rem;">
          <li><strong>Freemium Starter (₹0/mo):</strong> Business profile, 10 AI generations/month, basic analytics.</li>
          <li><strong>Growth Pro (₹799 / $12 per month):</strong> Unlimited 7-format copy, AI Campaign Planner, Margin-Safe Offer Engine & AI Marketing Doctor.</li>
          <li><strong>Multi-Branch / Agency Partner (₹2,499 / $39 per month):</strong> Multi-store workspaces, white-label PDF reports, and WhatsApp catalog integrations.</li>
        </ul>
      </section>

      <section class="card">
        <h3 style="font-size:1.02rem;margin-bottom:0.45rem;">3. How Small Businesses Benefit</h3>
        <ul style="padding-left:1.2rem;">
          <li><strong>90% Cost Reduction:</strong> Replaces ₹25,000+/month agency retainers with an all-in-one self-serve AI copilot.</li>
          <li><strong>Margin Protection:</strong> Uses unit-cost data so promos lift basket size rather than destroying net profit.</li>
          <li><strong>5 Hours Saved Weekly:</strong> Turns product details into ready-to-paste WhatsApp, Instagram, and ad assets in seconds.</li>
        </ul>
      </section>

      <section class="card">
        <h3 style="font-size:1.02rem;margin-bottom:0.45rem;">4. Expansion & Scalability Roadmap</h3>
        <ul style="padding-left:1.2rem;">
          <li><strong>Phase 1 (Local Retail & Cafés):</strong> Multilingual copy (English + regional Indian languages) & WhatsApp workflows.</li>
          <li><strong>Phase 2 (Direct Integrations):</strong> One-click publishing to Meta Ads, Google Business Profile, and Shopify/POS imports.</li>
          <li><strong>Phase 3 (B2B2C Channel Partnerships):</strong> Bundled distribution via payment gateways, POS providers, and SMB chambers.</li>
        </ul>
      </section>
    </div>

    <section class="card">
      <h3 style="font-size:1.02rem;margin-bottom:0.75rem;">5. Competitor Comparison Matrix</h3>
      <table>
        <thead>
          <tr><th>Capability</th><th>MarketMate AI</th><th>Traditional Marketing Agency</th><th>Generic ChatGPT / Copy Tools</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Monthly Cost for SMB</strong></td><td><span class="badge badge-live">₹0 – ₹799 / mo</span></td><td>₹20,000 – ₹75,000 / mo</td><td>₹1,650 / mo (unstructured)</td></tr>
          <tr><td><strong>Persistent Shop & SKU Margin Memory</strong></td><td>Yes (Built-in Catalog + COGS)</td><td>Manual onboarding</td><td>No (re-prompt every session)</td></tr>
          <tr><td><strong>End-to-End Funnel (Copy + Segments + Analytics + Audit)</strong></td><td>All 7 modules integrated</td><td>Yes, slow turnaround</td><td>Text-only output</td></tr>
          <tr><td><strong>Built for Local WhatsApp & Instagram Workflows</strong></td><td>Native templates & CTAs</td><td>Extra retainer fees</td><td>Generic western tone</td></tr>
        </tbody>
      </table>
    </section>
    """
    return render_page("model", "Business Model & Strategy", body)


# ------------------------------------------------------------------------------
# REST API ENDPOINTS
# ------------------------------------------------------------------------------
@bp.route("/api/seed-demo", methods=["POST"])
@login_required
def api_seed_demo():
    db = get_db()
    seed_demo_workspace(db, g.current_user["id"])
    return jsonify({"ok": True})


@bp.route("/api/generate-content", methods=["POST"])
@login_required
def api_generate_content():
    payload = request.get_json(silent=True) or {}
    product_name = (payload.get("product_name") or "").strip()
    if not product_name:
        return jsonify({"error": "Product name is required."}), 400
    platform = payload.get("platform", "Instagram")
    content_type = payload.get("content_type", "Product Launch")
    tone = payload.get("tone", "Warm & Inviting")
    language_style = payload.get("language_style", "English")

    db = get_db()
    uid = g.current_user["id"]
    data, engine = generate_marketing_content(_user_context(db, uid), product_name, platform, content_type, tone, language_style)
    db.execute(
        """
        INSERT INTO generated_content (
            user_id, product_name, platform, content_type, tone, language_style,
            instagram_caption, facebook_post, ad_copy, product_description, hashtags, whatsapp_promo, cta_suggestions
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            uid, product_name, platform, content_type, tone, language_style,
            data["instagram_caption"], data["facebook_post"], data["ad_copy"],
            data["product_description"], data["hashtags"], data["whatsapp_promo"],
            json.dumps(data["cta_suggestions"]),
        ),
    )
    db.commit()
    return jsonify({"ok": True, "engine": engine, "data": data})


@bp.route("/api/generate-campaign", methods=["POST"])
@login_required
def api_generate_campaign():
    payload = request.get_json(silent=True) or {}
    product_focus = (payload.get("product_focus") or "").strip()
    if not product_focus:
        return jsonify({"error": "Product focus is required."}), 400
    objective = (payload.get("objective") or "Boost local sales").strip()
    platform = payload.get("platform", "Instagram & WhatsApp")
    duration_days = int(payload.get("duration_days") or 14)
    budget = float(payload.get("budget") or 3000)

    db = get_db()
    uid = g.current_user["id"]
    plan, engine = generate_campaign_plan(_user_context(db, uid), product_focus, objective, platform, duration_days, budget)
    db.execute(
        """
        INSERT INTO campaigns (
            user_id, campaign_name, objective, target_audience, platform, duration_days,
            content_strategy, promotional_strategy, suggested_budget, expected_kpis_json, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
        """,
        (
            uid, plan["campaign_name"], plan["objective"], plan["target_audience"], platform,
            duration_days, plan["content_strategy"], plan["promotional_strategy"],
            plan["suggested_budget"], json.dumps({
                "estimated_reach": plan["estimated_reach"],
                "estimated_clicks": plan["estimated_clicks"],
                "estimated_conversions": plan["estimated_conversions"],
            }),
        ),
    )
    db.commit()
    return jsonify({"ok": True, "engine": engine, "data": plan})


@bp.route("/api/generate-segments", methods=["POST"])
@login_required
def api_generate_segments():
    db = get_db()
    uid = g.current_user["id"]
    segs, engine = generate_customer_segments(_user_context(db, uid))
    db.execute("DELETE FROM customer_segments WHERE user_id = ?", (uid,))
    db.executemany(
        """
        INSERT INTO customer_segments (
            user_id, segment_name, description, demographics_interests,
            pain_points_needs, recommended_message, best_platform
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [(uid, s["segment_name"], s["description"], s["demographics_interests"], s["pain_points_needs"], s["recommended_message"], s["best_platform"]) for s in segs],
    )
    db.commit()
    return jsonify({"ok": True, "engine": engine, "segments": segs})


@bp.route("/api/generate-offers", methods=["POST"])
@login_required
def api_generate_offers():
    payload = request.get_json(silent=True) or {}
    goal = (payload.get("goal") or "Increase repeat sales safely").strip()
    db = get_db()
    uid = g.current_user["id"]
    offs, engine = generate_promotional_offers(_user_context(db, uid), goal)
    db.execute("DELETE FROM promotional_offers WHERE user_id = ?", (uid,))
    db.executemany(
        """
        INSERT INTO promotional_offers (
            user_id, offer_type, headline, offer_details, discount_value,
            margin_protection_note, why_it_works, validity_suggestion
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [(uid, o["offer_type"], o["headline"], o["offer_details"], o["discount_value"], o["margin_protection_note"], o["why_it_works"], o["validity_suggestion"]) for o in offs],
    )
    db.commit()
    return jsonify({"ok": True, "engine": engine, "offers": offs})


@bp.route("/api/generate-audit", methods=["POST"])
@login_required
def api_generate_audit():
    db = get_db()
    uid = g.current_user["id"]
    audit, engine = generate_audit_recommendations(_user_context(db, uid))
    db.execute(
        """
        INSERT INTO ai_recommendations (
            user_id, performance_summary, weaknesses_json, content_improvements_json,
            audience_improvements_json, promo_improvements_json, next_actions_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            uid, audit["performance_summary"], json.dumps(audit["weaknesses"]),
            json.dumps(audit["content_improvements"]), json.dumps(audit["audience_improvements"]),
            json.dumps(audit["promo_improvements"]), json.dumps(audit["next_actions"]),
        ),
    )
    db.commit()
    return jsonify({"ok": True, "engine": engine, "audit": audit})


@bp.route("/api/doctor-chat", methods=["POST"])
@login_required
def api_doctor_chat():
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Question is required."}), 400
    db = get_db()
    uid = g.current_user["id"]
    hist = [dict(r) for r in db.execute("SELECT role, message FROM chat_history WHERE user_id = ? ORDER BY id DESC LIMIT 8", (uid,)).fetchall()][::-1]
    reply, engine = generate_doctor_reply(_user_context(db, uid), hist, question)
    db.executemany(
        "INSERT INTO chat_history (user_id, role, message) VALUES (?, ?, ?)",
        [(uid, "user", question), (uid, "assistant", reply)],
    )
    db.commit()
    return jsonify({"ok": True, "engine": engine, "reply": reply})


@bp.route("/health")
def health():
    return jsonify({"status": "ok", "app": "MarketMate AI"})