"""Gemini AI integration with structured Pydantic schemas and resilient fallback."""
from __future__ import annotations

from typing import Any
from flask import current_app
from google import genai
from google.genai import types
from pydantic import BaseModel, Field


class ContentStudioOutput(BaseModel):
    instagram_caption: str
    facebook_post: str
    ad_copy: str
    product_description: str
    hashtags: str
    whatsapp_promo: str
    cta_suggestions: list[str] = Field(..., min_length=3, max_length=3)


class CampaignPlanOutput(BaseModel):
    campaign_name: str
    objective: str
    target_audience: str
    content_strategy: str
    promotional_strategy: str
    suggested_budget: float
    estimated_reach: str
    estimated_clicks: str
    estimated_conversions: str


class BuyerPersona(BaseModel):
    segment_name: str
    description: str
    demographics_interests: str
    pain_points_needs: str
    recommended_message: str
    best_platform: str


class SegmentsOutput(BaseModel):
    segments: list[BuyerPersona] = Field(..., min_length=4, max_length=4)


class PromoOfferItem(BaseModel):
    offer_type: str
    headline: str
    offer_details: str
    discount_value: str
    margin_protection_note: str
    why_it_works: str
    validity_suggestion: str


class OffersOutput(BaseModel):
    offers: list[PromoOfferItem] = Field(..., min_length=4, max_length=6)


class RecommendationsOutput(BaseModel):
    performance_summary: str
    weaknesses: list[str]
    content_improvements: list[str]
    audience_improvements: list[str]
    promo_improvements: list[str]
    next_actions: list[str] = Field(..., min_length=3, max_length=5)


def format_business_context(
    profile: dict | None,
    products: list[dict],
    campaigns: list[dict] | None = None,
    metrics: list[dict] | None = None,
) -> str:
    """Serialize business profile, catalog, campaigns, and metrics into compact prompt context."""
    if not profile:
        return "Business Profile: Local Small Business (General Retail/Services)."
    cur = profile.get("currency", "₹")
    lines = [
        f"Business Name: {profile.get('business_name', '')}",
        f"Category: {profile.get('category', '')}",
        f"Location: {profile.get('location', '')}",
        f"Description: {profile.get('description', '')}",
        f"Target Audience: {profile.get('target_audience', '')}",
        f"Marketing Goals: {profile.get('marketing_goals', '')}",
        f"Preferred Platforms: {profile.get('preferred_platforms', '')}",
    ]
    if products:
        lines.append(
            "Catalog:\n"
            + "\n".join(
                f"- {p['name']} ({cur}{p['price']}, Cost {cur}{p['cost_price'] if p.get('cost_price') is not None else 'N/A'}): {p.get('description', '')}"
                for p in products[:10]
            )
        )
    if campaigns:
        lines.append(
            "Campaigns:\n"
            + "\n".join(
                f"- {c['campaign_name']} [{c['status']}] on {c['platform']} ({c['duration_days']}d, Budget {cur}{c['suggested_budget']})"
                for c in campaigns[:6]
            )
        )
    if metrics:
        lines.append(
            "Metrics:\n"
            + "\n".join(
                f"- Imp:{m['impressions']} Clicks:{m['clicks']} Conv:{m['conversions']} Spend:{cur}{m['spend']} Rev:{cur}{m['revenue_generated']}"
                for m in metrics[:8]
            )
        )
    return "\n".join(lines)


def _call_gemini_structured(system_instruction: str, prompt: str, schema_cls: type) -> dict[str, Any] | None:
    api_key = current_app.config.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=schema_cls,
                temperature=0.7,
            ),
        )
        return schema_cls.model_validate_json(resp.text or "").model_dump()
    except Exception:
        return None


def generate_marketing_content(
    context: str,
    product_name: str,
    platform: str,
    content_type: str,
    tone: str,
    language_style: str,
) -> tuple[dict[str, Any], str]:
    """Generate 7-format copy via Gemini or smart local template fallback."""
    sys_msg = (
        "You are MarketMate AI, an expert small-business marketing copywriter. "
        "Create authentic, high-converting local marketing copy grounded strictly in the business context."
    )
    prompt = (
        f"{context}\n\nGenerate marketing content for:\n"
        f"Product/Service: {product_name}\nPlatform: {platform}\n"
        f"Format: {content_type}\nTone: {tone}\nLanguage Style: {language_style}"
    )
    ai_res = _call_gemini_structured(sys_msg, prompt, ContentStudioOutput)
    if ai_res:
        return ai_res, "gemini"

    fallback = {
        "instagram_caption": (
            f"Freshly crafted just for you! Meet {product_name} — made with care for our local community. "
            f"Drop by today or DM us to reserve yours before today's batch sells out! ✨"
        ),
        "facebook_post": (
            f"Looking for something special this week? Try our {product_name}! "
            f"Loved by local regulars for quality, freshness, and honest value. Visit us in-store or message us directly to order."
        ),
        "ad_copy": (
            f"Upgrade your day with {product_name}. Local favorite, fresh daily, fast pickup & delivery. Tap below to claim today's offer!"
        ),
        "product_description": (
            f"{product_name} is thoughtfully prepared using quality ingredients and small-batch attention to detail—designed to delight everyday customers."
        ),
        "hashtags": "#SupportLocal #SmallBusinessLove #LocalFavorites #FreshDaily #ShopLocal #MarketMateAI",
        "whatsapp_promo": (
            f"Hey! 👋 Fresh batch of *{product_name}* is ready today! Reply *ORDER* to reserve yours for quick pickup or doorstep delivery."
        ),
        "cta_suggestions": [
            f"Order {product_name} on WhatsApp Now",
            "Visit Us Today & Claim Your Bonus",
            "Tap to Reserve Limited Daily Batch",
        ],
    }
    return fallback, "smart-fallback"


def generate_campaign_plan(
    context: str,
    product_focus: str,
    objective: str,
    platform: str,
    duration_days: int,
    budget: float,
) -> tuple[dict[str, Any], str]:
    sys_msg = "You are a small-business growth strategist creating realistic, high-ROI local marketing campaigns."
    prompt = (
        f"{context}\n\nDesign a {duration_days}-day campaign for '{product_focus}' on {platform}. "
        f"Objective: {objective}. Budget: {budget}."
    )
    ai_res = _call_gemini_structured(sys_msg, prompt, CampaignPlanOutput)
    if ai_res:
        return ai_res, "gemini"

    est_reach_low = max(1500, int(budget * 3.2))
    est_reach_high = max(3000, int(budget * 5.0))
    fallback = {
        "campaign_name": f"{duration_days}-Day {product_focus} Local Growth Sprint",
        "objective": objective or f"Drive local inquiries and repeat orders for {product_focus}",
        "target_audience": "Local buyers within 5 km + past WhatsApp & Instagram engagers",
        "content_strategy": f"Publish 3 short-form reels/posts per week highlighting {product_focus} behind-the-scenes, customer proof, and daily availability on {platform}.",
        "promotional_strategy": f"Offer a low-cost value add-on or first-order bundle on {product_focus} to lift conversion without eroding gross margin.",
        "suggested_budget": budget,
        "estimated_reach": f"{est_reach_low:,} - {est_reach_high:,}",
        "estimated_clicks": f"{max(60, int(est_reach_low * 0.035)):,} - {max(140, int(est_reach_high * 0.045)):,}",
        "estimated_conversions": f"{max(12, int(budget / 85))} - {max(25, int(budget / 50))} orders",
    }
    return fallback, "smart-fallback"


def generate_customer_segments(context: str) -> tuple[list[dict[str, Any]], str]:
    sys_msg = "You are a customer research strategist identifying 4 distinct, actionable buyer personas for a small business."
    prompt = f"{context}\n\nIdentify 4 distinct customer segments with demographics, pain points, messaging, and best platform."
    ai_res = _call_gemini_structured(sys_msg, prompt, SegmentsOutput)
    if ai_res and ai_res.get("segments"):
        return ai_res["segments"], "gemini"

    fallback = [
        {
            "segment_name": "Busy Weekday Convenience Seekers",
            "description": "Local professionals and students wanting fast, reliable quality during workdays.",
            "demographics_interests": "Ages 22–38, within 3 km radius, mobile-first buyers.",
            "pain_points_needs": "Limited time; value quick ordering, predictable quality, and clear pricing.",
            "recommended_message": "Fast, fresh, and ready when you are—pre-order in 30 seconds.",
            "best_platform": "WhatsApp Business & Google Business",
        },
        {
            "segment_name": "Weekend Family & Group Buyers",
            "description": "Households and friend groups shopping or dining together on weekends.",
            "demographics_interests": "Ages 28–50, value combo packs and shared experiences.",
            "pain_points_needs": "Looking for crowd-pleasing value bundles without high delivery fees.",
            "recommended_message": "Make this weekend special with our curated family value combo.",
            "best_platform": "Instagram & Facebook",
        },
        {
            "segment_name": "Loyal Repeat Regulars",
            "description": "Existing happy customers who buy at least twice a month.",
            "demographics_interests": "All ages, high trust, responsive to VIP previews.",
            "pain_points_needs": "Appreciate recognition, early access to new items, and simple loyalty perks.",
            "recommended_message": "VIP Early Access: Our newest batch is live for regulars first!",
            "best_platform": "WhatsApp Broadcast List",
        },
        {
            "segment_name": "Value-Conscious First-Time Explorers",
            "description": "Nearby residents discovering local businesses through social proof and offers.",
            "demographics_interests": "Ages 20–40, follow local neighborhood pages and reviews.",
            "pain_points_needs": "Hesitant to try a new brand without a low-risk starter offer.",
            "recommended_message": "New in the neighborhood? Try our bestseller with a complimentary welcome add-on.",
            "best_platform": "Instagram Reels & Local Ads",
        },
    ]
    return fallback, "smart-fallback"


def generate_promotional_offers(context: str, goal: str) -> tuple[list[dict[str, Any]], str]:
    sys_msg = "You are a retail pricing & promotions specialist designing margin-safe offers for small businesses."
    prompt = f"{context}\n\nCreate 4 margin-protecting promotional offers tailored to goal: {goal}."
    ai_res = _call_gemini_structured(sys_msg, prompt, OffersOutput)
    if ai_res and ai_res.get("offers"):
        return ai_res["offers"], "gemini"

    fallback = [
        {
            "offer_type": "Value-Add Bonus",
            "headline": "Complimentary Signature Add-On on Orders Above ₹399",
            "offer_details": "Customers receive a high-perceived-value add-on item free when crossing the minimum basket threshold.",
            "discount_value": "Free Add-On (~₹60 value)",
            "margin_protection_note": "Ingredient/unit cost is under 15% of basket minimum, preserving >65% gross margin.",
            "why_it_works": "Lifts average order value without training customers to wait for price cuts.",
            "validity_suggestion": "Mon–Thu off-peak hours",
        },
        {
            "offer_type": "Bestseller Bundle",
            "headline": "Two-Item Duo Pack at 12% Bundle Savings",
            "offer_details": "Pair your flagship item with a high-margin companion product at a single combo price.",
            "discount_value": "12% Bundle Value",
            "margin_protection_note": "Higher combined ticket offsets single-order packaging and acquisition cost.",
            "why_it_works": "Introduces customers to a second SKU while accelerating inventory turnover.",
            "validity_suggestion": "All week, limited daily stock",
        },
        {
            "offer_type": "Repeat Loyalty Reward",
            "headline": "4th Order VIP Treat on WhatsApp",
            "offer_details": "Customers who complete 3 orders within 30 days unlock a free treat on their 4th visit.",
            "discount_value": "25% effective reward spread over 4 orders",
            "margin_protection_note": "Reward is funded only after 3 full-margin purchases are already banked.",
            "why_it_works": "Turns one-time trial buyers into habitual monthly regulars.",
            "validity_suggestion": "30-day rolling window",
        },
        {
            "offer_type": "Bring-a-Friend Referral",
            "headline": "Give ₹50, Get ₹50 Neighborhood Referral",
            "offer_details": "Existing customers share a WhatsApp referral code; both friends get ₹50 off their next bundle.",
            "discount_value": "₹50 credit each",
            "margin_protection_note": "Zero upfront ad spend—acquisition cost is paid strictly on completed sales.",
            "why_it_works": "Word-of-mouth trust converts 3x higher than cold local ads.",
            "validity_suggestion": "Ongoing evergreen campaign",
        },
    ]
    return fallback, "smart-fallback"


def generate_audit_recommendations(context: str) -> tuple[dict[str, Any], str]:
    sys_msg = "You are a data-driven marketing auditor analyzing campaign metrics to give concrete improvements."
    prompt = f"{context}\n\nAudit current marketing performance and provide weaknesses, content/audience/promo improvements, and 4 next actions."
    ai_res = _call_gemini_structured(sys_msg, prompt, RecommendationsOutput)
    if ai_res:
        return ai_res, "gemini"

    fallback = {
        "performance_summary": "Your campaigns show positive return on ad spend with strong initial click-through intent, with clear upside in repeat customer retention and off-peak conversion.",
        "weaknesses": [
            "Traffic drops during mid-week afternoon hours.",
            "Single-item orders limit average order value compared to bundle offers.",
        ],
        "content_improvements": [
            "Open every short video with the finished product + local neighborhood callout in the first 2 seconds.",
            "Add clear WhatsApp click-to-order links and pricing in captions.",
        ],
        "audience_improvements": [
            "Split local targeting into morning convenience buyers vs. weekend family bundles.",
            "Build a dedicated WhatsApp VIP broadcast list for past buyers.",
        ],
        "promo_improvements": [
            "Replace flat percentage discounts with minimum-basket add-on bonuses.",
            "Test a 30-day repeat loyalty perk to double purchase frequency.",
        ],
        "next_actions": [
            "Launch a 7-day WhatsApp VIP broadcast offer for existing customers.",
            "Bundle top-selling product with highest-margin add-on.",
            "Record 2 customer testimonial reels this week.",
            "Review CTR and conversion metrics every Sunday evening.",
        ],
    }
    return fallback, "smart-fallback"


def generate_doctor_reply(context: str, history: list[dict], question: str) -> tuple[str, str]:
    api_key = current_app.config.get("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            convo = "\n".join(f"{h['role'].upper()}: {h['message']}" for h in history[-6:])
            prompt = f"{context}\n\nRecent Conversation:\n{convo}\n\nOwner Question: {question}"
            resp = client.models.generate_content(
                model=current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash"),
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        "You are the AI Marketing Doctor for small businesses. Give concise, practical, "
                        "numbered advice tailored to the user's actual business profile, products, and metrics."
                    ),
                    temperature=0.65,
                ),
            )
            if resp.text:
                return resp.text.strip(), "gemini"
        except Exception:
            pass

    reply = (
        f"Based on your business profile, here is a 3-step action plan for '{question}':\n"
        "1. **Focus on your highest-margin flagship item**: Feature it in a 15-second Instagram Reel and WhatsApp status with clear pricing and pickup/delivery info.\n"
        "2. **Use a margin-safe bundle**: Pair your bestseller with a low-cost add-on rather than cutting prices.\n"
        "3. **Follow up within 24 hours**: Message past inquiries on WhatsApp with a friendly reminder and a limited-time bonus."
    )
    return reply, "smart-fallback"