import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import date
import warnings
warnings.filterwarnings("ignore")

st.set_page_config(page_title="הראל סל WAR (6F) 3X | הראל קרנות נאמנות", page_icon="🛡️", layout="wide")

# ── Design system (minimal-luxury dark) ─────────────────────────────────────────
ACCENT   = "#00A651"   # ירוק הראל — צבע ההדגשה היחיד
POS      = "#29c46b"   # ירוק לתשואה חיובית
NEG      = "#ef4444"   # אדום לשלילי
MUTED    = "#8b93a3"
SURFACE  = "#141922"
BORDER   = "#232a36"

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;700;800;900&display=swap');

    html, body, .block-container, [data-testid="stSidebar"],
    .stMarkdown, .stMetric, button, input, .stSelectbox, .stRadio {{
        font-family: 'Heebo', system-ui, -apple-system, sans-serif !important;
    }}
    .block-container {{ padding-top: 1.4rem; max-width: 1320px; direction: rtl; }}
    /* גודל טקסט בסיסי — מוגדל לתצוגת מצגת/מקרן */
    .block-container p, .block-container li {{ font-size: 17px; line-height: 1.7; text-align: right; }}
    .block-container h1 {{ font-size: 34px; }}
    .block-container h2 {{ font-size: 28px; }}
    .block-container h3 {{ font-size: 24px; }}
    .block-container h4 {{ font-size: 20px; }}
    .block-container h1, .block-container h2, .block-container h3, .block-container h4 {{ text-align: right; }}
    [data-testid="stSidebar"] {{ direction: rtl; text-align: right; }}
    /* טבלאות ומספרים נשארים LTR לקריאות נכונה */
    [data-testid="stDataFrame"], .js-plotly-plot {{ direction: ltr; }}
    h1, h2, h3 {{ letter-spacing: .2px; font-weight: 800; }}
    /* כיתובים (caption) גדולים יותר */
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ font-size: 14.5px !important; }}
    /* תוויות פקדים (רדיו, בחירה, מספר) */
    [data-testid="stWidgetLabel"] p, .stRadio label {{ font-size: 15.5px !important; }}

    /* טאבים — הדגשת ירוק הראל בטאב הפעיל */
    .stTabs [data-baseweb="tab-list"] {{ gap: 6px; }}
    .stTabs [data-baseweb="tab"] {{ font-weight: 700; font-size: 17px; padding: 9px 16px; }}
    .stTabs [aria-selected="true"] {{ color: {ACCENT} !important; }}
    .stTabs [data-baseweb="tab-highlight"] {{ background-color: {ACCENT} !important; }}

    .hero {{
        background: radial-gradient(130% 150% at 50% 0%, #18222d 0%, #0c0f14 68%);
        border: 1px solid {BORDER}; border-bottom: 3px solid {ACCENT};
        border-radius: 18px; padding: 34px 30px; text-align: center; margin-bottom: 24px;
        box-shadow: 0 12px 44px rgba(0,0,0,.38), inset 0 1px 0 rgba(255,255,255,.04);
    }}
    .hero-title {{ font-size: 46px; font-weight: 900; letter-spacing: 1px; color: #fff; margin: 0;
                   text-shadow: 0 2px 26px rgba(0,166,81,.28); }}
    .hero-sub   {{ color: #c2c9d4; margin-top: 10px; font-size: 18.5px; }}
    .hero-tag   {{ color: {MUTED}; font-size: 13px; margin-top: 14px;
                   text-transform: uppercase; letter-spacing: 3px; }}

    .kpi {{
        background: linear-gradient(180deg, {SURFACE}, #10151d);
        border: 1px solid {BORDER}; border-radius: 16px;
        padding: 20px 14px; text-align: center; height: 100%;
        transition: transform .16s ease, border-color .16s ease, box-shadow .16s ease;
    }}
    .kpi:hover {{ transform: translateY(-3px); border-color: {ACCENT}66;
                  box-shadow: 0 10px 26px rgba(0,0,0,.36); }}
    .kpi-label {{ font-size: 14px; color: {MUTED}; letter-spacing: .3px; }}
    .kpi-value {{ font-size: 30px; font-weight: 900; margin: 9px 0 5px; line-height: 1.05;
                  font-variant-numeric: tabular-nums; white-space: nowrap; }}
    .kpi-sub   {{ font-size: 12.5px; color: #6b7280; }}

    .sector-card {{
        background: linear-gradient(180deg, {SURFACE}, #10151d);
        border: 1px solid {BORDER}; border-right: 4px solid;
        border-radius: 14px; padding: 16px 18px; height: 100%;
        transition: transform .16s ease, box-shadow .16s ease;
    }}
    .sector-card:hover {{ transform: translateY(-3px); box-shadow: 0 10px 26px rgba(0,0,0,.32); }}
    .sector-name {{ font-size: 17px; font-weight: 800; }}
    .sector-tk   {{ font-size: 13.5px; color: {MUTED}; }}

    /* כפתורים */
    .stButton>button {{ border-radius: 10px; font-weight: 700; font-size: 15.5px; border: 1px solid {BORDER};
                        transition: all .15s ease; }}
    .stButton>button:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}
</style>
""", unsafe_allow_html=True)

def kpi(label, value, sub, color="#e6e8ec"):
    return (f'<div class="kpi"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value" style="color:{color}">{value}</div>'
            f'<div class="kpi-sub">{sub}</div></div>')

def pos_neg(v):
    return POS if v >= 0 else NEG

# ── Definitions ─────────────────────────────────────────────────────────────────
SECTORS = {
    "סקטור 1: תעשיות ביטחוניות ונשק 🛡️": {
        "stocks": ["LMT", "RTX", "NOC", "GD", "HII", "LHX"],
        "color": "#3b82f6", "he": "תעשיות ביטחוניות ונשק",
        "desc": "חברות תעשייה כבדה בעלות חוזים ממשלתיים קשיחים הנהנות מזינוק מיידי ב\"צבר ההזמנות\" בעת הסלמה.",
    },
    "סקטור 2: סייבר הגנתי 🔐": {
        "stocks": ["CRWD", "PANW", "ZS", "FTNT", "NET", "S"],
        "color": "#ec4899", "he": "סייבר הגנתי",
        "desc": "חברות טכנולוגיית אבטחה לענן. מלחמות מודרניות כוללות חזית דיגיטלית המאלצת הקפצת תקציבי הגנה.",
    },
    "סקטור 3: אנרגיה מסורתית ⛽": {
        "stocks": ["XOM", "CVX", "COP", "SLB", "HAL", "MPC"],
        "color": "#f59e0b", "he": "אנרגיה מסורתית",
        "desc": "חברות הפקה וזיקוק נפט וגז. סכסוכים משבשים אספקה ומזניקים את מחירי החביות ושולי הרווח.",
    },
    "סקטור 4: ספנות ותובלה ימית 🚢": {
        "stocks": ["ZIM", "FRO", "STNG", "GSL", "MATX", "KEX"],
        "color": "#8b5cf6", "he": "ספנות ותובלה ימית",
        "desc": "חברות צי מיכליות. חסימת נתיבי שיט מאלצת הארכת מסלולים המקפיצה את מחירי השילוח העולמיים.",
    },
    "סקטור 5: תקשורת לוויינית ומודיעין AI 🛰️": {
        "stocks": ["PLTR", "IRDM", "VSAT", "GSAT", "LDOS", "CACI"],
        "color": "#06b6d4", "he": "תקשורת לוויינית ומודיעין AI",
        "desc": "חברות המפעילות לוויינים ומערכות AI בזמן אמת. ביקוש קריטי למידע וניווט במקומות בהם נפגעו תשתיות.",
    },
}

# מאגר מועמדים מורחב לכל סקטור (מעבר ל-6 הליבה) — עבור הדגמת מנוע הבחירה של ה-AI
CANDIDATE_EXTRAS = {
    "תעשיות ביטחוניות ונשק": ["BA", "TDG", "KTOS", "AXON"],
    "סייבר הגנתי": ["VRNS", "OKTA", "TENB", "RPD"],
    "אנרגיה מסורתית": ["OXY", "VLO", "PSX", "EOG"],
    "ספנות ותובלה ימית": ["DAC", "SBLK", "GNK", "INSW"],
    "תקשורת לוויינית ומודיעין AI": ["BAH", "SAIC", "RKLB", "ASTS"],
}

BENCHMARK_ETFS = {
    "ITA (iShares Defense ETF)": {"ticker": "ITA", "color": "#2196F3", "dash": "dash"},
    "XAR (SPDR Aerospace ETF)":  {"ticker": "XAR", "color": "#FF9800", "dash": "dot"},
    "PPA (Invesco Defense ETF)": {"ticker": "PPA", "color": "#9C27B0", "dash": "dashdot"},
    "DFEN (3x Defense ⚔️ מתחרה ממונף)": {"ticker": "DFEN", "color": "#f43f5e", "dash": "longdash"},
}

WAR_PERIODS = {
    "פלישת רוסיה לאוקראינה":        {"start": "2022-02-24", "end": "2022-12-31", "fill": "rgba(220,50,50,0.10)",  "line": "rgba(220,50,50,0.5)"},
    "מלחמת עזה":                    {"start": "2023-10-07", "end": "2024-06-30", "fill": "rgba(255,140,0,0.10)", "line": "rgba(255,140,0,0.5)"},
    "תקיפות ישראל-איראן 2024":      {"start": "2024-04-13", "end": "2024-10-31", "fill": "rgba(130,80,220,0.10)", "line": "rgba(130,80,220,0.5)"},
    "מלחמת 12 הימים ישראל-איראן":   {"start": "2025-06-13", "end": "2025-06-24", "fill": "rgba(0,180,255,0.12)", "line": "rgba(0,180,255,0.6)"},
}

PERIODS_ANALYSIS = {
    "מלחמת אוקראינה (2022)":       ("2022-02-24", "2022-12-31"),
    "בין המלחמות (2023 H1)":       ("2023-01-01", "2023-10-06"),
    "מלחמת עזה (2023-24)":         ("2023-10-07", "2024-06-30"),
    "תקיפות ישראל-איראן (2024)":   ("2024-04-13", "2024-10-31"),
    "מלחמת 12 הימים (יוני 2025)":  ("2025-06-13", "2025-06-30"),
}

FUND_STRUCTURE = {
    "שם הקרן": "הראל סל WAR (6F) 3X",
    "מנהל הקרן (מנפיק)": "הראל קרנות נאמנות בע\"מ (קבוצת הראל ביטוח ופיננסים)",
    "נאמן": "מזרחי טפחות חברה לנאמנויות בע\"מ",
    "סוג קרן": "קרן פטורה",
    "דמי ניהול": "2.00% לשנה — מנוכה יומית",
    "מינוף": "3x — ניהול ע\"י מנוע AI",
    "בורסה": "הבורסה לני\"ע בתל אביב (TASE)",
    "מספר מניות": "30 מניות (6 בכל סקטור)",
    "משקל סקטור": "20% לכל אחד מ-5 הסקטורים",
    "יחידות יצירה": "500,000 (משתתפים מורשים · in-kind/מזומן)",
    "מדיניות דיבידנד": "צבירה (Accumulating)",
    "מטבע מסחר": "שקל (₪) — נכסי בסיס דולריים",
}

GLOBAL_PERIODS = {
    "📅 כל הזמן":                      ("2021-01-01", str(date.today())),
    "🇺🇦 מלחמת אוקראינה":             ("2022-02-24", "2022-12-31"),
    "⚔️ בין המלחמות":                 ("2023-01-01", "2023-10-06"),
    "🇮🇱 מלחמת עזה":                  ("2023-10-07", "2024-06-30"),
    "🇮🇷 תקיפות ישראל-איראן 2024":    ("2024-04-13", "2024-10-31"),
    "💥 מלחמת 12 הימים (יוני 2025)":  ("2025-06-13", "2025-06-30"),
    "🔥 כל מלחמות המזרח התיכון":      ("2023-10-07", str(date.today())),
    "📆 בחירה חופשית":                None,
}

# תחילת הנתונים האחידה — כל הסל (30 המניות) קיים מ-2021. כל סרגלי הזמן חסומים לכאן.
DATA_START = "2021-01-01"
DATA_START_DATE = date(2021, 1, 1)

# ── Risk helpers ────────────────────────────────────────────────────────────────
def sharpe(rets, rf=0.045):
    excess = rets - rf / 252
    return float(excess.mean() / excess.std() * np.sqrt(252)) if excess.std() > 0 else 0

def max_dd(rets):
    cum = (1 + rets).cumprod()
    return float(((cum / cum.expanding().max()) - 1).min() * 100)

def ann_vol(rets):
    return float(rets.std() * np.sqrt(252) * 100)

def ann_ret(rets):
    n = len(rets) / 252
    return float(((1 + rets).prod() ** (1 / n) - 1) * 100) if n > 0.1 else 0

def calmar(rets):
    mdd = abs(max_dd(rets) / 100)
    return ann_ret(rets) / 100 / mdd if mdd > 0 else 0

def drawdown_series(rets):
    cum = (1 + rets).cumprod()
    return (cum / cum.expanding().max() - 1) * 100

@st.cache_data(ttl=3600, show_spinner=False)
def load_prices(tickers, start, end):
    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw
    if isinstance(close, pd.Series):
        close = close.to_frame()
    return close.dropna(thresh=int(len(close) * 0.5), axis=1)

@st.cache_data(ttl=3600, show_spinner=False)
def load_custom_series(csv_name):
    """קורא קרן מקובץ CSV מקומי (snapshot מגלובס) ומחזיר סדרת מחירי סגירה לפי תאריך."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), csv_name)
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path, parse_dates=["date"]).set_index("date")
    return df["close"]

@st.cache_data(ttl=3600, show_spinner=False)
def load_fx(start, end):
    """שער חליפין USD/ILS יומי מ-Yahoo (USDILS=X) — כמה שקלים לדולר."""
    raw = yf.download("USDILS=X", start=start, end=end, auto_adjust=True, progress=False)
    if raw is None or raw.empty:
        return None
    s = raw["Close"]
    if isinstance(s, pd.DataFrame):
        s = s.iloc[:, 0]
    return s.dropna()

def bench_label(name):
    """תווית קצרה לגרף: החלק בסוגריים אם קיים, אחרת השם המלא."""
    return name.split("(")[1].rstrip(")") if "(" in name else name

def sector_returns(prices, stock_selection):
    out = {}
    for sname, stocks in stock_selection.items():
        cols = [t for t in stocks if t in prices.columns]
        if cols:
            out[SECTORS[sname]["he"]] = prices[cols].pct_change().mean(axis=1)
    return pd.DataFrame(out).dropna()

def fund_weights(stock_selection, cap=0.20):
    """מנוע משקולות שיטתי: משקל שווה לסקטור (20%) ולמניה בתוכו, ואז אכיפת תקרת
    משקל קשיחה של `cap` למניה בודדת מתוך כלל הקרן, עם דילול ופיזור-מחדש אוטומטי."""
    n_sec = len(stock_selection)
    rows = []
    for sname, stocks in stock_selection.items():
        if not stocks:
            continue
        per = (1.0 / n_sec) / len(stocks)
        for t in stocks:
            rows.append({"מניה": t, "סקטור": SECTORS[sname]["he"], "color": SECTORS[sname]["color"], "w": per})
    df = pd.DataFrame(rows)
    # אכיפת תקרה עם פיזור-מחדש (איטרטיבי, עד התכנסות)
    for _ in range(20):
        over = df["w"] > cap + 1e-12
        if not over.any():
            break
        excess = float((df.loc[over, "w"] - cap).sum())
        df.loc[over, "w"] = cap
        room = ~over
        base = float(df.loc[room, "w"].sum())
        if base <= 0:
            break
        df.loc[room, "w"] += excess * df.loc[room, "w"] / base
    return df

# עלויות המוצר הממונף — מנוכות מהתשואה כדי שהמספרים יהיו נטו (ולא ברוטו אופטימי)
TER_ANNUAL   = 0.02    # דמי ניהול הראל (2%)
FINANCE_RATE = 0.045   # עלות מימון המינוף ≈ ריבית חסרת-סיכון, על החלק המושאל
TRADING_DAYS = 252

def lev_net(rets, lev):
    """תשואה יומית ממונפת נטו: מינוף×תשואת הסל פחות עלות יומית (TER + מימון על החלק הממונף).
    ב-lev=1 מחזיר ברוטו — מתאים לקווי ייחוס (S&P / תעודות אמיתיות שכבר כוללות עלויות)."""
    daily = rets * lev
    if lev > 1:
        daily = daily - (TER_ANNUAL + (lev - 1) * FINANCE_RATE) / TRADING_DAYS
    return daily

def lev_nav(rets, lev):
    return (1 + lev_net(rets, lev)).cumprod() * 100

def period_return(series, start, end):
    s = series.loc[start:end]
    return float((1 + s).prod() - 1) if len(s) > 5 else None

def range_selector():
    return dict(
        buttons=[
            dict(count=1, label="1M", step="month", stepmode="backward"),
            dict(count=6, label="6M", step="month", stepmode="backward"),
            dict(count=1, label="YTD", step="year", stepmode="todate"),
            dict(count=1, label="1Y", step="year", stepmode="backward"),
            dict(count=3, label="3Y", step="year", stepmode="backward"),
            dict(step="all", label="ALL"),
        ],
        bgcolor="#1c2230", activecolor=ACCENT,
        bordercolor=BORDER, borderwidth=1,
        font=dict(color="white", size=11),
    )

def style_fig(fig):
    """אחידות עיצובית לכל הגרפים — רקע שקוף, רשת עדינה, tooltip וטיפוגרפיה אחידים."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Heebo, system-ui, sans-serif", color="#cbd2dc", size=14),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=13, color="#cbd2dc")),
        margin=dict(l=24, r=24, t=28, b=24),
        hoverlabel=dict(bgcolor="#0f141c", bordercolor=BORDER,
                        font=dict(family="Heebo, sans-serif", color="#e6e8ec", size=14)),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.045)", zeroline=False,
                     linecolor=BORDER, tickcolor=BORDER, tickfont=dict(size=13),
                     title_font=dict(color=MUTED, size=14))
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.055)", zeroline=False,
                     linecolor=BORDER, tickcolor=BORDER, tickfont=dict(size=13),
                     title_font=dict(color=MUTED, size=14))
    return fig

# ── Sidebar (פשוט — מתקדם מוסתר) ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ הגדרות")
    # מוצר קבוע — הקרן ממונפת ×3. המינוף מובנה במוצר ואינו נבחר ע"י המשקיע.
    lev_factor = 3
    st.markdown(f"**מינוף הקרן:** ×{lev_factor} · קבוע")
    st.caption("תעודת סל ממונפת ×3 — המינוף מובנה במוצר, לא לבחירת המשקיע.")

    with st.expander("הגדרות מתקדמות", expanded=False):
        st.caption("סקטורים ומניות")
        stock_selection = {}
        for sname, sinfo in SECTORS.items():
            on = st.checkbox(sname, value=True, key=f"chk_{sname}")
            if on:
                chosen = st.multiselect(
                    f"מניות — {sinfo['he']}", options=sinfo["stocks"],
                    default=sinfo["stocks"], key=f"stocks_{sname}",
                    label_visibility="collapsed",
                )
                if chosen:
                    stock_selection[sname] = chosen

        st.caption("השוואה לתעודות קיימות")
        bench_selected = [n for n in BENCHMARK_ETFS
                          if st.checkbox(n, value=True, key=f"bench_{n}")]

    st.divider()
    if st.button("🔄 רענן נתונים", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption("נתונים: Yahoo Finance · TASE/גלובס")

if len(stock_selection) < 2:
    st.warning("⚠️ בחר לפחות 2 סקטורים ב'הגדרות מתקדמות'.")
    st.stop()

# ── Load data ───────────────────────────────────────────────────────────────────
all_tickers = list({t for s in stock_selection.values() for t in s})
all_tickers += ["SPY"] + [BENCHMARK_ETFS[b]["ticker"] for b in bench_selected
                          if "custom" not in BENCHMARK_ETFS[b]]

with st.spinner("📡 טוען נתוני שוק..."):
    prices_full = load_prices(all_tickers, DATA_START, str(date.today()))
    # קרנות מ-CSV מקומי (כמו הראל ת"א בטחוניות) — מיישרים לימי המסחר עם ffill
    for b in bench_selected:
        cfg = BENCHMARK_ETFS[b]
        if "custom" in cfg:
            s = load_custom_series(cfg["custom"])
            if s is not None and not s.empty:
                prices_full[cfg["ticker"]] = s.reindex(prices_full.index, method="ffill")
    sec_ret_full = sector_returns(prices_full, stock_selection)
    fx_raw = load_fx(DATA_START, str(date.today()))
    fx_full = (fx_raw.reindex(prices_full.index, method="ffill").bfill()
               if fx_raw is not None and not fx_raw.empty else None)

# ── Brand / logo ────────────────────────────────────────────────────────────────
# אם קיים harel_logo.png בתיקייה — מוצג אוטומטית מעל הכותרת. אחרת מוצג wordmark טקסטואלי.
import os as _os
_LOGO = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "harel_logo.png")
if _os.path.exists(_LOGO):
    _lc = st.columns([2, 1, 2])
    _lc[1].image(_LOGO, use_container_width=True)

# ── Hero ────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hero">
    <div style="display:inline-block; padding:6px 18px; border:1px solid {ACCENT}66; border-radius:999px;
                color:{ACCENT}; font-weight:800; font-size:15px; letter-spacing:3px; margin-bottom:16px;
                background:rgba(0,166,81,.06)">◆ הראל סל</div>
    <div class="hero-title">🛡️ WAR (6F) ETF 3X</div>
    <div class="hero-sub">תעודת סל ממונפת ×3 — חשיפה ממוקדת לכלכלת מלחמה</div>
    <div class="hero-tag">הראל קרנות נאמנות בע״מ · הנפקה ראשונה לציבור · ניהול ע״י מנוע AI</div>
</div>
""", unsafe_allow_html=True)

# ── Period selector ─────────────────────────────────────────────────────────────
_default_period = "📅 כל הזמן"
sel_period = st.radio("תקופת ניתוח", list(GLOBAL_PERIODS.keys()), horizontal=True,
                      index=list(GLOBAL_PERIODS.keys()).index(_default_period))
if GLOBAL_PERIODS[sel_period] is None:
    fc1, fc2 = st.columns(2)
    d_s = fc1.date_input("מתאריך", value=DATA_START_DATE, min_value=DATA_START_DATE, max_value=date.today())
    d_e = fc2.date_input("עד תאריך", value=date.today(), min_value=DATA_START_DATE, max_value=date.today())
    g_start, g_end = str(d_s), str(d_e)
else:
    g_start, g_end = GLOBAL_PERIODS[sel_period]

prices  = prices_full.loc[g_start:g_end]
sec_ret = sec_ret_full.loc[g_start:g_end]

# Common series
etf_r     = sec_ret.mean(axis=1)
spy_r     = prices["SPY"].pct_change().dropna() if "SPY" in prices.columns else None
etf_r_lev = lev_net(etf_r, lev_factor)   # נטו: בניכוי דמי ניהול + מימון מינוף

tab_story, tab_perf, tab_sim, tab_biz, tab_prospectus = st.tabs([
    "🎯 ההזדמנות",
    "📈 ביצועים וסיכון",
    "💰 סימולציית השקעה",
    "💼 מודל עסקי ומבנה",
    "📄 תשקיף",
])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — ההזדמנות (story + thesis + sectors)
# ═══════════════════════════════════════════════════════════════════════════════
with tab_story:
    # KPIs
    tot_ret_lev = ann_ret(etf_r_lev)
    tot_ret_1x  = ann_ret(etf_r)
    spy_ret     = ann_ret(spy_r) if spy_r is not None else 0
    sr_lev, mdd_lev, vol_lev, cal_lev = sharpe(etf_r_lev), max_dd(etf_r_lev), ann_vol(etf_r_lev), calmar(etf_r_lev)

    cards = st.columns(6)
    cards[0].markdown(kpi("תשואה שנתית", f"{tot_ret_lev:+.1f}%", f"ETF {lev_factor}x · נטו", pos_neg(tot_ret_lev)), unsafe_allow_html=True)
    cards[1].markdown(kpi("עודף על S&P", f"{tot_ret_lev-spy_ret:+.1f}%", "תשואה עודפת", pos_neg(tot_ret_lev-spy_ret)), unsafe_allow_html=True)
    cards[2].markdown(kpi("Sharpe", f"{sr_lev:.2f}", "תשואה מותאמת-סיכון", ACCENT), unsafe_allow_html=True)
    cards[3].markdown(kpi("Max Drawdown", f"{mdd_lev:.1f}%", "ירידה מקסימלית", NEG), unsafe_allow_html=True)
    cards[4].markdown(kpi("תנודתיות", f"{vol_lev:.1f}%", "שנתית", "#e6e8ec"), unsafe_allow_html=True)
    cards[5].markdown(kpi("Calmar", f"{cal_lev:.2f}", "תשואה / סיכון", ACCENT), unsafe_allow_html=True)

    st.caption(f"📌 כל המספרים הממונפים מוצגים **נטו** — בניכוי דמי ניהול {TER_ANNUAL*100:.0f}% "
               f"ועלות מימון המינוף (~{FINANCE_RATE*100:.1f}% שנתי על החלק המושאל). "
               f"⏱️ **התשואה השנתית תלויה בתקופה שנבחרה** — זהו מוצר טקטי, ונתוני טווח ארוך "
               f"הם אילוסטרטיביים בלבד (ראו סימולציית העסקה הטקטית).")

    st.divider()
    st.markdown("### 💡 התזה")
    st.markdown(f"""
**🌍 עולם עם יותר מלחמות** — מאז 2022 פרצו 3 מלחמות גדולות (אוקראינה, עזה, איראן).
שוק תעודות הסל הקיים לא מציע חשיפה ממוקדת וממונפת לתמה הזו.

**📈 ביצועי מלחמה עוקפים את השוק** — ב-{len(WAR_PERIODS)} תקופות מלחמה שנבחנו,
הסקטורים בתעודה עשו בממוצע `{tot_ret_1x:.1f}%` שנתי לעומת `{spy_ret:.1f}%` ב-S&P 500.

**🛡️ מינוף ×{lev_factor} על הנכס הנכון** — חשיפה מובנית ל-30 מניות מ-5 סקטורים שמרוויחים בזמן הסלמה.

**🆕 מוצר ייחודי בשוק** — אין היום תעודה ממונפת ×3 עם פוקוס על כלכלת מלחמה.
ITA/XAR/PPA הן ×1 בלבד ולא כוללות סייבר, אנרגיה וספנות.
    """)

    st.divider()
    st.markdown("### 🧩 הסקטורים בתעודה")
    scols = st.columns(len(stock_selection))
    for i, (sname, stocks) in enumerate(stock_selection.items()):
        info = SECTORS[sname]
        ok = [t for t in stocks if t in prices.columns]
        tr = float((prices[ok].iloc[-1] / prices[ok].iloc[0] - 1).mean() * 100) if ok else None
        ret_html = (f'<span style="color:{pos_neg(tr)};font-weight:800;font-size:18px">'
                    f'{"▲" if (tr or 0)>=0 else "▼"} {abs(tr):.1f}%</span>') if tr is not None else "—"
        scols[i].markdown(f"""
        <div class="sector-card" style="border-right-color:{info['color']}">
            <div class="sector-name" style="color:{info['color']}">{info['he']}</div>
            <div class="sector-tk">{', '.join(ok)}</div>
            <div style="margin-top:10px">{ret_html}
            <span style="font-size:11px;color:{MUTED}"> · {sel_period}</span></div>
        </div>""", unsafe_allow_html=True)

    with st.expander("⚙️ מנוע ניהול המשקולות — אכיפת תקרת 20% למניה"):
        wdf = fund_weights(stock_selection, cap=0.20).sort_values("w", ascending=True)
        fig_w = go.Figure(go.Bar(
            x=(wdf["w"] * 100).values, y=wdf["מניה"].values, orientation="h",
            marker_color=wdf["color"].values,
            text=[f"{v*100:.1f}%" for v in wdf["w"]], textposition="outside",
            customdata=wdf["סקטור"].values,
            hovertemplate="%{y} · %{customdata}<br>משקל: %{x:.2f}%<extra></extra>",
        ))
        fig_w.add_vline(x=20, line_dash="dot", line_color=ACCENT, line_width=1.5,
                        annotation_text="תקרה 20%", annotation_position="top")
        fig_w.update_layout(height=520, xaxis=dict(title="משקל בקרן (%)", ticksuffix="%", range=[0, 22]),
                            yaxis=dict(title=""))
        st.plotly_chart(style_fig(fig_w), use_container_width=True)
        mx = float(wdf["w"].max()) * 100
        st.caption(f"מנוע ה-AI מקצה את המשקולות ואוכף **תקרה קשיחה של 20% למניה** עם דילול אוטומטי בחריגה. "
                   f"המשקל הגבוה ביותר כרגע: **{mx:.1f}%** — ✅ כל המניות מתחת לתקרה "
                   f"(בדמו: סל ייצוגי במשקל שווה).")

    # ── מנוע הבחירה של ה-AI — הדגמה אינטראקטיבית ──
    st.divider()
    st.markdown("### 🤖 מנוע הבחירה — כך ה-AI בוחר ומחליף מניות")
    st.caption("המנוע מדרג מאגר מועמדים בכל סקטור לפי סיגנל ובוחר את 6 המובילים. "
               "שנה את מצב השוק וראה איך הבחירה מתחלפת. הציונים מחושבים מנתונים אמיתיים — "
               "הדגמת מתודולוגיה; במוצר, שכבת ML תעדכן דינמית לפי מחקר ונתונים חיים.")

    scenario = st.radio("מצב שוק (מדמה שינוי פרמטרים של המנוע)",
                        ["🔴 הסלמה", "🟢 רגיעה", "⚪ נורמלי"], horizontal=True, key="sel_scenario")

    st.markdown(f"""
    <div style="background:{SURFACE}; border:1px solid {BORDER}; border-radius:12px;
                padding:14px 18px; margin:10px 0 8px; font-size:15.5px; line-height:1.8;">
        <b style="color:{ACCENT};">איך לקרוא את זה:</b><br>
        • כל סקטור מציג <b>10 מניות מועמדות</b>, מדורגות לפי <b>ציון 0–100</b>.<br>
        • <b style="color:{ACCENT};">צבוע + ✓</b> = 6 המניות שהמנוע בחר לקרן ·
          <span style="color:{MUTED};">אפור = "על הספסל", לא נבחרו כרגע</span>.<br>
        • הציון = כמה המניה נהנתה מתקופות הסלמה בעבר (מחושב מנתוני אמת).<br>
        • <b>שנה את "מצב השוק" למעלה</b> — והבחירה מתחלפת מול העיניים.
          זה בדיוק ה-AI שמחליף מניות לפי התנאים בשוק.
    </div>""", unsafe_allow_html=True)

    cand_by_sector = {k: list(dict.fromkeys(SECTORS[k]["stocks"] + CANDIDATE_EXTRAS.get(SECTORS[k]["he"], [])))
                      for k in SECTORS}
    all_cands = sorted({t for v in cand_by_sector.values() for t in v})
    with st.spinner("טוען מאגר מועמדים..."):
        cpx = load_prices(all_cands, "2021-01-01", str(date.today()))
    cret = cpx.pct_change()

    _WARW  = [("2022-02-24", "2022-12-31"), ("2023-10-07", "2024-06-30"),
              ("2024-04-13", "2024-10-31"), ("2025-06-13", "2025-06-24")]
    _CALMW = [("2021-01-01", "2022-02-23"), ("2023-01-01", "2023-10-06")]

    def _winmean(t, wins):
        vals = []
        for a, b in wins:
            if t in cret.columns:
                s = cret[t].loc[a:b].dropna()
                if len(s) > 3:
                    vals.append(float((1 + s).prod() - 1))
        return float(np.mean(vals)) if vals else None

    def _score(t):
        if t not in cpx.columns:
            return None
        if "הסלמה" in scenario:
            return _winmean(t, _WARW)
        elif "רגיעה" in scenario:
            return _winmean(t, _CALMW)
        s = cret[t].dropna().tail(126)          # נורמלי — מומנטום ~6 חודשים
        return float((1 + s).prod() - 1) if len(s) > 20 else None

    for k in SECTORS:
        sinfo = SECTORS[k]
        scored = [(t, _score(t)) for t in cand_by_sector[k]]
        scored = [(t, s) for t, s in scored if s is not None]
        if not scored:
            continue
        scored.sort(key=lambda x: x[1], reverse=True)
        selected = {t for t, _ in scored[:6]}
        vals = [s for _, s in scored]
        lo, hi = min(vals), max(vals)
        def _norm(s):
            return int(round((s - lo) / (hi - lo) * 100)) if hi > lo else 50
        pills = ""
        for t, s in reversed(scored):   # תצוגה עולה — ב-RTL הנבחרות (הגבוהות) יוצאות משמאל
            sel = t in selected
            pills += (f'<span style="display:inline-block; margin:3px; padding:5px 12px; border-radius:999px; '
                      f'border:1px solid {sinfo["color"] if sel else BORDER}; '
                      f'background:{sinfo["color"]+"26" if sel else "transparent"}; '
                      f'color:{"#fff" if sel else MUTED}; font-size:14px; font-weight:{800 if sel else 500};">'
                      f'{"✓ " if sel else ""}{t} · {_norm(s)}</span>')
        st.markdown(
            f'<div style="margin:8px 0;"><span style="color:{sinfo["color"]}; font-weight:800; font-size:16px;">'
            f'{sinfo["he"]}</span> <span style="color:{MUTED}; font-size:13px;">— נבחרו 6 מתוך {len(scored)}</span>'
            f'<div style="margin-top:6px;">{pills}</div></div>',
            unsafe_allow_html=True)

    st.caption("💡 ההדגמה מבוססת על נתוני אמת. במוצר, שכבת ML תעדכן את הבחירה דינמית לפי מחקר ונתונים חיים.")

    with st.expander("📋 מתודולוגיה וגילוי נאות — חשוב לקרוא"):
        st.markdown(f"""
**ניהול ע"י מנוע AI (לפי התשקיף):** הרכב הקרן אינו קבוע ידנית — מנוע בינה מלאכותית של מנהל הקרן בוחר ומעדכן
**דינמית** 6 מניות בכל סקטור (סה"כ 30), לפי מתאם גבוה לאירועי הסלמה ומתח גיאופוליטי. משקל 20% לכל סקטור,
עם תקרת משקל קשיחה למניה בודדת ודילול אוטומטי.

**ℹ️ לגבי הדמו:** להמחשה, האתר מציג סל **ייצוגי קבוע** של 30 המניות ומריץ עליו Backtesting. במוצר עצמו המנוע
מעדכן את ההרכב דינמית. ביצועי העבר **אילוסטרטיביים ואינם תחזית לעתיד**.

**⏱️ אופק החזקה — מוצר טקטי:** בשל המינוף היומי, דשדוש תנודתי שוחק את ערך הקרן (vol decay). התעודה מיועדת
להחזקה **טקטית סביב אירועי הסלמה**, ולא להחזקה ארוכת-טווח. התשואות הרב-שנתיות מוצגות להמחשת התזה בלבד.

**עלויות:** התשואות הממונפות מוצגות **נטו** — בניכוי דמי ניהול {TER_ANNUAL*100:.0f}% לשנה ועלות מימון
המינוף (~{FINANCE_RATE*100:.1f}% שנתי על החלק המושאל, ≈{(TER_ANNUAL+(lev_factor-1)*FINANCE_RATE)*100:.1f}%
דראג שנתי כולל ב-{lev_factor}x). תעודות ההשוואה (ITA/XAR/PPA/DFEN/S&P) משקפות את עלויותיהן בפועל דרך מחירן.
        """)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — ביצועים וסיכון
# ═══════════════════════════════════════════════════════════════════════════════
with tab_perf:
    st.markdown(f"### 📈 ביצועים היסטוריים — War ETF {lev_factor}x מול השוק")
    fig_bt = go.Figure()
    for war_name, wp in WAR_PERIODS.items():
        fig_bt.add_vrect(x0=wp["start"], x1=wp["end"], fillcolor=wp["fill"],
                         line=dict(color=wp["line"], width=1, dash="dot"), layer="below",
                         annotation_text=war_name, annotation_position="top left", annotation_font_size=10)
    if spy_r is not None:
        nav_spy = lev_nav(spy_r, 1)
        fig_bt.add_trace(go.Scatter(x=nav_spy.index, y=nav_spy.values,
                                    name="S&P 500", line=dict(color="#888", width=1.8, dash="dash")))
    for bname in bench_selected:
        bt = BENCHMARK_ETFS[bname]["ticker"]
        if bt in prices.columns:
            nav_b = lev_nav(prices[bt].pct_change().dropna(), 1)
            fig_bt.add_trace(go.Scatter(x=nav_b.index, y=nav_b.values, name=bench_label(bname),
                                        line=dict(color=BENCHMARK_ETFS[bname]["color"], width=2,
                                                  dash=BENCHMARK_ETFS[bname]["dash"])))
    if lev_factor > 1:
        nav_1x = lev_nav(etf_r, 1)
        fig_bt.add_trace(go.Scatter(x=nav_1x.index, y=nav_1x.values,
                                    name="War ETF 1x", line=dict(color="#5b7fb0", width=1.6, dash="dot")))
    nav_lev = lev_nav(etf_r, lev_factor)
    fig_bt.add_trace(go.Scatter(x=nav_lev.index, y=nav_lev.values,
                                name=f"War ETF {lev_factor}x ⭐", line=dict(color=ACCENT, width=3.5),
                                fill="tozeroy", fillcolor="rgba(0,166,81,0.06)"))
    fig_bt.update_layout(height=470, hovermode="x unified", yaxis_title="שווי תיק (בסיס 100)",
                         xaxis=dict(rangeselector=range_selector(), type="date", title="תאריך"),
                         legend=dict(x=0.01, y=0.99))
    st.plotly_chart(style_fig(fig_bt), use_container_width=True)

    st.divider()
    st.markdown("#### 📊 תשואה לפי תקופה — מול תעודות ההשוואה")
    rows = []
    for pname, (ps, pe) in PERIODS_ANALYSIS.items():
        r_etf = period_return(etf_r, ps, pe)
        if r_etf is None: continue
        r_lev = float((1 + lev_net(etf_r.loc[ps:pe], lev_factor)).prod() - 1)
        r_spy = period_return(spy_r, ps, pe) if spy_r is not None else None
        row = {"תקופה": pname, f"War ETF {lev_factor}x": f"{r_lev*100:+.1f}%",
               "War ETF 1x": f"{r_etf*100:+.1f}%",
               "S&P 500": f"{r_spy*100:+.1f}%" if r_spy else "—"}
        for bname in bench_selected:
            bt = BENCHMARK_ETFS[bname]["ticker"]
            if bt in prices.columns:
                r_b = period_return(prices[bt].pct_change().dropna(), ps, pe)
                row[bench_label(bname)] = f"{r_b*100:+.1f}%" if r_b else "—"
        rows.append(row)
    if rows:
        def color_cell(val):
            if not isinstance(val, str) or val == "—": return ""
            try:
                return f"color:{POS if float(val.replace('%','').replace('+',''))>0 else NEG};font-weight:bold"
            except: return ""
        st.dataframe(pd.DataFrame(rows).set_index("תקופה").style.map(color_cell), use_container_width=True)

    st.divider()
    st.markdown("#### ⚠️ מדדי סיכון — כל הנכסים")
    series_map = {f"War ETF {lev_factor}x": lev_net(etf_r, lev_factor), "War ETF 1x": etf_r}
    if spy_r is not None: series_map["S&P 500"] = spy_r
    for bname in bench_selected:
        bt = BENCHMARK_ETFS[bname]["ticker"]
        if bt in prices.columns:
            series_map[bench_label(bname)] = prices[bt].pct_change().dropna()

    risk_rows = [{
        "נכס": name, "תשואה שנתית": f"{ann_ret(r):+.1f}%", "תנודתיות": f"{ann_vol(r):.1f}%",
        "Sharpe": f"{sharpe(r):.2f}", "Max DD": f"{max_dd(r):.1f}%", "Calmar": f"{calmar(r):.2f}",
    } for name, r in series_map.items()]
    st.dataframe(pd.DataFrame(risk_rows).set_index("נכס"), use_container_width=True)
    st.caption("📋 **מקרא:** תשואה שנתית = רווח ממוצע בשנה · תנודתיות = רמת הסיכון · "
               "**Sharpe** = תשואה ביחס לסיכון (מעל 1 = טוב) · **Max DD** = הירידה הכי עמוקה מהשיא · "
               "**Calmar** = תשואה ביחס לירידה המקסימלית (גבוה = טוב).")

    colors_line = {"War ETF 1x": "#5b7fb0", "S&P 500": "#888", f"War ETF {lev_factor}x": ACCENT}

    col_dd, col_vol = st.columns(2)
    with col_dd:
        st.markdown("#### 📉 Drawdown — ירידה מהשיא")
        fig_dd = go.Figure()
        for name, r in series_map.items():
            dd = drawdown_series(r)
            is_lev = name == f"War ETF {lev_factor}x"
            fig_dd.add_trace(go.Scatter(x=dd.index, y=dd.values, name=name, mode="lines",
                line=dict(color=colors_line.get(name, "#6b7280"), width=2),
                fill="tozeroy" if is_lev else None,
                fillcolor="rgba(0,166,81,0.07)" if is_lev else None))
        fig_dd.add_hline(y=0, line_dash="dot", line_color="#555", line_width=1)
        fig_dd.update_layout(height=330, hovermode="x unified", yaxis=dict(title="Drawdown (%)", ticksuffix="%"),
                             xaxis=dict(rangeselector=range_selector(), type="date"), legend=dict(x=0.01, y=0.01))
        st.plotly_chart(style_fig(fig_dd), use_container_width=True)
        st.caption("📉 **Drawdown** = כמה אחוז ירדת מהשיא. הנקודה הכי עמוקה היא ההפסד הגדול ביותר "
                   "שהיית חווה — וב-×3 היא חדה במיוחד.")

    with col_vol:
        st.markdown("#### 📊 תנודתיות רולינג (30 יום)")
        fig_vol = go.Figure()
        for name, r in list(series_map.items())[:3]:
            rv = r.rolling(30).std() * np.sqrt(252) * 100
            fig_vol.add_trace(go.Scatter(x=rv.index, y=rv.values, name=name, mode="lines",
                                         line=dict(color=colors_line.get(name, "#6b7280"), width=2)))
        for war_name, wp in WAR_PERIODS.items():
            fig_vol.add_vrect(x0=wp["start"], x1=wp["end"], fillcolor=wp["fill"],
                              line=dict(color=wp["line"], width=1), layer="below")
        fig_vol.update_layout(height=330, hovermode="x unified", yaxis=dict(title="תנודתיות שנתית (%)", ticksuffix="%"),
                              xaxis=dict(rangeselector=range_selector(), type="date"), legend=dict(x=0.01, y=0.99))
        st.plotly_chart(style_fig(fig_vol), use_container_width=True)
        st.caption("📊 **תנודתיות** = עוצמת התנודות במחיר. קו גבוה יותר = השקעה פראית ומסוכנת יותר. "
                   "שים לב שה-×3 (אדום) תנודתי בהרבה מה-S&P.")

    st.markdown("#### 🎯 Risk / Return — כל הנכסים")
    rr = pd.DataFrame([{"נכס": n, "תנודתיות (%)": ann_vol(r), "תשואה שנתית (%)": ann_ret(r),
                        "Sharpe": sharpe(r)} for n, r in series_map.items()])
    rr["גודל"] = rr["Sharpe"].clip(lower=0.1)
    fig_rr = px.scatter(rr, x="תנודתיות (%)", y="תשואה שנתית (%)", text="נכס",
                        size="גודל", color="Sharpe", hover_data={"גודל": False},
                        color_continuous_scale="RdYlGn", size_max=38)
    fig_rr.update_traces(textposition="top center")
    fig_rr.add_hline(y=0, line_dash="dot", line_color="#aaa")
    fig_rr.update_layout(height=380, coloraxis_colorbar_title="Sharpe")
    st.plotly_chart(style_fig(fig_rr), use_container_width=True)
    st.caption("🎯 כל בועה = נכס: גובה = תשואה, ימין = סיכון. הכי טוב **שמאל-למעלה** (הרבה תשואה, מעט סיכון). "
               "צבע/גודל = **Sharpe** — תשואה ביחס לסיכון (ירוק = משתלם).")

    # ── קורלציה (משני — באקורדיון) ──
    with st.expander("🔗 קורלציה וגיוון בין הסקטורים"):
        col_corr, col_roll = st.columns(2)
        with col_corr:
            corr = sec_ret.corr()
            fig_corr = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdYlGn_r",
                                 zmin=-1, zmax=1, aspect="auto")
            fig_corr.update_traces(textfont_size=12)
            fig_corr.update_layout(height=360, coloraxis_colorbar_title="קורלציה", xaxis_title="", yaxis_title="")
            st.plotly_chart(style_fig(fig_corr), use_container_width=True)
            upper = corr.values[np.triu_indices_from(corr.values, k=1)]
            avg_c = float(upper.mean())
            if avg_c < 0.6:   st.success(f"✅ קורלציה ממוצעת {avg_c:.2f} — גיוון טוב.")
            elif avg_c < 0.8: st.warning(f"⚠️ קורלציה ממוצעת {avg_c:.2f} — גיוון בינוני.")
            else:             st.error(f"❌ קורלציה ממוצעת {avg_c:.2f} — הסקטורים נעים יחד מדי.")
        with col_roll:
            if len(sec_ret.columns) >= 2:
                pairs = [(sec_ret.columns[i], sec_ret.columns[j])
                         for i in range(len(sec_ret.columns))
                         for j in range(i + 1, min(i + 3, len(sec_ret.columns)))]
                fig_roll = go.Figure()
                for a, b in pairs[:4]:
                    roll = sec_ret[a].rolling(60).corr(sec_ret[b]).dropna()
                    fig_roll.add_trace(go.Scatter(x=roll.index, y=roll.values,
                                                  name=f"{a.split()[0]}×{b.split()[0]}",
                                                  mode="lines", line=dict(width=1.8)))
                fig_roll.add_hline(y=0, line_dash="dash", line_color="#aaa", line_width=1)
                fig_roll.update_layout(height=360, hovermode="x unified",
                                       yaxis=dict(title="קורלציה רולינג (60י')", range=[-1, 1]),
                                       legend=dict(x=0, y=1, font=dict(size=10)))
                st.plotly_chart(style_fig(fig_roll), use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — סימולציית השקעה (עצמאי, עם טווחי זמן משלו)
# ═══════════════════════════════════════════════════════════════════════════════
with tab_sim:
    st.markdown("### 💰 סימולציית עסקה טקטית — כמה היית מרוויח סביב אירוע?")
    st.caption("בחר סכום, מטבע ואירוע הסלמה — וראה את העסקה הטקטית: נכנסת בתחילת האירוע, יצאת בסופו. "
               "נטו (בניכוי דמי ניהול ומימון מינוף), עם המרת שער חליפין ₪/$ אמיתית.")

    data_start, data_end = prices_full.index.min(), prices_full.index.max()

    SIM_EVENTS = {
        "🇮🇱 מלחמת עזה (2023–24)":       ("2023-10-07", "2024-06-30"),
        "🇮🇷 תקיפות ישראל-איראן (2024)":  ("2024-04-13", "2024-10-31"),
        "🇮🇷 מלחמת 12 הימים (יוני 2025)": ("2025-06-13", "2025-06-24"),
        "🇺🇦 מלחמת אוקראינה (2022)":      ("2022-02-24", "2022-12-31"),
        "🔥 כל מלחמות המזה\"ת (7.10 →)":   ("2023-10-07", None),
        "📆 חלון מותאם אישית":            None,
    }

    cc = st.columns([1.3, 0.9, 2.4])
    invest_amount = cc[0].number_input("💵 סכום השקעה", min_value=100, max_value=10_000_000,
                                       value=10_000, step=1_000, format="%d")
    cur = cc[1].radio("מטבע", ["₪", "$"], horizontal=True)
    ev_choice = cc[2].selectbox("⚔️ בחר אירוע הסלמה", list(SIM_EVENTS.keys()))
    sym = cur

    if SIM_EVENTS[ev_choice] is None:
        dca, dcb = st.columns(2)
        s_in = dca.date_input("מתאריך", value=pd.Timestamp("2025-06-13").date(),
                              min_value=data_start.date(), max_value=data_end.date())
        e_in = dcb.date_input("עד תאריך", value=pd.Timestamp("2025-06-24").date(),
                              min_value=data_start.date(), max_value=data_end.date())
        sim_s, sim_e = pd.Timestamp(s_in), pd.Timestamp(e_in)
    else:
        _es, _ee = SIM_EVENTS[ev_choice]
        sim_s = pd.Timestamp(_es)
        sim_e = data_end if _ee is None else pd.Timestamp(_ee)
    sim_s, sim_e = max(sim_s, data_start), min(sim_e, data_end)

    # סדרות תשואה
    etf_full = sec_ret_full.mean(axis=1)
    etf_lev_full = lev_net(etf_full, lev_factor)
    spy_full = prices_full["SPY"].pct_change().dropna() if "SPY" in prices_full.columns else None

    # נכסים להשוואה: (תווית, תשואות יומיות, שקלי?, צבע, dash, כוכב)
    assets = [(f"WAR ETF {lev_factor}x", etf_lev_full, False, ACCENT, None, True)]
    if spy_full is not None:
        assets.append(("S&P 500", spy_full, False, "#8a93a3", "dash", False))
    for bname in bench_selected:
        cfg = BENCHMARK_ETFS[bname]; bt = cfg["ticker"]
        if bt in prices_full.columns:
            assets.append((bench_label(bname), prices_full[bt].pct_change().dropna(),
                           bt == "HRL_DEF", cfg["color"], cfg.get("dash"), False))

    def nav_series(r_full, ps, pe, is_ils=False):
        """שווי תיק במטבע הנבחר על פני חלון — כולל המרת ₪/$ אמיתית. None אם אין נתון."""
        r = r_full.loc[ps:pe].dropna()
        if len(r) < 3:
            return None
        cum = (1 + r).cumprod()
        mult = 1.0
        if fx_full is not None and len(fx_full):
            fw = fx_full.loc[ps:pe]
            if len(fw):
                fr = (fw / float(fw.iloc[0])).reindex(cum.index, method="ffill").bfill()
                mult = (1.0 if is_ils else fr) if cur == "₪" else ((1.0 / fr) if is_ils else 1.0)
        return cum * mult * invest_amount

    nav_fund = nav_series(etf_lev_full, sim_s, sim_e, False)
    if nav_fund is None:
        st.warning("אין מספיק נתונים בחלון שנבחר. בחר אירוע אחר או חלון רחב יותר.")
    else:
        final_lev = float(nav_fund.iloc[-1]); profit = final_lev - invest_amount
        n_days = (sim_e - sim_s).days; n_trade = len(nav_fund)

        st.markdown(f"""
        <div class="hero" style="margin-top:10px">
            <div class="hero-tag">השקעת {sym}{invest_amount:,.0f} בתחילת {ev_choice}</div>
            <div class="hero-title" style="color:{pos_neg(profit)}">{sym}{final_lev:,.0f}</div>
            <div class="hero-sub">רווח {sym}{profit:,.0f} ({(final_lev/invest_amount-1)*100:+.0f}%) ·
            על פני {n_days} ימים ({n_trade} ימי מסחר) · WAR ETF {lev_factor}x</div>
        </div>""", unsafe_allow_html=True)

        # שיא בתוך האירוע — נקודת המימוש הטקטית
        peak_val = float(nav_fund.max()); peak_date = nav_fund.idxmax()
        peak_ret = (peak_val / invest_amount - 1) * 100
        st.markdown(f"""
        <div style="background:rgba(0,166,81,.08); border:1px solid {ACCENT}55; border-radius:12px;
                    padding:13px 18px; margin:2px 0 16px; text-align:center; font-size:16.5px;">
            🚀 <b>שיא בתוך האירוע:</b>
            <span style="color:{ACCENT}; font-weight:900;">{peak_ret:+.1f}%</span>
            ({sym}{peak_val:,.0f}) ב-{peak_date.strftime('%d.%m.%y')} —
            <span style="color:{MUTED};">נקודת המימוש הטקטית, לפני דה-אסקלציה</span>
        </div>""", unsafe_allow_html=True)

        # NAV לכל נכס בחלון — מדלגים על מי שאין לו נתון (טיפול חלק בהראל)
        navs = []
        for (lbl, r, is_ils, color, dash, star) in assets:
            nv = nav_series(r, sim_s, sim_e, is_ils)
            if nv is not None:
                navs.append((lbl, nv, color, dash, star))

        st.markdown("#### 📊 מול תעודות ההשוואה — באותו חלון בדיוק")
        kcols = st.columns(len(navs))
        for i, (lbl, nv, color, dash, star) in enumerate(navs):
            fv = float(nv.iloc[-1]); ret = (fv / invest_amount - 1) * 100
            kcols[i].markdown(kpi(lbl, f"{sym}{fv:,.0f}", f"{ret:+.1f}%",
                                  ACCENT if star else pos_neg(ret)), unsafe_allow_html=True)

        fig_sim = go.Figure()
        for lbl, nv, color, dash, star in navs:
            fig_sim.add_trace(go.Scatter(
                x=nv.index, y=nv.values, name=lbl, mode="lines+markers",
                line=dict(color=color, width=3.6 if star else 1.9, dash=dash),
                marker=dict(size=6 if star else 3)))
        # סימון השיא על גרף הקרן
        fig_sim.add_trace(go.Scatter(
            x=[peak_date], y=[peak_val], mode="markers+text",
            marker=dict(size=15, color=ACCENT, symbol="star", line=dict(color="#fff", width=1.2)),
            text=[f"🚀 שיא {peak_ret:+.1f}%"], textposition="top center",
            textfont=dict(color=ACCENT, size=13), showlegend=False, hoverinfo="skip"))
        fig_sim.add_hline(y=invest_amount, line_dash="dot", line_color="#999", line_width=1,
                          annotation_text="קרן (סכום ההשקעה)", annotation_position="right")
        # טווח Y אוטומטי סביב הנתונים (לא מ-0) — כדי שתנועות קטנות בחלון קצר יהיו קריאות
        fig_sim.update_layout(height=430, hovermode="x unified", xaxis=dict(type="date", title="תאריך"),
                              yaxis=dict(title=f"שווי התיק ({sym})", tickprefix=sym, tickformat=",.0f",
                                         autorange=True),
                              legend=dict(x=0.01, y=0.99))
        st.plotly_chart(style_fig(fig_sim), use_container_width=True)

        _fxnote = ("כולל המרת ₪/$ אמיתית לפי שער יומי" if (fx_full is not None and len(fx_full))
                   else "ללא המרת מטבע — נתוני שער חסרים")
        st.caption(f"💡 נטו · השקעה חד-פעמית בתחילת האירוע · {_fxnote}. "
                   "🚀 השיא = הרווח המרבי במהלך האירוע (נקודת המימוש הטקטית, לפני דה-אסקלציה). "
                   "DFEN = תעודת ביטחון ממונפת ×3 (מתחרה ישיר). תעודות ללא נתון בחלון הנבחר לא מוצגות.")

        st.divider()
        st.markdown(f"#### ⚔️ סיכום — כמה היית מרוויח בכל אירוע ({sym})")
        tbl_rows = []
        for ev, span in SIM_EVENTS.items():
            if span is None:
                continue
            _es, _ee = span
            _pe = data_end if _ee is None else pd.Timestamp(_ee)
            row = {"אירוע": ev}
            _navf = nav_series(etf_lev_full, pd.Timestamp(_es), _pe, False)
            row["🚀 שיא ×3"] = (f"{sym}{float(_navf.max()):,.0f} ({(float(_navf.max())/invest_amount-1)*100:+.1f}%)"
                               if _navf is not None else "—")
            for (lbl, r, is_ils, color, dash, star) in assets:
                nv = nav_series(r, pd.Timestamp(_es), _pe, is_ils)
                row[lbl] = (f"{sym}{float(nv.iloc[-1]):,.0f} ({(float(nv.iloc[-1])/invest_amount-1)*100:+.1f}%)"
                            if nv is not None else "—")
            tbl_rows.append(row)
        if tbl_rows:
            def color_cell(val):
                if not isinstance(val, str) or val == "—":
                    return ""
                return f"color:{POS if '+' in val else NEG};font-weight:bold"
            st.dataframe(pd.DataFrame(tbl_rows).set_index("אירוע").style.map(color_cell),
                         use_container_width=True)

        st.divider()
        with st.expander("📉 ומה היה קורה בהחזקה ארוכת טווח? (אילוסטרטיבי — לא המלצת החזקה)"):
            st.caption("להמחשת התזה בלבד. מוצר ×3 יומי אינו מיועד להחזקה ממושכת — שחיקת מינוף (vol decay) "
                       "שוחקת ערך בתקופות דשדוש. המספרים כאן ממחישים את התזה, לא אסטרטגיית החזקה.")
            RANGES = {"שנה": 1, "3 שנים": 3, "5 שנים": 5}
            long_choice = st.radio("טווח", list(RANGES) + ["כל התקופה"],
                                   horizontal=True, index=1, key="long_horizon")
            if long_choice == "כל התקופה":
                ls, le = data_start, data_end
            else:
                ls, le = data_end - pd.DateOffset(years=RANGES[long_choice]), data_end
            ls = max(ls, data_start)
            nav_long = nav_series(etf_lev_full, ls, le, False)
            nav_spy_long = nav_series(spy_full, ls, le, False) if spy_full is not None else None
            if nav_long is not None:
                fl = float(nav_long.iloc[-1]); yrs = max((le - ls).days / 365.25, 0.01)
                lc = st.columns(2)
                lc[0].markdown(kpi(f"WAR ETF {lev_factor}x · אילוסטרטיבי", f"{sym}{fl:,.0f}",
                                   f"{(fl/invest_amount-1)*100:+.1f}% · {yrs:.1f} שנים",
                                   pos_neg(fl - invest_amount)), unsafe_allow_html=True)
                if nav_spy_long is not None:
                    fs = float(nav_spy_long.iloc[-1])
                    lc[1].markdown(kpi("S&P 500", f"{sym}{fs:,.0f}",
                                       f"{(fs/invest_amount-1)*100:+.1f}%",
                                       pos_neg(fs - invest_amount)), unsafe_allow_html=True)
                figL = go.Figure()
                for war_name, wp in WAR_PERIODS.items():
                    ws, we = pd.Timestamp(wp["start"]), pd.Timestamp(wp["end"])
                    if ws <= le and we >= ls:
                        figL.add_vrect(x0=max(ws, ls), x1=min(we, le), fillcolor=wp["fill"],
                                       line=dict(color=wp["line"], width=1), layer="below")
                if nav_spy_long is not None:
                    figL.add_trace(go.Scatter(x=nav_spy_long.index, y=nav_spy_long.values, name="S&P 500",
                                              line=dict(color="#8a93a3", width=1.8, dash="dash")))
                figL.add_trace(go.Scatter(x=nav_long.index, y=nav_long.values, name=f"WAR ETF {lev_factor}x",
                                          line=dict(color=ACCENT, width=3), fill="tozeroy",
                                          fillcolor="rgba(0,166,81,0.08)"))
                figL.update_layout(height=340, hovermode="x unified", xaxis=dict(type="date"),
                                   yaxis=dict(title=f"שווי ({sym})", tickprefix=sym, tickformat=",.0f"),
                                   legend=dict(x=0.01, y=0.99))
                st.plotly_chart(style_fig(figL), use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — מודל עסקי ומבנה
# ═══════════════════════════════════════════════════════════════════════════════
with tab_biz:
    col_fee, col_why = st.columns([2, 1])
    with col_fee:
        st.markdown("### 💸 דמי ניהול — מול מתחרים")
        fee_data = {
            "TQQQ\n3x Nasdaq": 0.86, "UPRO\n3x S&P 500": 0.91, "SOXL\n3x Chips": 0.99,
            "LABU\n3x Biotech": 1.09, "ITA\nDefense 1x": 0.40, "XAR\nAerospace 1x": 0.35,
            "WAR ETF 3x\n⭐ הראל": 2.0,
        }
        colors_fee = [ACCENT if "WAR" in k else "#3a4252" for k in fee_data]
        fig_fee = go.Figure(go.Bar(x=list(fee_data.keys()), y=list(fee_data.values()),
                                   marker_color=colors_fee, text=[f"{v:.2f}%" for v in fee_data.values()],
                                   textposition="outside"))
        fig_fee.add_hline(y=2.0, line_dash="dot", line_color=ACCENT, line_width=1.5,
                          annotation_text="WAR ETF 2%", annotation_position="right")
        fig_fee.update_layout(height=330, showlegend=False,
                              yaxis=dict(title="דמי ניהול שנתיים (%)", ticksuffix="%", range=[0, 2.4]))
        st.plotly_chart(style_fig(fig_fee), use_container_width=True)
    with col_why:
        st.markdown("### 🎯 למה 2% מוצדק?")
        st.markdown("""
**תמה ייחודית** — אפס מתחרים ישירים, pricing power מלא.

**עלות תפעולית גבוהה** — ריבאלנס יומי של 30 מניות ב-5 סקטורים + swaps.

**מינוף ×3 בנוי** — מורכבות תפעולית גבוהה מתעודה רגילה.

**קהל יעד מחויב** — משקיע שמחפש war exposure לא יסרב לפרמיה על מוצר ייחודי.
        """)

    st.divider()
    st.markdown("### 🏗️ מבנה הקרן")
    fs_items = list(FUND_STRUCTURE.items())
    fc = st.columns(2)
    for i, (k, v) in enumerate(fs_items):
        fc[i % 2].markdown(f"**{k}:** {v}")

    st.caption("⚠️ לצרכי מחקר ולמידה בלבד — אין לראות בכך ייעוץ השקעות. ביצועי עבר אינם ערובה לעתיד.")

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5 — תשקיף (הנפקה ראשונה לציבור)
# ═══════════════════════════════════════════════════════════════════════════════
with tab_prospectus:
    st.markdown("## 📄 תשקיף — הנפקה ראשונה לציבור")
    st.markdown("### תעודת סל: **הראל סל WAR (6F) 3X**")
    st.divider()

    st.markdown("""
#### 1. תמצית התשקיף ופרטי המנפיק
- **1.1 שם המנפיק ומבנה משפטי:** הראל קרנות נאמנות בע״מ, מקבוצת הראל ביטוח ופיננסים.
- **1.2 תיאור כללי:** נייר הערך המוצע הוא תעודת סל הרשומה למסחר בבורסה לני"ע. הקרן מציעה חשיפה ישירה לחמישה סקטורים.
- **1.3 מטרת הגיוס:** התמורה מהנפקת היחידות תשמש לרכישת נכסי המעקב של המדד, בניכוי עמלות ודמי ניהול.

#### 2. הרכב נכסים מיועד ומשקולות
מניות הקרן והרכבן **אינם קבועים מראש ידנית**. מנוע **בינה מלאכותית (AI)** של מנהל הקרן קובע ומעדכן **באופן דינמי** את המניות בכל אחד מחמשת הסקטורים, כאשר משקל כל סקטור = 20% מהקרן, בכפוף ל:
- **מבנה קשיח:** בדיוק **6 מניות מכל סקטור** (סה"כ **30 מניות** בקרן).
- **מתאם גבוה לאירועים גיאופוליטיים:** מודל ה-AI מזהה ברציפות מניות בעלות רגישות גבוהה לאירועי הסלמה, מתח צבאי ושינויים גיאופוליטיים.

**הסקטורים (20% לכל אחד):**
1. **תעשיות ביטחוניות ונשק** — תעשייה כבדה ויצרניות נשק בעלות חוזים ממשלתיים קשיחים.
2. **סייבר הגנתי** — אבטחה מתקדמת לענן, תשתיות קריטיות ורשתות דיגיטליות.
3. **אנרגיה מסורתית** — הפקה, קידוח וזיקוק נפט וגז, רגישות לשיבושי אספקה.
4. **ספנות ותובלה ימית** — ציי מיכליות ואוניות משא הנהנות מזינוק במחירי השילוח בעת משברים.
5. **תקשורת לוויינית ומודיעין AI** — לוויינים, תקשורת מוצפנת ומערכות ניתוח מודיעין בזמן אמת.

#### 3. מבנה עלויות, דמי ניהול ועמלות
- **דמי ניהול שנתיים:** **2.00%** משווי הנכסים המנוהל (AUM), מנוכים יומית משווי היחידה.
- **עמלת קנייה/מכירה (יצירה ופדיון):** בהתאם למוסד הפיננסי בו נקנתה התעודה.
- **טעות עקיבה צפויה (Expected Tracking Error):** אם הקרן לא עמדה במינוף ×3 — יוחזרו "דמי ניהול שליליים" ללקוח; אם עברה את התשואה הממונפת ×3 — תיקח דמי ניהול חיוביים לעצמה.

#### 5. גורמי סיכון
- **5.1 סיכון מטבע:** שינויים בשער החליפין ₪/$ עלולים להקטין את תשואת הקרן.
- **5.2 סיכון נזילות:** ייתכן שלא ניתן יהיה לקנות/למכור יחידות במחיר הוגן בהיעדר עושי שוק פעילים.
- **5.3 סיכון עקיבה (Tracking Error):** ביצועי הקרן עלולים שלא להתאים במדויק למדד הייחוס בשל עלויות, עמלות או פערי תזמון.

#### 6. מנגנון יצירה ופדיון (Creation & Redemption)
יצירה ופדיון יתבצעו **רק באמצעות משתתפים מורשים**, בחבילות מינימליות של **500,000 יחידות** (Creation Units), תמורת סל המניות (In-Kind) או מזומן, לפי שיקול דעת מנהל הקרן.

#### 7. הצהרת מנהלים
המנהלים מצהירים כי למיטב ידיעתם התשקיף משקף נאמנה את מדיניות ההשקעה, מבנה העלויות וגורמי הסיכון של תעודת הסל המוצעת.
""")
    st.caption("📌 המסמך מובא לצרכי לימוד והדגמה — אינו תשקיף משפטי מחייב.")

# ── Footer ──────────────────────────────────────────────────────────────────────
st.divider()
st.markdown(f"""<div style="text-align:center;color:{MUTED};font-size:12px;padding:8px 0">
    הראל סל WAR (6F) 3X — הראל קרנות נאמנות בע״מ &nbsp;|&nbsp; נתונים: Yahoo Finance · TASE/גלובס<br>
    <b>לצרכי מחקר ולמידה בלבד — אין לראות בכך ייעוץ השקעות</b>
</div>""", unsafe_allow_html=True)
