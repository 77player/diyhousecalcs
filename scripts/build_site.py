import datetime
import email.utils
import html
import json
import math
import re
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


def extensionless_path(path):
    """Cloudflare serves these pages extensionless and 301s .html to it,
    so canonical/sitemap/internal links must use the extensionless form."""
    path=str(path or "/")
    suffix=""
    for marker in ("?","#"):
        if marker in path:
            path,tail=path.split(marker,1); suffix=marker+tail; break
    if path.endswith("/index.html"): path=path[:-len("index.html")]
    elif path.endswith(".html"): path=path[:-len(".html")]
    return (path or "/")+suffix

def normalize_url(url):
    url=str(url)
    return SITE_URL+extensionless_path(url[len(SITE_URL):] or "/") if url.startswith(SITE_URL) else url

def normalize_html_links(markup):
    pattern=re.compile(r'(href=)(["\'])((?:'+re.escape(SITE_URL)+r')?/[^"\'<>]*?\.html)((?:[?#][^"\'<>]*)?)\2')
    def repl(m):
        prefix,quote,target,suffix=m.groups()
        target=normalize_url(target) if target.startswith(SITE_URL) else extensionless_path(target)
        return f"{prefix}{quote}{target}{suffix or ''}{quote}"
    return pattern.sub(repl,markup)


def render_page(title, desc, body_html, canonical_path="/", schema_json=None, og_image=None):
    canonical_path=extensionless_path(canonical_path)
    body_html=normalize_html_links(body_html)
    adsense_tag = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if ADSENSE_CLIENT
        else "<!-- AdSense activates once ADSENSE_CLIENT is set -->"
    )
    og_img = f'<meta property="og:image" content="{og_image}" />' if og_image else ""
    def _norm_schema(v):
        if isinstance(v,str): return normalize_url(v)
        if isinstance(v,list): return [_norm_schema(x) for x in v]
        if isinstance(v,dict): return {k:_norm_schema(x) for k,x in v.items()}
        return v
    schema_tag = f'<script type="application/ld+json">{json.dumps(_norm_schema(schema_json), ensure_ascii=False)}</script>' if schema_json else ""
    return normalize_html_links(f"""<!DOCTYPE html>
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
</html>""")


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
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5 no-print">
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Length (ft)</label><input id="cLen" type="number" step="0.5" value="{def_l}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Width (ft)</label><input id="cWid" type="number" step="0.5" value="{def_w}" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Thickness (in)</label><select id="cThk" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="4" {'selected' if def_t==4 else ''}>4" (Patio/Walkway)</option><option value="5">5" (Heavy Patio)</option><option value="6" {'selected' if def_t==6 else ''}>6" (Driveway/Garage)</option></select></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Waste Buffer</label><select id="cWaste" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold"><option value="1.0">0% Exact</option><option value="1.1" selected>10% Standard</option><option value="1.15">15% Uneven Base</option></select></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">80lb Bag Price ($)</label><input id="cP80" type="number" step="0.25" min="0" value="6.25" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Ready-Mix Price ($/yd&sup3;)</label><input id="cTruckRate" type="number" step="5" min="0" value="165" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Delivery / Short-Load Fee ($)</label><input id="cTruckFee" type="number" step="10" min="0" value="150" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
        <div><label class="block text-xs font-bold text-stone-600 mb-1">Truck Minimum Order (yd&sup3;)</label><input id="cTruckMin" type="number" step="0.5" min="0" value="2" class="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm font-semibold" /></div>
      </div>
      <p class="text-xs text-stone-500 -mt-2 mb-4 no-print">Bag-vs-truck verdict compares your actual numbers: bags &times; bag price vs. ready-mix (billable yards, incl. the minimum order, &times; $/yd&sup3; + delivery/short-load fee). Edit any price to your local quote and the verdict updates.</p>
      <div id="cMetrics" class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4"></div>
      <div id="cVerdict" role="status" class="rounded-xl border-2 border-orange-300 bg-orange-50 p-4 mb-5 text-stone-900"></div>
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
        function price(id, dflt){{ const v = parseFloat(document.getElementById(id).value); return isNaN(v) ? dflt : Math.max(0, v); }}
        const P80 = price("cP80", 6.25);
        const truckRate = price("cTruckRate", 165);
        const truckFee = price("cTruckFee", 150);
        const truckMin = price("cTruckMin", 2);
        const WF = parseFloat(document.getElementById("cWaste").value)||1.1;
        const cuft = L * W * (T / 12) * WF;
        const cuyd = cuft / 27;
        const bags80 = Math.ceil(cuft / 0.60);
        const bags60 = Math.ceil(cuft / 0.45);
        const cost80 = bags80 * P80;
        const billableYd = Math.max(cuyd, truckMin);
        const truckCost = billableYd * truckRate + truckFee;
        const diff = cost80 - truckCost; // >0: truck cheaper; <0: bags cheaper
        const closeCall = Math.abs(diff) <= Math.max(10, 0.02 * Math.min(cost80, truckCost));
        const verdict = closeCall
          ? `Close call: bags $${{cost80.toFixed(0)}} vs. ready-mix $${{truckCost.toFixed(0)}} &mdash; within $${{Math.abs(diff).toFixed(0)}} of each other, so decide on labor and timing, not price.`
          : (diff > 0
            ? `Ready-mix truck is cheaper by $${{diff.toFixed(0)}}: $${{truckCost.toFixed(0)}} delivered vs. $${{cost80.toFixed(0)}} in bags (${{bags80}} bags @ $${{P80.toFixed(2)}}). Bagged mix is NOT the cheaper option at these prices.`
            : `Bagged mix is cheaper by $${{Math.abs(diff).toFixed(0)}}: $${{cost80.toFixed(0)}} in bags (${{bags80}} bags @ $${{P80.toFixed(2)}}) vs. $${{truckCost.toFixed(0)}} for ready-mix delivered.`);
        const perim = 2 * (L + W);
        const formBoards = Math.ceil(perim / 8);
        const gravelCuyd = ((L * W * (4/12)) / 27).toFixed(2);
        document.getElementById("cMetrics").innerHTML = [
          ["80 lb Bags Needed", bags80 + " bags", "Est. $" + cost80.toFixed(0) + " @ $" + P80.toFixed(2) + "/bag"],
          ["60 lb Bags Needed", bags60 + " bags", "Easier to carry (~$" + (bags60 * (P80 * 0.8)).toFixed(0) + ")"],
          ["Cubic Yards (w/ Waste)", cuyd.toFixed(2) + " yd³", "Ready-mix est. $" + truckCost.toFixed(0) + " (" + billableYd.toFixed(2) + " yd³ billed incl. minimum + $" + truckFee.toFixed(0) + " fee)"],
          ["Slab Area", (L*W).toFixed(0) + " sq ft", T + '" thick · ' + cuft.toFixed(1) + " cu ft"]
        ].map(([k,v,n])=>`<div class="rounded-xl bg-stone-50 border border-stone-200 p-3.5"><div class="text-xs font-bold text-stone-500">${{k}}</div><div class="text-2xl font-black text-orange-600 my-0.5">${{v}}</div><div class="text-xs text-stone-600">${{n}}</div></div>`).join("");
        document.getElementById("cVerdict").innerHTML = `<div class="font-black text-base mb-1">Bag vs. truck verdict</div><p class="text-sm leading-relaxed">${{verdict}}</p><p class="text-xs text-stone-600 mt-1">Ready-mix math: ${{billableYd.toFixed(2)}} yd&sup3; billed (you need ${{cuyd.toFixed(2)}} yd&sup3;, minimum order ${{truckMin}} yd&sup3;) &times; $${{truckRate.toFixed(0)}}/yd&sup3; + $${{truckFee.toFixed(0)}} delivery/short-load fee = $${{truckCost.toFixed(0)}}. Bag math: ${{bags80}} bags &times; $${{P80.toFixed(2)}} = $${{cost80.toFixed(0)}}. Estimates only &mdash; enter your local quotes above.</p>`;
        const concreteLine = (!closeCall && diff > 0)
          ? `<b>Order ${{cuyd.toFixed(2)}} yd&sup3; Ready-Mix Concrete</b> (${{billableYd.toFixed(2)}} yd&sup3; billed incl. minimum order) — approx. $${{truckCost.toFixed(0)}} delivered, cheaper than ${{bags80}} bags at $${{cost80.toFixed(0)}}`
          : `<b>${{bags80}} × 80 lb Concrete Mix Bags</b> (or ${{bags60}} × 60 lb bags) — approx. $${{cost80.toFixed(0)}} (ready-mix alternative: ~$${{truckCost.toFixed(0)}} delivered)`;
        document.getElementById("cShopList").innerHTML = [
          concreteLine,
          `<b>${{formBoards}} × 2x4x8 ft Lumber Form Boards</b> + 1 box 3" exterior deck screws`,
          `<b>${{gravelCuyd}} cu yd Crushed Gravel Base</b> (4" compacted sub-base under slab)`,
          `<b>Wire Mesh or #3 Rebar Grid</b> (for ${{L}}x${{W}} ft reinforcement) + Concrete Edger & Magnesium Float`,
          `<b>Concrete Sealer / Curing Compound</b> (1 gallon covers ~200–300 sq ft)`
        ].map(x=>`<li>${{x}}</li>`).join("");
      }}
      ["cLen","cWid","cThk","cP80","cWaste","cTruckRate","cTruckFee","cTruckMin"].forEach(id=>document.getElementById(id).addEventListener("input", run));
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
    # (name, running W, starting W, checked by default, voltage)
    appliances = [
        ("Refrigerator / Freezer", 150, 800, True, 120),
        ("Gas Furnace Blower Fan", 600, 1200, True, 120),
        ("Sump Pump (1/2 HP)", 800, 1800, True, 120),
        ("Well Pump (1/2 HP, 240V)", 1000, 2200, False, 240),
        ("Wi-Fi Router, Lights & Laptops", 250, 250, True, 120),
        ("Microwave (1,000W)", 1000, 1000, False, 120),
        ("Window AC (10,000 BTU)", 1000, 2200, False, 120),
        ("Central AC (3-Ton w/ Soft Start, 240V)", 3500, 5000, False, 240),
        ("Electric Water Heater (240V)", 4500, 4500, False, 240),
        ("CPAP / Medical Device", 60, 60, False, 120),
    ]
    rows = []
    for idx, (name, run_w, start_w, checked, voltage) in enumerate(appliances):
        chk = "checked" if checked else ""
        rows.append(
            f'<label class="flex items-center justify-between gap-2 p-3 rounded-xl border border-stone-200 bg-stone-50 cursor-pointer hover:border-orange-400">'
            f'<span class="flex items-center gap-2 text-sm font-semibold text-stone-800">'
            f'<input type="checkbox" class="gen-item w-4 h-4 accent-orange-600" data-name="{html.escape(name)}" data-run="{run_w}" data-surge="{start_w - run_w}" data-voltage="{voltage}" {chk} />'
            f'{html.escape(name)}</span>'
            f'<span class="text-xs font-mono text-stone-500">{run_w}W run / {start_w}W peak</span></label>'
        )
    return f"""
    <section class="bg-white rounded-2xl border border-stone-200 p-6 shadow-sm print-card">
      <p class="text-sm text-stone-600 mb-4">Check the appliances you need to run simultaneously during a power outage. Starting surge adds the single largest motor spike (staggered startup method).</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 mb-5 no-print">{"".join(rows)}</div>
      <div id="gen240Warning" role="alert" class="hidden mb-5 rounded-xl border-2 border-red-500 bg-red-50 p-4 text-red-900"></div>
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
        let runW = 0, maxSurge = 0, chosen = [], loads240 = [];
        document.querySelectorAll(".gen-item:checked").forEach(el=>{{
          runW += parseInt(el.dataset.run);
          maxSurge = Math.max(maxSurge, parseInt(el.dataset.surge));
          chosen.push(el.dataset.name);
          if (parseInt(el.dataset.voltage) === 240) loads240.push(el.dataset.name);
        }});
        const needs240 = loads240.length > 0;
        const warn240 = document.getElementById("gen240Warning");
        if (needs240) {{
          warn240.classList.remove("hidden");
          warn240.innerHTML = `<div class="font-black text-base mb-1">&#9888; 240V output required &mdash; wattage alone is not enough</div><p class="text-sm leading-relaxed">You selected 240V load(s): <b>${{loads240.join(", ")}}</b>. Your generator or power station <b>must provide 120/240V split-phase output</b> (a 240V outlet such as L14-30 or L14-50). A 120V-only generator or power station <b>cannot run these appliances at all</b>, no matter how many watts it is rated for &mdash; check the voltage/output spec, not just the wattage, before you buy.</p>`;
        }} else {{
          warn240.classList.add("hidden");
          warn240.innerHTML = "";
        }}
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
        const shopItems = [
          `<b>${{recRun.toLocaleString()}}W Running / ${{recPeak.toLocaleString()}}W Starting ${{needs240 ? "120/240V Split-Phase " : ""}}Inverter or Dual-Fuel Generator${{needs240 ? " &mdash; must have 240V output (L14-30/L14-50); do NOT buy a 120V-only model, even if the wattage looks big enough" : ""}}</b>`,
          `<b>${{inlet}}</b> + Panel Interlock Kit (never backfeed a wall outlet)`,
          `<b>2 × 5-Gallon Approved Gas Cans + Fuel Stabilizer</b> (~${{gasGalDay}} gal/day estimated burn)`,
          `<b>Battery-Operated Carbon Monoxide (CO) Detector</b> (run generator 20+ ft outdoors)`
        ];
        if (needs240) shopItems.splice(1, 0, `<b>240V check before buying:</b> confirm &ldquo;120/240V split-phase&rdquo; on the spec sheet for ${{loads240.join(", ")}} &mdash; most small inverter generators and power stations are 120V-only and will not power a 240V well pump, water heater or central AC.`);
        document.getElementById("genShopList").innerHTML = shopItems.map(x=>`<li>${{x}}</li>`).join("");
      }}
      document.querySelectorAll(".gen-item").forEach(el=>el.addEventListener("change", run));
      run();
    }})();
    </script>"""


# ---------------------------------------------------------------------------
# Deep-dive content for the 5 core tool pages. Each page is written
# separately (different order, headings and examples) so the pages do not
# read as one template with swapped nouns. Figures match the calculators
# above exactly; prices are planning estimates, not store quotes.
# ---------------------------------------------------------------------------
TOOL_DEEP_CONTENT = {
    "concrete-calculator": """
    <section id="method" class="mt-8 bg-white rounded-2xl border border-stone-200 p-6 sm:p-8">
      <h2 class="text-2xl font-black text-stone-900 mb-3">How the bag count is worked out</h2>
      <p class="text-stone-700 leading-relaxed mb-3">A slab is just a flat box, so the math starts with volume: length &times; width &times; thickness (converted from inches to feet by dividing by 12) gives cubic feet, and dividing by 27 converts that to cubic yards &mdash; the unit ready-mix trucks sell by. We then add a 10% waste buffer before converting to bags. That buffer is not padding for its own sake: subgrade is never perfectly level, forms bow slightly under wet concrete, and a wheelbarrow or two always ends up as spillage and screed waste. Ordering the exact geometric volume is how a pour runs short with the last corner still open.</p>
      <p class="text-stone-700 leading-relaxed mb-3">Bag yields come from the mix manufacturers' published figures. Quikrete, whose bagged mixes are the ones most US hardware stores stock, rates an 80 lb bag at about 0.60 cubic feet of placed concrete, a 60 lb bag at about 0.45 cubic feet, and a 40 lb bag at about 0.30 cubic feet. Those are the divisors used above, and the result is always rounded up to whole bags &mdash; you cannot buy 0.4 of a bag, and an unopened spare bag is returnable while a short pour is not fixable.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Worked example: a 10&times;12 ft patio, 4 inches thick</h3>
      <ol class="list-decimal pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li>Volume: 10 ft &times; 12 ft &times; (4 &divide; 12) ft = 40.0 cubic feet.</li>
        <li>Add 10% waste: 40.0 &times; 1.10 = 44.0 cubic feet, which is 44.0 &divide; 27 &asymp; 1.63 cubic yards.</li>
        <li>80 lb bags: 44.0 &divide; 0.60 = 73.3, rounded up to <strong>74 bags</strong>.</li>
        <li>Estimated bag cost at the default $6.25/bag planning price: 74 &times; $6.25 &asymp; <strong>$463</strong> (estimate only &mdash; edit the price field to your store's shelf price).</li>
      </ol>
      <p class="text-stone-700 leading-relaxed mt-3">At roughly 1.6 cubic yards this patio is usually still bag territory &mdash; but only at ordinary bag prices. The calculator's verdict is a straight price comparison, not a size rule: bag total (bags &times; your bag price) against ready-mix total (billable yards including the truck's minimum order, &times; your $/yd&sup3; quote, plus the delivery/short-load fee). At the defaults above that is $463 in bags versus 2.00 yd&sup3; billed &times; $165 + $150 fee = $480 for the truck, so bags win narrowly. Raise the bag price, lower the delivery fee, or pour a bigger slab and the same calculator will tell you the truck is cheaper &mdash; edit the four price fields to your local quotes before deciding.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Where slab estimates usually go wrong</h3>
      <ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li><strong>Forgetting the gravel sub-base.</strong> The concrete is only the top layer. A 4-inch compacted crushed-stone base under the slab needs its own yardage &mdash; the shopping list includes it, but people who price only the bags under-budget the job.</li>
        <li><strong>Trusting the nominal thickness.</strong> If the excavated base dips half an inch in the middle, a "4-inch" slab is really 4.5 inches there, which is over 10% more volume on its own. That is exactly what the waste buffer is for; on visibly uneven ground, switch it to 15%.</li>
        <li><strong>Mixing speed vs. bag count.</strong> Seventy-four bags mixed one or two at a time in a drum mixer takes hours, and the first-placed concrete starts setting while the last is still dry powder. For pours this size, plan on a helper, a rented mixer, or split the slab into two pours with a proper joint.</li>
        <li><strong>Skipping form boards and reinforcement in the budget.</strong> Lumber forms, wire mesh or rebar, an edger and curing compound are small line items individually, but together they routinely add $80&ndash;$150 (estimate) that first-timers forget.</li>
      </ul>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Concrete questions, answered straight</h3>
      <div class="space-y-3">
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How many 80 lb bags do I need for a 10x10 slab?</div><div class="text-sm text-stone-700">At 4 inches thick with 10% waste: 10 &times; 10 &times; (4&divide;12) &times; 1.10 = 36.7 cubic feet, &divide; 0.60 &asymp; 62 bags, or about 1.36 cubic yards. That is roughly 4,960 lb of dry mix &mdash; check your truck or trailer payload before loading it all in one trip.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">When is a ready-mix truck cheaper than bags?</div><div class="text-sm text-stone-700">It depends on your prices, which is why the calculator compares totals instead of using a fixed size cutoff. At the default planning prices ($6.25/bag, $165/yd&sup3; ready-mix, $150 delivery/short-load fee, 2 yd&sup3; minimum order) the crossover sits around 1.5&ndash;2 cubic yards: below that, the truck minimum and fees exceed the bag cost; above it, bags lose on both price and labor (2 cubic yards is about 100 eighty-pound bags to lift, mix and place before the first batch sets). Enter your store's bag price and a local ready-mix quote &mdash; including the real delivery fee and minimum order &mdash; and the verdict above flips as soon as the truck total beats the bag total.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">Should I buy 60 lb or 80 lb bags?</div><div class="text-sm text-stone-700">Per cubic foot, 80 lb bags are normally the cheaper buy, and the calculator prices them that way. The case for 60 lb bags is your back: if you are carrying bags through a side gate or up steps, the extra few dollars (estimate) is cheaper than a strained shoulder mid-pour.</div></div>
      </div>
    </section>""",
    "paint-calculator": """
    <section id="method" class="mt-8 bg-white rounded-2xl border border-stone-200 p-6 sm:p-8">
      <h2 class="text-2xl font-black text-stone-900 mb-3">A 12&times;12 bedroom, gallon by gallon</h2>
      <p class="text-stone-700 leading-relaxed mb-3">Start with the walls, not the floor. A 12&times;12 ft room with 8 ft ceilings has a wall perimeter of 48 ft, so gross wall area is 48 &times; 8 = 384 square feet. Nobody paints the door or the window, so the calculator deducts about 35 square feet for one standard door plus one window, leaving roughly <strong>349 square feet</strong> of paintable wall. Two coats means covering that area twice: 698 square feet of coverage. At 350 square feet per gallon that is 698 &divide; 350 &asymp; 2.0, so <strong>2 gallons</strong> of wall paint. Primer is figured separately at about 300 square feet per gallon for one coat, which rounds to 2 gallons here &mdash; primer is thicker and thirstier than finish paint, especially over bare drywall.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Why 350 square feet per gallon?</h3>
      <p class="text-stone-700 leading-relaxed mb-3">Major paint makers such as Sherwin-Williams and Benjamin Moore typically print coverage of about 350&ndash;400 square feet per gallon for smooth, previously painted drywall. We deliberately use 350, the conservative end of that range, because real rooms have texture, roller stipple, cut-in waste at edges, and paint left in the tray and roller cover. Using 400 would shave the estimate on paper and send you back to the store with one wall half done &mdash; and a second trip also risks a slightly different tint batch showing as a lap line.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Mistakes that leave you a gallon short (or long)</h3>
      <ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li><strong>Painting the openings on paper.</strong> Forgetting to deduct doors and windows overstates a small room by 10% or more. The reverse error &mdash; deducting every closet door and picture window &mdash; is how people under-buy. One door plus one window (about 35 sq ft) is the calculator's default assumption; rooms with a wall of glass need a manual adjustment.</li>
        <li><strong>Ignoring wall texture.</strong> Orange-peel or knockdown texture can cut real coverage by 10&ndash;20% versus smooth drywall. If your walls are heavily textured, treat the gallon count as a floor, not a ceiling.</li>
        <li><strong>Dark-to-light color changes.</strong> Going from a deep color to white often needs a third coat or a tinted primer even when the math says two coats. The calculator's 3-coat option exists for exactly this; primer tinted toward the finish color usually beats a third finish coat on cost.</li>
        <li><strong>Forgetting the ceiling is its own purchase.</strong> Ceiling paint is flat white and sold separately from wall paint. The estimate lists it on its own line so it does not get silently absorbed into the wall gallon count.</li>
      </ul>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Paint questions people actually ask</h3>
      <div class="space-y-3">
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How many gallons of paint for a 12x12 room?</div><div class="text-sm text-stone-700">About 2 gallons for two coats on the walls (8 ft ceiling, one door and one window deducted), plus roughly 1&ndash;2 gallons of primer if the walls are bare or patched, and 1 gallon of ceiling paint if you are doing the ceiling too. Taller ceilings change this fast: at 10 ft the same room needs noticeably more.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">Do I really need primer if the paint says paint-and-primer in one?</div><div class="text-sm text-stone-700">For recoating a similar color over sound paint, usually not &mdash; that is what those products are made for. Over bare drywall, joint compound patches, stains, or a drastic color change, a dedicated primer still seals better and can save a whole finish coat, which is the expensive layer.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How much area does one gallon of paint cover?</div><div class="text-sm text-stone-700">Plan on about 350 square feet per gallon per coat on smooth walls &mdash; the low end of the 350&ndash;400 range manufacturers print on the can. Rough or porous surfaces cover less; a second coat over sealed paint sometimes covers a bit more than the first.</div></div>
      </div>
    </section>""",
}
TOOL_DEEP_CONTENT["gravel-calculator"] = """
    <section id="method" class="mt-8 bg-white rounded-2xl border border-stone-200 p-6 sm:p-8">
      <h2 class="text-2xl font-black text-stone-900 mb-3">Tons, yards, and why we add 10%</h2>
      <p class="text-stone-700 leading-relaxed mb-3">Gravel is sold two ways that confuse everyone: by the cubic yard (volume) at landscape yards, and by the ton (weight) at quarries and for delivery pricing. The calculator computes volume first &mdash; length &times; width &times; depth in feet, divided by 27 &mdash; then converts to weight with a material density. Crushed stone runs about 1.4 tons per cubic yard, pea gravel about 1.35, and hardwood mulch only about 0.45, which is why the same truckload of mulch covers so much more ground. Those density figures are the standard conversion factors aggregate suppliers themselves publish for estimating; actual stone varies a little with rock type and moisture, so treat the tonnage as a close estimate, not a scale ticket.</p>
      <p class="text-stone-700 leading-relaxed mb-3">The 10% added on top is compaction allowance. Loose gravel dumped from a truck contains air voids; once you rake it level and drive or tamp on it, it settles and packs down, and a layer spread at exactly 3 inches loose finishes closer to 2.5&ndash;2.75 inches. Ordering the geometric volume guarantees a thin, patchy finish. Ten percent is the usual estimating allowance for that settling on a prepared base.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Four ways gravel orders come up short</h3>
      <ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li><strong>Measuring depth before settling.</strong> If you want 3 inches finished and compacted, you must spread roughly 3.3 inches loose. People who spread exactly 3 inches and then compact end up reordering a top-up load &mdash; and paying a second delivery fee.</li>
        <li><strong>Skipping geotextile fabric.</strong> Without a woven landscape fabric under driveway gravel, stone migrates down into the soil and mud pumps up into the stone, so the layer effectively thins every season. The fabric and staples on the shopping list are cheap insurance compared with re-graveling.</li>
        <li><strong>No edging.</strong> Uncontained gravel creeps sideways under tires and mower wheels. Budget the border material for the full perimeter, not just the visible front edge.</li>
        <li><strong>Buying bags past the break-even point.</strong> Half-cubic-foot bags make sense for a small path. Once the count passes roughly 35 bags, bulk delivery usually costs half as much per yard even after the delivery fee &mdash; the calculator flags that crossover.</li>
      </ul>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Worked example: a 20&times;30 ft parking pad at 3 inches</h3>
      <ol class="list-decimal pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li>Area: 20 &times; 30 = 600 square feet. Volume: 600 &times; (3 &divide; 12) = 150 cubic feet = 5.56 cubic yards.</li>
        <li>Add 10% compaction: 5.56 &times; 1.10 &asymp; <strong>6.11 cubic yards</strong>.</li>
        <li>Weight in crushed stone: 6.11 &times; 1.4 &asymp; <strong>8.6 tons</strong>, so order 9 tons bulk.</li>
        <li>Estimated cost at the default $55/ton planning price plus a typical local delivery allowance: about <strong>$566</strong> (estimate &mdash; quarry prices and delivery fees vary a lot by region, so edit the price field).</li>
      </ol>
      <p class="text-stone-700 leading-relaxed mt-3">For comparison, that same pad in 0.5 cubic foot bags would take about 330 bags. Nobody should do that to themselves; it is bulk-delivery territory many times over.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Gravel questions, with numbers</h3>
      <div class="space-y-3">
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How much area does 1 ton of gravel cover?</div><div class="text-sm text-stone-700">One ton of crushed stone is about 0.71 cubic yards. Spread 3 inches deep, that covers roughly 70 square feet after compaction (about 77 before settling). At 2 inches deep it stretches to roughly 105 square feet; at 4 inches, only about 53.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How deep should gravel be for a driveway?</div><div class="text-sm text-stone-700">For a top layer over an existing solid base, 3 inches compacted is the common residential target. A brand-new driveway over soft soil usually needs a thicker build &mdash; often 4 inches or more of larger base stone under the finish layer &mdash; which is why the calculator offers a 4-inch heavy-base option.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">Why does mulch cover so much more per ton than gravel?</div><div class="text-sm text-stone-700">Density. Hardwood mulch is roughly 0.45 tons per cubic yard versus about 1.4 for crushed stone, so a ton of mulch is over three times the volume. That is also why mulch is normally priced by the yard, not the ton.</div></div>
      </div>
    </section>"""

TOOL_DEEP_CONTENT["fence-calculator"] = """
    <section id="method" class="mt-8 bg-white rounded-2xl border border-stone-200 p-6 sm:p-8">
      <h2 class="text-2xl font-black text-stone-900 mb-3">Pricing a 100-foot privacy fence, piece by piece</h2>
      <p class="text-stone-700 leading-relaxed mb-3">Fences are built in bays between posts, and the standard bay is 8 feet because rails come in 8-foot lengths. A 100 ft run therefore needs 100 &divide; 8 = 12.5, rounded up to <strong>13 bays</strong>, and bays need a post at both ends, so <strong>14 posts</strong>. A 6 ft fence gets 3 horizontal rails per bay, which is 39 rails of 2&times;4&times;8. Pickets are where people miscount: a nominal 1&times;6 dog-ear picket is actually 5.5 inches wide, so 100 feet (1,200 inches) takes 1,200 &divide; 5.5 &asymp; 218 pickets before waste, and about <strong>230</strong> after the 5% culling allowance explained below. Concrete runs 2 fifty-pound fast-setting bags per post hole, so 28 bags. At the default planning prices that totals roughly <strong>$1,504 in materials (estimate)</strong>, about $15 per linear foot &mdash; lumber prices swing regionally, so edit the picket and post price fields before trusting the total.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">The reasoning behind the allowances</h3>
      <p class="text-stone-700 leading-relaxed mb-3">The 5% picket allowance exists because fence pickets are the lowest grade of lumber in the store: a predictable share are warped, split, or badly knotted, and you will cull them at the rack or on the fence line. Buying exactly 218 guarantees a mid-job store run for the last bay. Post length is fence height plus 2 feet (8 ft posts for a 6 ft fence), which puts roughly a quarter to a third of the post in the ground &mdash; the usual rule of thumb for a fence that should not lean after the first wet winter. Two 50 lb bags of fast-setting concrete per hole is the standard DIY quantity for a 4&times;4 post in a roughly 10&ndash;12 inch diameter hole; very loose or sandy soil can take more.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Fence questions before you order lumber</h3>
      <div class="space-y-3">
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How much does a 6 ft wood privacy fence cost per foot in materials?</div><div class="text-sm text-stone-700">Using this calculator's default planning prices, about $15 per linear foot for pickets, posts, rails, concrete and screws (estimate). Your number moves mostly with picket price, since pickets are over half the material bill &mdash; check your local store's per-picket price and enter it above.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How far apart should fence posts be?</div><div class="text-sm text-stone-700">8 feet on center is standard for 2&times;4 rails. Stretching to 10 feet saves a few posts but rails sag and pickets wave between posts within a season or two, especially on a 6 ft privacy fence that catches wind like a sail.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How many bags of concrete per fence post?</div><div class="text-sm text-stone-700">Plan on two 50 lb fast-setting bags per 4&times;4 post hole. One bag leaves the post under-anchored in most soils; the second bag is cheap compared with straightening a leaning fence later.</div></div>
      </div>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Errors that cost a second lumber run</h3>
      <ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li><strong>Forgetting the gate.</strong> The calculator prices a straight run. A gate opening still needs its two gate posts (often beefier than line posts), hinges, a latch, and usually a diagonal brace &mdash; none of which are in the straight-run count, while the pickets for that opening come off the total.</li>
        <li><strong>Counting posts as length &divide; 8.</strong> Thirteen bays need fourteen posts. Every corner and every end of a run adds a post that simple division misses, and L-shaped yards have several.</li>
        <li><strong>Ignoring slope.</strong> On sloped ground, bays step down or rack, picket bottoms need trimming, and effective fence length along the slope is longer than the flat map measurement. Measure along the ground, not off a plat drawing.</li>
        <li><strong>Digging before calling 811.</strong> In the US, calling 811 before digging is free and legally required in most states; a post hole through a buried utility line is the most expensive fence mistake there is.</li>
      </ul>
    </section>"""

TOOL_DEEP_CONTENT["generator-wattage"] = """
    <section id="method" class="mt-8 bg-white rounded-2xl border border-stone-200 p-6 sm:p-8">
      <h2 class="text-2xl font-black text-stone-900 mb-3">The mistake that trips every generator: motor surge</h2>
      <p class="text-stone-700 leading-relaxed mb-3">Most generator sizing failures come from one thing: motors draw far more power for a second or two while starting than while running. A refrigerator that cruises at about 150 watts can spike to roughly 800 watts when its compressor kicks on; a half-horsepower sump pump running at 800 watts can demand around 1,800 watts at startup. Size a generator on running watts alone and it will bog down or trip its breaker the first time two motors start together. The wattages in the checklist are typical nameplate-class figures for these appliances &mdash; your units' labels are the final word, and older or larger models can run higher.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">How the recommendation is calculated</h3>
      <p class="text-stone-700 leading-relaxed mb-3">The calculator sums the running watts of everything you check, then adds only the <em>single largest</em> starting surge on top &mdash; the staggered-start assumption. In a real outage you can plug appliances in one at a time and let each motor settle before starting the next, so stacking every surge at once would oversize the generator and its fuel bill. The recommended running rating then adds 20% headroom over your running load (generators are happiest and most fuel-efficient not running flat-out, and headroom absorbs the appliance you forgot), and the recommended starting rating adds 15% over the peak, both rounded up to the nearest 500 watts because that is how generators are actually sold.</p>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Worked example: the default essentials load</h3>
      <ol class="list-decimal pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li>Running load with fridge/freezer (150W), furnace blower (600W), sump pump (800W) and router/lights/laptops (250W): <strong>1,800 watts</strong>.</li>
        <li>Largest single surge is the sump pump's extra ~1,000W, so peak demand is about <strong>2,800 watts</strong>.</li>
        <li>Recommended size: 1,800 &times; 1.20 = 2,160, rounded up to a <strong>2,500W running</strong> rating, with at least <strong>3,500W starting</strong> capacity.</li>
        <li>A 2 kWh portable power station at about 85% usable efficiency would carry that 1,800W load for roughly <strong>1 hour</strong> &mdash; fine for lights and Wi-Fi, not a substitute for a fuel generator when a sump pump is cycling all night.</li>
      </ol>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Safety and sizing traps</h3>
      <ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
        <li><strong>Right watts, wrong voltage.</strong> Well pumps, electric water heaters and central AC typically run on 240V. A generator or power station that only outputs 120V cannot power them at all, however large its wattage rating &mdash; you need a model with 120/240V split-phase output (look for an L14-30 or L14-50 outlet). The calculator flags this in red whenever a 240V appliance is checked.</li>
        <li><strong>Backfeeding a wall outlet.</strong> Never plug a generator into a household outlet to power the panel. It can energize utility lines and endanger line crews, and it is illegal in most jurisdictions. The safe routes are extension cords to individual appliances, or a proper inlet box with an interlock kit or transfer switch installed by an electrician.</li>
        <li><strong>Carbon monoxide.</strong> Run any fuel generator outdoors, at least 20 feet from windows and doors, exhaust pointing away from the house &mdash; and keep a battery CO detector inside. This is the one non-negotiable on the shopping list.</li>
        <li><strong>Everything starting at once.</strong> After an outage, thermostats all call for power simultaneously. Stagger restarts manually: fridge first, let it settle, then the pump, then the furnace.</li>
        <li><strong>Altitude and heat derating.</strong> Air-cooled engines lose output at altitude and in extreme heat, so a generator that is exactly big enough on paper at sea level may fall short in the mountains. The 20% headroom helps; high-altitude users should size up another step.</li>
      </ul>
      <h3 class="text-lg font-black text-stone-900 mt-6 mb-2">Backup power questions</h3>
      <div class="space-y-3">
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">What will a 5,000-watt generator run?</div><div class="text-sm text-stone-700">Typically a fridge and freezer, a sump or well pump, a gas furnace blower, lights and Wi-Fi, and one larger item at a time such as a microwave or a window AC &mdash; provided motor starts are staggered. It will not comfortably run central AC plus an electric water heater together; that is 9,000W-plus territory. And if it is a 120V-only model, it will not run a 240V well pump or water heater at all &mdash; voltage matters as much as wattage.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">Inverter generator or conventional?</div><div class="text-sm text-stone-700">Inverter models produce cleaner power for sensitive electronics, run quieter, and sip fuel at partial load, but cost more per watt. Conventional open-frame units are cheaper per watt and fine for pumps and tools. If a CPAP, home office gear or a modern furnace control board is on your list, inverter power is the safer match.</div></div>
        <div class="p-4 rounded-xl bg-stone-50 border border-stone-200"><div class="font-bold text-stone-900 mb-1">How long will a 2 kWh power station run my fridge?</div><div class="text-sm text-stone-700">A fridge averaging about 150W while running (it cycles on and off, so real average draw is often lower) gives roughly 1,700 usable watt-hours &divide; 150W &asymp; 11 hours of compressor run time, which in practice can stretch across a day of cycling. Add a furnace blower or sump pump and that runtime collapses to a few hours.</div></div>
      </div>
    </section>"""
# __DEEP_CONTENT_END__

def build_rss(items):
    xml_items = []
    for it in items[:50]:
        xml_items.append(
            "    <item>\n"
            f"      <title>{html.escape(it['title'])}</title>\n"
            f"      <link>{html.escape(normalize_url(it['link']))}</link>\n"
            f"      <guid isPermaLink=\"true\">{html.escape(normalize_url(it['link']))}</guid>\n"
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
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{inner}{TOOL_DEEP_CONTENT.get(slug, "")}'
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
            rows_html.append(f'<tr class="border-t border-stone-200"><td class="py-2.5 px-3 font-bold">{thk}" Thick</td><td class="py-2.5 px-3">{cuyd:.2f} yd³</td><td class="py-2.5 px-3 font-bold text-orange-700">{b80} bags</td><td class="py-2.5 px-3">{b60} bags</td><td class="py-2.5 px-3">${b80*6.25:,.0f} (bags) / ${max(2.0, cuyd)*165+150:,.0f} (truck)</td></tr>')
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
          <p class="text-sm text-stone-600 mt-4">Curious where these bag counts come from? See <a href="/tools/concrete-calculator.html#method" class="text-orange-600 font-bold hover:underline">how we calculate concrete quantities</a>, including bag yields and the 10% waste buffer.</p>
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
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{paint_calc_html(l, w, h)}<p class="text-sm text-stone-600 mt-6">Wondering how the gallon count is derived? Read <a href="/tools/paint-calculator.html#method" class="text-orange-600 font-bold hover:underline">our paint coverage method</a> &mdash; wall area, door/window deductions, and the 350 sq ft per gallon assumption.</p>'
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
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{gravel_calc_html(l, w, 3)}<p class="text-sm text-stone-600 mt-6">Yards vs. tons explained: see <a href="/tools/gravel-calculator.html#method" class="text-orange-600 font-bold hover:underline">how we calculate gravel quantities</a>, including material density and the 10% compaction allowance.</p>'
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
        body = f'<h1 class="text-3xl sm:text-4xl font-black text-stone-900 mb-2">{html.escape(title)}</h1><p class="text-stone-600 mb-6">{html.escape(desc)}</p>{fence_calc_html(run_ft, hgt)}<p class="text-sm text-stone-600 mt-6">How the picket, post and rail counts are figured: <a href="/tools/fence-calculator.html#method" class="text-orange-600 font-bold hover:underline">our fence material method</a>, including the 5% culling allowance.</p>'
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
        {generator_calc_html()}
        <p class="text-sm text-stone-600 mt-6">Running watts are only half the story &mdash; see <a href="/tools/generator-wattage.html#method" class="text-orange-600 font-bold hover:underline">how we size generators</a>, including motor-start surge and staggered starts.</p>"""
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
    <section class="mb-10 bg-white rounded-2xl border border-stone-200 p-6 sm:p-8">
      <h2 class="text-2xl font-black text-stone-900 mb-3">How we calculate</h2>
      <p class="text-stone-700 leading-relaxed mb-3">Every calculator on this site shows its working. Quantities start from plain geometry &mdash; slab volume, wall area, fence bays, appliance wattage &mdash; then apply the allowances tradespeople actually order by: 10% waste on concrete, 10% compaction on gravel, 5% culling on fence pickets, and motor-start surge on generator loads. Conversion factors come from manufacturer-published figures (for example Quikrete's bag yields and paint makers' coverage ranges), each tool page explains its own method with a worked example, and every price is a planning estimate you can edit to match your local store. Nothing here replaces measuring your own project or checking local code, but you can audit every number before you spend a dollar.</p>
      <ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed mb-3">
        <li><a href="/tools/concrete-calculator.html#method" class="text-orange-600 font-bold hover:underline">Concrete method</a> &mdash; bag yields, waste buffer, and the bag-vs-truck break-even.</li>
        <li><a href="/tools/paint-calculator.html#method" class="text-orange-600 font-bold hover:underline">Paint method</a> &mdash; why we use 350 sq ft per gallon and deduct doors and windows.</li>
        <li><a href="/tools/gravel-calculator.html#method" class="text-orange-600 font-bold hover:underline">Gravel method</a> &mdash; tons vs. yards, material densities, and compaction allowance.</li>
        <li><a href="/tools/fence-calculator.html#method" class="text-orange-600 font-bold hover:underline">Fence method</a> &mdash; 8 ft bays, real picket widths, and concrete per post.</li>
        <li><a href="/tools/generator-wattage.html#method" class="text-orange-600 font-bold hover:underline">Generator method</a> &mdash; running vs. starting watts and staggered motor starts.</li>
      </ul>
      <p class="text-sm text-stone-500">Methodology last reviewed: {now_dt:%B %d, %Y}.</p>
    </section>
    <section>
      <h2 class="text-2xl font-black text-stone-900 mb-4">Latest Contractor-Grade DIY Guides</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-5">{"".join(art_cards[:6]) if art_cards else "<p class=text-stone-600>Fresh homeowner guides publish daily.</p>"}</div>
    </section>"""
    (DIST / "index.html").write_text(render_page("US Home DIY Material & Backup Power Calculators (2026)", "Free concrete, paint, gravel, privacy fence, and home backup generator calculators with 2026 retail cost estimates and printable hardware store shopping lists.", home_body, "/"), encoding="utf-8")

    # 9. Build 5 AdSense-Mandatory Trust & Legal Pages
    privacy_content = f"""
<h1 class="text-3xl font-black text-stone-900 mb-2">Privacy Policy</h1>
<p class="text-sm text-stone-500 mb-6">Last updated: December 30, 2026</p>
<p class="mt-3 text-stone-700 leading-relaxed">This policy explains what information {SITE_NAME} (diyhousecalcs.com) collects, how third parties such as advertising partners may collect information when you use this site, and the choices you have. If anything here is unclear, contact us at <a class="text-orange-600 font-bold" href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Information we collect directly</h2>
<ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
  <li><strong>No account, no calculator data.</strong> {SITE_NAME} does not require registration, and all calculator math runs locally in your browser. The dimensions, prices and appliance selections you enter are not sent to or stored by us.</li>
  <li><strong>Email you send us.</strong> If you email us, we receive your email address and whatever you include in the message, and we use it only to reply and to handle your request.</li>
  <li><strong>Basic server and security logs.</strong> Our hosting provider may automatically log technical information such as your IP address, browser/user-agent string, the pages requested and timestamps, for operating the site, preventing abuse and diagnosing errors.</li>
</ul>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Advertising and third-party cookies (Google AdSense)</h2>
<p class="text-stone-700 leading-relaxed mb-3">We may display advertising on this site. If and when advertising is enabled &mdash; for example, if the site is approved for and begins using Google AdSense &mdash; Google and other third-party advertising vendors and ad networks may collect information about your visits to this and other websites in order to serve, personalize and measure ads. That collection may include:</p>
<ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
  <li><strong>Cookies and similar technologies.</strong> Third parties, including Google, may place and read cookies, web beacons or similar identifiers on your browser or device as a result of ad serving on this site.</li>
  <li><strong>Ad-serving data.</strong> Information such as your IP address, device and browser type, approximate location, the pages you view and your interactions with ads may be collected by those third parties.</li>
  <li><strong>Personalized advertising.</strong> Google may use cookies (including the DoubleClick cookie) to serve ads based on your prior visits to this website and other websites, and to report ad performance.</li>
</ul>
<p class="text-stone-700 leading-relaxed mt-3">We do not control the cookies or data collection of Google or other third-party vendors; their use of your information is governed by their own privacy policies. You can learn how Google uses information from sites that use its services at <a class="text-orange-600 font-bold hover:underline" href="https://policies.google.com/technologies/partner-sites" rel="noopener">policies.google.com/technologies/partner-sites</a>.</p>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Your choices and opt-outs</h2>
<ul class="list-disc pl-5 text-stone-700 space-y-1.5 leading-relaxed">
  <li><strong>Google personalized ads:</strong> you may opt out of personalized advertising through <a class="text-orange-600 font-bold hover:underline" href="https://adssettings.google.com" rel="noopener">Google Ads Settings</a> (adssettings.google.com).</li>
  <li><strong>Third-party vendors:</strong> you may opt out of some third-party vendors' use of cookies for personalized advertising at <a class="text-orange-600 font-bold hover:underline" href="https://www.aboutads.info/choices/" rel="noopener">aboutads.info/choices</a> or via the Network Advertising Initiative at <a class="text-orange-600 font-bold hover:underline" href="https://optout.networkadvertising.org/" rel="noopener">optout.networkadvertising.org</a>.</li>
  <li><strong>Browser controls:</strong> most browsers let you block or delete cookies and limit tracking in their privacy settings. Blocking cookies may affect how some sites (including ads on this one) work, but our calculators do not require cookies.</li>
  <li><strong>Consent where required:</strong> where applicable law requires consent for advertising cookies or personalized ads (for example for visitors in the EEA or UK), we will seek that consent before such technologies are used for those purposes, and you may withdraw it through the consent controls provided.</li>
</ul>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Outbound and affiliate links</h2>
<p class="text-stone-700 leading-relaxed">Some outbound links on this site may be affiliate links. If you click through to a retailer or other third-party site, that site may collect information about you under its own privacy policy, which we do not control. Affiliate relationships do not change the price you pay.</p>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">How we share information</h2>
<p class="text-stone-700 leading-relaxed">We do not sell personal information you provide to us (such as your email address). As described above, advertising and hosting providers may collect technical and ad-related information directly through their own technologies when you visit the site. We may disclose information if required by law or to protect the site against abuse.</p>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Your rights</h2>
<p class="text-stone-700 leading-relaxed">Depending on where you live, you may have rights to access, correct or delete personal information we hold about you (in practice, mainly email correspondence), or to object to certain processing. To make a request, email <a class="text-orange-600 font-bold" href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> and we will respond within a reasonable time.</p>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Children</h2>
<p class="text-stone-700 leading-relaxed">This site is intended for adults planning home projects and is not directed at children under 13. We do not knowingly collect personal information from children.</p>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Changes to this policy</h2>
<p class="text-stone-700 leading-relaxed">We may update this policy as the site changes &mdash; for example, if advertising is enabled or a new third-party service is added. The &ldquo;Last updated&rdquo; date above will change when we do, and the current version will always be posted on this page.</p>

<h2 class="text-xl font-black text-stone-900 mt-8 mb-2">Contact</h2>
<p class="text-stone-700 leading-relaxed">Questions about this Privacy Policy or your information: <a class="text-orange-600 font-bold" href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>
"""
    trust_pages = {
        "about.html": ("About DIYHouseCalcs", f"<h1>About {SITE_NAME}</h1><p class='mt-3 text-stone-700'>{SITE_NAME} builds fast, practical material estimators and printable hardware store checklists for US homeowners tackling concrete slabs, interior painting, gravel driveways, wood fencing, and home backup power projects.</p>"),
        "contact.html": ("Contact Us", f"<h1>Contact {SITE_NAME}</h1><p class='mt-3 text-stone-700'>Questions, formula feedback, or partnership inquiries? Email us at <a class='text-orange-600 font-bold' href='mailto:{CONTACT_EMAIL}'>{CONTACT_EMAIL}</a>.</p>"),
        "privacy.html": ("Privacy Policy", privacy_content),
        "terms.html": ("Terms of Use", f"<h1>Terms of Use</h1><p class='mt-3 text-stone-700'>All calculators and material checklists on {SITE_NAME} are provided free for informational DIY planning. Users are responsible for confirming measurements, local building codes, electrical safety requirements, and retail prices before purchasing materials.</p>"),
        "disclaimer.html": ("Estimator & Affiliate Disclaimer", f"<h1>Disclaimer</h1><p class='mt-3 text-stone-700'>Material quantities and 2026 US retail prices are estimates only. Electrical transfer switches and generator hookups should be installed by a licensed electrician. Some outbound links may be affiliate links that earn a small commission at no extra cost to you.</p>"),
    }
    trust_descs = {"privacy.html": "How DIYHouseCalcs handles your information, including advertising cookies from third parties such as Google AdSense, opt-out choices and contact details."}
    for fn, (t, content) in trust_pages.items():
        (DIST / fn).write_text(render_page(t, trust_descs.get(fn, t), f'<article class="max-w-3xl mx-auto bg-white rounded-2xl border border-stone-200 p-8 prose">{content}</article>', f"/{fn}"), encoding="utf-8")

    # 10. robots.txt, sitemap.xml, rss.xml
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    sm_entries = "\n".join(f"  <url><loc>{normalize_url(u)}</loc></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm_entries}\n</urlset>\n', encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(rss_items), encoding="utf-8")
    print(f"Built DIYHouseCalcs: {len(urls)} sitemap URLs + {len(rss_items)} Pin PNGs + rss.xml into dist/")


if __name__ == "__main__":
    build()