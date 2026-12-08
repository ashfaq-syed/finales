"""Database layer with schema initialization, indexes, and rich demo dataset."""
from __future__ import annotations

import json
import os
import sqlite3
from flask import current_app, g
from werkzeug.security import generate_password_hash

_INITIALIZED_PATHS: set[str] = set()


def get_db() -> sqlite3.Connection:
    """Return a request-scoped SQLite connection with foreign keys enabled."""
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        ensure_db_initialized(db_path)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_db(error=None) -> None:
    """Close request-scoped DB connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def ensure_db_initialized(db_path: str) -> None:
    """Idempotently initialize tables and indexes once per database path."""
    if db_path in _INITIALIZED_PATHS and os.path.exists(db_path):
        return

    parent = os.path.dirname(db_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS business_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            business_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            location TEXT NOT NULL DEFAULT '',
            currency TEXT NOT NULL DEFAULT '₹',
            target_audience TEXT NOT NULL DEFAULT '',
            marketing_goals TEXT NOT NULL DEFAULT '',
            preferred_platforms TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL DEFAULT 0,
            cost_price REAL,
            category_tag TEXT NOT NULL DEFAULT 'General',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS generated_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            platform TEXT NOT NULL,
            content_type TEXT NOT NULL,
            tone TEXT NOT NULL,
            language_style TEXT NOT NULL,
            instagram_caption TEXT NOT NULL DEFAULT '',
            facebook_post TEXT NOT NULL DEFAULT '',
            ad_copy TEXT NOT NULL DEFAULT '',
            product_description TEXT NOT NULL DEFAULT '',
            hashtags TEXT NOT NULL DEFAULT '',
            whatsapp_promo TEXT NOT NULL DEFAULT '',
            cta_suggestions TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            campaign_name TEXT NOT NULL,
            objective TEXT NOT NULL,
            target_audience TEXT NOT NULL,
            platform TEXT NOT NULL,
            duration_days INTEGER NOT NULL DEFAULT 7,
            content_strategy TEXT NOT NULL DEFAULT '',
            promotional_strategy TEXT NOT NULL DEFAULT '',
            suggested_budget REAL NOT NULL DEFAULT 0,
            expected_kpis_json TEXT NOT NULL DEFAULT '{}',
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS customer_segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            segment_name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            demographics_interests TEXT NOT NULL DEFAULT '',
            pain_points_needs TEXT NOT NULL DEFAULT '',
            recommended_message TEXT NOT NULL DEFAULT '',
            best_platform TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS promotional_offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            offer_type TEXT NOT NULL,
            headline TEXT NOT NULL,
            offer_details TEXT NOT NULL DEFAULT '',
            discount_value TEXT NOT NULL DEFAULT '',
            margin_protection_note TEXT NOT NULL DEFAULT '',
            why_it_works TEXT NOT NULL DEFAULT '',
            validity_suggestion TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS campaign_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            campaign_id INTEGER,
            impressions INTEGER NOT NULL DEFAULT 0,
            clicks INTEGER NOT NULL DEFAULT 0,
            engagement INTEGER NOT NULL DEFAULT 0,
            conversions INTEGER NOT NULL DEFAULT 0,
            spend REAL NOT NULL DEFAULT 0,
            revenue_generated REAL NOT NULL DEFAULT 0,
            recorded_date TEXT NOT NULL DEFAULT (date('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS ai_recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            performance_summary TEXT NOT NULL DEFAULT '',
            weaknesses_json TEXT NOT NULL DEFAULT '[]',
            content_improvements_json TEXT NOT NULL DEFAULT '[]',
            audience_improvements_json TEXT NOT NULL DEFAULT '[]',
            promo_improvements_json TEXT NOT NULL DEFAULT '[]',
            next_actions_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_products_user ON products(user_id);
        CREATE INDEX IF NOT EXISTS idx_campaigns_user ON campaigns(user_id);
        CREATE INDEX IF NOT EXISTS idx_metrics_user_date ON campaign_metrics(user_id, recorded_date);
        CREATE INDEX IF NOT EXISTS idx_content_user ON generated_content(user_id);
        """
    )
    conn.commit()
    conn.close()
    _INITIALIZED_PATHS.add(db_path)


def seed_demo_workspace(db: sqlite3.Connection, user_id: int | None = None) -> int:
    """Populate a complete small-business workspace so judges can test all 7 modules immediately."""
    if user_id is None:
        demo_email = "demo@marketmate.ai"
        existing = db.execute("SELECT id FROM users WHERE email = ?", (demo_email,)).fetchone()
        if existing:
            user_id = existing["id"]
        else:
            cur = db.execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                ("Ananya Rao", demo_email, generate_password_hash("JudgeDemo#2026")),
            )
            user_id = cur.lastrowid

    has_profile = db.execute("SELECT id FROM business_profiles WHERE user_id = ?", (user_id,)).fetchone()
    if has_profile:
        return user_id

    db.execute(
        """
        INSERT INTO business_profiles (
            user_id, business_name, category, description, location, currency,
            target_audience, marketing_goals, preferred_platforms
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            "Spice & Crust Artisanal Café",
            "Café & Bakery",
            "Small-batch sourdough bakery, Chikmagalur pour-over coffee, and spiced focaccia melts baked fresh every morning.",
            "Indiranagar, Bengaluru",
            "₹",
            "Remote workers, startup teams, young professionals, and weekend foodies within 4 km.",
            "Increase weekday morning coffee + breakfast footfall and grow repeat WhatsApp pre-orders.",
            "Instagram, WhatsApp Business, Google Business",
        ),
    )

    products = [
        ("Cardamom Cortado & Sourdough Toast", "Double-shot specialty espresso with house cardamom milk and toasted country sourdough.", 280.0, 75.0, "Morning Combo"),
        ("Peri-Peri Chicken Focaccia Melt", "Warm rosemary focaccia stacked with roasted peri-peri chicken, cheddar, and herb aioli.", 360.0, 115.0, "Savory"),
        ("Cold Brew Concentrate Bottle (250ml)", "18-hour steep Chikmagalur cold brew bottled for home or office refrigerators.", 420.0, 120.0, "Take-Home"),
        ("Jaggery Basque Cheesecake Slice", "Caramelized crust cheesecake sweetened with organic palm jaggery.", 260.0, 82.0, "Dessert"),
    ]
    db.executemany(
        "INSERT INTO products (user_id, name, description, price, cost_price, category_tag) VALUES (?, ?, ?, ?, ?, ?)",
        [(user_id, *p) for p in products],
    )

    c1 = db.execute(
        """
        INSERT INTO campaigns (
            user_id, campaign_name, objective, target_audience, platform, duration_days,
            content_strategy, promotional_strategy, suggested_budget, expected_kpis_json, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            "9 AM Indiranagar Workday Fuel Sprint",
            "Drive weekday morning walk-ins and coffee + sourdough orders between 8:30 AM and 11:00 AM.",
            "Bengaluru remote workers & café regulars on Instagram Reels and WhatsApp broadcast.",
            "Instagram & WhatsApp",
            14,
            "Daily 15-second pour-over and crumb-shot Reels paired with morning WhatsApp status drops.",
            "Free extra espresso shot or sourdough butter upgrade on weekday combos before 10:30 AM.",
            4500.0,
            json.dumps({
                "estimated_reach": "14,000 - 22,000",
                "estimated_clicks": "420 - 780",
                "estimated_conversions": "65 - 110 orders",
            }),
            "Active",
        ),
    ).lastrowid

    c2 = db.execute(
        """
        INSERT INTO campaigns (
            user_id, campaign_name, objective, target_audience, platform, duration_days,
            content_strategy, promotional_strategy, suggested_budget, expected_kpis_json, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            "Weekend Cold Brew Take-Home Bundle",
            "Boost high-margin take-home bottle sales every Friday-Sunday.",
            "Home brewers & apartment communities within 5 km.",
            "WhatsApp & Instagram Stories",
            10,
            "Story polls + recipe reels showing 30-second iced tonic and Vietnamese coffee at home.",
            "Buy 2 Cold Brew Bottles, get 1 Jaggery Cheesecake slice free.",
            3000.0,
            json.dumps({
                "estimated_reach": "9,500 - 15,000",
                "estimated_clicks": "310 - 540",
                "estimated_conversions": "45 - 80 bundles",
            }),
            "Active",
        ),
    ).lastrowid

    metrics_rows = [
        (user_id, c1, 4200, 195, 340, 28, 1200.0, 8960.0, "2026-12-01"),
        (user_id, c1, 5100, 248, 420, 36, 1450.0, 11880.0, "2026-12-03"),
        (user_id, c2, 3800, 182, 295, 24, 980.0, 10080.0, "2026-12-05"),
        (user_id, c1, 6400, 312, 530, 47, 1750.0, 15980.0, "2026-12-07"),
    ]
    db.executemany(
        """
        INSERT INTO campaign_metrics (
            user_id, campaign_id, impressions, clicks, engagement, conversions,
            spend, revenue_generated, recorded_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        metrics_rows,
    )

    segments = [
        (
            user_id,
            "Morning Remote Workers",
            "Freelancers, designers, and founders looking for quiet seating, fast Wi-Fi, and reliable morning caffeine.",
            "Ages 24–38, within 3 km, active 8 AM–12 PM on weekdays.",
            "Need energizing breakfast without heavy oily food or slow table service.",
            "Skip the desk rush—fresh sourdough + Cardamom Cortado ready in 7 mins.",
            "Instagram Reels & Google Business",
        ),
        (
            user_id,
            "Office Lunch Squads",
            "Small startup teams ordering hearty savory melts together around 1 PM.",
            "Ages 23–35, corporate & coworking hubs nearby.",
            "Want filling, flavorful lunch combos with predictable delivery timing.",
            "Team Lunch Box: 4 Focaccia Melts + 4 Cold Brews delivered warm at 12:45 PM.",
            "WhatsApp Business Broadcast",
        ),
        (
            user_id,
            "Weekend Dessert & Coffee Explorers",
            "Couples and friends discovering artisanal cafés for Saturday/Sunday treats.",
            "Ages 21–42, foodies following Bengaluru café guides.",
            "Seek photogenic, unique local flavors like palm-jaggery cheesecake.",
            "Baked at dawn, gone by dusk—reserve your Jaggery Basque Cheesecake slice.",
            "Instagram Stories & Carousel",
        ),
    ]
    db.executemany(
        """
        INSERT INTO customer_segments (
            user_id, segment_name, description, demographics_interests,
            pain_points_needs, recommended_message, best_platform
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        segments,
    )

    offers = [
        (
            user_id,
            "Value-Add Morning Upgrade",
            "Free Extra Espresso Shot Before 10:30 AM",
            "Order any Cardamom Cortado & Sourdough Toast on weekdays before 10:30 AM and get an extra shot or house berry compote free.",
            "₹60 value add-on (₹12 actual cost)",
            "Protects 73% gross margin while avoiding flat percentage discounting.",
            "Creates daily morning urgency without cheapening brand perception.",
            "Mon–Fri, 8:00 AM – 10:30 AM",
        ),
        (
            user_id,
            "High-Margin Bundle",
            "Weekend Cold Brew Duo + Free Cheesecake Slice",
            "Buy 2 Cold Brew Concentrate Bottles (250ml) for ₹840 and receive 1 Jaggery Basque Cheesecake Slice free.",
            "Save ₹260 on bundle",
            "Blended COGS is ₹322 on ₹840 revenue = 61.6% net margin.",
            "Increases average order value (AOV) from ₹320 to ₹840.",
            "Fri–Sun only",
        ),
    ]
    db.executemany(
        """
        INSERT INTO promotional_offers (
            user_id, offer_type, headline, offer_details, discount_value,
            margin_protection_note, why_it_works, validity_suggestion
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        offers,
    )

    db.execute(
        """
        INSERT INTO ai_recommendations (
            user_id, performance_summary, weaknesses_json, content_improvements_json,
            audience_improvements_json, promo_improvements_json, next_actions_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            "Strong 8.7x blended ROAS (₹46,900 revenue on ₹5,380 ad spend) with a healthy 4.8% CTR across 19,500 impressions.",
            json.dumps([
                "Weekday afternoon engagement drops between 3 PM and 6 PM.",
                "Take-home Cold Brew campaign has lower click volume than morning combo ads.",
            ]),
            json.dumps([
                "Add price + preparation time hooks in the first 2 seconds of Reels.",
                "Turn customer WhatsApp reviews into 3-slide Instagram proof carousels.",
            ]),
            json.dumps([
                "Retarget video viewers (>50% watch time) within a 3 km radius.",
                "Create a dedicated coworking-space pass segment for weekday regulars.",
            ]),
            json.dumps([
                "Introduce a 5-visit digital punch card via WhatsApp to lift repeat frequency.",
                "Pair slow-moving afternoon desserts with iced coffee bundles.",
            ]),
            json.dumps([
                "Launch a 4 PM 'Coffee + Cheesecake Break' WhatsApp broadcast to repeat buyers.",
                "Shift 20% of weekend ad spend toward the Cold Brew Duo bundle.",
                "Pin top-performing morning combo Reel with direct WhatsApp order CTA.",
            ]),
        ),
    )

    db.executemany(
        "INSERT INTO chat_history (user_id, role, message) VALUES (?, ?, ?)",
        [
            (user_id, "user", "How can I bring more weekday morning customers without heavy discounts?"),
            (
                user_id,
                "assistant",
                "Use a high-perceived-value add-on instead of a price cut: offer a free extra espresso shot or house fruit compote on your Cardamom Cortado & Sourdough Toast before 10:30 AM. Your ingredient cost stays around ₹12 while customers feel they get a ₹60 bonus.",
            ),
        ],
    )

    db.commit()
    return user_id