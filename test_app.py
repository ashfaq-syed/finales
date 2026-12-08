"""Comprehensive automated test suite for MarketMate AI."""
import pytest
from app import create_app


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_marketmate.db"
    app = create_app({
        "TESTING": True,
        "DATABASE_PATH": str(db_file),
        "GEMINI_API_KEY": "",  # Uses deterministic fallback for fast offline CI
        "SECRET_KEY": "test-secret-key",
    })
    with app.test_client() as c:
        yield c


def test_health_and_landing_accessibility(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"

    landing = client.get("/")
    html = landing.get_data(as_text=True)
    assert landing.status_code == 200
    assert 'class="skip-link"' in html
    assert "<main" in html
    assert landing.headers["X-Content-Type-Options"] == "nosniff"


def test_demo_login_and_all_7_core_pages(client):
    res = client.post("/demo-login", follow_redirects=True)
    assert res.status_code == 200
    assert "Spice &amp; Crust Artisanal Café" in res.get_data(as_text=True)

    routes = [
        "/dashboard",
        "/profile",
        "/content-studio",
        "/campaigns",
        "/segments",
        "/offers",
        "/analytics",
        "/recommendations",
        "/ai-doctor",
        "/business-model",
    ]
    for route in routes:
        page = client.get(route)
        assert page.status_code == 200, f"Failed on {route}"


def test_business_model_covers_all_5_brief_requirements(client):
    client.post("/demo-login")
    html = client.get("/business-model").get_data(as_text=True)
    for expected in [
        "Target Customers",
        "Revenue &amp; Monetization Model",
        "How Small Businesses Benefit",
        "Expansion &amp; Scalability Roadmap",
        "Competitor Comparison Matrix",
    ]:
        assert expected in html


def test_ai_endpoints_end_to_end(client):
    client.post("/demo-login")

    r1 = client.post("/api/generate-content", json={"product_name": "Cardamom Cortado", "platform": "Instagram"})
    assert r1.status_code == 200
    assert "instagram_caption" in r1.get_json()["data"]

    r2 = client.post("/api/generate-campaign", json={"product_focus": "Cold Brew", "budget": 4000, "duration_days": 10})
    assert r2.status_code == 200
    assert "campaign_name" in r2.get_json()["data"]

    r3 = client.post("/api/generate-segments")
    assert r3.status_code == 200
    assert len(r3.get_json()["segments"]) == 4

    r4 = client.post("/api/generate-offers", json={"goal": "Increase weekend AOV"})
    assert r4.status_code == 200
    assert len(r4.get_json()["offers"]) >= 4

    r5 = client.post("/api/generate-audit")
    assert r5.status_code == 200
    assert "next_actions" in r5.get_json()["audit"]

    r6 = client.post("/api/doctor-chat", json={"question": "How can I lift weekday orders?"})
    assert r6.status_code == 200
    assert len(r6.get_json()["reply"]) > 20