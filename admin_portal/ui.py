"""Shared UI helpers and the premium theme for the admin portal."""

import html
from datetime import datetime

import streamlit as st

# Chart colours (caramel -> espresso family, matches the student app)
PALETTE = ["#A8741F", "#5C3825", "#D9A24A", "#7D6859", "#C0713A", "#8C5A2B"]

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700;12..96,800&family=DM+Sans:wght@400;500;600;700&display=swap');

:root {
    --ink: #2B1810;
    --paper: #F4EDE6;
    --card: #FFFDFB;
    --soft: #FAF4EE;
    --line: #E7DACE;
    --text: #33211A;
    --muted: #7D6859;
    --accent: #D9A24A;
    --accent-deep: #A8741F;
    --hover: #FBF1E1;
    --radius: 16px;
    --shadow: 0 1px 2px rgba(43,24,16,.06), 0 10px 26px -14px rgba(43,24,16,.30);
}

/* ---------- Base ---------- */
html, body, .stApp, [data-testid="stAppViewContainer"] {
    background: var(--paper) !important;
    color: var(--text);
    font-family: 'DM Sans', 'Segoe UI', system-ui, sans-serif;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1280px; padding-top: 1.6rem; padding-bottom: 3rem; }
h1, h2, h3, h4 {
    font-family: 'Bricolage Grotesque', 'DM Sans', system-ui, sans-serif !important;
    color: var(--ink);
    letter-spacing: -0.02em;
}
h3 { font-weight: 700 !important; font-size: 1.3rem !important; }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { color: var(--text); }
[data-testid="stWidgetLabel"] p { color: var(--text); font-weight: 500; }
[data-testid="stCaptionContainer"], .stCaption { color: var(--muted) !important; }
hr { border-color: var(--line) !important; }

/* ---------- Page hero ---------- */
.ad-hero {
    position: relative; overflow: hidden;
    display: flex; justify-content: space-between; align-items: flex-end;
    gap: 1rem; flex-wrap: wrap;
    padding: 1.7rem 2rem; margin-bottom: 1.3rem;
    border-radius: 22px;
    background:
        radial-gradient(circle at 92% -10%, rgba(217,162,74,.40), transparent 45%),
        linear-gradient(120deg, #22110A 0%, #3E2417 58%, #5C3825 100%);
    box-shadow: 0 22px 44px -28px rgba(34,17,10,.75);
}
.ad-eyebrow {
    color: #D9A24A; text-transform: uppercase; letter-spacing: .14em;
    font-size: .72rem; font-weight: 700;
}
.ad-hero h1 {
    font-family: 'Bricolage Grotesque', sans-serif;
    color: #FFF6EC !important; font-size: 2.2rem !important; font-weight: 800 !important;
    line-height: 1.1 !important; margin: .35rem 0 .3rem !important; padding: 0 !important;
}
.ad-hero p { color: #E6D2BF; margin: 0; font-size: .98rem; }
.ad-chip {
    color: #F1E2D3; font-size: .82rem; font-weight: 600;
    padding: .45rem .9rem; border-radius: 999px;
    background: rgba(255,246,236,.10); border: 1px solid rgba(255,246,236,.18);
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #22110A 0%, #35190F 100%); border-right: none; }
[data-testid="stSidebar"] * { color: #EFE3D8; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #C2AB99 !important; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: .25rem; }
[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: .65rem .9rem; border-radius: 12px; width: 100%;
    border-left: 3px solid transparent; transition: background .15s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.07); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: rgba(217,162,74,.18); border-left-color: #D9A24A;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #FFDFA6 !important; font-weight: 600; }
[data-testid="stSidebar"] [data-testid^="stBaseButton"] {
    background: rgba(255,255,255,.08) !important; border: 1px solid rgba(255,255,255,.18) !important;
    color: #EFE3D8 !important;
}
[data-testid="stSidebar"] [data-testid^="stBaseButton"]:hover { background: rgba(255,255,255,.16) !important; }
.sb-brand { display: flex; align-items: center; gap: .8rem; margin: .3rem 0 1.1rem; }
.sb-logo {
    width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center;
    background: linear-gradient(135deg, #E3AE5A, #B9791F);
    font-family: 'Bricolage Grotesque', sans-serif; font-weight: 800; font-size: 1rem;
}
[data-testid="stSidebar"] .sb-logo { color: #2B1810; }
.sb-title { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 800; font-size: 1.2rem; line-height: 1.1; }
.sb-sub { font-size: .75rem; letter-spacing: .08em; text-transform: uppercase; opacity: .7; }
.sb-user {
    display: flex; align-items: center; gap: .7rem; padding: .7rem .8rem; margin-bottom: 1rem;
    border-radius: 14px; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.1);
}
.sb-avatar {
    width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center;
    background: rgba(217,162,74,.25); font-weight: 700; font-size: .85rem;
}
.sb-name { font-weight: 600; font-size: .92rem; line-height: 1.2; }
.sb-handle { font-size: .78rem; opacity: .65; }

/* ---------- Cards / containers ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--card);
    border: 1px solid var(--line) !important;
    border-radius: var(--radius) !important;
    box-shadow: var(--shadow);
}
[class*="st-key-row_"] { box-shadow: 0 1px 2px rgba(43,24,16,.05); transition: border-color .15s ease, transform .15s ease; }
[class*="st-key-row_"]:hover { border-color: var(--accent) !important; transform: translateY(-1px); }
.st-key-toolbar, .st-key-bulk_bar { background: var(--soft); }
.st-key-bulk_bar { border-color: #E9CFA0 !important; }
.st-key-login_card { padding: .6rem .8rem; }
[data-testid="stImage"] img { border-radius: 12px; }

.col-head {
    font-size: .68rem; letter-spacing: .12em; text-transform: uppercase;
    color: var(--muted); font-weight: 700;
}
.thumb-ph {
    width: 56px; height: 56px; border-radius: 12px; display: grid; place-items: center;
    background: linear-gradient(135deg, #F3DDB7, #E3C28A);
    color: #6B4414; font-family: 'Bricolage Grotesque', sans-serif; font-weight: 800; font-size: 1.4rem;
}
.thumb-ph.big { width: 100%; height: 190px; font-size: 3.4rem; border-radius: 14px; }

/* ---------- Metrics as cards ---------- */
[data-testid="stMetric"] {
    background: var(--card); border: 1px solid var(--line); border-left: 4px solid var(--accent);
    border-radius: 14px; padding: .9rem 1.1rem; box-shadow: var(--shadow);
}
[data-testid="stMetricLabel"] p {
    color: var(--muted); font-weight: 700; text-transform: uppercase;
    letter-spacing: .07em; font-size: .72rem;
}
[data-testid="stMetricValue"] { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 800; color: var(--ink); }

/* ---------- Trending cards ---------- */
.trend-card {
    position: relative; overflow: hidden; height: 100%;
    background: var(--card); border: 1px solid var(--line); border-radius: 16px;
    padding: 1rem 1.1rem 1rem 1.3rem; box-shadow: var(--shadow);
}
.trend-card:before {
    content: ""; position: absolute; inset: 0 auto 0 0; width: 5px;
    background: linear-gradient(180deg, #E3AE5A, #A8741F);
}
.trend-rank { font-size: .72rem; font-weight: 700; color: var(--accent-deep); letter-spacing: .14em; text-transform: uppercase; }
.trend-name { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 700; font-size: 1.15rem; color: var(--ink); margin: .3rem 0 .1rem; }
.trend-shop { color: var(--muted); font-size: .85rem; }
.trend-units { margin-top: .8rem; font-size: .85rem; color: var(--muted); }
.trend-units b { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 800; font-size: 1.9rem; color: var(--ink); margin-right: .25rem; }
.trend-delta { display: inline-block; margin-top: .45rem; padding: .15rem .6rem; border-radius: 999px; font-size: .75rem; font-weight: 700; }
.trend-delta.up { background: #E3F3E6; color: #1E6B35; }
.trend-delta.down { background: #FBE5E3; color: #A8261C; }
.trend-delta.flat { background: #EFE7DF; color: #6F5B4C; }

/* ---------- Buttons ---------- */
[data-testid^="stBaseButton"] {
    border-radius: 999px !important; font-weight: 600; transition: all .15s ease;
}
[data-testid^="stBaseButton"] p { color: inherit; }
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] {
    background: var(--card); color: var(--ink); border: 1px solid var(--line);
}
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-secondaryFormSubmit"]:hover {
    border-color: var(--accent); color: var(--accent-deep); background: var(--hover);
}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(135deg, #E3AE5A, #C98A2B); color: #2B1810; border: none;
    box-shadow: 0 8px 18px -10px rgba(168,116,31,.95);
}
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
    filter: brightness(1.06); transform: translateY(-1px); color: #2B1810;
}
[data-testid^="stBaseButton"]:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.st-key-confirm_delete_btn button {
    background: linear-gradient(135deg, #D6453B, #A8261C) !important; color: #fff !important;
    box-shadow: 0 8px 18px -10px rgba(168,38,28,.9) !important;
}

/* ---------- Inputs ---------- */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"], [data-baseweb="textarea"] {
    background: var(--card) !important; border-radius: 12px !important; border-color: var(--line) !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: var(--accent) !important; box-shadow: 0 0 0 3px rgba(217,162,74,.25);
}
input, textarea, [data-baseweb="select"] *, [data-baseweb="select"] input { color: var(--text) !important; }
input::placeholder { color: var(--muted) !important; opacity: .8; }
[data-baseweb="popover"] > div, [data-baseweb="menu"], ul[role="listbox"] { background: var(--card) !important; color: var(--text) !important; }
ul[role="listbox"] li, [data-baseweb="menu"] li { color: var(--text) !important; background: transparent !important; }
ul[role="listbox"] li:hover, [data-baseweb="menu"] li:hover { background: var(--hover) !important; }
[data-testid="stFileUploaderDropzone"] { background: var(--soft); border: 1px dashed #D8C3AB; border-radius: 14px; }
[data-testid="stFileUploaderDropzone"] * { color: var(--text) !important; }

/* ---------- Tabs / expander / alerts ---------- */
[data-baseweb="tab-list"] { gap: .4rem; border-bottom: 1px solid var(--line); }
button[data-baseweb="tab"] { font-weight: 600; }
button[data-baseweb="tab"] p { color: var(--muted); }
button[data-baseweb="tab"][aria-selected="true"] p { color: var(--accent-deep); }
[data-baseweb="tab-highlight"] { background: var(--accent) !important; }
[data-testid="stExpander"] { border: 1px solid var(--line) !important; border-radius: 14px !important; background: var(--soft); }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p { font-weight: 600; color: var(--ink); }
[data-testid="stAlert"], [data-testid="stAlertContainer"] {
    border-radius: 14px; background: var(--soft) !important; border: 1px solid var(--line);
}
[data-testid="stAlert"] *, [data-testid="stAlertContainer"] * { color: var(--text) !important; }

/* ---------- Login ---------- */
.login-hero { text-align: center; margin: 1.5rem 0 1.2rem; }
.login-hero .sb-logo { width: 58px; height: 58px; font-size: 1.3rem; margin: 0 auto .9rem; border-radius: 16px; color: #2B1810; }
.login-hero h1 { font-size: 2.3rem !important; font-weight: 800 !important; margin: 0 !important; }
.login-hero p { color: var(--muted); margin: .3rem 0 0; }
/* ---------- Login ---------- */
.login-hero { text-align: center; margin: 1.5rem 0 1.2rem; }
.login-hero .sb-logo { width: 58px; height: 58px; font-size: 1.3rem; margin: 0 auto .9rem; border-radius: 16px; color: #2B1810; }
.login-hero h1 { font-size: 2.3rem !important; font-weight: 800 !important; margin: 0 !important; }
.login-hero p { color: var(--muted); margin: .3rem 0 0; }

/* ---------- Sidebar nav text fix ---------- */
[data-testid="stSidebar"] [role="radiogroup"] label,
[data-testid="stSidebar"] [role="radiogroup"] label *,
[data-testid="stSidebar"] [role="radiogroup"] label p {
    color: #EFE3D8 !important;
    opacity: 1 !important;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked),
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) * {
    color: #FFDFA6 !important;
}
</style>
"""


def inject_theme():
    st.html(THEME_CSS)


def page_header(title, subtitle=""):
    today = datetime.now().strftime("%A, %d %b %Y")
    st.html(
        f"""
        <div class="ad-hero">
          <div>
            <div class="ad-eyebrow">Smart Campus Canteen &nbsp;·&nbsp; Admin</div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
          </div>
          <div class="ad-chip">{today}</div>
        </div>
        """
    )


def login_hero():
    st.html(
        """
        <div class="login-hero">
          <div class="sb-logo">SC</div>
          <h1>Canteen admin</h1>
          <p>Smart Campus Canteen &nbsp;·&nbsp; CHRIST University &nbsp;·&nbsp; Staff only</p>
        </div>
        """
    )


def sidebar_brand(user):
    initials = "".join(part[0] for part in user["full_name"].split()[:2]).upper() or "A"
    with st.sidebar:
        st.html(
            f"""
            <div class="sb-brand">
              <div class="sb-logo">SC</div>
              <div><div class="sb-title">Smart Canteen</div><div class="sb-sub">Admin console</div></div>
            </div>
            <div class="sb-user">
              <div class="sb-avatar">{html.escape(initials)}</div>
              <div>
                <div class="sb-name">{html.escape(user['full_name'])}</div>
                <div class="sb-handle">@{html.escape(user['username'])}</div>
              </div>
            </div>
            """
        )


def flash(message):
    """Remember a message to show after the next rerun."""
    st.session_state["_flash"] = message


def show_flash():
    message = st.session_state.pop("_flash", None)
    if message:
        st.success(message, icon=":material/check_circle:")
