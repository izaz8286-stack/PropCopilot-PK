"""
PropCopilot PK - Agentic AI Real Estate Tax & Deal Assistant
Streamlit app for property dealers (and their buyers) in Pakistan.

Deploy: GitHub + Streamlit Community Cloud.
Dealer list, admin rights, official rates and API keys live in Streamlit "Secrets"
(never in this file). See the SETUP NOTES at the bottom of this file.
"""

import datetime as dt
import html
import os
import random
import re
import urllib.parse

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

# ----------------------------------------------------------------------------
# APP IDENTITY  (change the name here only - it updates everywhere)
# ----------------------------------------------------------------------------
APP_NAME = "PropCopilot PK"
APP_TAGLINE = "Agentic AI Real Estate Tax & Deal Assistant"
APP_VERSION = "v2.2.0"
VERSION_DATE = "20 Dec 2026"
OWNER_CONTACT = "Izaz - 0313 9873204"

st.set_page_config(page_title=APP_NAME, page_icon="🏡", layout="wide")

# ----------------------------------------------------------------------------
# LOOK & FEEL
# ----------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* One fixed light theme - readable on every device, even if the computer uses dark mode */
    :root {--green:#0b6e4f; --green-dark:#08553d; --text:#1f2937; --muted:#6b7280; --line:#e5e7eb; --soft:#f4f7f6;}
    .stApp, .stApp [data-testid="stAppViewContainer"], .stApp header {background:#ffffff !important;}
    .stApp, .stApp p, .stApp span, .stApp label, .stApp li, .stApp div, .stApp h1, .stApp h2, .stApp h3,
    .stApp h4, .stApp h5, .stApp td, .stApp th {color: var(--text);}
    section[data-testid="stSidebar"] {background: var(--soft) !important; border-right:1px solid var(--line);}
    section[data-testid="stSidebar"] * {color: var(--text) !important;}
    .stApp input, .stApp textarea, .stApp [data-baseweb="select"] > div, .stApp [data-baseweb="input"] > div {
        background:#ffffff !important; color: var(--text) !important; border-color:#d1d5db !important;}
    .stApp [data-baseweb="popover"] li, .stApp [data-baseweb="menu"] * {background:#fff !important; color:var(--text) !important;}
    .stApp input::placeholder, .stApp textarea::placeholder {color:#9ca3af !important;}

    .topbar {background: var(--green); border-radius:12px; padding:16px 22px; margin-bottom:12px;
             display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;}
    .topbar .t1 {color:#fff !important; font-size:1.6rem; font-weight:700; margin:0;}
    .topbar .t2 {color:#d1fae5 !important; font-size:.92rem; margin:0;}
    .topbar .who {color:#fff !important; background:rgba(255,255,255,.15); padding:6px 14px; border-radius:8px;
                  font-weight:600; font-size:.9rem;}
    .version {background:#fff; color: var(--green) !important; padding:1px 8px; border-radius:6px;
              font-size:.72rem; font-weight:700; margin-left:8px; vertical-align:middle;}

    .card {background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px 18px;}
    .price-card {background:#fff; border:1px solid var(--line); border-left:5px solid var(--green);
                 border-radius:12px; padding:16px 20px;}
    .price-card .lbl {color: var(--muted) !important; font-size:.85rem;}
    .price-card .mid {color: var(--text) !important; font-size:1.15rem; font-weight:600; margin-bottom:6px;}
    .price-card .big {color: var(--green) !important; font-size:1.7rem; font-weight:700;}
    .pill {display:inline-block; background:#ecfdf5; color: var(--green) !important; border:1px solid #a7f3d0;
           border-radius:6px; padding:2px 10px; margin:2px; font-size:.8rem; font-weight:600;}
    .welcome {text-align:center; padding:36px 16px;}
    .welcome h3 {color: var(--green) !important;}
    .step {display:inline-block; background: var(--soft); border:1px solid var(--line); border-radius:8px;
           padding:8px 14px; margin:4px; color: var(--text) !important; font-size:.88rem;}
    .note, .note * {font-size:.8rem; color: var(--muted) !important;}

    div.stButton > button, div.stDownloadButton > button, a[data-testid="stLinkButton"] {
        border-radius:8px !important; font-weight:600 !important; cursor:pointer !important;
        background:#fff !important; color: var(--green) !important; border:1px solid var(--green) !important;}
    div.stButton > button p, div.stDownloadButton > button p, a[data-testid="stLinkButton"] p {color:inherit !important;}
    div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"],
    a[data-testid="stLinkButton"][kind="primary"], div.stFormSubmitButton > button {
        background: var(--green) !important; color:#fff !important; border-color: var(--green) !important;}
    div.stButton > button:hover, div.stDownloadButton > button:hover {background:#ecfdf5 !important;}
    div.stButton > button[kind="primary"]:hover, div.stDownloadButton > button[kind="primary"]:hover {
        background: var(--green-dark) !important;}
    div.stFormSubmitButton > button * , div.stButton > button[kind="primary"] *,
    div.stDownloadButton > button[kind="primary"] *, a[data-testid="stLinkButton"][kind="primary"] * {color:#fff !important;}

    .stTabs [role="tablist"] {border-bottom:1px solid var(--line);}
    .stTabs button[role="tab"] {cursor:pointer;}
    .stTabs button[role="tab"] p {color: var(--muted) !important; font-weight:600;}
    .stTabs button[role="tab"][aria-selected="true"] p {color: var(--green) !important;}
    [data-testid="stMetric"] {background:#fff; border:1px solid var(--line); border-radius:10px; padding:10px 14px;}
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {font-size:1.3rem !important; color: var(--green) !important;
                                                                     font-weight:700;}
    [data-testid="stChatMessage"] {background: var(--soft); border-radius:10px;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# DATA: SOCIETIES, BLOCKS AND OFFICIAL RATES
# Default rates per marla (possession, middle plot, society grid, cash). Researched Dec 2026
# from Zameen.com price index (Jul 2026 data) and society payment plans.
# The ADMIN can override any rate in Secrets under [rates] - dealers cannot.
# ----------------------------------------------------------------------------
SQFT_PER_MARLA = 225
RATES_SOURCE = "Zameen.com price index (Jul 2026) and society payment plans"
RATES_UPDATED = "20 Dec 2026"  # admin can override with rates_updated = "..." in Secrets

SOCIETIES = {
    "Lahore Motorway City (LMC)": {
        "active": True,
        "map_query": "Lahore Motorway City, Lahore, Pakistan",
        "plan_image": "assets/lmc_master_plan.jpg",  # optional: add the official master plan here
        "blocks": {
            # block: [sector, default rate per marla, WAPDA available?]
            "Block P": ["Main LMC", 650_000, True],
            "Block Q": ["Main LMC", 560_000, True],
            "Block R": ["Main LMC", 820_000, True],
            "Block S": ["Main LMC", 950_000, True],
            "Block S Homes": ["Main LMC", 620_000, True],
            "Block T": ["Main LMC", 900_000, True],
            "Block T Prime": ["Main LMC", 850_000, True],
            "Block U": ["Main LMC", 600_000, True],
            "Overseas Premium Block": ["Dream Orchards", 450_000, False],
            "Overseas Block": ["Dream Orchards", 380_000, False],
            "Garden Block": ["Dream Orchards", 320_000, False],
            "Trust Prime Block": ["Trust Sector", 250_000, False],
        },
    },
    "Lake City (coming soon)": {"active": False, "blocks": {}},
    "Bahria Town Lahore (coming soon)": {"active": False, "blocks": {}},
}

PLOT_SIZES = {
    "3 Marla": 3, "3.5 Marla": 3.5, "5 Marla": 5, "7 Marla": 7, "10 Marla": 10,
    "1 Kanal (20 Marla)": 20, "2 Kanal (40 Marla)": 40,
}

DEFAULT_SETTINGS = {
    "dealer_margin": 0.03,          # max % a dealer may add to / take off the official price
    "corner_premium": 0.10,
    "main_road_premium": 0.10,
    "park_premium": 0.05,
    "wapda_premium": 0.04,
    "file_factor": 0.65,            # file price as share of possession price
    "installment_premium": 0.12,
    "down_payment": 0.20,
    "possession_payment": 0.10,
    "installment_months": 42,
    "k236_filer": 0.0125,           # Tax Year 2026-27 - verify on FBR IRIS
    "k236_nonfiler_upto_50m": 0.105,
    "k236_nonfiler_50_100m": 0.145,
    "k236_nonfiler_above_100m": 0.185,
    "c236_filer": 0.0275,
    "c236_nonfiler": 0.115,
    "stamp_duty": 0.01,
    "transfer_fee_per_marla": 5_000,
    "commission": 0.01,
}

SETTING_LABELS = {
    "dealer_margin": "Max dealer price change (%)",
    "corner_premium": "Corner premium (%)", "main_road_premium": "Main road premium (%)",
    "park_premium": "Park facing premium (%)", "wapda_premium": "WAPDA premium (%)",
    "file_factor": "File price as % of possession", "installment_premium": "Installment premium (%)",
    "down_payment": "Down payment (%)", "possession_payment": "Possession payment (%)",
    "installment_months": "Installment months", "k236_filer": "236K filer (%)",
    "k236_nonfiler_upto_50m": "236K non-filer up to 5 Cr (%)", "k236_nonfiler_50_100m": "236K non-filer 5-10 Cr (%)",
    "k236_nonfiler_above_100m": "236K non-filer above 10 Cr (%)", "c236_filer": "236C seller filer (%)",
    "c236_nonfiler": "236C seller non-filer (%)", "stamp_duty": "Stamp duty (%)",
    "transfer_fee_per_marla": "Transfer fee per marla (PKR)", "commission": "Dealer commission (%)",
}
NOT_PERCENT = {"installment_months", "transfer_fee_per_marla"}


# ----------------------------------------------------------------------------
# SECRETS HELPERS
# ----------------------------------------------------------------------------
def get_secret(path, default=None):
    try:
        node = st.secrets
        for key in path:
            node = node[key]
        return node
    except Exception:
        return default


def norm_phone(number) -> str:
    digits = "".join(ch for ch in str(number) if ch.isdigit())
    if digits.startswith("0092"):
        digits = digits[4:]
    elif digits.startswith("92") and len(digits) == 12:
        digits = digits[2:]
    if len(digits) == 10 and digits.startswith("3"):
        digits = "0" + digits
    return digits


def load_dealers() -> dict:
    raw = get_secret(["dealers"], []) or []
    if isinstance(raw, dict):
        raw = list(raw.values())
    out = {}
    for rec in raw:
        rec = dict(rec)
        phone = norm_phone(rec.get("phone", ""))
        if not phone:
            continue
        out[phone] = {
            "id": phone,
            "name": str(rec.get("name", "Dealer")).strip(),
            "whatsapp": "92" + phone[1:] if phone.startswith("0") else phone,
            "code": str(rec.get("dealer_id", rec.get("code", ""))).strip(),
            "valid_until": str(rec.get("valid_until", "")).strip(),
            "active": rec.get("active", True) not in (False, "no", "No", "false"),
            "admin": rec.get("role", "") == "admin",
        }
    return out


def access_problem(d: dict):
    if not d["active"]:
        return "Your access is paused."
    if d["valid_until"]:
        try:
            if dt.date.today() > dt.date.fromisoformat(d["valid_until"]):
                return f"Your subscription ended on {d['valid_until']}."
        except ValueError:
            pass
    return None


def official_settings() -> dict:
    s = DEFAULT_SETTINGS.copy()
    for k, v in (get_secret(["settings"], {}) or {}).items():
        if k in s:
            s[k] = float(v)
    s.update(st.session_state.get("admin_settings_preview", {}))
    return s


def official_rates() -> pd.DataFrame:
    overrides = dict(get_secret(["rates"], {}) or {})
    overrides.update(st.session_state.get("admin_rates_preview", {}))
    rows = []
    for soc, info in SOCIETIES.items():
        for blk, (sector, rate, wapda) in info["blocks"].items():
            rows.append({"Society": soc, "Sector": sector, "Block": blk,
                         "Rate per Marla (PKR)": float(overrides.get(blk, rate)), "WAPDA available": wapda})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# STATE
# ----------------------------------------------------------------------------
for key, val in {"dealer": None, "history": [], "chat": []}.items():
    if key not in st.session_state:
        st.session_state[key] = val
if "quote_id" not in st.session_state:
    st.session_state.quote_id = f"PC-{random.randint(10000, 99999)}"

S = official_settings()
RATES = official_rates()


# ----------------------------------------------------------------------------
# FORMAT HELPERS
# ----------------------------------------------------------------------------
def pkr(amount: float) -> str:
    amount = float(amount)
    if abs(amount) >= 10_000_000:
        words = f"{amount / 10_000_000:.2f} Crore"
    elif abs(amount) >= 100_000:
        words = f"{amount / 100_000:.2f} Lakh"
    else:
        words = f"{amount:,.0f}"
    return f"PKR {amount:,.0f} ({words})"


def short_pkr(amount: float) -> str:
    amount = float(amount)
    if abs(amount) >= 10_000_000:
        return f"{amount / 10_000_000:.2f} Cr"
    if abs(amount) >= 100_000:
        return f"{amount / 100_000:.2f} Lac"
    return f"{amount:,.0f}"


# ----------------------------------------------------------------------------
# PRICING ENGINE
# ----------------------------------------------------------------------------
def block_info(society, block):
    row = RATES[(RATES["Society"] == society) & (RATES["Block"] == block)]
    if row.empty:
        return 0.0, False, ""
    r = row.iloc[0]
    return float(r["Rate per Marla (PKR)"]), bool(r["WAPDA available"]), r["Sector"]


def k236_rate(value, filer):
    if filer:
        return S["k236_filer"]
    if value <= 50_000_000:
        return S["k236_nonfiler_upto_50m"]
    if value <= 100_000_000:
        return S["k236_nonfiler_50_100m"]
    return S["k236_nonfiler_above_100m"]


def calculate(inp: dict) -> dict:
    rate, _, sector = block_info(inp["society"], inp["block"])
    marlas = PLOT_SIZES[inp["size"]]
    base = rate * marlas

    adj = []
    if inp.get("corner"):
        adj.append(("Corner plot", S["corner_premium"]))
    if inp["position"] == "Facing main road / boulevard":
        adj.append(("Main road / boulevard facing", S["main_road_premium"]))
    elif inp["position"] == "Park facing":
        adj.append(("Park facing", S["park_premium"]))
    if inp["electricity"] == "WAPDA":
        adj.append(("WAPDA electricity", S["wapda_premium"]))

    possession_price = base * (1 + sum(a for _, a in adj))
    official_cash = possession_price * (1.0 if inp["status"] == "Possession" else S["file_factor"])
    margin = max(-S["dealer_margin"], min(S["dealer_margin"], inp.get("margin", 0.0)))
    cash_price = official_cash * (1 + margin)

    if inp["payment"] == "Installments":
        deal_price = cash_price * (1 + S["installment_premium"])
        official_deal = official_cash * (1 + S["installment_premium"])
        down = deal_price * S["down_payment"]
        at_pos = deal_price * S["possession_payment"]
        months = int(S["installment_months"])
        plan = {"down": down, "monthly": (deal_price - down - at_pos) / months, "months": months,
                "at_possession": at_pos}
    else:
        deal_price, official_deal, plan = cash_price, official_cash, None

    k_rate = k236_rate(deal_price, inp["buyer_filer"])
    taxes_on = inp.get("include_taxes", True)
    buyer_tax = deal_price * k_rate if taxes_on else 0
    stamp = deal_price * S["stamp_duty"] if taxes_on else 0
    transfer = S["transfer_fee_per_marla"] * marlas
    commission = deal_price * S["commission"] if inp.get("include_commission", True) else 0
    seller_rate = S["c236_filer"] if inp.get("seller_filer", True) else S["c236_nonfiler"]
    filer_saving = deal_price * (k_rate - S["k236_filer"]) if (not inp["buyer_filer"] and taxes_on) else 0

    return {**inp, "sector": sector, "marlas": marlas, "sqft": marlas * SQFT_PER_MARLA, "rate": rate,
            "base": base, "adjustments": adj, "official_cash": official_cash, "official_deal": official_deal,
            "margin": margin, "cash_price": cash_price, "deal_price": deal_price, "plan": plan,
            "k_rate": k_rate, "buyer_tax": buyer_tax, "stamp": stamp, "transfer": transfer,
            "commission": commission, "buyer_total": deal_price + buyer_tax + stamp + transfer + commission,
            "seller_rate": seller_rate, "seller_tax": deal_price * seller_rate, "filer_saving": filer_saving}


# ----------------------------------------------------------------------------
# QUOTE OUTPUTS: WhatsApp text and PDF
# ----------------------------------------------------------------------------
def quote_text(q, dealer_name, quote_id) -> str:
    lines = [
        f"🏡 *{APP_NAME} - Property Quote* ({quote_id})",
        f"Dealer: {dealer_name}",
        f"Date: {dt.date.today():%d %b %Y} (valid 7 days)",
        "",
        f"📍 {q['society']} - {q['block']} ({q['sector']})",
        f"📐 {q['size']} ({q['sqft']:,.0f} sq ft)",
        f"🏷️ {q['status']} | {q['position']}{' | Corner' if q['corner'] else ''} | {q['electricity']}",
        f"💳 {q['payment']}",
        "",
        f"Official price: {pkr(q['official_deal'])}",
        f"Dealer's offer: {pkr(q['deal_price'])}",
    ]
    if q["plan"]:
        p = q["plan"]
        lines += [f"  • Down payment: {pkr(p['down'])}",
                  f"  • Monthly: {pkr(p['monthly'])} x {p['months']} months",
                  f"  • At possession: {pkr(p['at_possession'])}"]
    lines += [f"FBR 236K buyer tax ({q['k_rate']*100:.2f}%): {pkr(q['buyer_tax'])}",
              f"Stamp duty: {pkr(q['stamp'])}",
              f"Society transfer fee (est.): {pkr(q['transfer'])}"]
    if q["commission"]:
        lines.append(f"Dealer commission: {pkr(q['commission'])}")
    lines += ["", f"✅ *Total buyer cost: {pkr(q['buyer_total'])}*",
              f"Buyer status: {'Filer' if q['buyer_filer'] else 'Non-filer'}"]
    if q["filer_saving"] > 0:
        lines.append(f"💡 Becoming a filer could save about {pkr(q['filer_saving'])}")
    lines += ["", "اردو خلاصہ:", f"پلاٹ: {q['block']}، {q['size']}",
              f"کل لاگت (ٹیکس سمیت): {short_pkr(q['buyer_total'])} روپے", "",
              "_Estimate only. Final price depends on the actual plot, society dues and FBR valuation._"]
    return "\n".join(lines)


def _latin(text) -> str:
    """PDF core fonts only support Latin-1: swap unsupported characters."""
    swaps = {"–": "-", "—": "-", "•": "-", "×": "x", "≤": "<=", "’": "'", "‘": "'", "“": '"', "”": '"'}
    text = str(text)
    for a, b in swaps.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def quote_pdf(q, dealer_name, quote_id) -> bytes:
    from fpdf import FPDF

    green, light, dark = (11, 110, 79), (232, 246, 239), (30, 30, 30)
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    # Header band
    pdf.set_fill_color(*green)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(12, 8)
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 9, _latin(APP_NAME), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(12)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _latin(APP_TAGLINE), new_x="LMARGIN", new_y="NEXT")
    pdf.set_xy(120, 9)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(78, 6, _latin(f"Quote {quote_id}"), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_xy(120, 15)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(78, 5, _latin(f"{dt.date.today():%d %b %Y} - valid 7 days"), align="R")
    pdf.set_xy(120, 20)
    pdf.cell(78, 5, _latin(dealer_name), align="R")

    pdf.set_text_color(*dark)
    pdf.set_y(42)

    def section(title):
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(*green)
        pdf.cell(0, 8, _latin(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*dark)

    def row(label, value, shade=False, bold=False):
        pdf.set_fill_color(*light)
        pdf.set_font("Helvetica", "B" if bold else "", 10)
        pdf.cell(95, 8, _latin(label), border="B", fill=shade)
        pdf.cell(91, 8, _latin(value), border="B", fill=shade, align="R", new_x="LMARGIN", new_y="NEXT")

    section("Property")
    details = [("Society", q["society"]), ("Block / Sector", f"{q['block']} ({q['sector']})"),
               ("Plot size", f"{q['size']} ({q['sqft']:,.0f} sq ft)"),
               ("Location", f"{q['position']}{' + Corner' if q['corner'] else ''}"),
               ("Status", q["status"]), ("Electricity", q["electricity"]), ("Payment", q["payment"]),
               ("Buyer tax status", "Filer" if q["buyer_filer"] else "Non-filer")]
    for i, (a, b) in enumerate(details):
        row(a, b, shade=i % 2 == 0)

    section("Price")
    row("Official price (set by admin)", pkr(q["official_deal"]), True)
    row(f"Dealer's offer ({q['margin']*100:+.1f}%)", pkr(q["deal_price"]), False, True)
    if q["plan"]:
        p = q["plan"]
        row("Down payment", pkr(p["down"]), True)
        row(f"Monthly installment x {p['months']}", pkr(p["monthly"]))
        row("At possession", pkr(p["at_possession"]), True)

    section("Buyer costs")
    row(f"FBR 236K advance tax ({q['k_rate']*100:.2f}%)", pkr(q["buyer_tax"]), True)
    row(f"Stamp duty ({S['stamp_duty']*100:.1f}%)", pkr(q["stamp"]))
    row("Society transfer fee (estimate)", pkr(q["transfer"]), True)
    row(f"Dealer commission ({S['commission']*100:.1f}%)", pkr(q["commission"]))

    pdf.ln(4)
    pdf.set_fill_color(*green)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(95, 12, "  TOTAL BUYER COST", fill=True)
    pdf.cell(91, 12, _latin(pkr(q["buyer_total"])) + "  ", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*dark)

    if q["filer_saving"] > 0:
        pdf.ln(3)
        pdf.set_font("Helvetica", "I", 10)
        pdf.multi_cell(0, 6, _latin(f"Tip: becoming a tax filer could save about {pkr(q['filer_saving'])} "
                                    "in 236K tax on this deal."))

    pdf.ln(6)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(110, 110, 110)
    pdf.multi_cell(0, 4.5, _latin(
        "Estimate only. Final price depends on the actual plot, society dues and FBR valuation (FBR charges tax "
        "on the higher of FBR valuation and declared value). Tax rates: Tax Year 2026-27, verify on FBR IRIS. "
        f"Generated by {APP_NAME} {APP_VERSION}."))
    return bytes(pdf.output())


def wa_link(number: str, text: str) -> str:
    digits = norm_phone(number)
    if digits.startswith("0"):
        digits = "92" + digits[1:]
    base = f"https://api.whatsapp.com/send?phone={digits}" if digits else "https://api.whatsapp.com/send?"
    sep = "&" if digits else ""
    return f"{base}{sep}text={urllib.parse.quote(text)}"



# ----------------------------------------------------------------------------
# AGENTIC SMART FILL: one sentence (English / Urdu / Roman Urdu) -> fills the whole form
# ----------------------------------------------------------------------------
POSITIONS = ["Middle / inner street", "Facing main road / boulevard", "Park facing"]


def parse_rules(text: str) -> dict:
    """Free fallback parser (works without an API key)."""
    t = " " + text.lower().replace("-", " ") + " "
    out = {}
    for blk in sorted(RATES["Block"], key=len, reverse=True):  # longest name first ("Block T Prime" before "Block T")
        short = re.sub(r"\s+", " ", blk.lower().replace("block", "")).strip()
        if f" {blk.lower()} " in t or re.search(rf"\b(block|blk)\s+{re.escape(short)}\b", t) \
                or (len(short) > 3 and short in t):
            out["block"] = blk
            break
    m = re.search(r"(\d+(?:\.\d+)?)\s*(marla|mrla|kanal|canal)", t)
    if m:
        n, unit = float(m.group(1)), m.group(2)
        marlas = n * 20 if unit in ("kanal", "canal") else n
        for label, val in PLOT_SIZES.items():
            if val == marlas:
                out["size"] = label
    if re.search(r"corner|kona|کارنر", t):
        out["corner"] = True
    if re.search(r"main road|boulevard|main boulevard|road facing|سڑک", t):
        out["position"] = POSITIONS[1]
    elif re.search(r"park", t):
        out["position"] = POSITIONS[2]
    elif re.search(r"middle|inner|street|gali", t):
        out["position"] = POSITIONS[0]
    if re.search(r"\bfile\b|non possession|فائل", t):
        out["status"] = "File"
    elif re.search(r"possession|qabza|قبضہ", t):
        out["status"] = "Possession"
    if re.search(r"non ?filer|not a filer|filer nahi", t):
        out["filer"] = False
    elif re.search(r"\bfiler\b", t):
        out["filer"] = True
    if re.search(r"wapda|واپڈا", t):
        out["electricity"] = "WAPDA"
    elif re.search(r"grid|society bijli", t):
        out["electricity"] = "Society grid"
    if re.search(r"install|qist|aqsat|اقساط|قسط", t):
        out["payment"] = "Installments"
    elif re.search(r"cash|naqad|lump|one time|نقد", t):
        out["payment"] = "Cash"
    m = re.search(r"(\d+(?:\.\d+)?)\s*(lakh|lac|crore|cr)\b", t)
    if m:
        out["budget"] = float(m.group(1)) * (10_000_000 if m.group(2) in ("crore", "cr") else 100_000)
    return out


def parse_ai(text: str, key: str):
    """Ask Groq to turn the sentence into structured fields. Returns dict or None."""
    import json

    prompt = (
        "Extract plot search details from the user's message (English, Urdu or Roman Urdu). Reply with JSON only, "
        "using these keys and ONLY these allowed values (omit a key if not mentioned):\n"
        f"block: one of {list(RATES['Block'])}\n"
        f"size: one of {list(PLOT_SIZES.keys())}\n"
        f"position: one of {POSITIONS}\n"
        "corner: true/false\nstatus: 'Possession' or 'File'\nfiler: true/false\n"
        "electricity: 'WAPDA' or 'Society grid'\npayment: 'Cash' or 'Installments'\n"
        "budget: number in PKR\n\nMessage: " + text)
    for model in [get_secret(["GROQ_MODEL"]), "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "llama-3.1-8b-instant"]:
        if not model:
            continue
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=30,
                              headers={"Authorization": f"Bearer {key}"},
                              json={"model": model, "temperature": 0, "max_tokens": 300,
                                    "response_format": {"type": "json_object"},
                                    "messages": [{"role": "user", "content": prompt}]})
            if r.status_code == 200:
                return json.loads(r.json()["choices"][0]["message"]["content"])
            if r.status_code in (401, 403):
                return None
        except Exception:
            continue
    return None


def smart_fill():
    """Button callback: reads the sentence, fills the sidebar, reports what is still missing."""
    text = st.session_state.get("smart_text", "").strip()
    if not text:
        return
    key = get_secret(["GROQ_API_KEY"])
    found = (parse_ai(text, key) if key else None) or {}
    rules = parse_rules(text)
    for k, v in rules.items():  # rules fill any gaps the AI missed
        found.setdefault(k, v)
    ss = st.session_state
    filled = []
    society = next(s for s, v in SOCIETIES.items() if v["active"])
    if found.get("block") in list(RATES["Block"]):
        ss["society"], ss["sector"], ss["block"] = society, "All sectors", found["block"]
        filled.append(found["block"])
    elif not ss.get("society"):
        ss["society"] = society
    if found.get("size") in PLOT_SIZES:
        ss["size"] = found["size"]; filled.append(found["size"])
    if found.get("position") in POSITIONS:
        ss["position"] = found["position"]; filled.append(found["position"])
    if isinstance(found.get("corner"), bool):
        ss["corner"] = found["corner"]
        if found["corner"]:
            filled.append("Corner")
    if found.get("status") in ("Possession", "File"):
        ss["status"] = "Possession" if found["status"] == "Possession" else "File (non-possession)"
        filled.append(found["status"])
    if isinstance(found.get("filer"), bool):
        ss["filer"] = "Filer (on ATL)" if found["filer"] else "Non-filer"
        filled.append("Filer" if found["filer"] else "Non-filer")
    if found.get("electricity") in ("WAPDA", "Society grid"):
        ss["elec"] = found["electricity"]; filled.append(found["electricity"])
    if found.get("payment") in ("Cash", "Installments"):
        ss["pay"] = "Cash (one time)" if found["payment"] == "Cash" else "Installments"
        filled.append(found["payment"])
    try:
        ss["smart_budget"] = float(found.get("budget") or 0)
    except (TypeError, ValueError):
        ss["smart_budget"] = 0
    engine = "AI" if key else "basic mode"
    ss["smart_msg"] = (f"✅ Filled by {engine}: " + ", ".join(filled)) if filled else \
        "🤔 I couldn't find plot details. Try: '5 marla corner plot in Block S, installments, non-filer'."

# ----------------------------------------------------------------------------
# MODE: DEALER (login) or BUYER (?mode=buyer&dealer=03XXXXXXXXX)
# ----------------------------------------------------------------------------
def hero(right_html=""):
    st.markdown(
        f"""<div class="topbar"><div><p class="t1">🏡 {html.escape(APP_NAME)}<span class="version">{APP_VERSION}</span></p>
        <p class="t2">{html.escape(APP_TAGLINE)}</p></div><div>{right_html}</div></div>""",
        unsafe_allow_html=True)


params = st.query_params
dealers = load_dealers()
buyer_mode = params.get("mode", "") == "buyer"

if buyer_mode:
    d = dealers.get(norm_phone(params.get("dealer", "")))
    if not d or access_problem(d):
        hero()
        st.error("This buyer link is not active. Please contact your property dealer.")
        st.stop()
    active = d
else:
    if st.session_state.dealer is None:
        hero('<span class="who">🔐 Dealer Login</span>')
        c1, c2 = st.columns([1, 1.3])
        with c1:
            with st.form("login"):
                st.markdown("#### Welcome back 👋")
                phone_in = st.text_input("Registered mobile number", placeholder="03XX XXXXXXX")
                code_in = st.text_input("Dealer ID number", type="password")
                ok = st.form_submit_button("Login", type="primary", width="stretch")
            if ok:
                d = dealers.get(norm_phone(phone_in))
                if not d:
                    st.error(f"This number is not registered. To buy access, contact {OWNER_CONTACT}.")
                elif not d["code"]:
                    st.error(f"Your Dealer ID is not set up yet. Contact {OWNER_CONTACT}.")
                elif code_in.strip() != d["code"]:
                    st.error("Mobile number and Dealer ID do not match.")
                elif access_problem(d):
                    st.error(f"{access_problem(d)} To renew, contact {OWNER_CONTACT}.")
                else:
                    # fresh, blank screen for every login
                    for k in list(st.session_state.keys()):
                        del st.session_state[k]
                    st.session_state.dealer = d
                    st.rerun()
        with c2:
            st.markdown(
                """<div class="card"><h4 style="margin-top:0">Why dealers use it</h4>
                <span class="pill">⚡ Quote in 30 seconds</span><span class="pill">🧾 FBR 236K / 236C</span>
                <span class="pill">💳 Installment plans</span><span class="pill">🤖 AI assistant (Urdu/English)</span>
                <span class="pill">📄 PDF quotes</span><span class="pill">💬 WhatsApp sharing</span>
                <span class="pill">🗺️ Society map</span><p class="note" style="margin-top:12px">
                Prices are set centrally by the admin, so every buyer sees fair, consistent rates.</p></div>""",
                unsafe_allow_html=True)
        st.caption(f"{APP_NAME} {APP_VERSION} · Buyer? Ask your dealer for the buyer link.")
        st.stop()
    active = st.session_state.dealer

is_admin = (not buyer_mode) and active.get("admin", False)

# ----------------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------------
role = "Buyer view" if buyer_mode else ("Admin" if is_admin else "Dealer")
hero(f'<span class="who">👤 {html.escape(active["name"])} · {role}</span>')
if not buyer_mode:
    hc1, hc2 = st.columns([5, 1])
    with hc1:
        if active["valid_until"]:
            st.caption(f"Access valid until {active['valid_until']}")
    with hc2:
        if st.button("🚪 Logout", width="stretch"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

# ----------------------------------------------------------------------------
# SIDEBAR - everything starts blank
# ----------------------------------------------------------------------------
PICK = "Select..."
with st.sidebar:
    st.markdown("## 🔎 Property details")
    st.caption("Fill each step - the quote appears when all are selected.")
    active_socs = [s for s, v in SOCIETIES.items() if v["active"]]
    society = st.selectbox("1. Society", list(SOCIETIES.keys()), index=None, placeholder=PICK, key="society")
    if society and not SOCIETIES[society]["active"]:
        st.info("Coming soon - please choose Lahore Motorway City.")
        society = None

    block = sector = None
    if society:
        bdf = RATES[RATES["Society"] == society]
        sector = st.selectbox("2. Sector", ["All sectors"] + sorted(bdf["Sector"].unique()), index=None,
                              placeholder=PICK, key="sector")
        opts = bdf if sector in (None, "All sectors") else bdf[bdf["Sector"] == sector]
        block = st.selectbox("3. Block", list(opts["Block"]), index=None, placeholder=PICK, key="block")
    else:
        st.selectbox("2. Sector", [], index=None, placeholder="Choose society first", disabled=True)
        st.selectbox("3. Block", [], index=None, placeholder="Choose society first", disabled=True)

    size = st.selectbox("4. Plot size", list(PLOT_SIZES.keys()), index=None, placeholder=PICK, key="size")
    if size:
        st.caption(f"= {PLOT_SIZES[size] * SQFT_PER_MARLA:,.0f} sq ft")

    position = st.radio("5. Plot location", ["Middle / inner street", "Facing main road / boulevard",
                                             "Park facing"], index=None, key="position")
    corner = st.checkbox("Corner plot", key="corner")
    status_raw = st.radio("6. Possession or file", ["Possession", "File (non-possession)"], index=None,
                          horizontal=True, key="status")
    filer_raw = st.radio("7. Buyer tax status", ["Filer (on ATL)", "Non-filer"], index=None, horizontal=True,
                         key="filer")
    electricity = st.radio("8. Electricity", ["WAPDA", "Society grid"], index=None, horizontal=True, key="elec")
    if block and electricity == "WAPDA" and not block_info(society, block)[1]:
        st.caption("⚠️ WAPDA may not be available in this block yet - confirm with the society.")
    pay_raw = st.radio("9. Payment", ["Cash (one time)", "Installments"], index=None, horizontal=True, key="pay")

    margin = 0.0
    if not buyer_mode:
        lim = S["dealer_margin"] * 100
        margin = st.slider(f"Your price adjustment (±{lim:.0f}% allowed)", -lim, lim, 0.0, 0.5,
                           key="margin") / 100
    with st.expander("More options"):
        include_taxes = st.checkbox("Include FBR tax & stamp duty", value=True, key="taxes")
        include_commission = st.checkbox("Include dealer commission", value=not buyer_mode, key="comm")
        seller_filer = st.checkbox("Seller is a filer", value=True, key="sfiler")
    st.markdown("---")
    st.caption(f"{APP_NAME} {APP_VERSION} · {VERSION_DATE}")

required = {"Society": society, "Block": block, "Plot size": size, "Location": position,
            "Possession/file": status_raw, "Tax status": filer_raw, "Electricity": electricity,
            "Payment": pay_raw}
missing = [k for k, v in required.items() if not v]
ready = not missing

q = None
if ready:
    q = calculate(dict(society=society, block=block, size=size, corner=corner, position=position,
                       status="Possession" if status_raw == "Possession" else "File",
                       buyer_filer=filer_raw.startswith("Filer"), electricity=electricity,
                       payment="Cash" if pay_raw.startswith("Cash") else "Installments", margin=margin,
                       include_taxes=include_taxes, include_commission=include_commission,
                       seller_filer=seller_filer))
quote_id = st.session_state.quote_id


def welcome(msg="Start by choosing your property details in the left panel."):
    done = len(required) - len(missing)
    st.markdown(
        f"""<div class="welcome"><h3>👈 {msg}</h3>
        <p class="note">{done} of {len(required)} steps done</p>
        {''.join(f'<span class="step">{k}</span>' for k in missing)}</div>""",
        unsafe_allow_html=True)
    st.progress(done / len(required))


# ----------------------------------------------------------------------------
# TABS
# ----------------------------------------------------------------------------
names = ["💰 Quote & Tax", "🏘️ Compare Blocks", "🤖 AI Chat", "🗺️ Society Map", "📲 Share Quote"]
if not buyer_mode:
    names.append("🔗 Buyer Link")
if is_admin:
    names.append("🛡️ Admin")
tabs = st.tabs(names)

# --- QUOTE ---------------------------------------------------------------------
with tabs[0]:
    if not ready:
        welcome()
    else:
        c1, c2 = st.columns([3, 2])
        with c1:
            st.markdown(f"### {q['block']} · {q['size']}")
            st.markdown(f'<span class="pill">{q["society"]}</span><span class="pill">{q["status"]}</span>'
                        f'<span class="pill">{q["position"]}</span>'
                        f'{"<span class=pill>Corner</span>" if q["corner"] else ""}'
                        f'<span class="pill">{q["electricity"]}</span><span class="pill">{q["payment"]}</span>',
                        unsafe_allow_html=True)
            st.markdown(
                f"""<div class="price-card" style="margin-top:12px">
                <div class="lbl">Official price (set by admin)</div><div class="mid">{pkr(q['official_deal'])}</div>
                <div class="lbl" style="margin-top:8px">Dealer's offer ({q['margin']*100:+.1f}%)</div>
                <div class="mid">{pkr(q['deal_price'])}</div>
                <div class="lbl" style="margin-top:10px">Total cost to buyer incl. taxes & fees</div>
                <div class="big">{pkr(q['buyer_total'])}</div></div>""", unsafe_allow_html=True)
            if q["plan"]:
                p = q["plan"]
                st.write("")
                m1, m2, m3 = st.columns(3)
                m1.metric("Down payment", short_pkr(p["down"]))
                m2.metric(f"Monthly × {p['months']}", short_pkr(p["monthly"]))
                m3.metric("At possession", short_pkr(p["at_possession"]))
            if q["filer_saving"] > 0:
                st.warning(f"💡 Buyer is a non-filer. Becoming a filer could save about "
                           f"**{pkr(q['filer_saving'])}** in 236K tax.")
        with c2:
            st.markdown("**How the price was built**")
            rows = [("Official rate", f"{pkr(q['rate'])} / marla"), ("Base price", pkr(q["base"]))]
            rows += [(lbl, f"+{f*100:.0f}%") for lbl, f in q["adjustments"]]
            if q["status"] == "File":
                rows.append(("File (non-possession)", f"× {S['file_factor']:.2f}"))
            if q["margin"]:
                rows.append(("Dealer adjustment", f"{q['margin']*100:+.1f}%"))
            if q["payment"] == "Installments":
                rows.append(("Installment premium", f"+{S['installment_premium']*100:.0f}%"))
            st.dataframe(pd.DataFrame(rows, columns=["Item", "Value"]), hide_index=True, width="stretch")
            st.markdown("**Buyer costs**")
            st.dataframe(pd.DataFrame([
                ("Plot price", pkr(q["deal_price"])),
                (f"FBR 236K ({q['k_rate']*100:.2f}%)", pkr(q["buyer_tax"])),
                (f"Stamp duty ({S['stamp_duty']*100:.1f}%)", pkr(q["stamp"])),
                ("Transfer fee (est.)", pkr(q["transfer"])),
                (f"Commission ({S['commission']*100:.1f}%)", pkr(q["commission"])),
                ("TOTAL", pkr(q["buyer_total"]))], columns=["Item", "Amount"]), hide_index=True, width="stretch")
            if not buyer_mode:
                st.caption(f"Seller side: FBR 236C ({q['seller_rate']*100:.2f}%) = {pkr(q['seller_tax'])}")
        updated = get_secret(["settings", "rates_updated"], RATES_UPDATED)
        st.markdown(f'<p class="note">📊 Rates source: {RATES_SOURCE} · last updated {html.escape(str(updated))} '
                    'by the admin. Estimates only. FBR charges tax on the higher of FBR valuation and declared value '
                    '- verify rates on FBR IRIS before every deal.</p>', unsafe_allow_html=True)

# --- COMPARE -------------------------------------------------------------------
comp_df = pd.DataFrame()
if society and size:
    comp = []
    base_inp = dict(society=society, size=size, corner=corner, position=position or "Middle / inner street",
                    status="File" if status_raw == "File (non-possession)" else "Possession",
                    buyer_filer=(filer_raw or "Filer").startswith("Filer"), electricity=electricity or "Society grid",
                    include_taxes=include_taxes, include_commission=include_commission, seller_filer=seller_filer)
    for blk in RATES[RATES["Society"] == society]["Block"]:
        rc = calculate({**base_inp, "block": blk, "payment": "Cash"})
        ri = calculate({**base_inp, "block": blk, "payment": "Installments"})
        comp.append({"Block": blk, "Sector": rc["sector"], "Cash price": round(rc["deal_price"]),
                     "Total with taxes": round(rc["buyer_total"]), "Monthly installment": round(ri["plan"]["monthly"]),
                     "Down payment": round(ri["plan"]["down"])})
    comp_df = pd.DataFrame(comp).sort_values("Cash price")

with tabs[1]:
    if comp_df.empty:
        welcome("Choose a society and plot size to compare blocks.")
    else:
        st.markdown(f"### All blocks · {size}")
        budget = st.number_input("Buyer budget (PKR, total incl. taxes) - 0 to show all", min_value=0,
                                 value=int(st.session_state.get("smart_budget", 0)), step=500_000)
        show = comp_df if budget == 0 else comp_df[comp_df["Total with taxes"] <= budget]
        if show.empty:
            st.info("No block fits this budget. Try a smaller plot or installments.")
        else:
            st.dataframe(show.style.format({c: "{:,.0f}" for c in show.columns if c not in ("Block", "Sector")}),
                         width="stretch", hide_index=True)
            st.bar_chart(show.set_index("Block")["Cash price"], color="#12946b")

# --- AI CHAT -------------------------------------------------------------------
with tabs[2]:
    st.markdown("### 🤖 AI Property Assistant")
    with st.container(border=True):
        st.markdown("**✨ Smart fill** - describe the plot in one sentence and the AI fills the whole form")
        sc1, sc2 = st.columns([5, 1])
        with sc1:
            st.text_input("smart", key="smart_text", label_visibility="collapsed",
                          placeholder="e.g. 5 marla corner plot Block S, WAPDA, installments, buyer non filer")
        with sc2:
            st.button("Fill for me", type="primary", width="stretch", on_click=smart_fill)
        if st.session_state.get("smart_msg"):
            st.caption(st.session_state.smart_msg)
            if missing and "✅" in st.session_state.smart_msg:
                st.caption("Still needed: " + ", ".join(missing) + " - choose them in the left panel.")
            elif not missing and "✅" in st.session_state.smart_msg:
                st.caption("👉 Open the **Quote & Tax** tab to see the full quote.")
            if st.session_state.get("smart_budget"):
                st.caption(f"Budget noted: {pkr(st.session_state.smart_budget)} - see the Compare Blocks tab.")
    st.markdown("**💬 Chat** - ask anything in English or Urdu; it remembers the conversation")
    groq_key = get_secret(["GROQ_API_KEY"])
    if st.button("🧹 New conversation"):
        st.session_state.chat = []
    chat_box = st.container(height=420)
    with chat_box:
        if not st.session_state.chat:
            st.markdown("👋 *Assalam o Alaikum! Ask me e.g. 'Which block is best for 60 lakh on installments?'*")
        for m in st.session_state.chat:
            with st.chat_message(m["role"], avatar="🧑" if m["role"] == "user" else "🏡"):
                st.markdown(m["content"])
    prompt = st.chat_input("Type your question...")
    if prompt:
        st.session_state.chat.append({"role": "user", "content": prompt})
        data = []
        if q:
            data.append("CURRENT QUOTE:\n" + quote_text(q, active["name"], quote_id))
        if not comp_df.empty:
            data.append(f"BLOCK COMPARISON ({size}, PKR):\n" +
                        comp_df[["Block", "Sector", "Cash price", "Total with taxes", "Monthly installment"]]
                        .to_string(index=False))
        else:
            data.append("OFFICIAL RATES PER MARLA (PKR):\n" +
                        RATES[["Block", "Sector", "Rate per Marla (PKR)"]].to_string(index=False))
        data.append(f"Taxes: 236K filer {S['k236_filer']*100:.2f}%, non-filer from "
                    f"{S['k236_nonfiler_upto_50m']*100:.1f}%; 236C filer {S['c236_filer']*100:.2f}%.")
        system = ("You are the AI assistant of " + APP_NAME + ", helping Pakistani property dealers and buyers. "
                  "Use only the data below for prices. Keep answers short and practical, in the user's language "
                  "(English, Urdu or Roman Urdu). Remind that prices are estimates and you are not a financial "
                  "or tax advisor when giving advice.\n\n" + "\n\n".join(data))
        if groq_key:
            msgs = [{"role": "system", "content": system}] + st.session_state.chat[-12:]
            answer, err = None, ""
            with chat_box, st.spinner("Thinking..."):
                for model in [get_secret(["GROQ_MODEL"]), "llama-3.3-70b-versatile", "openai/gpt-oss-120b",
                              "llama-3.1-8b-instant"]:
                    if not model:
                        continue
                    try:
                        r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=60,
                                          headers={"Authorization": f"Bearer {groq_key}"},
                                          json={"model": model, "messages": msgs, "max_tokens": 700,
                                                "temperature": 0.3})
                        if r.status_code == 200:
                            answer = r.json()["choices"][0]["message"]["content"]
                            break
                        err = f"{r.status_code}: {r.text[:150]}"
                        if r.status_code in (401, 403):
                            break
                    except Exception as e:
                        err = str(e)
            if not answer:
                answer = ("⚠️ The API key in Secrets is not valid." if err.startswith(("401", "403"))
                          else f"⚠️ AI service error: {err}")
        else:
            nums = re.findall(r"(\d+(?:\.\d+)?)\s*(lakh|lac|crore|cr)?", prompt.lower())
            budget_guess = 0
            for n, unit in nums:
                v = float(n) * (10_000_000 if unit in ("crore", "cr") else 100_000 if unit in ("lakh", "lac") else 1)
                budget_guess = max(budget_guess, v)
            if comp_df.empty:
                answer = "Please choose a society and plot size first, then ask again."
            elif budget_guess:
                fit = comp_df[comp_df["Total with taxes"] <= budget_guess]
                answer = (f"With {pkr(budget_guess)}, the best {size} option is **{fit.iloc[-1]['Block']}**."
                          if not fit.empty else f"No {size} plot fits {pkr(budget_guess)} in cash. Try installments.")
            else:
                answer = f"Cheapest {size} block: **{comp_df.iloc[0]['Block']}**. Tell me your budget, e.g. '50 lakh'."
            answer += "\n\n_Basic mode - add GROQ_API_KEY in Secrets for full AI chat._"
        st.session_state.chat.append({"role": "assistant", "content": answer})
        st.rerun()

# --- MAP -----------------------------------------------------------------------
with tabs[3]:
    soc_for_map = society or active_socs[0]
    info = SOCIETIES[soc_for_map]
    st.markdown(f"### 🗺️ {soc_for_map}")
    target = f"{soc_for_map.split(' (')[0]} {block}" if block else info["map_query"]
    mc1, mc2 = st.columns([3, 1])
    with mc2:
        map_type = st.radio("Map view", ["Satellite", "Road map"], key="maptype")
        st.link_button("📍 Open in Google Maps",
                       f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(target)}",
                       width="stretch")
        st.caption("Use + / - to zoom and drag to move around the society.")
    with mc1:
        t = "k" if map_type == "Satellite" else "m"
        map_url = (f"https://maps.google.com/maps?q={urllib.parse.quote(info['map_query'])}"
                   f"&t={t}&z=15&output=embed")
        if hasattr(st, "iframe"):
            st.iframe(map_url, height=460)
        else:
            components.iframe(map_url, height=460)
    plan = info.get("plan_image")
    st.markdown("#### Official master plan (blocks & plots)")
    if plan and os.path.exists(plan):
        st.image(plan, width="stretch")
    else:
        st.info("The official master plan will appear here once the admin adds it "
                "(file `assets/lmc_master_plan.jpg` in GitHub).")

# --- SHARE ---------------------------------------------------------------------
with tabs[4]:
    if not ready:
        welcome("Complete the property details to create a quote to share.")
    else:
        text = quote_text(q, active["name"], quote_id)
        st.markdown(f"### 📲 Quote {quote_id}")
        s1, s2 = st.columns([1, 1])
        with s1:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown("**📄 PDF quote**")
            st.download_button("⬇️ Download PDF", quote_pdf(q, active["name"], quote_id),
                               file_name=f"{quote_id}.pdf", mime="application/pdf", type="primary",
                               width="stretch")
            st.caption("Attach this PDF in WhatsApp, email or print it.")
            st.markdown("</div>", unsafe_allow_html=True)
        with s2:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown("**💬 WhatsApp**")
            if buyer_mode:
                st.link_button("Send this quote to my dealer", wa_link(active["whatsapp"], text),
                               type="primary", width="stretch")
            else:
                buyer_no = st.text_input("Buyer's WhatsApp number", placeholder="03XX XXXXXXX", key="buyer_no")
                valid = len(norm_phone(buyer_no)) == 11
                if buyer_no and not valid:
                    st.caption("⚠️ Enter an 11-digit number like 03001234567")
                st.link_button("Send to buyer on WhatsApp", wa_link(buyer_no if valid else "", text),
                               type="primary", width="stretch", disabled=not valid)
                st.caption("Opens the buyer's chat with the quote typed in - just press Send.")
            st.markdown("</div>", unsafe_allow_html=True)
        with st.expander("Preview / copy quote text"):
            st.code(text, language=None)
        if st.button("💾 Save to today's quote list"):
            st.session_state.history.append({"Quote": quote_id, "Date": f"{dt.date.today():%d-%m-%Y}",
                                             "Time": dt.datetime.now().strftime("%H:%M"),
                                             "Buyer number": st.session_state.get("buyer_no", ""),
                                             "Block": q["block"], "Size": q["size"], "Status": q["status"],
                                             "Payment": q["payment"], "Price": round(q["deal_price"]),
                                             "Total with taxes": round(q["buyer_total"])})
            st.session_state.quote_id = f"PC-{random.randint(10000, 99999)}"
            st.toast("Saved ✅ New quote number ready")
            st.rerun()
        if st.session_state.history:
            hist = pd.DataFrame(st.session_state.history)
            st.dataframe(hist, hide_index=True, width="stretch")
            st.download_button("📊 Download today's quotes (opens in Excel)", hist.to_csv(index=False).encode("utf-8-sig"),
                               file_name=f"quotes_{dt.date.today():%Y-%m-%d}.csv", mime="text/csv")
            st.caption("Download before logging out - the list clears when you log out.")

# --- BUYER LINK ----------------------------------------------------------------
if not buyer_mode:
    with tabs[5]:
        st.markdown("### 🔗 Share the app with your buyer")
        app_url = st.text_input("Your app address (copy from the browser bar)",
                                placeholder="https://your-app.streamlit.app", key="app_url")
        if app_url:
            link = f"{app_url.rstrip('/')}/?mode=buyer&dealer={active['id']}"
            st.code(link, language=None)
            st.link_button("💬 Send buyer link on WhatsApp",
                           wa_link("", f"Assalam o Alaikum! Check plot prices and taxes here: {link}"))
            st.caption("Buyers see official prices and your name, and can send their quote to your WhatsApp.")

# --- ADMIN ---------------------------------------------------------------------
if is_admin:
    with tabs[6]:
        st.markdown("### 🛡️ Admin · Official prices")
        st.caption("Only the admin sees this. Dealers can change prices only within the allowed margin.")
        st.markdown("**1. Block rates per marla**")
        edit = st.data_editor(RATES[["Society", "Sector", "Block", "Rate per Marla (PKR)"]], hide_index=True,
                              width="stretch", disabled=["Society", "Sector", "Block"], key="admin_rates")
        st.markdown("**2. Rules, margins and taxes**")
        new_settings = {}
        cols = st.columns(3)
        for i, (k, v) in enumerate(S.items()):
            with cols[i % 3]:
                if k in NOT_PERCENT:
                    new_settings[k] = float(st.number_input(SETTING_LABELS[k], value=float(v), step=1.0, key=f"s_{k}"))
                else:
                    new_settings[k] = st.number_input(SETTING_LABELS[k], value=round(v * 100, 3), step=0.25,
                                                      key=f"s_{k}") / 100
        b1, b2 = st.columns(2)
        if b1.button("👀 Preview changes (this session only)", width="stretch"):
            st.session_state.admin_rates_preview = dict(zip(edit["Block"], edit["Rate per Marla (PKR)"]))
            st.session_state.admin_settings_preview = new_settings
            st.rerun()
        if b2.button("↩️ Clear preview", width="stretch"):
            st.session_state.pop("admin_rates_preview", None)
            st.session_state.pop("admin_settings_preview", None)
            st.rerun()
        st.markdown("**3. Make it permanent for all dealers**")
        st.caption("Copy this text, open Streamlit → ⋮ → Settings → Secrets, replace any old [settings] and "
                   "[rates] sections with it, keep your [[dealers]] blocks, and Save.")
        toml = "[settings]\n" + "\n".join(f"{k} = {round(v, 5)}" for k, v in new_settings.items())
        toml += "\n\n[rates]\n" + "\n".join(f'"{b}" = {int(r)}' for b, r in
                                            zip(edit["Block"], edit["Rate per Marla (PKR)"]))
        st.code(toml, language="toml")
        st.markdown("**Registered dealers**")
        st.dataframe(pd.DataFrame([{"Name": v["name"], "Phone": v["id"], "Valid until": v["valid_until"] or "-",
                                    "Active": v["active"], "Admin": v["admin"]} for v in dealers.values()]),
                     hide_index=True, width="stretch")

st.markdown("---")
st.markdown(f'<p class="note" style="text-align:center">© 2026 {APP_NAME} {APP_VERSION} · '
            f'{html.escape(active["name"])} · Intelligent Real Estate Solutions</p>', unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# SETUP NOTES  (Streamlit Cloud -> your app -> Settings -> Secrets)
#
# GROQ_API_KEY = "your-groq-key"
#
# [[dealers]]
# name = "Izaz Property Dealer LMC"
# phone = "03139873204"
# dealer_id = "your-6-digit-id"
# role = "admin"                 # only for you: shows the Admin tab
# valid_until = "2027-12-31"
#
# [[dealers]]
# name = "Another Dealer"
# phone = "03001234567"
# dealer_id = "another-6-digit-id"
# valid_until = "2027-06-30"
#
# Optional, copied from the Admin tab:
# [settings]  ...   [rates]  ...
#
# Master plan image: upload the official plan as assets/lmc_master_plan.jpg in GitHub.
# ----------------------------------------------------------------------------
