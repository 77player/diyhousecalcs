import datetime
import json
import os
import re
import time
from pathlib import Path

from google import genai
from google.genai import types

DATA_FILE = Path("data/articles.json")
SUMMARY_FILE = Path("data/last_zh_summary.txt")

DIY_TOPICS = [
    {"category": "Concrete & Patio", "topic": "Bagged Concrete vs Ready-Mix Truck Delivery: Exact Break-Even Cubic Yards & Cost Math (2026)"},
    {"category": "Backup Power", "topic": "What Size Generator Runs a House Essentials Load? Fridge, Sump Pump, Furnace & Well Pump Math"},
    {"category": "Painting & Interior", "topic": "How Much Paint Does a 12x12 Bedroom Really Need? 1-Coat vs 2-Coat, Primer & Trim Breakdown"},
    {"category": "Gravel & Landscaping", "topic": "Crushed Stone vs Pea Gravel for Driveways: Exact Depth, Tonnage & Compaction Loss Guide"},
    {"category": "Fencing & Decking", "topic": "6-Foot Cedar vs Pressure-Treated Pine Privacy Fence: Full Material List & 10-Year Cost Math"},
    {"category": "Backup Power", "topic": "Portable Power Station (EcoFlow / Jackery) Runtime Formula: Real Wh Efficiency & Surge Limits"},
    {"category": "Concrete & Patio", "topic": "4-Inch vs 6-Inch Concrete Slab Thickness: When You Need Rebar, Wire Mesh & Gravel Base"},
    {"category": "Painting & Interior", "topic": "Exterior House Painting Material Estimate: Siding Texture Factors, Primer & Spray Loss"},
    {"category": "Gravel & Landscaping", "topic": "Mulch Calculator Mistakes: Why 3 Inches Settled Requires 20% More Cubic Yards Than You Think"},
    {"category": "Backup Power", "topic": "30-Amp vs 50-Amp Generator Inlet Box & Interlock Kit: Sizing Your Home Backup Panel Safely"},
    {"category": "Fencing & Decking", "topic": "How Many Bags of Fast-Setting Concrete Per Fence Post? 4x4 vs 6x6 Hole Depth Chart"},
    {"category": "Concrete & Patio", "topic": "Concrete Patio Expansion Joints & Control Cuts: Spacing Rules to Prevent Hairline Cracks"},
    {"category": "HVAC & Energy", "topic": "Mini-Split & Window AC BTU Sizing Chart by Room Square Footage, Ceiling Height & Climate"},
    {"category": "Gravel & Landscaping", "topic": "Topsoil & Lawn Leveling Math: Cubic Yards Needed for 1,000 to 10,000 Sq Ft Yards"},
    {"category": "Flooring & Tile", "topic": "LVP & Hardwood Flooring Waste Factor: Straight Lay vs Herringbone Extra Boxes Guide"},
    {"category": "Backup Power", "topic": "Inverter Generator Fuel Consumption Chart: How Many Gallons of Gas for a 72-Hour Outage?"},
    {"category": "Painting & Interior", "topic": "Ceiling Paint & Accent Wall Coverage: Exact Gallons Needed for Textured vs Smooth Drywall"},
    {"category": "Fencing & Decking", "topic": "Composite vs Wood Deck Boards: Exact Joist Spacing, Hidden Fasteners & Material Cost Comparison"},
    {"category": "Concrete & Patio", "topic": "Pouring a Shed Pad or Hot Tub Slab: Gravel Sub-Base Depth & 80lb Bag Count Checklist"},
    {"category": "HVAC & Energy", "topic": "Attic Insulation R-Value & Blown-In Cellulose Bag Count Guide by US Climate Zone"},
    {"category": "Flooring & Tile", "topic": "Subway Tile, Thinset Mortar & Grout Calculator Guide: Trowel Notch Size Coverage Rates"},
    {"category": "Gravel & Landscaping", "topic": "French Drain Gravel & Perforated Pipe Material List: Exact Cubic Yards Per 50 Linear Feet"},
    {"category": "Backup Power", "topic": "Running a Sump Pump & Well Pump on a Backup Generator: Starting Surge Wattage Explained"},
    {"category": "Painting & Interior", "topic": "Kitchen Cabinet Painting Supply List: Degreaser, Bonding Primer & Urethane Enamel Coverage"},
]

STOPWORDS = {
    "the", "and", "for", "with", "from", "into", "your", "that", "this", "what",
    "why", "how", "best", "top", "real", "full", "guide", "breakdown", "explained",
    "2025", "2026", "2027", "vs", "new", "free", "complete", "exact", "math",
    "in", "on", "to", "of", "a", "an", "is", "are", "do", "does", "you", "by", "or",
}


def normalize_tokens(text):
    cleaned = re.sub(r"[^a-z0-9\s]", " ", str(text).lower())
    return {w for w in cleaned.split() if len(w) > 1 and w not in STOPWORDS}


def is_duplicate_topic(candidate_title, existing_titles, threshold=0.5):
    cand_tokens = normalize_tokens(candidate_title)
    if not cand_tokens:
        return False
    for existing in existing_titles:
        ex_tokens = normalize_tokens(existing)
        if not ex_tokens:
            continue
        overlap = len(cand_tokens & ex_tokens)
        if overlap / min(len(cand_tokens), len(ex_tokens)) >= threshold:
            return True
    return False


def load_articles():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Warning: Missing GEMINI_API_KEY; skipping new article generation.")
        return

    articles = load_articles()
    existing_titles = [str(a.get("title", "")) for a in articles if isinstance(a, dict)]

    chosen = None
    for item in DIY_TOPICS:
        if not is_duplicate_topic(item["topic"], existing_titles, threshold=0.45):
            chosen = item
            break

    today = datetime.date.today().isoformat()
    topic_hint = chosen["topic"] if chosen else f"Practical 2026 US Homeowner Material Estimation, Yard Project, or Backup Power Guide ({today})"
    category = chosen["category"] if chosen else "Home DIY"
    recent_block = "\n".join(f"- {t}" for t in existing_titles[:35]) or "- (none yet)"

    client = genai.Client(api_key=api_key)
    prompt = f"""
You are the Senior Building Materials & Homeowner DIY Editor of DIYHouseCalcs.com, a practical US-focused material estimation and backup power calculator site.

Today's date: {today}
Category: {category}
Target Topic: {topic_hint}

Already Published Articles (STRICTLY DO NOT repeat, rephrase, or overlap with any of these):
{recent_block}

Write a deeply practical, contractor-grade English guide (800+ words total) for US homeowners standing in the hardware store aisle. Use US customary units (feet, inches, cubic yards, 60lb/80lb bags, gallons, watts, USD) and realistic 2026 retail price ranges.
Return STRICT JSON:
{{
  "id": "diy-slug-{today}",
  "category": "{category}",
  "date": "{today}",
  "title": "High-CTR English SEO title (distinct from all already-published titles)",
  "excerpt": "2-sentence practical meta description with concrete units",
  "intro": "120+ word practical introduction written like a seasoned US contractor",
  "shopping_checklist": [
    "Primary material item with quantity rule",
    "Waste buffer / extra allowance item",
    "Essential tool or accessory item 1",
    "Essential tool or accessory item 2"
  ],
  "sections": [
    {{"heading": "H2 Section 1", "body": "180+ word exact formula & sizing table walkthrough"}},
    {{"heading": "H2 Section 2", "body": "180+ word 2026 US material cost comparison & pro tips"}},
    {{"heading": "H2 Section 3", "body": "150+ word common DIY mistakes that waste money"}}
  ],
  "faqs": [
    {{"q": "FAQ 1", "a": "Clear, practical answer 1"}},
    {{"q": "FAQ 2", "a": "Clear, practical answer 2"}},
    {{"q": "FAQ 3", "a": "Clear, practical answer 3"}}
  ],
  "zh_summary": "120字内中文审核摘要"
}}
"""
    resp = None
    for attempt in range(1, 4):
        try:
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            break
        except Exception as exc:
            print(f"Attempt {attempt}/3 API warning: {exc}")
            if attempt < 3:
                time.sleep(6 * attempt)

    if resp is None:
        print("Gemini API temporarily unavailable. Skipping today's article so build_site.py still deploys cleanly.")
        return

    new_art = json.loads(resp.text)
    if any(isinstance(a, dict) and a.get("id") == new_art.get("id") for a in articles):
        print("Duplicate slug skipped.")
        return
    if is_duplicate_topic(new_art.get("title", ""), existing_titles, threshold=0.55):
        print(f"Duplicate topic blocked: {new_art.get('title', '')}")
        return

    articles.insert(0, new_art)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")
    SUMMARY_FILE.write_text(f"### 新文章：{new_art.get('title','')}\n\n{new_art.get('zh_summary','')}\n", encoding="utf-8")
    print(f"Generated DIY guide: {new_art.get('id')}")


if __name__ == "__main__":
    main()