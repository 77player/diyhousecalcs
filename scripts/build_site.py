import datetime
import email.utils
import html
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SITE_NAME = "DIYHouseCalcs"
SITE_URL = "https://diyhousecalcs.com"
CONTACT_EMAIL = "contact@diyhousecalcs.com"
ADSENSE_CLIENT = ""  # Plug in ca-pub-XXXXXXXXXXXXXXXX once approved
DIST = Path("dist")
DATA_FILE = Path("data/articles.json")

# ---------------------------------------------------------------------------
# 60 Programmatic Long-Tail Project Pages (Concrete, Paint, Gravel, Fence, Power)
# Each page includes exact pre-computed sizing table, 2026 US retail cost range,
# and a Printable / Copyable Hardware Store Shopping List.
# ---------------------------------------------------------------------------
CONCRETE_SIZES = [
    (8, 8, "Small Shed or Hot Tub Pad"),
    (8, 10, "Backyard Shed Slab"),
    (10, 10, "Compact Patio or Grill Pad"),
    (10, 12, "Standard Backyard Patio"),
    (10, 14, "Dining Patio Slab"),
    (10, 16, "Long Porch or Patio"),
    (10, 20, "Single-Car Driveway Extension"),
    (12, 12, "Medium Outdoor Patio"),
    (12, 14, "Entertaining Patio Slab"),
    (12, 16, "Large Patio or Workshop Pad"),
    (12, 20, "Carport or RV Pad"),
    (14, 16, "Family Patio Slab"),
    (16, 16, "Square Outdoor Lounge Slab"),
    (16, 20, "Large Workshop or Gazebo Pad"),
    (20, 20, "Two-Car Garage Slab"),
    (20, 24, "Oversized Two-Car Garage Slab"),
]

PAINT_ROOMS = [
    (10, 10, 8, "Small Bedroom or Home Office"),
    (10, 12, 8, "Standard Guest Bedroom"),
    (12, 12, 8, "Classic American Bedroom"),
    (12, 14, 8, "Master Bedroom (8ft Ceiling)"),
    (12, 14, 9, "Master Bedroom (9ft Ceiling)"),
    (12, 16, 8, "Large Bedroom or Dining Room"),
    (14, 16, 9, "Primary Living Room"),
    (15, 18, 9, "Open Family Room"),
    (16, 20, 9, "Great Room (9ft Ceiling)"),
    (16, 20, 10, "Great Room (10ft Ceiling)"),
    (8, 10, 8, "Bathroom or Nursery"),
    (20, 20, 9, "Finished Basement or Garage"),
]

GRAVEL_AREAS = [
    (10, 10, "Shed Base or Fire Pit Pad"),
    (10, 20, "Single-Car Parking Pad"),
    (10, 30, "Narrow Gravel Driveway"),
    (10, 50, "Long Single-Lane Driveway"),
    (12, 24, "RV or Boat Parking Pad"),
    (12, 40, "Standard Residential Driveway"),
    (12, 50, "Suburban Gravel Driveway"),
    (16, 20, "Two-Car Parking Pad"),
    (20, 20, "Square Gravel Courtyard"),
    (20, 30, "Two-Car Gravel Driveway"),
    (20, 40, "Wide Two-Car Driveway"),
    (20, 50, "Large Rural Driveway"),
]

FENCE_RUNS = [
    (50, 6, "Side Yard Gate & Run"),
    (75, 6, "Compact Townhome Backyard"),
    (100, 6, "Standard Backyard Section"),
    (120, 6, "Medium Suburban Fence Run"),
    (150, 6, "Quarter-Acre Rear Privacy Fence"),
    (180, 6, "Three-Sided Suburban Yard"),
    (200, 6, "Full Backyard Privacy Perimeter"),
    (250, 6, "Large Suburban Lot Perimeter"),
    (300, 6, "Half-Acre Backyard Enclosure"),
    (100, 8, "8-Foot Tall Privacy Fence Section"),
]

POWER_LOADS = [
    (2000, "Camping, Fridge & Essentials", "Fridge (150W run / 800W surge), Wi-Fi router (20W), 2 laptops (120W), LED lights (80W), phone chargers (40W)"),
    (3000, "Small Home Essentials & TV", "Fridge (150W), freezer (150W), gas furnace blower (600W), TV + router (150W), lights (100W)"),
    (3500, "Essentials + Sump Pump", "Fridge (150W), sump pump 1/2 HP (800W run / 1,800W surge), furnace fan (600W), router & lights (180W)"),
    (4000, "Essentials + Microwave / Coffee", "Fridge (150W), microwave (1,000W), sump pump (800W), TV, router & home office (350W)"),
    (5000, "Most Popular Home Backup Size", "Fridge + freezer (300W), well or sump pump (1,000W), furnace fan (600W), window AC 10K BTU (1,000W), lights & Wi-Fi (250W)"),
    (6500, "Essentials + 240V Well Pump", "240V well pump (1,500W run / 3,000W surge), fridge + freezer (300W), furnace (600W), microwave (1,000W), lights (300W)"),
    (7500, "Whole Essentials + Transfer Switch", "Well pump (1,500W), central gas furnace (800W), fridge + freezer (300W), 2 window ACs (1,800W), kitchen circuits (1,200W)"),
    (9000, "Heavy Outage Load + Water Heater", "Electric water heater (4,500W), fridge + freezer (300W), well pump (1,500W), furnace fan (600W), lights & electronics (400W)"),
    (10000, "Large Home 50-Amp Inlet Load", "Central AC 3-ton w/ soft start (3,500W), fridge + freezer (300W), well pump (1,500W), kitchen + office circuits (2,000W)"),
    (12000, "Whole-House Portable / Standby", "Central AC (4,000W), electric water heater (4,500W), fridge + freezer (300W), well/sump pump (1,500W), lights & Wi-Fi (500W)"),
]


def load_font(size, bold=False):
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _wrap_text_px(draw, text, font, max_w, max_lines):
    words = str(text or "").split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        test = cur + " " + w
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    last = kept[-1]
    while last and draw.textbbox((0, 0), last + "...", font=font)[2] > max_w:
        parts = last.rsplit(" ", 1)
        last = last[:-1] if len(parts) == 1 else parts[0]
    kept[-1] = (last.rstrip(" ,;:-") + "...") if last else "..."
    return kept


def _fit_single_line(draw, text, max_w, start_size, min_size=18, bold=True):
    txt = str(text or "").strip()
    for sz in range(start_size, min_size - 1, -2):
        font = load_font(sz, bold=bold)
        if draw.textbbox((0, 0), txt, font=font)[2] <= max_w:
            return txt, font
    font = load_font(min_size, bold=bold)
    cur = ""
    for w in txt.split():
        test = (cur + " " + w).strip()
        if draw.textbbox((0, 0), test + "...", font=font)[2] <= max_w:
            cur = test
        else:
            break
    return (cur.rstrip(" ,;:-") + "...") if cur else txt[:24], font


def generate_pin_image(out_path, badge, headline, subline, cards):
    """Warm craftsman stone-ivory & burnt-orange vertical Pin PNG (1000x1500)."""
    W, H = 1000, 1500
    BG = (250, 248, 244)
    CARD_BG = (255, 255, 255)
    CARD_BORDER = (214, 211, 209)
    PRIMARY = (234, 88, 12)
    PILL_BG = (255, 237, 213)
    PILL_TXT = (154, 52, 18)
    H1_COLOR = (28, 25, 23)
    SUB_COLOR = (87, 83, 78)
    VAL_COLOR = (28, 25, 23)
    NOTE_COLOR = (120, 113, 108)
    PALETTE = [(234, 88, 12), (13, 148, 136), (37, 99, 235)]

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, 0), (W, 20)], fill=PRIMARY)

    badge_txt, f_pill = _fit_single_line(draw, str(badge).upper(), W - 220, start_size=26, min_size=18, bold=True)
    pb = draw.textbbox((0, 0), badge_txt, font=f_pill)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    pill_w = min(pw + 64, W - 160)
    pill_h = max(ph + 30, 58)
    draw.rounded_rectangle([(80, 68), (80 + pill_w, 68 + pill_h)], radius=pill_h // 2, fill=PILL_BG, outline=PRIMARY, width=3)
    draw.text((80 + (pill_w - pw) // 2, 68 + (pill_h - ph) // 2 - pb[1]), badge_txt, fill=PILL_TXT, font=f_pill)

    max_text_w = W - 160
    h1_lines, f_h1, line_h = [], load_font(56, bold=True), 68
    for sz in (62, 56, 50, 44):
        f_try = load_font(sz, bold=True)
        wrapped = _wrap_text_px(draw, headline, f_try, max_text_w, max_lines=10)
        if len(wrapped) <= 3:
            h1_lines, f_h1, line_h = wrapped, f_try, int(sz * 1.24)
            break
    else:
        f_h1 = load_font(44, bold=True)
        h1_lines = _wrap_text_px(draw, headline, f_h1, max_text_w, max_lines=4)
        line_h = 56

    y = 68 + pill_h + 38
    for line in h1_lines:
        draw.text((80, y), line, fill=H1_COLOR, font=f_h1)
        y += line_h

    f_sub = load_font(30, bold=False)
    y += 14
    for line in _wrap_text_px(draw, subline, f_sub, max_text_w, max_lines=2):
        draw.text((80, y), line, fill=SUB_COLOR, font=f_sub)
        y += 42

    cy = max(y + 40, 550)
    card_h = 212
    card_inner_w = W - 240
    for idx, (label, val, note) in enumerate(cards[:3]):
        accent = PALETTE[idx % len(PALETTE)]
        draw.rounded_rectangle([(80, cy), (W - 80, cy + card_h)], radius=26, fill=CARD_BG, outline=CARD_BORDER, width=2)
        draw.rounded_rectangle([(80, cy), (98, cy + card_h)], radius=8, fill=accent)
        lbl_txt, f_lbl = _fit_single_line(draw, label, card_inner_w, start_size=28, min_size=20, bold=True)
        val_txt, f_val = _fit_single_line(draw, val, card_inner_w, start_size=48, min_size=28, bold=True)
        note_txt, f_note = _fit_single_line(draw, note, card_inner_w, start_size=25, min_size=18, bold=False)
        draw.text((126, cy + 26), lbl_txt, fill=accent, font=f_lbl)
        draw.text((126, cy + 74), val_txt, fill=VAL_COLOR, font=f_val)
        draw.text((126, cy + 152), note_txt, fill=NOTE_COLOR, font=f_note)
        cy += card_h + 28

    draw.rounded_rectangle([(80, H - 170), (W - 80, H - 72)], radius=24, fill=PRIMARY)
    cta_fit, f_cta = _fit_single_line(draw, "Free Calculator + Shopping List -> DIYHouseCalcs.com", W - 200, start_size=28, min_size=20, bold=True)
    bbox = draw.textbbox((0, 0), cta_fit, font=f_cta)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((W - tw) // 2, H - 121 - th // 2 - bbox[1]), cta_fit, fill=(255, 255, 255), font=f_cta)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path.stat().st_size


def render_page(title, desc, body_html, canonical_path="/", schema_json=None, og_image=None):
    adsense_tag = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if ADSENSE_CLIENT
        else "<!-- AdSense activates once ADSENSE_CLIENT is set -->"
    )
    og_img = f'<meta property="og:image" content="{og_image}" />' if og_image else ""
    schema_tag = f'<script type="application/ld+json">{json.dumps(schema_json, ensure_ascii=False)}</script>' if schema_json else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} | {SITE_NAME}</title>
  <meta name="description" content="{html.escape(desc)}" />
  <link rel="canonical" href="{SITE_URL}{canonical_path}" />
  <link rel="alternate" type="application/rss+xml" title="DIYHouseCalcs RSS" href="{SITE_URL}/rss.xml" />
  <meta property="og:title" content="{html.escape(title)}" />
  <meta property="og:description" content="{html.escape(desc)}" />
  <meta property="og:url" content="{SITE_URL}{canonical_path}" />
  {og_img}
  {adsense_tag}
  {schema_tag}
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    @media print {{
      header, footer, .no-print {{ display: none !important; }}
      body {{ background: #fff !important; color: #000 !important; }}
      .print-card {{ border: 1px solid #999 !important; box-shadow: none !important; break-inside: avoid; }}
    }}
  </style>
</head>
<body class="bg-stone-50 text-stone-900 antialiased min-h-screen flex flex-col">
  <header class="bg-white border-b border-stone-200 sticky top-0 z-30">
    <div class="max-w-6xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
      <a href="/" class="flex items-center gap-2 font-black text-lg tracking-tight text-stone-900">
        <span class="inline-flex items-center justify-center w-8 h-8 rounded-lg bg-orange-600 text-white text-sm">DH</span>
        <span>DIYHouse<span class="text-orange-600">Calcs</span></span>
      </a>
      <nav class="flex flex-wrap items-center gap-4 text-sm font-semibold text-stone-700">
        <a href="/tools/concrete-calculator.html" class="hover:text-orange-600">Concrete</a>
        <a href="/tools/paint-calculator.html" class="hover:text-orange-600">Paint</a>
        <a href="/tools/gravel-calculator.html" class="hover:text-orange-600">Gravel</a>
        <a href="/tools/fence-calculator.html" class="hover:text-orange-600">Fence</a>
        <a href="/tools/generator-wattage.html" class="hover:text-orange-600">Generator</a>
        <a href="/guides.html" class="hover:text-orange-600">Guides</a>
      </nav>
    </div>
  </header>

  <main class="flex-1 max-w-6xl w-full mx-auto px-4 py-8">
    {body_html}
  </main>

  <footer class="bg-stone-900 text-stone-300 mt-16">
    <div class="max-w-6xl mx-auto px-4 py-10 grid grid-cols-1 md:grid-cols-3 gap-8 text-sm">
      <div>
        <div class="font-black text-white text-base mb-2">{SITE_NAME}</div>
        <p class="text-stone-400">Free US homeowner material estimators, 2026 retail cost breakdowns, and printable hardware store shopping lists.</p>
      </div>
      <div>
        <div class="font-bold text-white mb-2">Core Calculators</div>
        <ul class="space-y-1.5 text-stone-400">
          <li><a href="/tools/concrete-calculator.html" class="hover:text-orange-400">Concrete Slab &amp; Bag Calculator</a></li>
          <li><a href="/tools/paint-calculator.html" class="hover:text-orange-400">Room Paint &amp; Primer Calculator</a></li>
          <li><a href="/tools/gravel-calculator.html" class="hover:text-orange-400">Gravel &amp; Mulch Yardage Calculator</a></li>
          <li><a href="/tools/fence-calculator.html" class="hover:text-orange-400">Wood Privacy Fence Calculator</a></li>
          <li><a href="/tools/generator-wattage.html" class="hover:text-orange-400">Home Generator Wattage Calculator</a></li>
        </ul>
      </div>
      <div>
        <div class="font-bold text-white mb-2">Site Info</div>
        <ul class="space-y-1.5 text-stone-400">
          <li><a href="/about.html" class="hover:text-orange-400">About</a></li>
          <li><a href="/contact.html" class="hover:text-orange-400">Contact</a></li>
          <li><a href="/privacy.html" class="hover:text-orange-400">Privacy Policy</a></li>
          <li><a href="/terms.html" class="hover:text-orange-400">Terms of Use</a></li>
          <li><a href="/disclaimer.html" class="hover:text-orange-400">Estimator Disclaimer</a></li>
          <li><a href="/rss.xml" class="hover:text-orange-400">RSS Feed</a></li>
        </ul>
      </div>
    </div>
    <div class="border-t border-stone-800 py-4 text-center text-xs text-stone-500">
      &copy; 2026 {SITE_NAME}. All estimates are for DIY planning purposes; verify local building codes and store pricing before purchase.
    </div>
  </footer>
</body>
</html>"""


def shopping_buttons_html(list_id):
    return f"""
    <div class="flex flex-wrap gap-3 mt-4 no-print">
      <button type="button" onclick="copyList('{list_id}', this)" class="px-4 py-2.5 rounded-xl bg-orange-600 hover:bg-orange-700 text-white font-bold text-sm">Copy Shopping List</button>
      <button type="button" onclick="window.print()" class="px-4 py-2.5 rounded-xl bg-stone-900 hover:bg-stone-800 text-white font-bold text-sm">Print Store Checklist</button>
    </div>
    <script>
    function copyList(id, btn){{
      const el = document.getElementById(id);
      if(!el) return;
      navigator.clipboard.writeText(el.innerText.trim());
      const orig = btn.textContent;
      btn.textContent = "Copied ✓";
      setTimeout(()=> btn.textContent = orig, 1800);
    }}
    </script>"""


# ---------------------------------------------------------------------------
# 5 Interactive Calculators (with editable local pricing + printable shopping list)
# ---------------------------------------------------------------------------
def concrete_calc_html(def_l=10, def_w=12, def_t=4):
    return f"""
    <section class="bg-white rounded-2xl border border-stone-200 p-6 shadow-sm print-card">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
        <span class="px-3 py-1 rounded-full bg-orange-100 text-orange-800 text-xs font-extrabold uppercase">Interactive Estimator + 2026 Local Pricing</span>
        <span class="text-xs text-stone-500">Includes 10% waste buffer &amp; bag-vs-truck check</span>
      </div>
      <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-5 no-print">
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Length (ft)</label><input id="cLen" type="number" step="0.5" value="{def_l}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Width (ft)</label><input id="cWid" type="number" step="0.5" value="{def_w}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Thickness (in)</label><select id="cThk" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="4" {'selected' if def_t==4 else ''}>4" (Patio/Walkway)</option><option value="5">5" (Heavy Patio)</option><option value="6" {'selected' if def_t==6 else ''}>6" (Driveway/Garage)</option></select></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">80lb Bag Price ($)</label><input id="cP80" type="number" step="0.25" value="6.25" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Waste Buffer</label><select id="cWaste" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="1.0">0% Exact</option><option value="1.1" selected>10% Standard</option><option value="1.15">15% Uneven Base</option></select></div>
      </div>
      <div id="cMetrics" class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5"></div>
      <div class="rounded-xl bg-stone-50 border border-stone-200 p-4">
        <div class="font-extrabold text-stone-900 text-sm mb-2">Printable Hardware Store Shopping List (Home Depot / Lowe's)</div>
        <ul id="cShopList" class="text-sm text-stone-700 space-y-1.5 list-disc pl-5"></ul>
        {shopping_buttons_html("cShopList")}
      </div>
    </section>
    <script>
    (function(){{
      function run(){{
        const L = Math.max(1, parseFloat(document.getElementById("cLen").value)||10);
        const W = Math.max(1, parseFloat(document.getElementById("cWid").value)||12);
        const T = parseFloat(document.getElementById("cThk").value)||4;
        const P80 = Math.max(1, parseFloat(document.getElementById("cP80").value)||6.25);
        const WF = parseFloat(document.getElementById("cWaste").value)||1.1;
        const cuft = L * W * (T / 12) * WF;
        const cuyd = cuft / 27;
        const bags80 = Math.ceil(cuft / 0.60);
        const bags60 = Math.ceil(cuft / 0.45);
        const cost80 = bags80 * P80;
        const truckCost = Math.max(450, cuyd * 165 + 150);
        const perim = 2 * (L + W);
        const formBoards = Math.ceil(perim / 8);
        const gravelCuyd = ((L * W * (4/12)) / 27).toFixed(2);
        document.getElementById("cMetrics").innerHTML = [
          ["80 lb Bags Needed", bags80 + " bags", "Est. $" + cost80.toFixed(0) + " @ $" + P80.toFixed(2) + "/bag"],
          ["60 lb Bags Needed", bags60 + " bags", "Easier to carry (~$" + (bags60 * (P80 * 0.8)).toFixed(0) + ")"],
          ["Cubic Yards (w/ Waste)", cuyd.toFixed(2) + " yd³", cuyd >= 2.0 ? "Consider Ready-Mix (~$" + truckCost.toFixed(0) + ")" : "Bagged mix is cheaper than truck"],
          ["Slab Area", (L*W).toFixed(0) + " sq ft", T + '" thick · ' + cuft.toFixed(1) + " cu ft"]
        ].map(([k,v,n])=>`<div class="rounded-xl bg-stone-50 border border-stone-200 p-3.5"><div class="text-xs font-bold text-stone-500">${{k}}</div><div class="text-2xl font-black text-orange-600 my-0.5">${{v}}</div><div class="text-xs text-stone-600">${{n}}</div></div>`).join("");
        document.getElementById("cShopList").innerHTML = [
          `<b>${{bags80}} × 80 lb Concrete Mix Bags</b> (or ${{bags60}} × 60 lb bags) — approx. $${{cost80.toFixed(0)}}`,
          `<b>${{formBoards}} × 2x4x8 ft Lumber Form Boards</b> + 1 box 3" exterior deck screws`,
          `<b>${{gravelCuyd}} cu yd Crushed Gravel Base</b> (4" compacted sub-base under slab)`,
          `<b>Wire Mesh or #3 Rebar Grid</b> (for ${{L}}x${{W}} ft reinforcement) + Concrete Edger & Magnesium Float`,
          `<b>Concrete Sealer / Curing Compound</b> (1 gallon covers ~200–300 sq ft)`
        ].map(x=>`<li>${{x}}</li>`).join("");
      }}
      ["cLen","cWid","cThk","cP80","cWaste"].forEach(id=>document.getElementById(id).addEventListener("input", run));
      run();
    }})();
    </script>"""


def paint_calc_html(def_l=12, def_w=12, def_h=8):
    return f"""
    <section class="bg-white rounded-2xl border border-stone-200 p-6 shadow-sm print-card">
      <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-5 no-print">
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Length (ft)</label><input id="pLen" type="number" value="{def_l}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Width (ft)</label><input id="pWid" type="number" value="{def_w}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Ceiling (ft)</label><input id="pHgt" type="number" value="{def_h}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Coats</label><select id="pCoats" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="1">1 Coat (Refresh)</option><option value="2" selected>2 Coats (Standard)</option><option value="3">3 Coats (Dark-to-Light)</option></select></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Paint $/Gal</label><input id="pPrice" type="number" value="42" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
      </div>
      <div id="pMetrics" class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5"></div>
      <div class="rounded-xl bg-stone-50 border border-stone-200 p-4">
        <div class="font-extrabold text-stone-900 text-sm mb-2">Printable Painting Supply Checklist</div>
        <ul id="pShopList" class="text-sm text-stone-700 space-y-1.5 list-disc pl-5"></ul>
        {shopping_buttons_html("pShopList")}
      </div>
    </section>
    <script>
    (function(){{
      function run(){{
        const L = Math.max(4, parseFloat(document.getElementById("pLen").value)||12);
        const W = Math.max(4, parseFloat(document.getElementById("pWid").value)||12);
        const H = Math.max(7, parseFloat(document.getElementById("pHgt").value)||8);
        const C = parseInt(document.getElementById("pCoats").value)||2;
        const P = Math.max(15, parseFloat(document.getElementById("pPrice").value)||42);
        const grossWall = 2 * (L + W) * H;
        const netWall = Math.max(60, grossWall - 35); // subtract 1 door + 1 window
        const galWall = Math.ceil((netWall * C) / 350);
        const galPrimer = Math.ceil(netWall / 300);
        const galCeil = Math.ceil((L * W) / 350);
        const totalEst = galWall * P + galPrimer * 26 + 38;
        document.getElementById("pMetrics").innerHTML = [
          ["Wall Paint Needed", galWall + " gal", C + " coats · ~350 sq ft/gal"],
          ["Primer Needed", galPrimer + " gal", "1 coat stain-blocking (~$26/gal)"],
          ["Ceiling Paint (Opt.)", galCeil + " gal", (L*W).toFixed(0) + " sq ft flat white"],
          ["Est. Total Budget", "$" + totalEst.toFixed(0), "Paint + primer + rollers/tape"]
        ].map(([k,v,n])=>`<div class="rounded-xl bg-stone-50 border border-stone-200 p-3.5"><div class="text-xs font-bold text-stone-500">${{k}}</div><div class="text-2xl font-black text-orange-600 my-0.5">${{v}}</div><div class="text-xs text-stone-600">${{n}}</div></div>`).join("");
        document.getElementById("pShopList").innerHTML = [
          `<b>${{galWall}} × 1-Gallon Interior Wall Paint</b> (Eggshell or Satin) — ~$${{(galWall*P).toFixed(0)}}`,
          `<b>${{galPrimer}} × 1-Gallon Drywall Primer</b> (skip only if recoating similar color)`,
          `<b>2 × 9" Roller Covers (3/8" nap)</b> + 1 × 2.5" Angled Sash Brush for cutting in`,
          `<b>2 Rolls Painter's Tape (1.5")</b> + 9x12 ft Canvas Drop Cloth + Paint Tray Liners`
        ].map(x=>`<li>${{x}}</li>`).join("");
      }}
      ["pLen","pWid","pHgt","pCoats","pPrice"].forEach(id=>document.getElementById(id).addEventListener("input", run));
      run();
    }})();
    </script>"""


def gravel_calc_html(def_l=20, def_w=30, def_d=3):
    return f"""
    <section class="bg-white rounded-2xl border border-stone-200 p-6 shadow-sm print-card">
      <div class="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-5 no-print">
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Length (ft)</label><input id="gLen" type="number" value="{def_l}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Width (ft)</label><input id="gWid" type="number" value="{def_w}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Depth (in)</label><select id="gDep" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="2">2" (Top-up)</option><option value="3" {'selected' if def_d==3 else ''}>3" (Standard Path/Drive)</option><option value="4" {'selected' if def_d==4 else ''}>4" (Heavy Driveway Base)</option></select></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Material</label><select id="gMat" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="1.4">Crushed Gravel (1.4 t/yd³)</option><option value="1.35">Pea Gravel (1.35 t/yd³)</option><option value="0.45">Hardwood Mulch (0.45 t/yd³)</option></select></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Price / Ton ($)</label><input id="gPrice" type="number" value="55" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
      </div>
      <div id="gMetrics" class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5"></div>
      <div class="rounded-xl bg-stone-50 border border-stone-200 p-4">
        <div class="font-extrabold text-stone-900 text-sm mb-2">Printable Yard Delivery &amp; Prep Checklist</div>
        <ul id="gShopList" class="text-sm text-stone-700 space-y-1.5 list-disc pl-5"></ul>
        {shopping_buttons_html("gShopList")}
      </div>
    </section>
    <script>
    (function(){{
      function run(){{
        const L = Math.max(2, parseFloat(document.getElementById("gLen").value)||20);
        const W = Math.max(2, parseFloat(document.getElementById("gWid").value)||30);
        const D = parseFloat(document.getElementById("gDep").value)||3;
        const dens = parseFloat(document.getElementById("gMat").value)||1.4;
        const P = Math.max(15, parseFloat(document.getElementById("gPrice").value)||55);
        const cuyd = (L * W * (D / 12) / 27) * 1.1; // +10% compaction
        const tons = cuyd * dens;
        const bags05 = Math.ceil((cuyd * 27) / 0.5);
        const estCost = tons * P + 95; // incl. local dump delivery
        const fabRolls = Math.ceil((L * W) / 150);
        document.getElementById("gMetrics").innerHTML = [
          ["Cubic Yards (+10%)", cuyd.toFixed(2) + " yd³", (L*W).toFixed(0) + ' sq ft @ ' + D + '" deep'],
          ["Weight Needed", tons.toFixed(2) + " tons", "Order " + Math.ceil(tons) + " tons bulk"],
          ["Bulk Est. Cost", "$" + estCost.toFixed(0), "Material + ~$95 dump delivery"],
          ["If Buying 0.5 ft³ Bags", bags05 + " bags", bags05 > 35 ? "Bulk delivery saves 50%+" : "Bagged is practical"]
        ].map(([k,v,n])=>`<div class="rounded-xl bg-stone-50 border border-stone-200 p-3.5"><div class="text-xs font-bold text-stone-500">${{k}}</div><div class="text-2xl font-black text-orange-600 my-0.5">${{v}}</div><div class="text-xs text-stone-600">${{n}}</div></div>`).join("");
        document.getElementById("gShopList").innerHTML = [
          `<b>${{Math.ceil(tons)}} Tons Bulk Crushed Stone / Gravel</b> (${{cuyd.toFixed(1)}} cu yd including 10% compaction)`,
          `<b>${{fabRolls}} Rolls Woven Geotextile Landscape Fabric</b> (3x50 ft) + 1 box 6" landscape staples`,
          `<b>Steel Bow Rake + Hand Tamper</b> (or rent a plate compactor for driveways)`,
          `<b>Landscape Edging / Border</b> (${{2*(L+W)}} linear ft to prevent stone spread)`
        ].map(x=>`<li>${{x}}</li>`).join("");
      }}
      ["gLen","gWid","gDep","gMat","gPrice"].forEach(id=>document.getElementById(id).addEventListener("input", run));
      run();
    }})();
    </script>"""


def fence_calc_html(def_len=100, def_h=6):
    return f"""
    <section class="bg-white rounded-2xl border border-stone-200 p-6 shadow-sm print-card">
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5 no-print">
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Total Length (ft)</label><input id="fLen" type="number" value="{def_len}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Fence Height</label><select id="fHgt" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="6" {'selected' if def_h==6 else ''}>6 ft Privacy (3 Rails)</option><option value="8" {'selected' if def_h==8 else ''}>8 ft Tall Privacy (4 Rails)</option></select></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Picket Price ($)</label><input id="fPkt" type="number" step="0.25" value="3.45" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">4x4 Post Price ($)</label><input id="fPost" type="number" step="0.5" value="14.50" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
      </div>
      <div id="fMetrics" class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5"></div>
      <div class="rounded-xl bg-stone-50 border border-stone-200 p-4">
        <div class="font-extrabold text-stone-900 text-sm mb-2">Printable Fence Lumber &amp; Concrete List</div>
        <ul id="fShopList" class="text-sm text-stone-700 space-y-1.5 list-disc pl-5"></ul>
        {shopping_buttons_html("fShopList")}
      </div>
    </section>
    <script>
    (function(){{
      function run(){{
        const L = Math.max(8, parseFloat(document.getElementById("fLen").value)||100);
        const H = parseInt(document.getElementById("fHgt").value)||6;
        const pPkt = parseFloat(document.getElementById("fPkt").value)||3.45;
        const pPost = parseFloat(document.getElementById("fPost").value)||14.5;
        const sections = Math.ceil(L / 8);
        const posts = sections + 1;
        const railsPerSec = H >= 8 ? 4 : 3;
        const rails = sections * railsPerSec;
        const pickets = Math.ceil((L * 12) / 5.5 * 1.05); // 5.5" dog-ear pickets + 5% waste
        const concreteBags = posts * 2; // 2 x 50lb fast-setting bags per post
        const estMat = pickets * pPkt + posts * pPost + rails * 6.5 + concreteBags * 6.75 + 65;
        document.getElementById("fMetrics").innerHTML = [
          ["5.5\" Pickets (+5%)", pickets + " pcs", "$" + (pickets*pPkt).toFixed(0) + " @ $" + pPkt.toFixed(2)],
          ["4x4x" + (H+2) + "ft Posts", posts + " posts", "8 ft spacing · " + concreteBags + " bags concrete"],
          ["2x4x8ft Rails", rails + " rails", railsPerSec + " rails per 8-ft bay"],
          ["Est. Material Cost", "$" + estMat.toFixed(0), "$" + (estMat/L).toFixed(2) + " / linear ft (DIY)"]
        ].map(([k,v,n])=>`<div class="rounded-xl bg-stone-50 border border-stone-200 p-3.5"><div class="text-xs font-bold text-stone-500">${{k}}</div><div class="text-2xl font-black text-orange-600 my-0.5">${{v}}</div><div class="text-xs text-stone-600">${{n}}</div></div>`).join("");
        document.getElementById("fShopList").innerHTML = [
          `<b>${{pickets}} × 1x6x${{H}} ft Dog-Ear Fence Pickets</b> (includes 5% culling allowance)`,
          `<b>${{posts}} × 4x4x${{H+2}} ft Pressure-Treated Ground-Contact Posts</b>`,
          `<b>${{rails}} × 2x4x8 ft Pressure-Treated Rails</b>`,
          `<b>${{concreteBags}} × 50 lb Fast-Setting Concrete Bags</b> (2 bags per post hole) + 2 bags drainage gravel`,
          `<b>${{Math.ceil(pickets*6/350)}} Boxes 1-5/8" Exterior Fence Screws</b> (coated/stainless) + Mason String Line`
        ].map(x=>`<li>${{x}}</li>`).join("");
      }}
      ["fLen","fHgt","fPkt","fPost"].forEach(id=>document.getElementById(id).addEventListener("input", run));
      run();
    }})();
    </script>"""


def generator_calc_html():
    appliances = [
        ("Refrigerator / Freezer", 150, 800, True),
        ("Gas Furnace Blower Fan", 600, 1200, True),
        ("Sump Pump (1/2 HP)", 800, 1800, True),
        ("Well Pump (1/2 HP, 240V)", 1000, 2200, False),
        ("Wi-Fi Router, Lights & Laptops", 250, 250, True),
        ("Microwave (1,000W)", 1000, 1000, False),
        ("Window AC (10,000 BTU)", 1000, 2200, False),
        ("Central AC (3-Ton w/ Soft Start)", 3500, 5000, False),
        ("Electric Water Heater (240V)", 4500, 4500, False),
        ("CPAP / Medical Device", 60, 60, False),
    ]
    rows = []
    for idx, (name, run_w, start_w, checked) in enumerate(appliances):
        chk = "checked" if checked else ""
        rows.append(
            f'<label class="flex items-center justify-between gap-2 p-3 rounded-xl border border-stone-200 bg-stone-50 cursor-pointer hover:border-orange-400">'
            f'<span class="flex items-center gap-2 text-sm font-semibold text-stone-800">'
            f'<input type="checkbox" class="gen-item w-4 h-4 accent-orange-600" data-name="{html.escape(name)}" data-run="{run_w}" data-surge="{start_w - run_w}" {chk} />'
            f'{html.escape(name)}</span>'
            f'<span class="text-xs font-mono text-stone-500">{run_w}W run / {start_w}W peak</span></label>'
        )
    return f"""
    <section class="bg-white rounded-2xl border border-stone-200 p-6 shadow-sm print-card">
      <p class="text-sm text-stone-600 mb-4">Check the appliances you need to run simultaneously during a power outage. Starting surge adds the single largest motor spike (staggered startup method).</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 mb-5 no-print">{"".join(rows)}</div>
      <div id="genMetrics" class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5"></div>
      <div class="rounded-xl bg-stone-50 border border-stone-200 p-4">
        <div class="font-extrabold text-stone-900 text-sm mb-2">Printable Backup Power &amp; Safety Shopping List</div>
        <ul id="genShopList" class="text-sm text-stone-700 space-y-1.5 list-disc pl-5"></ul>
        {shopping_buttons_html("genShopList")}
      </div>
    </section>
    <script>
    (function(){{
      function run(){{
        let runW = 0, maxSurge = 0, chosen = [];
        document.querySelectorAll(".gen-item:checked").forEach(el=>{{
          runW += parseInt(el.dataset.run);
          maxSurge = Math.max(maxSurge, parseInt(el.dataset.surge));
          chosen.push(el.dataset.name);
        }});
        const peakW = runW + maxSurge;
        const recRun = Math.ceil((runW * 1.2) / 500) * 500;
        const recPeak = Math.max(recRun + 1000, Math.ceil((peakW * 1.15) / 500) * 500);
        const batteryHrs = runW > 0 ? ((2048 * 0.85) / runW).toFixed(1) : "0";
        const gasGalDay = Math.max(3, Math.round((runW / 1000) * 2.6 + 2));
        document.getElementById("genMetrics").innerHTML = [
          ["Running Load", runW.toLocaleString() + " W", chosen.length + " items selected"],
          ["Peak Surge Load", peakW.toLocaleString() + " W", "Includes +" + maxSurge + "W motor start"],
          ["Recommended Generator", recRun.toLocaleString() + "W / " + recPeak.toLocaleString() + "W", "Running / Starting rating"],
          ["2kWh Power Station", batteryHrs + " hrs", "EcoFlow/Jackery @ 85% eff."]
        ].map(([k,v,n])=>`<div class="rounded-xl bg-stone-50 border border-stone-200 p-3.5"><div class="text-xs font-bold text-stone-500">${{k}}</div><div class="text-2xl font-black text-orange-600 my-0.5">${{v}}</div><div class="text-xs text-stone-600">${{n}}</div></div>`).join("");
        const inlet = recRun >= 7500 ? "50-Amp Generator Inlet Box + 6-AWG Cord" : "30-Amp Generator Inlet Box + 10-AWG L14-30 Cord";
        document.getElementById("genShopList").innerHTML = [
          `<b>${{recRun.toLocaleString()}}W Running / ${{recPeak.toLocaleString()}}W Starting Inverter or Dual-Fuel Generator</b>`,
          `<b>${{inlet}}</b> + Panel Interlock Kit (never backfeed a wall outlet)`,
          `<b>2 × 5-Gallon Approved Gas Cans + Fuel Stabilizer</b> (~${{gasGalDay}} gal/day estimated burn)`,
          `<b>Battery-Operated Carbon Monoxide (CO) Detector</b> (run generator 20+ ft outdoors)`
        ].map(x=>`<li>${{x}}</li>`).join("");
      }}
      document.querySelectorAll(".gen-item").forEach(el=>el.addEventListener("change", run));
      run();
    }})();
    </script>"""


def build_rss(items):
    xml_items = []
    for it in items[:50]:
        xml_items.append(
            "    <item>\n"
            f"      <title>{html.escape(it['title'])}</title>\n"
            f"      <link>{html.escape(it['link'])}</link>\n"
            f"      <guid isPermaLink=\"true\">{html.escape(it['link'])}</guid>\n"
            f"      <pubDate>{it['pubDate']}</pubDate>\n"
            f"      <description>{html.escape(it['desc'])}</description>\n"
            f"      <enclosure url=\"{html.escape(it['img_url'])}\" length=\"{it['img_len']}\" type=\"image/png\" />\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n  <channel>\n'
        f'    <title>{SITE_NAME} — US Home DIY &amp; Backup Power Calculators</title>\n'
        f'    <link>{SITE_URL}</link>\n'
        '    <description>Exact US material calculators, 2026 cost estimates, and printable hardware store shopping lists.</description>\n'
        + "\n".join(xml_items)
        + "\n  </channel>\n</rss>\n"
    )


def build():
    for d in [DIST, DIST / "tools", DIST / "concrete", DIST / "paint", DIST / "gravel", DIST / "fence", DIST / "power", DIST / "articles", DIST / "pins"]:
        d.mkdir(parents=True, exist_ok=True)

    articles = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    urls = [
        f"{SITE_URL}/", f"{SITE_URL}/guides.html",
        f"{SITE_URL}/tools/concrete-calculator.html",
        f"{SITE_URL}/tools/paint-calculator.html",
        f"{SITE_URL}/tools/gravel-calculator.html",
        f"{SITE_URL}/tools/fence-calculator.html",
        f"{SITE_URL}/tools/generator-wattage.html",
        f"{SITE_URL}/about.html", f"{SITE_URL}/contact.html", f"{SITE_URL}/privacy.html", f"{SITE_URL}/terms.html", f"{SITE_URL}/disclaimer.html",
    ]
    rss_items = []
    now_dt = datetime.datetime.now(datetime.timezone.utc)

    # 1. Build 5 Core Calculator Hubs
    core_tools = [
        ("concrete-calculator", "Concrete Slab & Bag Calculator (60lb & 80lb + 2026 Cost)", "Calculate exact 80lb and 60lb concrete bags, cubic yards, ready-mix break-even cost, and print your Home Depot/Lowe's shopping list.", concrete_calc_html(10, 12, 4)),
        ("paint-calculator", "Room Paint & Primer Calculator (Gallons + 2026 Cost)", "Calculate exact wall paint gallons, primer, ceiling paint, and a printable hardware store painting supply list.", paint_calc_html(12, 12, 8)),
        ("gravel-calculator", "Gravel, Crushed Stone & Mulch Yardage Calculator", "Calculate exact cubic yards, tons, 10% compaction buffer, and bulk delivery vs bagged cost for US driveways and yards.", gravel_calc_html(20, 30, 3)),
        ("fence-calculator", "Wood Privacy Fence Material & Cost Calculator", "Estimate exact 5.5-inch dog-ear pickets, 4x4 posts, 2x4 rails, fast-setting concrete bags, and total DIY material cost.", fence_calc_html(100, 6)),
        ("generator-wattage", "Home Backup Generator & Power Station Wattage Calculator", "Size your home backup generator or EcoFlow/Jackery power station with real motor surge math and printable safety checklist.", generator_calc_html()),
    ]
    for idx, (slug, title, desc, inner) in enumerate(core_tools):
        pin_file = DIST / "pins" / f"{slug}.png"
        pin_url = f"{SITE_URL}/pins/{slug}.png"
        img_len = generate_pin_image(pin_file, "DIYHouseCalcs · Free Tool", title, desc, [
            ("Editable Local Pricing", "2026 US Retail Rates", "Adjust to your local Home Depot or Lowe's price"),
            ("Built-In Waste Buffer", "10% Pro Allowance", "Avoid mid-project hardware store runs"),
            ("Store-Ready Output", "Printable Checklist", "1-tap copy or print directly from your phone"),
        ])
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{inner}'
        (DIST / f"tools/{slug}.html").write_text(render_page(title, desc, body, f"/tools/{slug}.html", og_image=pin_url), encoding="utf-8")
        rss_items.append({"title": title, "link": f"{SITE_URL}/tools/{slug}.html", "pubDate": email.utils.format_datetime(now_dt - datetime.timedelta(hours=idx)), "desc": desc, "img_url": pin_url, "img_len": img_len})

    # 2. Build 16 Concrete Slab Long-Tail Pages
    concrete_links = []
    for idx, (l, w, use_case) in enumerate(CONCRETE_SIZES):
        slug = f"{l}x{w}-slab"
        path = f"/concrete/{slug}.html"
        urls.append(f"{SITE_URL}{path}")
        area = l * w
        rows_html = []
        for thk in (4, 5, 6):
            cuft = area * (thk / 12.0) * 1.1
            cuyd = cuft / 27.0
            b80 = math.ceil(cuft / 0.60)
            b60 = math.ceil(cuft / 0.45)
            rows_html.append(f'<tr class="border-t border-stone-200"><td class="py-2.5 px-3 font-bold">{thk}" Thick</td><td class="py-2.5 px-3">{cuyd:.2f} yd³</td><td class="py-2.5 px-3 font-bold text-orange-700">{b80} bags</td><td class="py-2.5 px-3">{b60} bags</td><td class="py-2.5 px-3">${b80*6.25:,.0f} (bags) / ${max(450, cuyd*165+150):,.0f} (truck)</td></tr>')
        b80_4 = math.ceil(area * (4/12.0) * 1.1 / 0.60)
        cuyd_4 = area * (4/12.0) * 1.1 / 27.0
        title = f"{l}x{w} Concrete Slab: Exact Bags, Cubic Yards & 2026 Cost"
        desc = f"A {l}x{w} ft ({area} sq ft) concrete slab at 4 inches thick needs {b80_4} 80-lb bags ({cuyd_4:.2f} cubic yards) with 10% waste. Includes printable shopping list."
        body = f"""
        <div class="mb-6">
          <span class="px-3 py-1 rounded-full bg-orange-100 text-orange-800 text-xs font-extrabold uppercase">{html.escape(use_case)}</span>
          <h1 class="text-3xl sm:text-4xl font-black text-stone-900 mt-2 mb-2">{html.escape(title)}</h1>
          <p class="text-stone-600">{html.escape(desc)}</p>
        </div>
        {concrete_calc_html(l, w, 4)}
        <section class="mt-8 bg-white rounded-2xl border border-stone-200 p-6">
          <h2 class="text-xl font-black text-stone-900 mb-3">{l}×{w} ft Slab Thickness Comparison (Includes 10% Waste)</h2>
          <div class="overflow-x-auto"><table class="w-full text-sm text-left"><thead class="bg-stone-100 text-stone-700"><tr><th class="py-2.5 px-3">Thickness</th><th class="py-2.5 px-3">Cubic Yards</th><th class="py-2.5 px-3">80 lb Bags</th><th class="py-2.5 px-3">60 lb Bags</th><th class="py-2.5 px-3">2026 Est. Cost</th></tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>
        </section>"""
        pin_url = f"{SITE_URL}/pins/concrete-{slug}.png"
        if idx < 8:
            il = generate_pin_image(DIST / f"pins/concrete-{slug}.png", "Concrete Slab Chart", f"How Many Bags for a {l}x{w} Concrete Slab?", f"4\" to 6\" thickness table, 10% waste buffer & 2026 cost", [
                ("4\" Standard Slab", f"{b80_4} × 80 lb Bags", f"{cuyd_4:.2f} cubic yards (incl. 10% waste)"),
                ("2026 Bag Cost", f"~${b80_4*6.25:,.0f} USD", "Based on $6.25/bag Home Depot/Lowe's avg"),
                ("Store Checklist", "Print or Copy Free", "Includes forms, gravel base & rebar"),
            ])
            rss_items.append({"title": title, "link": f"{SITE_URL}{path}", "pubDate": email.utils.format_datetime(now_dt - datetime.timedelta(hours=idx + 6)), "desc": desc, "img_url": pin_url, "img_len": il})
        (DIST / f"concrete/{slug}.html").write_text(render_page(title, desc, body, path, og_image=pin_url if idx < 8 else None), encoding="utf-8")
        concrete_links.append(f'<a href="{path}" class="px-3 py-2 rounded-xl bg-white border border-stone-200 hover:border-orange-500 text-sm font-bold text-stone-800">{l}×{w} ft Slab ({b80_4} bags)</a>')

    # 3. Build 12 Room Paint Long-Tail Pages
    paint_links = []
    for l, w, h, label in PAINT_ROOMS:
        slug = f"{l}x{w}-{h}ft-room"
        path = f"/paint/{slug}.html"
        urls.append(f"{SITE_URL}{path}")
        net_wall = max(60, 2 * (l + w) * h - 35)
        g2 = math.ceil((net_wall * 2) / 350)
        title = f"How Much Paint for a {l}x{w} Room ({h}ft Ceiling)? 2026 Chart"
        desc = f"A {l}x{w} ft {label.lower()} with {h} ft ceilings has ~{net_wall} sq ft of paintable wall area and requires {g2} gallons of paint for 2 coats."
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{paint_calc_html(l, w, h)}'
        (DIST / f"paint/{slug}.html").write_text(render_page(title, desc, body, path), encoding="utf-8")
        paint_links.append(f'<a href="{path}" class="px-3 py-2 rounded-xl bg-white border border-stone-200 hover:border-orange-500 text-sm font-bold text-stone-800">{l}×{w} Room ({g2} gal)</a>')

    # 4. Build 12 Gravel Driveway / Pad Pages
    gravel_links = []
    for l, w, label in GRAVEL_AREAS:
        slug = f"{l}x{w}-gravel"
        path = f"/gravel/{slug}.html"
        urls.append(f"{SITE_URL}{path}")
        cuyd = (l * w * (3 / 12.0) / 27.0) * 1.1
        tons = cuyd * 1.4
        title = f"Gravel Calculator for {l}x{w} {label}: Yards, Tons & Cost"
        desc = f"Covering a {l}x{w} ft area ({l*w} sq ft) 3 inches deep takes {cuyd:.2f} cubic yards ({tons:.1f} tons) of crushed gravel including 10% compaction."
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{gravel_calc_html(l, w, 3)}'
        (DIST / f"gravel/{slug}.html").write_text(render_page(title, desc, body, path), encoding="utf-8")
        gravel_links.append(f'<a href="{path}" class="px-3 py-2 rounded-xl bg-white border border-stone-200 hover:border-orange-500 text-sm font-bold text-stone-800">{l}×{w} Gravel ({tons:.1f} tons)</a>')

    # 5. Build 10 Fence Run Pages
    fence_links = []
    for run_ft, hgt, label in FENCE_RUNS:
        slug = f"{run_ft}ft-{hgt}ft-fence"
        path = f"/fence/{slug}.html"
        urls.append(f"{SITE_URL}{path}")
        posts = math.ceil(run_ft / 8) + 1
        pickets = math.ceil((run_ft * 12) / 5.5 * 1.05)
        title = f"{run_ft} Linear Feet {hgt}ft Privacy Fence Material List & 2026 Cost"
        desc = f"A {run_ft}-ft ({hgt} ft tall) privacy fence needs {pickets} pickets, {posts} 4x4 posts, and {posts*2} bags of fast-setting concrete."
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{fence_calc_html(run_ft, hgt)}'
        (DIST / f"fence/{slug}.html").write_text(render_page(title, desc, body, path), encoding="utf-8")
        fence_links.append(f'<a href="{path}" class="px-3 py-2 rounded-xl bg-white border border-stone-200 hover:border-orange-500 text-sm font-bold text-stone-800">{run_ft} ft × {hgt} ft Fence ({pickets} pickets)</a>')

    # 6. Build 10 Generator Wattage Load Pages
    power_links = []
    for watts, label, load_desc in POWER_LOADS:
        slug = f"{watts}w-generator-load"
        path = f"/power/{slug}.html"
        urls.append(f"{SITE_URL}{path}")
        title = f"What Will a {watts:,}-Watt Generator Run? 2026 Home Outage Chart"
        desc = f"See exactly which home appliances a {watts:,}W generator can safely power ({label}), plus surge rules and printable backup setup checklist."
        body = f"""
        <div class="mb-6">
          <span class="px-3 py-1 rounded-full bg-teal-100 text-teal-800 text-xs font-extrabold uppercase">Backup Power Load Chart</span>
          <h1 class="text-3xl sm:text-4xl font-black text-stone-900 mt-2 mb-2">{html.escape(title)}</h1>
          <p class="text-stone-600">{html.escape(desc)}</p>
        </div>
        <div class="bg-amber-50 border border-amber-200 rounded-2xl p-5 mb-6 text-sm text-stone-800">
          <div class="font-extrabold text-amber-900 mb-1">Typical Safe Load for a {watts:,}W Generator ({html.escape(label)}):</div>
          <p>{html.escape(load_desc)}</p>
        </div>
        {generator_calc_html()}"""
        (DIST / f"power/{slug}.html").write_text(render_page(title, desc, body, path), encoding="utf-8")
        power_links.append(f'<a href="{path}" class="px-3 py-2 rounded-xl bg-white border border-stone-200 hover:border-teal-600 text-sm font-bold text-stone-800">{watts:,}W Generator Load</a>')

    # 7. Build Daily Articles + Guides Index
    art_cards = []
    for a in articles:
        if not isinstance(a, dict):
            continue
        slug = str(a.get("id", "guide"))
        title = str(a.get("title", "DIY Guide"))
        excerpt = str(a.get("excerpt", ""))
        cat = str(a.get("category", "Home DIY"))
        dt = str(a.get("date", "2026-12-24"))
        path = f"/articles/{slug}.html"
        urls.append(f"{SITE_URL}{path}")
        pin_url = f"{SITE_URL}/pins/{slug}.png"
        il = generate_pin_image(DIST / f"pins/{slug}.png", f"DIYHouseCalcs · {cat}", title, excerpt, [
            ("2026 Homeowner Guide", cat, f"Published {dt}"),
            ("Built-In Calculators", "5 Free Tools", "Concrete, Paint, Gravel, Fence & Power"),
            ("Store-Ready Output", "Printable Checklist", "Save for your next hardware store run"),
        ])
        rss_items.insert(0, {"title": title, "link": f"{SITE_URL}{path}", "pubDate": email.utils.format_datetime(now_dt), "desc": excerpt, "img_url": pin_url, "img_len": il})
        checklist = a.get("shopping_checklist", [])
        chk_html = ""
        if checklist:
            chk_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in checklist)
            chk_html = f'<div class="rounded-2xl bg-orange-50 border border-orange-200 p-5 my-6 print-card"><div class="font-extrabold text-orange-900 mb-2">Printable Hardware Store Shopping Checklist</div><ul id="artShop" class="list-disc pl-5 text-sm text-stone-800 space-y-1.5">{chk_items}</ul>{shopping_buttons_html("artShop")}</div>'
        secs = "".join(f'<section class="mb-6"><h2 class="text-xl font-black text-stone-900 mb-2">{html.escape(s.get("heading",""))}</h2><p class="text-stone-700 leading-relaxed">{html.escape(s.get("body",""))}</p></section>' for s in a.get("sections", []) if isinstance(s, dict))
        faqs = "".join(f'<div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">{html.escape(f.get("q",""))}</div><div class="text-sm text-stone-700">{html.escape(f.get("a",""))}</div></div>' for f in a.get("faqs", []) if isinstance(f, dict))
        body = f'<article class="max-w-3xl mx-auto"><span class="px-3 py-1 rounded-full bg-orange-100 text-orange-800 text-xs font-extrabold">{html.escape(cat)} · {html.escape(dt)}</span><h1 class="text-3xl sm:text-4xl font-black text-stone-900 mt-3 mb-4">{html.escape(title)}</h1><p class="text-stone-700 leading-relaxed mb-6">{html.escape(a.get("intro",""))}</p>{chk_html}{secs}<div class="mt-8 space-y-3"><h2 class="text-xl font-black text-stone-900">Frequently Asked Questions</h2>{faqs}</div></article>'
        (DIST / f"articles/{slug}.html").write_text(render_page(title, excerpt, body, path, og_image=pin_url), encoding="utf-8")
        art_cards.append(f'<article class="rounded-2xl bg-white border border-stone-200 p-5 flex flex-col justify-between"><div><div class="text-xs font-bold text-orange-600 mb-1">{html.escape(cat)} · {html.escape(dt)}</div><h3 class="font-black text-stone-900 text-lg mb-2"><a href="{path}" class="hover:text-orange-600">{html.escape(title)}</a></h3><p class="text-sm text-stone-600">{html.escape(excerpt)}</p></div><a href="{path}" class="mt-4 text-sm font-extrabold text-orange-600">Read Guide →</a></article>')

    guides_body = f'<h1 class="text-3xl font-black text-stone-900 mb-6">2026 Home DIY &amp; Backup Power Guides</h1><div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">{"".join(art_cards) if art_cards else "<p class=text-stone-600>New contractor-grade guides publish daily.</p>"}</div>'
    (DIST / "guides.html").write_text(render_page("Home DIY & Material Guides", "Daily contractor-grade material estimation and backup power guides.", guides_body, "/guides.html"), encoding="utf-8")

    # 8. Build Homepage
    home_body = f"""
    <section class="rounded-3xl bg-stone-900 text-white p-8 sm:p-10 mb-10">
      <span class="inline-block px-3 py-1 rounded-full bg-orange-500/20 text-orange-300 text-xs font-extrabold mb-3">2026 US HOMEOWNER ESTIMATORS · FREE &amp; ZERO LOGIN</span>
      <h1 class="text-3xl sm:text-5xl font-black tracking-tight mb-4">Calculate Exact Materials, Local Costs &amp; Printable Store Checklists</h1>
      <p class="text-stone-300 max-w-2xl mb-6">Built for US homeowners standing in the hardware store aisle. Get exact 60lb/80lb concrete bags, paint gallons, gravel tons, fence lumber, and backup generator wattage in seconds.</p>
      <div class="flex flex-wrap gap-3">
        <a href="/tools/concrete-calculator.html" class="px-5 py-3 rounded-xl bg-orange-600 hover:bg-orange-500 text-white font-extrabold text-sm">Concrete Slab Calculator</a>
        <a href="/tools/generator-wattage.html" class="px-5 py-3 rounded-xl bg-teal-600 hover:bg-teal-500 text-white font-extrabold text-sm">Generator Wattage Tool</a>
        <a href="/tools/paint-calculator.html" class="px-5 py-3 rounded-xl bg-stone-800 hover:bg-stone-700 text-white font-bold text-sm">Paint Calculator</a>
        <a href="/tools/gravel-calculator.html" class="px-5 py-3 rounded-xl bg-stone-800 hover:bg-stone-700 text-white font-bold text-sm">Gravel &amp; Mulch</a>
        <a href="/tools/fence-calculator.html" class="px-5 py-3 rounded-xl bg-stone-800 hover:bg-stone-700 text-white font-bold text-sm">Fence Material</a>
      </div>
    </section>

    <section class="mb-10">
      <h2 class="text-2xl font-black text-stone-900 mb-3">Popular Concrete Slab Sizes (with 10% Waste)</h2>
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">{"".join(concrete_links)}</div>
    </section>
    <section class="mb-10">
      <h2 class="text-2xl font-black text-stone-900 mb-3">Home Backup Generator Load Charts</h2>
      <div class="grid grid-cols-2 sm:grid-cols-5 gap-3">{"".join(power_links)}</div>
    </section>
    <section class="mb-10">
      <h2 class="text-2xl font-black text-stone-900 mb-3">Room Paint, Gravel Driveway &amp; Privacy Fence Charts</h2>
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">{"".join(paint_links[:8])}</div>
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">{"".join(gravel_links[:8])}</div>
      <div class="grid grid-cols-2 sm:grid-cols-5 gap-3">{"".join(fence_links[:5])}</div>
    </section>
    <section>
      <h2 class="text-2xl font-black text-stone-900 mb-4">Latest Contractor-Grade DIY Guides</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">{"".join(art_cards[:6]) if art_cards else "<p class=text-stone-600>Fresh homeowner guides publish daily.</p>"}</div>
    </section>"""
    (DIST / "index.html").write_text(render_page("US Home DIY Material & Backup Power Calculators (2026)", "Free concrete, paint, gravel, privacy fence, and home backup generator calculators with 2026 retail cost estimates and printable hardware store shopping lists.", home_body, "/"), encoding="utf-8")

    # 9. Build 5 AdSense-Mandatory Trust & Legal Pages
    trust_pages = {
        "about.html": ("About DIYHouseCalcs", f"<h1>About {SITE_NAME}</h1><p class='mt-3 text-stone-700'>{SITE_NAME} builds fast, practical material estimators and printable hardware store checklists for US homeowners tackling concrete slabs, interior painting, gravel driveways, wood fencing, and home backup power projects.</p>"),
        "contact.html": ("Contact Us", f"<h1>Contact {SITE_NAME}</h1><p class='mt-3 text-stone-700'>Questions, formula feedback, or partnership inquiries? Email us at <a class='text-orange-600 font-bold' href='mailto:{CONTACT_EMAIL}'>{CONTACT_EMAIL}</a>.</p>"),
        "privacy.html": ("Privacy Policy", f"<h1>Privacy Policy</h1><p class='mt-3 text-stone-700'>{SITE_NAME} does not require account registration and runs all calculator math locally in your browser. Third-party vendors, including Google AdSense, may use cookies to serve ads based on prior visits. You may opt out of personalized advertising via Google Ads Settings. Contact: {CONTACT_EMAIL}.</p>"),
        "terms.html": ("Terms of Use", f"<h1>Terms of Use</h1><p class='mt-3 text-stone-700'>All calculators and material checklists on {SITE_NAME} are provided free for informational DIY planning. Users are responsible for confirming measurements, local building codes, electrical safety requirements, and retail prices before purchasing materials.</p>"),
        "disclaimer.html": ("Estimator & Affiliate Disclaimer", f"<h1>Disclaimer</h1><p class='mt-3 text-stone-700'>Material quantities and 2026 US retail prices are estimates only. Electrical transfer switches and generator hookups should be installed by a licensed electrician. Some outbound links may be affiliate links that earn a small commission at no extra cost to you.</p>"),
    }
    for fn, (t, content) in trust_pages.items():
        (DIST / fn).write_text(render_page(t, t, f'<article class="max-w-3xl mx-auto bg-white rounded-2xl border border-stone-200 p-8 prose">{content}</article>', f"/{fn}"), encoding="utf-8")

    # 10. robots.txt, sitemap.xml, rss.xml
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    sm_entries = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm_entries}\n</urlset>\n', encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(rss_items), encoding="utf-8")
    print(f"Built DIYHouseCalcs: {len(urls)} sitemap URLs + {len(rss_items)} Pin PNGs + rss.xml into dist/")


if __name__ == "__main__":
    build()