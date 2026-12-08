"""WCAG 2.1 AA compliant HTML templates for MarketMate AI."""

BASE_CSS = """
:root {
  --sidebar-bg: #08201D; --sidebar-active: #113D37; --sidebar-text: #E2E8F0;
  --accent: #10B981; --primary: #047857; --primary-hover: #065F46;
  --canvas-bg: #F8FAFC; --card-bg: #FFFFFF; --border: #CBD5E1;
  --text-main: #0F172A; --text-muted: #475569;
  --live-bg: #DCFCE7; --live-text: #14532D; --warn-bg: #FEF3C7; --warn-text: #78350F;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Inter', system-ui, -apple-system, sans-serif; background: var(--canvas-bg); color: var(--text-main); font-size: 0.9rem; line-height: 1.55; }
h1, h2, h3, h4 { font-family: 'Plus Jakarta Sans', 'Inter', sans-serif; letter-spacing: -0.015em; color: var(--text-main); }
:focus-visible { outline: 3px solid #2563EB; outline-offset: 2px; }
.skip-link { position: absolute; left: -9999px; top: auto; width: 1px; height: 1px; overflow: hidden; }
.skip-link:focus { position: fixed; left: 1rem; top: 1rem; width: auto; height: auto; padding: 0.6rem 1rem; background: #0F172A; color: #fff; border-radius: 8px; z-index: 200; font-weight: 600; }
.tabular-nums { font-variant-numeric: tabular-nums; }
.app-shell { display: flex; min-height: 100vh; }
.sidebar { width: 256px; background: var(--sidebar-bg); color: var(--sidebar-text); display: flex; flex-direction: column; position: fixed; top: 0; bottom: 0; left: 0; z-index: 40; }
.sidebar-brand { padding: 1.15rem 1.2rem; display: flex; align-items: center; gap: 0.65rem; border-bottom: 1px solid rgba(255,255,255,0.12); color: #fff; font-weight: 700; font-size: 1.05rem; text-decoration: none; }
.brand-mark { width: 32px; height: 32px; border-radius: 8px; background: var(--accent); display: grid; place-items: center; color: #052E16; font-weight: 800; }
.sidebar-nav { padding: 0.75rem; display: flex; flex-direction: column; gap: 0.25rem; flex: 1; overflow-y: auto; }
.nav-item { display: flex; align-items: center; gap: 0.65rem; padding: 0.58rem 0.78rem; border-radius: 8px; color: var(--sidebar-text); text-decoration: none; font-weight: 500; }
.nav-item:hover { background: rgba(255,255,255,0.1); color: #fff; }
.nav-item.active { background: var(--sidebar-active); color: #fff; border-left: 4px solid var(--accent); font-weight: 600; }
.sidebar-footer { padding: 0.9rem 1rem; border-top: 1px solid rgba(255,255,255,0.12); font-size: 0.8rem; color: #CBD5E1; }
.main-area { flex: 1; margin-left: 256px; min-width: 0; }
.topbar { position: sticky; top: 0; z-index: 30; background: #FFFFFF; border-bottom: 1px solid var(--border); padding: 0.85rem 1.5rem; display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
.page-title { font-size: 1.4rem; font-weight: 700; }
.content-container { padding: 1.5rem; max-width: 1280px; margin: 0 auto; }
.card { background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px; box-shadow: 0 1px 3px rgba(15,23,42,0.05); padding: 1.25rem; }
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
.grid-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }
.kpi-value { font-size: 1.65rem; font-weight: 800; margin: 0.25rem 0; color: var(--text-main); }
.kpi-label { font-size: 0.76rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; }
.badge { display: inline-flex; align-items: center; padding: 0.22rem 0.6rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }
.badge-live { background: var(--live-bg); color: var(--live-text); }
.badge-warn { background: var(--warn-bg); color: var(--warn-text); }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 0.4rem; padding: 0.54rem 0.98rem; border-radius: 8px; font-weight: 600; font-size: 0.85rem; border: 1px solid transparent; cursor: pointer; text-decoration: none; }
.btn-primary { background: var(--primary); color: #fff; }
.btn-primary:hover { background: var(--primary-hover); }
.btn-outline { background: #fff; border-color: var(--border); color: var(--text-main); }
.btn-outline:hover { background: #F1F5F9; }
.btn-sm { padding: 0.38rem 0.72rem; font-size: 0.8rem; }
.form-group { margin-bottom: 0.9rem; }
.form-label { display: block; font-weight: 600; font-size: 0.82rem; margin-bottom: 0.32rem; color: var(--text-main); }
.form-control { width: 100%; padding: 0.55rem 0.75rem; border: 1px solid #94A3B8; border-radius: 8px; font-size: 0.88rem; background: #fff; color: var(--text-main); }
textarea.form-control { min-height: 82px; resize: vertical; }
table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
th, td { padding: 0.65rem 0.75rem; border-bottom: 1px solid var(--border); text-align: left; }
th { background: #F1F5F9; color: var(--text-main); font-size: 0.76rem; text-transform: uppercase; font-weight: 700; }
.alert { padding: 0.75rem 1rem; border-radius: 8px; margin-bottom: 1rem; font-weight: 500; }
.alert-error { background: #FEE2E2; color: #7F1D1D; border: 1px solid #FCA5A5; }
.alert-success { background: #DCFCE7; color: #14532D; border: 1px solid #86EFAC; }
.toast-container { position: fixed; bottom: 1.2rem; right: 1.2rem; z-index: 100; display: flex; flex-direction: column; gap: 0.5rem; }
.toast { background: #0F172A; color: #fff; padding: 0.65rem 1rem; border-radius: 8px; font-size: 0.84rem; }
.toast.error { background: #991B1B; }
.auth-wrap { min-height: 100vh; display: grid; place-items: center; padding: 1.5rem; }
.auth-card { width: 100%; max-width: 440px; }
.mobile-btn { display: none; }
@media (max-width: 960px) { .grid-4 { grid-template-columns: repeat(2, 1fr); } .grid-3 { grid-template-columns: 1fr; } }
@media (max-width: 768px) {
  .sidebar { transform: translateX(-100%); transition: transform 0.2s; }
  .sidebar.open { transform: translateX(0); }
  .main-area { margin-left: 0; }
  .mobile-btn { display: inline-flex; }
  .grid-2, .grid-4 { grid-template-columns: 1fr; }
}
"""

SHARED_JS = """
const CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]')?.content || "";
function showToast(msg, isError = false) {
  let c = document.getElementById("toastContainer");
  if (!c) { c = document.createElement("div"); c.id = "toastContainer"; c.className = "toast-container"; c.setAttribute("role", "status"); c.setAttribute("aria-live", "polite"); document.body.appendChild(c); }
  const d = document.createElement("div"); d.className = "toast" + (isError ? " error" : ""); d.textContent = msg;
  c.appendChild(d); setTimeout(() => d.remove(), 3200);
}
async function copyText(text) {
  try { await navigator.clipboard.writeText(text); } catch {
    const t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select(); document.execCommand("copy"); t.remove();
  }
  showToast("Copied to clipboard!");
}
async function apiRequest(url, options = {}) {
  const headers = { "Content-Type": "application/json", "X-CSRF-Token": CSRF_TOKEN, ...(options.headers || {}) };
  const res = await fetch(url, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}
function setLoading(btn, on, text = "Working...") {
  if (!btn) return;
  if (on) { btn.dataset.orig = btn.innerHTML; btn.disabled = true; btn.setAttribute("aria-busy", "true"); btn.textContent = text; }
  else { btn.disabled = false; btn.removeAttribute("aria-busy"); if (btn.dataset.orig) btn.innerHTML = btn.dataset.orig; }
}
document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) window.lucide.createIcons();
  const mobileBtn = document.getElementById("mobileBtn");
  const sidebar = document.getElementById("sidebar");
  mobileBtn?.addEventListener("click", () => {
    const open = sidebar?.classList.toggle("open");
    mobileBtn.setAttribute("aria-expanded", open ? "true" : "false");
  });
  document.getElementById("seedDemoBtn")?.addEventListener("click", async (e) => {
    setLoading(e.currentTarget, true, "Loading...");
    try { await apiRequest("/api/seed-demo", { method: "POST" }); showToast("Sample Café data loaded!"); location.reload(); }
    catch (err) { showToast(err.message, true); setLoading(e.currentTarget, false); }
  });
});
"""

APP_SHELL_TPL = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="csrf-token" content="{{ csrf_token }}" />
  <title>{{ page_title }} — MarketMate AI</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />
  <style>{{ base_css }}</style>
  <script src="https://unpkg.com/lucide@latest"></script>
</head>
<body>
<a href="#main-content" class="skip-link">Skip to main content</a>
<div class="app-shell">
  <aside id="sidebar" class="sidebar" aria-label="Primary Sidebar">
    <a href="/dashboard" class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true">M</span>
      <span>MarketMate AI</span>
    </a>
    <nav class="sidebar-nav" aria-label="Platform Modules">
      {% set links = [
        ('/dashboard', 'layout-dashboard', '1. Overview Dashboard', 'dashboard'),
        ('/profile', 'store', '2. Business & Catalog', 'profile'),
        ('/content-studio', 'pen-tool', '3. AI Content Studio', 'content'),
        ('/campaigns', 'megaphone', '4. Campaign Planner', 'campaigns'),
        ('/segments', 'users', '5. Customer Segments', 'segments'),
        ('/offers', 'tag', '6. Promo Offers', 'offers'),
        ('/analytics', 'bar-chart-3', '7. Performance Analytics', 'analytics'),
        ('/recommendations', 'clipboard-check', '8. AI Improvement Audit', 'audit'),
        ('/ai-doctor', 'stethoscope', '9. AI Marketing Doctor', 'doctor'),
        ('/business-model', 'briefcase', '10. Business & Revenue Model', 'model')
      ] %}
      {% for href, icon, label, key in links %}
        <a href="{{ href }}" class="nav-item {% if active_nav == key %}active{% endif %}" {% if active_nav == key %}aria-current="page"{% endif %}>
          <i data-lucide="{{ icon }}" aria-hidden="true"></i>
          <span>{{ label }}</span>
        </a>
      {% endfor %}
    </nav>
    <div class="sidebar-footer">
      <div style="color:#fff;font-weight:600;">{{ g.current_user.full_name }}</div>
      <div style="margin-bottom:0.5rem;">{{ g.current_user.email }}</div>
      <a href="/logout" class="btn btn-outline btn-sm" style="width:100%;">Sign Out</a>
    </div>
  </aside>
  <div class="main-area">
    <header class="topbar">
      <div style="display:flex;align-items:center;gap:0.7rem;">
        <button id="mobileBtn" class="btn btn-outline btn-sm mobile-btn" type="button" aria-label="Toggle navigation menu" aria-expanded="false" aria-controls="sidebar">
          <i data-lucide="menu" aria-hidden="true"></i>
        </button>
        <div>
          <h1 class="page-title">{{ page_title }}</h1>
          <div style="font-size:0.8rem;color:var(--text-muted);">Active Shop: <strong>{{ g.business_profile.business_name if g.business_profile else 'Not Configured Yet' }}</strong></div>
        </div>
      </div>
      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
        <button id="seedDemoBtn" class="btn btn-outline btn-sm" type="button">Load Sample Café Data</button>
        <a href="/content-studio" class="btn btn-primary btn-sm">Generate AI Copy</a>
      </div>
    </header>
    <main id="main-content" class="content-container" tabindex="-1">
      {% with messages = get_flashed_messages(with_categories=true) %}
        {% for cat, msg in messages %}
          <div class="alert {{ 'alert-error' if cat == 'error' else 'alert-success' }}" role="alert">{{ msg }}</div>
        {% endfor %}
      {% endwith %}
      {{ body_html | safe }}
    </main>
  </div>
</div>
<script>{{ shared_js }}</script>
{{ extra_js | safe }}
</body></html>"""