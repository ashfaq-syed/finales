# MarketMate AI — Smart Marketing Assistant for Small Businesses

MarketMate AI is an AI-powered marketing platform built for cafés, local shops, restaurants, and home-based businesses.

## Core Features Implemented
1. **Business & Product Catalog Profile** (`/profile`): Store business details, target audience, product pricing, and unit costs.
2. **AI Content & Caption Studio** (`/content-studio`): Generate 7 formats (Instagram, Facebook, Paid Ads, WhatsApp Promo, Product Description, Hashtags, and 3 CTAs) powered by Gemini 2.5 Flash.
3. **AI Campaign Planner** (`/campaigns`): Create multi-day local campaigns with content strategies, promo hooks, and KPI estimates.
4. **Customer Segmentation Dashboard** (`/segments`): Automatically discover 4 buyer personas with pain points and messaging hooks.
5. **Margin-Safe Promotional Offers** (`/offers`): Generate bundles, loyalty rewards, and value-add bonuses that protect gross profit.
6. **Marketing Performance Analytics** (`/analytics`): Track impressions, clicks, conversions, spend, and revenue with interactive Chart.js graphs.
7. **AI Improvement Audit & Marketing Doctor** (`/recommendations`, `/ai-doctor`): Diagnose funnel bottlenecks and chat with an AI advisor trained on your business catalog.
8. **Business & Revenue Strategy** (`/business-model`): Covers target ICP, SaaS monetization tiers, SMB ROI, competitor matrix, and scaling roadmap.

## Run Locally & Run Tests
```bash
pip install -r requirements.txt
pytest -v
python api/index.py