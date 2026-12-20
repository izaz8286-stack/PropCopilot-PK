"""
PropCopilot PK - Agentic AI Real Estate Tax & Deal Assistant
Streamlit app for property dealers (and their buyers) in Pakistan.
Starting society: Lahore Motorway City (LMC). More societies can be added in SOCIETIES.

Deploy: GitHub + Streamlit Community Cloud.
Dealer logins live in Streamlit "Secrets" (never in this file). See README section at the bottom.
"""

import datetime as dt
import html
import random
import urllib.parse

import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------
# PAGE SETUP
# ----------------------------------------------------------------------------
st.set_page_config(page_title="PropCopilot PK", page_icon="🏡", layout="wide")

st.markdown(
    """
    <style>
    .main-title {font-size: 2.2rem; font-weight: 800; color: #0f5132; margin-bottom: 0;}
    .sub-title {font-size: 1.05rem; color: #333; margin-top: 0;}
    .dealer-badge {background: #0f5132; color: #fff; padding: 8px 16px; border-radius: 10px;
                   font-weight: 700; display: inline-block; font-size: 1.05rem;}
    .price-box {background: #f1f8f4; border: 2px solid #0f5132; border-radius: 12px;
                padding: 16px; color: #111;}
    .price-box h2 {color: #0f5132; margin: 0;}
    .note {font-size: 0.85rem; color: #555;}
    .urdu {direction: rtl; text-align: right; font-size: 1.1rem; line-height: 2;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# DATA: SOCIETIES, BLOCKS AND RATES
# Rates are ESTIMATES per marla for a possession plot, middle location, society grid,
# cash payment. Researched Dec 2026 from Zameen.com price index (Jul 2026 data) and
# society payment plans. Dealers should update them in the "Rates" tab.
# ----------------------------------------------------------------------------
SQFT_PER_MARLA = 225  # Lahore standard used by most societies

SOCIETIES = {
    "Lahore Motorway City (LMC)": {
        "city": "Lahore",
        "location": "M-2 Kot Abdul Malik Interchange, Lahore-Sheikhupura Road",
        "active": True,
        "blocks": {
            # block name: [sector, rate per marla (PKR), WAPDA available?]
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
    # Future societies - set active True and add blocks when ready
    "Lake City (coming soon)": {"city": "Lahore", "location": "", "active": False, "blocks": {}},
    "Bahria Town Lahore (coming soon)": {"city": "Lahore", "location": "", "active": False, "blocks": {}},
}

PLOT_SIZES = {  # label: marlas
    "3 Marla": 3,
    "3.5 Marla": 3.5,
    "5 Marla": 5,
    "7 Marla": 7,
    "10 Marla": 10,
    "1 Kanal (20 Marla)": 20,
    "2 Kanal (40 Marla)": 40,
}

DEFAULT_SETTINGS = {
    # price adjustments (as fractions)
    "corner_premium": 0.10,         # corner plot
    "main_road_premium": 0.10,      # facing main road / boulevard
    "park_premium": 0.05,           # park facing
    "wapda_premium": 0.04,          # WAPDA electricity vs society grid
    "file_factor": 0.65,            # file (non-possession) price as share of possession price
    "installment_premium": 0.12,    # installment price above cash price
    "down_payment": 0.20,           # share paid at booking
    "possession_payment": 0.10,     # share paid at possession / balloon
    "installment_months": 42,       # 3.5 years
    # taxes and charges (Tax Year 2026-27 - verify on FBR IRIS before every deal)
    "k236_filer": 0.0125,           # buyer advance tax, active filer
    "k236_nonfiler_upto_50m": 0.105,
    "k236_nonfiler_50_100m": 0.145,
    "k236_nonfiler_above_100m": 0.185,
    "c236_filer": 0.0275,           # seller advance tax, active filer
    "c236_nonfiler": 0.115,
    "stamp_duty": 0.01,             # Punjab stamp duty (urban)
    "transfer_fee_per_marla": 5_000,  # society transfer fee estimate
    "commission": 0.01,             # dealer commission per side
}


def init_state():
    if "settings" not in st.session_state:
        st.session_state.settings = DEFAULT_SETTINGS.copy()
    if "rates" not in st.session_state:
        rows = []
        for soc, info in SOCIETIES.items():
            for blk, (sector, rate, wapda) in info["blocks"].items():
                rows.append({"Society": soc, "Sector": sector, "Block": blk,
                             "Rate per Marla (PKR)": rate, "WAPDA available": wapda})
        st.session_state.rates = pd.DataFrame(rows)
    if "history" not in st.session_state:
        st.session_state.history = []
    if "dealer" not in st.session_state:
        st.session_state.dealer = None


init_state()
S = st.session_state.settings


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def pkr(amount: float) -> str:
    """Format as PKR with lakh / crore."""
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


def get_secret(path, default=None):
    """Safely read nested st.secrets values; returns default if no secrets file."""
    try:
        node = st.secrets
        for key in path:
            node = node[key]
        return node
    except Exception:
        return default


OWNER_CONTACT = "Izaz - 0313 9873204"  # shown to dealers whose access is missing or expired


def norm_phone(number) -> str:
    """Turn any Pakistani number format into 03XXXXXXXXX (e.g. +92 313-987 3204 -> 03139873204)."""
    digits = "".join(ch for ch in str(number) if ch.isdigit())
    if digits.startswith("0092"):
        digits = digits[4:]
    elif digits.startswith("92") and len(digits) == 12:
        digits = digits[2:]
    if len(digits) == 10 and digits.startswith("3"):
        digits = "0" + digits
    return digits


def load_dealers() -> dict:
    """Dealer database = the [[dealers]] list in Streamlit Secrets (only the app owner can see it)."""
    raw = get_secret(["dealers"], []) or []
    if isinstance(raw, dict):  # also accept the older [dealers.xxx] format
        raw = list(raw.values())
    dealers = {}
    for rec in raw:
        rec = dict(rec)
        phone = norm_phone(rec.get("phone", ""))
        if not phone:
            continue
        until = str(rec.get("valid_until", "")).strip()
        dealers[phone] = {
            "id": phone,
            "name": str(rec.get("name", "Dealer")).strip(),
            "whatsapp": "92" + phone[1:] if phone.startswith("0") else phone,
            # unique Dealer ID number (older "code" field also accepted)
            "code": str(rec.get("dealer_id", rec.get("code", ""))).strip(),
            "valid_until": until,
            "active": rec.get("active", True) not in (False, "no", "No", "false"),
        }
    return dealers


def access_problem(dealer: dict):
    """Returns a message if the dealer may not use the app, else None."""
    if not dealer["active"]:
        return "Your access is paused."
    if dealer["valid_until"]:
        try:
            if dt.date.today() > dt.date.fromisoformat(dealer["valid_until"]):
                return f"Your subscription ended on {dealer['valid_until']}."
        except ValueError:
            pass
    return None


def k236_rate(value: float, filer: bool) -> float:
    if filer:
        return S["k236_filer"]
    if value <= 50_000_000:
        return S["k236_nonfiler_upto_50m"]
    if value <= 100_000_000:
        return S["k236_nonfiler_50_100m"]
    return S["k236_nonfiler_above_100m"]


def block_rate(society: str, block: str):
    df = st.session_state.rates
    row = df[(df["Society"] == society) & (df["Block"] == block)]
    if row.empty:
        return 0, False, ""
    r = row.iloc[0]
    return float(r["Rate per Marla (PKR)"]), bool(r["WAPDA available"]), r["Sector"]


def calculate(inp: dict) -> dict:
    """Core pricing engine. Returns a full breakdown."""
    rate, _, sector = block_rate(inp["society"], inp["block"])
    marlas = PLOT_SIZES[inp["size"]]
    base = rate * marlas

    adj = []  # (label, fraction)
    if inp["corner"]:
        adj.append(("Corner plot", S["corner_premium"]))
    if inp["position"] == "Facing main road / boulevard":
        adj.append(("Main road / boulevard facing", S["main_road_premium"]))
    elif inp["position"] == "Park facing":
        adj.append(("Park facing", S["park_premium"]))
    if inp["electricity"] == "WAPDA":
        adj.append(("WAPDA electricity", S["wapda_premium"]))

    total_adj = sum(a for _, a in adj)
    possession_price = base * (1 + total_adj)
    status_factor = 1.0 if inp["status"] == "Possession" else S["file_factor"]
    cash_price = possession_price * status_factor

    if inp["payment"] == "Installments":
        deal_price = cash_price * (1 + S["installment_premium"])
        down = deal_price * S["down_payment"]
        at_possession = deal_price * S["possession_payment"]
        months = int(S["installment_months"])
        monthly = (deal_price - down - at_possession) / months
        plan = {"down": down, "monthly": monthly, "months": months, "at_possession": at_possession}
    else:
        deal_price = cash_price
        plan = None

    # Taxes - FBR uses the higher of FBR valuation and declared value; we estimate on deal price
    k_rate = k236_rate(deal_price, inp["buyer_filer"])
    buyer_tax = deal_price * k_rate if inp["include_taxes"] else 0
    stamp = deal_price * S["stamp_duty"] if inp["include_taxes"] else 0
    transfer = S["transfer_fee_per_marla"] * marlas
    commission = deal_price * S["commission"] if inp["include_commission"] else 0
    seller_rate = S["c236_filer"] if inp["seller_filer"] else S["c236_nonfiler"]
    seller_tax = deal_price * seller_rate

    buyer_total = deal_price + buyer_tax + stamp + transfer + commission
    filer_saving = 0
    if not inp["buyer_filer"] and inp["include_taxes"]:
        filer_saving = deal_price * (k_rate - S["k236_filer"])

    return {
        **inp,
        "sector": sector,
        "marlas": marlas,
        "sqft": marlas * SQFT_PER_MARLA,
        "rate": rate,
        "base": base,
        "adjustments": adj,
        "cash_price": cash_price,
        "deal_price": deal_price,
        "plan": plan,
        "k_rate": k_rate,
        "buyer_tax": buyer_tax,
        "stamp": stamp,
        "transfer": transfer,
        "commission": commission,
        "buyer_total": buyer_total,
        "seller_rate": seller_rate,
        "seller_tax": seller_tax,
        "filer_saving": filer_saving,
    }


def quote_text(q: dict, dealer_name: str, quote_id: str) -> str:
    lines = [
        f"🏡 *PropCopilot PK - Property Quote* ({quote_id})",
        f"Dealer: {dealer_name}",
        f"Date: {dt.date.today():%d %b %Y} (valid 7 days)",
        "",
        f"📍 {q['society']} - {q['block']} ({q['sector']})",
        f"📐 {q['size']} ({q['sqft']:,.0f} sq ft)",
        f"🏷️ {q['status']} | {q['position']}{' | Corner' if q['corner'] else ''} | {q['electricity']}",
        f"💳 {q['payment']}",
        "",
        f"Plot price: {pkr(q['deal_price'])}",
    ]
    if q["plan"]:
        p = q["plan"]
        lines += [
            f"  • Down payment: {pkr(p['down'])}",
            f"  • Monthly: {pkr(p['monthly'])} x {p['months']} months",
            f"  • At possession: {pkr(p['at_possession'])}",
        ]
    lines += [
        f"FBR 236K buyer tax ({q['k_rate']*100:.2f}%): {pkr(q['buyer_tax'])}",
        f"Stamp duty: {pkr(q['stamp'])}",
        f"Society transfer fee (est.): {pkr(q['transfer'])}",
    ]
    if q["commission"]:
        lines.append(f"Dealer commission: {pkr(q['commission'])}")
    lines += [
        "",
        f"✅ *Total buyer cost: {pkr(q['buyer_total'])}*",
        f"Buyer status: {'Filer' if q['buyer_filer'] else 'Non-filer'}",
    ]
    if q["filer_saving"] > 0:
        lines.append(f"💡 Becoming a filer could save about {pkr(q['filer_saving'])}")
    lines += [
        "",
        "اردو خلاصہ:",
        f"پلاٹ: {q['block']}، {q['size']}",
        f"کل لاگت (ٹیکس سمیت): {short_pkr(q['buyer_total'])} روپے",
        "",
        "_Estimate only. Final price depends on the actual plot, society dues and FBR valuation._",
    ]
    return "\n".join(lines)


def quote_html(q: dict, dealer_name: str, quote_id: str) -> str:
    body = html.escape(quote_text(q, dealer_name, quote_id)).replace("*", "").replace("_", "")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Quote {quote_id}</title>
<style>body{{font-family:Arial,sans-serif;max-width:700px;margin:30px auto;padding:20px;
border:2px solid #0f5132;border-radius:12px}}h1{{color:#0f5132}}pre{{white-space:pre-wrap;
font-family:Arial,sans-serif;font-size:15px;line-height:1.6}}</style></head>
<body><h1>🏡 PropCopilot PK</h1><pre>{body}</pre>
<p style="color:#777;font-size:12px">Tip: press Ctrl+P and choose "Save as PDF".</p></body></html>"""


def wa_link(number: str, text: str) -> str:
    digits = "".join(ch for ch in str(number) if ch.isdigit())
    if digits.startswith("0"):
        digits = "92" + digits[1:]
    base = f"https://wa.me/{digits}" if digits else "https://wa.me/"
    return f"{base}?text={urllib.parse.quote(text)}"


# ----------------------------------------------------------------------------
# MODE: DEALER (login by registered number) or BUYER (shared link: ?mode=buyer&dealer=03XXXXXXXXX)
# ----------------------------------------------------------------------------
params = st.query_params
dealers = load_dealers()
buyer_mode = params.get("mode", "") == "buyer"
link_dealer_id = norm_phone(params.get("dealer", ""))


def title_block(subtitle: str):
    st.markdown('<p class="main-title">🏡 PropCopilot PK</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="sub-title">{subtitle}</p>', unsafe_allow_html=True)


if buyer_mode:
    # Buyer link works only while that dealer's subscription is active
    d = dealers.get(link_dealer_id)
    if not d or access_problem(d):
        title_block("Agentic AI Real Estate Tax & Deal Assistant")
        st.error("This buyer link is not active. Please contact your property dealer.")
        st.stop()
    active_dealer = d
else:
    if st.session_state.dealer is None:
        title_block("Agentic AI Real Estate Tax & Deal Assistant — Dealer Login")
        col, _ = st.columns([1, 2])
        with col:
            with st.form("login"):
                phone_in = st.text_input("Your registered mobile number", placeholder="03XX XXXXXXX")
                code_in = st.text_input("Dealer ID number", type="password")
                ok = st.form_submit_button("Login", width="stretch")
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
                    st.session_state.dealer = d
                    st.rerun()
            st.caption("Are you a buyer? Ask your dealer for the buyer link.")
        st.stop()
    active_dealer = st.session_state.dealer

# ----------------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------------
h1, h2 = st.columns([3, 2])
with h1:
    st.markdown('<p class="main-title">🏡 PropCopilot PK</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">Agentic AI Real Estate Tax & Deal Assistant</p>', unsafe_allow_html=True)
with h2:
    st.markdown(f'<div style="text-align:right;margin-top:14px"><span class="dealer-badge">👤 '
                f'{html.escape(active_dealer["name"])}</span></div>', unsafe_allow_html=True)
    if buyer_mode:
        st.markdown('<div style="text-align:right" class="note">Buyer view</div>', unsafe_allow_html=True)
    else:
        info = f"Access valid until {active_dealer['valid_until']}" if active_dealer["valid_until"] else ""
        st.markdown(f'<div style="text-align:right" class="note">{info}</div>', unsafe_allow_html=True)
        if st.button("Logout", key="logout"):
            st.session_state.dealer = None
            st.rerun()

# ----------------------------------------------------------------------------
# SIDEBAR: PROPERTY INPUTS
# ----------------------------------------------------------------------------
with st.sidebar:
    st.header("🔎 Property details")
    soc_names = list(SOCIETIES.keys())
    society = st.selectbox("1. Society", soc_names,
                           format_func=lambda s: s if SOCIETIES[s]["active"] else f"{s}")
    if not SOCIETIES[society]["active"]:
        st.info("This society is coming soon. Showing Lahore Motorway City.")
        society = soc_names[0]

    blocks_df = st.session_state.rates[st.session_state.rates["Society"] == society]
    sectors = sorted(blocks_df["Sector"].unique())
    sector = st.selectbox("2. Sector", ["All sectors"] + sectors)
    blk_options = blocks_df if sector == "All sectors" else blocks_df[blocks_df["Sector"] == sector]
    block = st.selectbox("3. Block", list(blk_options["Block"]))

    size = st.selectbox("4. Plot size (Marla / Kanal)", list(PLOT_SIZES.keys()), index=2)
    st.caption(f"= {PLOT_SIZES[size] * SQFT_PER_MARLA:,.0f} sq ft")

    st.markdown("**5. Plot location**")
    corner = st.checkbox("Corner plot")
    position = st.radio("Position", ["Middle / inner street", "Facing main road / boulevard", "Park facing"],
                        label_visibility="collapsed")

    status = st.radio("6. Possession or file", ["Possession", "File (non-possession)"], horizontal=True)
    status = "Possession" if status == "Possession" else "File"

    buyer_filer = st.radio("7. Buyer tax status", ["Filer (on ATL)", "Non-filer"], horizontal=True) \
        .startswith("Filer")

    _, wapda_ok, _ = block_rate(society, block)
    elec_opts = ["WAPDA", "Society grid"] if wapda_ok else ["Society grid", "WAPDA"]
    electricity = st.radio("8. Electricity", elec_opts, horizontal=True)
    if not wapda_ok and electricity == "WAPDA":
        st.caption("⚠️ WAPDA may not be available in this block yet — confirm with the society.")

    payment = st.radio("9. Payment", ["Cash (one time)", "Installments"], horizontal=True)
    payment = "Cash" if payment.startswith("Cash") else "Installments"

    with st.expander("More options"):
        include_taxes = st.checkbox("Include FBR tax & stamp duty", value=True,
                                    help="For files, FBR taxes are usually paid later at transfer/registry.")
        include_commission = st.checkbox("Include dealer commission", value=not buyer_mode)
        seller_filer = st.checkbox("Seller is a filer", value=True)

inputs = dict(society=society, block=block, size=size, corner=corner, position=position, status=status,
              buyer_filer=buyer_filer, electricity=electricity, payment=payment, include_taxes=include_taxes,
              include_commission=include_commission, seller_filer=seller_filer)
q = calculate(inputs)

if "quote_id" not in st.session_state:
    st.session_state.quote_id = f"PC-{random.randint(10000, 99999)}"
quote_id = st.session_state.quote_id

# ----------------------------------------------------------------------------
# TABS
# ----------------------------------------------------------------------------
tab_names = ["💰 Quote & Tax", "🏘️ Block Comparison", "🤖 AI Assistant", "📲 Share / Deal Sheet"]
if not buyer_mode:
    tab_names += ["⚙️ Rates & Settings", "🔗 Buyer Link"]
tabs = st.tabs(tab_names)

# --- TAB 1: QUOTE -------------------------------------------------------------
with tabs[0]:
    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader(f"{q['block']} · {q['size']} · {q['society']}")
        st.markdown(
            f"""<div class="price-box">
            <div>Plot price ({q['payment'].lower()})</div>
            <h2>{pkr(q['deal_price'])}</h2>
            <div style="margin-top:8px">Total cost to buyer incl. taxes & fees:</div>
            <h2>{pkr(q['buyer_total'])}</h2></div>""",
            unsafe_allow_html=True,
        )
        if q["plan"]:
            p = q["plan"]
            m1, m2, m3 = st.columns(3)
            m1.metric("Down payment", short_pkr(p["down"]))
            m2.metric(f"Monthly × {p['months']}", short_pkr(p["monthly"]))
            m3.metric("At possession", short_pkr(p["at_possession"]))
        if q["filer_saving"] > 0:
            st.warning(f"💡 Buyer is a non-filer. Becoming a filer could save about **{pkr(q['filer_saving'])}** "
                       f"in 236K tax on this deal.")

    with c2:
        st.markdown("**How the price was built**")
        rows = [("Base rate", f"{pkr(q['rate'])} / marla"),
                ("Base price", pkr(q["base"]))]
        for label, frac in q["adjustments"]:
            rows.append((label, f"+{frac*100:.0f}%"))
        if q["status"] == "File":
            rows.append(("File (non-possession)", f"× {S['file_factor']:.2f}"))
        rows.append(("Cash price", pkr(q["cash_price"])))
        if q["payment"] == "Installments":
            rows.append(("Installment premium", f"+{S['installment_premium']*100:.0f}%"))
        st.table(pd.DataFrame(rows, columns=["Item", "Value"]))

    st.markdown("**Buyer costs**")
    st.table(pd.DataFrame([
        ("Plot price", pkr(q["deal_price"])),
        (f"FBR 236K advance tax ({q['k_rate']*100:.2f}%)", pkr(q["buyer_tax"])),
        (f"Stamp duty ({S['stamp_duty']*100:.1f}%)", pkr(q["stamp"])),
        ("Society transfer fee (estimate)", pkr(q["transfer"])),
        (f"Dealer commission ({S['commission']*100:.1f}%)", pkr(q["commission"])),
        ("TOTAL", pkr(q["buyer_total"])),
    ], columns=["Item", "Amount"]))

    if not buyer_mode:
        st.markdown("**Seller side (for dealer)**")
        st.write(f"FBR 236C seller tax ({q['seller_rate']*100:.2f}%): **{pkr(q['seller_tax'])}**  ·  "
                 f"Seller is {'a filer' if seller_filer else 'a non-filer'}")

    st.markdown('<p class="note">Estimates only. Rates researched Dec 2026 (Zameen price index, '
                'society payment plans, Finance Act 2026 tax rates). FBR charges tax on the higher of FBR '
                'valuation and declared value — verify rates on FBR IRIS before every deal.</p>',
                unsafe_allow_html=True)

# --- TAB 2: BLOCK COMPARISON --------------------------------------------------
with tabs[1]:
    st.subheader(f"All blocks in {society} — {size}")
    comp = []
    for blk in st.session_state.rates[st.session_state.rates["Society"] == society]["Block"]:
        r = calculate({**inputs, "block": blk, "payment": "Cash"})
        ri = calculate({**inputs, "block": blk, "payment": "Installments"})
        comp.append({"Block": blk, "Sector": r["sector"], "Cash price": round(r["deal_price"]),
                     "Total with taxes": round(r["buyer_total"]),
                     "Monthly installment": round(ri["plan"]["monthly"]),
                     "Down payment": round(ri["plan"]["down"])})
    comp_df = pd.DataFrame(comp).sort_values("Cash price")
    budget = st.number_input("Buyer budget (PKR, total incl. taxes) — 0 to ignore", min_value=0,
                             value=0, step=500_000)
    show = comp_df if budget == 0 else comp_df[comp_df["Total with taxes"] <= budget]
    if show.empty:
        st.info("No block fits this budget for this size. Try a smaller plot or installments.")
    else:
        st.dataframe(show.style.format({c: "{:,.0f}" for c in show.columns if c not in ("Block", "Sector")}),
                     width="stretch", hide_index=True)
        st.bar_chart(show.set_index("Block")["Cash price"])

# --- TAB 3: AI ASSISTANT ------------------------------------------------------
with tabs[2]:
    st.subheader("🤖 AI Property Assistant")
    st.caption("Ask in English or Urdu, e.g. 'Which block is best for 60 lakh on installments?'")
    question = st.text_area("Your question", height=90)
    if st.button("Ask", type="primary") and question.strip():
        groq_key = get_secret(["GROQ_API_KEY"])
        context = (
            f"Society: {society}. Current quote: {quote_text(q, active_dealer['name'], quote_id)}\n\n"
            f"Block comparison for {size} (cash price PKR):\n"
            + comp_df[["Block", "Sector", "Cash price", "Monthly installment"]].to_string(index=False)
        )
        system_prompt = ("You are PropCopilot PK, a helpful assistant for Pakistani property dealers and "
                         "buyers. Use only the data given. Answer briefly in the language of the question. "
                         "Remind users prices are estimates and you are not a financial or tax advisor.")
        user_prompt = f"DATA:\n{context}\n\nQUESTION: {question}"
        if groq_key:
            import requests

            headers = {"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"}
            models = [get_secret(["GROQ_MODEL"]), "llama-3.3-70b-versatile", "openai/gpt-oss-120b",
                      "llama-3.1-8b-instant"]
            answer, last_err = None, ""
            with st.spinner("Thinking..."):
                for model in [m for m in models if m]:
                    try:
                        r = requests.post(
                            "https://api.groq.com/openai/v1/chat/completions", headers=headers, timeout=60,
                            json={"model": model, "max_tokens": 700, "temperature": 0.3,
                                  "messages": [{"role": "system", "content": system_prompt},
                                               {"role": "user", "content": user_prompt}]})
                        if r.status_code == 200:
                            answer = r.json()["choices"][0]["message"]["content"]
                            break
                        last_err = f"{r.status_code}: {r.text[:200]}"
                        if r.status_code in (401, 403):
                            break  # bad key - no point trying other models
                    except Exception as e:
                        last_err = str(e)
            if answer:
                st.markdown(answer)
            elif last_err.startswith(("401", "403")):
                st.error("Groq says the API key is not valid. Check GROQ_API_KEY in Secrets.")
            else:
                st.error(f"Groq AI error: {last_err}")
        else:
            # Rule-based fallback so the app works without an API key
            import re

            nums = re.findall(r"(\d+(?:\.\d+)?)\s*(lakh|lac|crore|cr)?", question.lower())
            budget_guess = 0
            for n, unit in nums:
                v = float(n)
                if unit in ("crore", "cr"):
                    v *= 10_000_000
                elif unit in ("lakh", "lac"):
                    v *= 100_000
                budget_guess = max(budget_guess, v)
            if budget_guess > 0:
                fit = comp_df[comp_df["Total with taxes"] <= budget_guess]
                if fit.empty:
                    st.write(f"For about {pkr(budget_guess)} no {size} plot fits in cash. "
                             f"Try a smaller size or installments — cheapest down payment is "
                             f"{pkr(comp_df['Down payment'].min())}.")
                else:
                    best = fit.iloc[-1]
                    st.write(f"With about {pkr(budget_guess)}, the best {size} option is **{best['Block']}** "
                             f"(total {pkr(best['Total with taxes'])}). Other options: "
                             f"{', '.join(fit['Block'].iloc[:-1]) or 'none'}.")
            else:
                cheapest = comp_df.iloc[0]
                st.write(f"Cheapest {size} block: **{cheapest['Block']}** at {pkr(cheapest['Cash price'])}. "
                         f"Mention your budget (e.g. '50 lakh') for a recommendation.")
            st.caption("Basic mode. Add GROQ_API_KEY in Secrets for full AI answers.")

# --- TAB 4: SHARE / DEAL SHEET ------------------------------------------------
with tabs[3]:
    st.subheader("📲 Deal sheet (English + Urdu)")
    text = quote_text(q, active_dealer["name"], quote_id)
    st.text_area("Quote text", text, height=420)
    col_a, col_b = st.columns(2)
    with col_a:
        if buyer_mode:
            if active_dealer["whatsapp"]:
                st.link_button("💬 Send this quote to the dealer on WhatsApp",
                               wa_link(active_dealer["whatsapp"], text), width="stretch")
            else:
                st.info("Dealer WhatsApp number is not set.")
        else:
            buyer_no = st.text_input("Buyer WhatsApp number (e.g. 03001234567)")
            st.link_button("💬 Share on WhatsApp", wa_link(buyer_no, text), width="stretch")
    with col_b:
        st.download_button("⬇️ Download quote (print to PDF)", quote_html(q, active_dealer["name"], quote_id),
                           file_name=f"{quote_id}.html", mime="text/html", width="stretch")
    if st.button("💾 Save to today's quote list"):
        st.session_state.history.append({"Quote": quote_id, "Block": q["block"], "Size": q["size"],
                                         "Payment": q["payment"], "Total": round(q["buyer_total"]),
                                         "Time": dt.datetime.now().strftime("%H:%M")})
        st.session_state.quote_id = f"PC-{random.randint(10000, 99999)}"
        st.success("Saved. A new quote number is ready.")
    if st.session_state.history:
        st.dataframe(pd.DataFrame(st.session_state.history), hide_index=True, width="stretch")
        st.caption("This list clears when the app restarts.")

# --- TAB 5 & 6: DEALER ONLY ---------------------------------------------------
if not buyer_mode:
    with tabs[4]:
        st.subheader("⚙️ Block rates")
        st.caption("Edit rates per marla after checking the market. Changes apply until the app restarts — "
                   "to make them permanent, update the numbers in app.py on GitHub.")
        edited = st.data_editor(st.session_state.rates, width="stretch", hide_index=True,
                                num_rows="dynamic", key="rates_editor")
        if st.button("Apply rate changes"):
            st.session_state.rates = edited
            st.rerun()

        st.subheader("Price adjustments (%)")
        a1, a2, a3 = st.columns(3)
        S["corner_premium"] = a1.number_input("Corner premium %", 0.0, 50.0, S["corner_premium"] * 100) / 100
        S["main_road_premium"] = a2.number_input("Main road premium %", 0.0, 50.0, S["main_road_premium"] * 100) / 100
        S["park_premium"] = a3.number_input("Park facing premium %", 0.0, 50.0, S["park_premium"] * 100) / 100
        S["wapda_premium"] = a1.number_input("WAPDA premium %", 0.0, 30.0, S["wapda_premium"] * 100) / 100
        S["file_factor"] = a2.number_input("File price as % of possession", 10.0, 100.0,
                                           S["file_factor"] * 100) / 100
        S["installment_premium"] = a3.number_input("Installment premium %", 0.0, 50.0,
                                                   S["installment_premium"] * 100) / 100
        S["down_payment"] = a1.number_input("Down payment %", 0.0, 100.0, S["down_payment"] * 100) / 100
        S["possession_payment"] = a2.number_input("Possession payment %", 0.0, 100.0,
                                                  S["possession_payment"] * 100) / 100
        S["installment_months"] = a3.number_input("Installment months", 1, 120, int(S["installment_months"]))

        st.subheader("Taxes & fees (%)")
        t1, t2, t3 = st.columns(3)
        S["k236_filer"] = t1.number_input("236K filer %", 0.0, 30.0, S["k236_filer"] * 100, 0.05) / 100
        S["k236_nonfiler_upto_50m"] = t2.number_input("236K non-filer ≤5 Cr %", 0.0, 30.0,
                                                      S["k236_nonfiler_upto_50m"] * 100, 0.5) / 100
        S["k236_nonfiler_50_100m"] = t3.number_input("236K non-filer 5–10 Cr %", 0.0, 30.0,
                                                     S["k236_nonfiler_50_100m"] * 100, 0.5) / 100
        S["k236_nonfiler_above_100m"] = t1.number_input("236K non-filer >10 Cr %", 0.0, 30.0,
                                                        S["k236_nonfiler_above_100m"] * 100, 0.5) / 100
        S["c236_filer"] = t2.number_input("236C seller filer %", 0.0, 30.0, S["c236_filer"] * 100, 0.05) / 100
        S["c236_nonfiler"] = t3.number_input("236C seller non-filer %", 0.0, 30.0, S["c236_nonfiler"] * 100, 0.5) / 100
        S["stamp_duty"] = t1.number_input("Stamp duty %", 0.0, 10.0, S["stamp_duty"] * 100, 0.1) / 100
        S["commission"] = t2.number_input("Dealer commission %", 0.0, 10.0, S["commission"] * 100, 0.1) / 100
        S["transfer_fee_per_marla"] = t3.number_input("Transfer fee per marla (PKR)", 0, 200_000,
                                                      int(S["transfer_fee_per_marla"]), 500)
        if st.button("Reset all to defaults"):
            st.session_state.settings = DEFAULT_SETTINGS.copy()
            st.rerun()

    with tabs[5]:
        st.subheader("🔗 Share the app with a buyer")
        app_url = st.text_input("Your app address (copy it from the browser bar)",
                                placeholder="https://propcopilot-pk.streamlit.app")
        if app_url:
            link = f"{app_url.rstrip('/')}/?mode=buyer&dealer={urllib.parse.quote(active_dealer['id'])}"
            st.code(link)
            st.link_button("💬 Send buyer link on WhatsApp",
                           wa_link("", f"Assalam o Alaikum! Check plot prices and taxes here: {link}"))
            st.caption("Buyers see your name, can't see the Rates tab or seller tax, and can send their "
                       "quote straight to your WhatsApp.")

st.markdown("---")
st.markdown(f'<p class="note" style="text-align:center">© 2026 PropCopilot PK · '
            f'{html.escape(active_dealer["name"])} · Intelligent Real Estate Solutions</p>',
            unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# DEALER DATABASE  (Streamlit Cloud -> your app -> Settings -> Secrets)
# Only the app owner can see this page. Copy one [[dealers]] block per paying dealer:
#
# GROQ_API_KEY = "your-groq-key"
#
# [[dealers]]
# name = "Izaz Property Dealer LMC"
# phone = "03139873204"
# dealer_id = "000000"           # required: this dealer's unique ID number (you choose it)
# valid_until = "2027-12-31"     # optional: access stops after this date (YYYY-MM-DD)
# active = true                  # set to false to pause a dealer
#
# Dealers log in with their mobile number + Dealer ID. Save -> changes work within a minute.
# ----------------------------------------------------------------------------
