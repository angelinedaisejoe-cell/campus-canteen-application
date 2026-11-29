import streamlit as st
import pandas as pd
import os
import html
import time
from PIL import Image, ImageOps
import streamlit.components.v1 as components
import canteen_db

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Smart Campus Canteen",
    page_icon=":material/restaurant:",
    layout="wide",
    initial_sidebar_state="auto"
)

# ==================================================
# 1b. PREMIUM THEME (visual styling only - no data changes)
# NOTE: never put raw < or > characters inside this CSS (e.g. in a
# data: URL) - Streamlit would drop the whole stylesheet.
# ==================================================

st.html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700;12..96,800&family=DM+Sans:wght@400;500;600;700&display=swap');

/* ---------- Chocolate palette (light mode) ---------- */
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
    --radius: 18px;
    --shadow: 0 1px 2px rgba(43,24,16,.06), 0 10px 26px -14px rgba(43,24,16,.30);
    --gutter: 3rem;
}
@media (max-width: 640px) { :root { --gutter: 1rem; } }

/* ---------- Base ---------- */
html, body, .stApp, [data-testid="stAppViewContainer"] {
    background: var(--paper) !important;
    color: var(--text);
    font-family: 'DM Sans', 'Segoe UI', system-ui, sans-serif;
}
html { scroll-behavior: smooth; }
[data-testid="stHeader"] { background: transparent; color: var(--text); }
[data-testid="stHeader"] button, [data-testid="stHeader"] a,
[data-testid="stHeader"] svg { color: var(--text) !important; }
.block-container {
    max-width: 100% !important;
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    padding-left: var(--gutter) !important;
    padding-right: var(--gutter) !important;
}

h1, h2, h3, h4 {
    font-family: 'Bricolage Grotesque', 'DM Sans', system-ui, sans-serif !important;
    color: var(--ink);
    letter-spacing: -0.02em;
}
h1 { font-weight: 800 !important; font-size: 2.5rem !important; line-height: 1.1 !important; }
h2 { font-weight: 700 !important; }
h3 { font-weight: 700 !important; font-size: 1.35rem !important; }

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li { color: var(--text); }
[data-testid="stWidgetLabel"] p { color: var(--text); }
[data-testid="stCaptionContainer"], .stCaption { color: var(--muted) !important; }
hr { border-color: var(--line) !important; margin: 1.5rem 0 !important; }

/* ---------- Sidebar (always dark chocolate) ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #22110A 0%, #35190F 100%);
    border-right: none;
}
[data-testid="stSidebar"] * { color: #EFE3D8; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #EFE3D8; }
[data-testid="stSidebar"] h1 { color: #FFFFFF !important; font-size: 1.55rem !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #C2AB99 !important; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    color: #C2AB99 !important;
    font-size: .8rem;
    margin-bottom: .35rem;
}
[data-testid="stSidebar"] [role="radiogroup"] { gap: .2rem; }
[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: .62rem .9rem;
    border-radius: 12px;
    border-left: 3px solid transparent;
    transition: background .15s ease;
    width: 100%;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.07); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: rgba(217,162,74,.18);
    border-left-color: #D9A24A;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
    color: #FFDFA6 !important;
    font-weight: 600;
}

/* sidebar: "On this page" section links */
.sb-nav-title {
    font-size: .72rem; letter-spacing: .12em; text-transform: uppercase;
    color: #C2AB99; font-weight: 700; margin: 1rem 0 .4rem;
}
.sb-nav { display: flex; flex-direction: column; gap: .2rem; }
.sb-nav-link {
    display: block; padding: .6rem .9rem; border-radius: 12px;
    border-left: 3px solid transparent; transition: background .15s ease;
    color: #EFE3D8 !important; text-decoration: none !important; font-size: .95rem;
}
.sb-nav-link:hover { background: rgba(255,255,255,.07); }
.sb-nav-link.active {
    background: rgba(217,162,74,.18); border-left-color: #D9A24A;
    color: #FFDFA6 !important; font-weight: 600;
}

/* scroll anchors */
.anchor { display: block; height: 0; scroll-margin-top: 4.5rem; }

/* ---------- Cards ---------- */
[data-testid="stVerticalBlockBorderWrapper"],
[class*="st-key-card_"] {
    background: var(--card);
    border: 1px solid var(--line) !important;
    border-radius: var(--radius) !important;
    box-shadow: var(--shadow);
}
[data-testid="stImage"] img { border-radius: 14px; }

/* ---------- Hero (full-bleed chocolate band) ---------- */
.st-key-home_hero {
    width: calc(100% + 2 * var(--gutter)) !important;
    max-width: none !important;
    flex: none;
    margin-left: calc(-1 * var(--gutter));
    margin-right: calc(-1 * var(--gutter));
    padding: 3rem var(--gutter);
    border-radius: 0;
    background:
        radial-gradient(circle at 88% 0%, rgba(217,162,74,.34), transparent 40%),
        linear-gradient(120deg, #22110A 0%, #3E2417 55%, #5C3825 100%);
    box-shadow: 0 24px 48px -28px rgba(34,17,10,.7);
}
.st-key-home_hero h1 { color: #FFF6EC !important; font-size: 3.1rem !important; }
.st-key-home_hero p,
.st-key-home_hero [data-testid="stMarkdownContainer"] p { color: #EBD9C8; }
.st-key-home_hero [data-testid="stCaptionContainer"] { color: #CDB49E !important; }

/* ---------- Latest arrival card: warm, premium look ---------- */
.st-key-home_hero .st-key-card_feature {
    position: relative; overflow: hidden;
    background:
        radial-gradient(circle at 100% 0%, rgba(217,162,74,.50), transparent 52%),
        radial-gradient(circle at 0% 100%, rgba(227,174,90,.28), transparent 46%),
        linear-gradient(135deg, #FFF9EF 0%, #FBE6BF 100%);
    border: 1px solid rgba(255,223,166,.85) !important;
    box-shadow:
        0 0 0 4px rgba(217,162,74,.20),
        0 28px 52px -22px rgba(0,0,0,.75);
}
.st-key-home_hero .st-key-card_feature::before {
    content: ""; position: absolute; top: 0; left: 0; right: 0; height: 5px;
    background: linear-gradient(90deg, #E3AE5A, #A8741F, #E3AE5A);
}
.st-key-home_hero .st-key-card_feature h3,
.st-key-home_hero .st-key-card_feature [data-testid="stMarkdownContainer"] p { color: var(--ink); }
.st-key-home_hero .st-key-card_feature h3 { font-size: 1.5rem !important; }
.st-key-home_hero .st-key-card_feature [data-testid="stCaptionContainer"],
.st-key-home_hero .st-key-card_feature [data-testid="stCaptionContainer"] p,
.st-key-home_hero .st-key-card_feature [data-testid="stCaptionContainer"] span { color: var(--muted) !important; }
.st-key-home_hero .st-key-card_feature [data-testid="stImage"] img {
    border: 3px solid #FFFFFF;
    box-shadow: 0 16px 30px -14px rgba(43,24,16,.65);
}
.st-key-home_hero .st-key-card_feature [data-testid="stMarkdownContainer"] strong {
    color: #A8741F; font-size: 1.4rem;
    font-family: 'Bricolage Grotesque', sans-serif;
}

/* ---------- Click-to-open food location ---------- */
[class*="st-key-pin_"] { position: relative; gap: 0 !important; }
[class*="st-key-pin_sm_"] { width: 140px; }
[class*="st-key-pin_"] > *,
[class*="st-key-pin_"] [data-testid="stElementContainer"],
[class*="st-key-pin_"] [data-testid="stLayoutWrapper"] { position: static !important; }
[class*="st-key-pin_"] [data-testid="stPopover"] {
    position: absolute !important;
    inset: 0;
    width: 100%; height: 100%;
}
[class*="st-key-pin_"] [data-testid="stPopover"] > div { height: 100%; }
[class*="st-key-pin_"] [data-testid="stPopover"] button {
    position: absolute !important;
    inset: 0;
    width: 100% !important;
    height: 100% !important;
    min-height: 0 !important;
    opacity: 0;
    cursor: pointer;
    border-radius: 14px;
}
[class*="st-key-pin_"]:hover img { filter: brightness(.93); }
[data-testid="stPopoverBody"] {
    min-width: 290px;
    background: var(--card) !important;
    border: 1px solid var(--line) !important;
    border-radius: 16px !important;
    box-shadow: var(--shadow);
    animation: loc-pop .16s ease-out;
}
@keyframes loc-pop {
    from { opacity: 0; }
    to   { opacity: 1; }
}
@media (prefers-reduced-motion: reduce) {
    [data-testid="stPopoverBody"] { animation: none; }
}

/* ---------- Canteen count advert in hero ---------- */
.hero-stat {
    display: flex; align-items: center; gap: 1.1rem;
    margin-top: 1.4rem;
    padding: .9rem 1.3rem .9rem 1.1rem;
    width: fit-content;
    border-left: 4px solid #D9A24A;
    background: rgba(255,246,236,.07);
    border-radius: 0 16px 16px 0;
}
.hero-stat-num {
    font-family: 'Bricolage Grotesque', sans-serif;
    font-weight: 800; font-size: 3.6rem; line-height: 1;
    color: #F2BE6A;
}
.hero-stat-text { color: #F1E2D3; font-size: 1rem; line-height: 1.45; }

/* ---------- Buttons ---------- */
.stButton > button {
    border-radius: 999px;
    border: 1px solid var(--line);
    background: var(--card);
    color: var(--ink);
    font-weight: 600;
    padding: .35rem 1rem;
    transition: all .15s ease;
}
.stButton > button p { color: inherit; }
.stButton > button:hover {
    border-color: var(--accent);
    color: var(--accent-deep);
    background: var(--hover);
}
.stButton > button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

/* ---------- Inputs ---------- */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"] {
    background: var(--card) !important;
    border-radius: 14px !important;
    border-color: var(--line) !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(217,162,74,.25);
}
input, [data-baseweb="select"] *, [data-baseweb="select"] input { color: var(--text) !important; }
input::placeholder { color: var(--muted) !important; opacity: .8; }
[data-baseweb="popover"] > div, [data-baseweb="menu"], ul[role="listbox"] {
    background: var(--card) !important;
    color: var(--text) !important;
}
ul[role="listbox"] li, [data-baseweb="menu"] li { color: var(--text) !important; background: transparent !important; }
ul[role="listbox"] li:hover, [data-baseweb="menu"] li:hover { background: var(--hover) !important; }

/* ---------- Expander / alerts ---------- */
[data-testid="stExpander"] {
    border: 1px solid var(--line) !important;
    border-radius: 14px !important;
    background: var(--soft);
}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p { font-weight: 600; color: var(--ink); }
[data-testid="stAlert"], [data-testid="stAlertContainer"] {
    border-radius: 14px;
    background: var(--soft) !important;
    border: 1px solid var(--line);
}
[data-testid="stAlert"] *, [data-testid="stAlertContainer"] * { color: var(--text) !important; }

/* ---------- Search section ---------- */
.st-key-search_section {
    max-width: 100%; width: 100%; margin: 1.8rem auto 1rem;
    padding: 1.8rem 2rem 1.6rem;
    border-radius: 28px;
    background: var(--card);
    border: 1px solid var(--line);
    box-shadow: 0 2px 4px rgba(43,24,16,.05), 0 24px 48px -28px rgba(43,24,16,.38);
}
.st-key-search_section h3,
.st-key-search_section [data-testid="stCaptionContainer"] p { text-align: center; }
.st-key-search_section [data-testid="stCaptionContainer"] p { color: var(--muted) !important; }
.st-key-search_section [data-testid="stHeadingWithActionElements"] { justify-content: center; }
.st-key-search_section [data-testid="stHeaderActionElements"] { display: none; }

.st-key-search_section [data-testid="stWidgetLabel"] p {
    color: var(--muted) !important; font-size: .74rem; font-weight: 700;
    letter-spacing: .1em; text-transform: uppercase;
}

/* search box: tall pill with a gold magnifier (svg is percent-encoded) */
.st-key-search_section [data-baseweb="input"] {
    min-height: 3.4rem; border-radius: 999px !important;
    border: 2px solid var(--accent) !important;
    background-color: var(--soft) !important;
    background-image: url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23A8741F' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='7'/%3E%3Cpath d='m20 20-3.5-3.5'/%3E%3C/svg%3E") !important;
    background-repeat: no-repeat !important;
    background-position: 1.1rem center !important;
    background-size: 20px !important;
    box-shadow: 0 14px 28px -18px rgba(168,116,31,.85);
}
.st-key-search_section [data-baseweb="base-input"] {
    min-height: 3.2rem; border-radius: 999px !important; background: transparent !important;
}
.st-key-search_section input { font-size: 1.05rem; padding-left: 2.9rem !important; }

/* category + availability: same height and pill shape as the search box */
.st-key-search_section [data-baseweb="select"] > div {
    min-height: 3.4rem; border-radius: 999px !important;
    border: 2px solid var(--line) !important;
    background: var(--soft) !important;
    padding-left: .8rem;
}
.st-key-search_section [data-baseweb="select"] > div:focus-within {
    border-color: var(--accent) !important;
}

/* ---------- Category photo cards ---------- */
.st-key-cat_section {
    max-width: 1100px;
    width: 100%;
    margin: 2rem auto 1.5rem;
}
.st-key-cat_section h3 { text-align: center; }
.st-key-cat_section [class*="st-key-card_cat_"] { text-align: center; }
.st-key-cat_section [data-testid="stHeadingWithActionElements"] { justify-content: center; }
.st-key-cat_section [data-testid="stHeaderActionElements"] { display: none; }
.st-key-cat_section [data-testid="stCaptionContainer"],
.st-key-cat_section [data-testid="stCaptionContainer"] p { text-align: center; }
.st-key-cat_section [class*="st-key-card_cat_"] h3 {
    font-size: 1.15rem !important;
    margin-top: .25rem;
}
.st-key-cat_section [data-testid="stImage"] img {
    width: 100%;
    aspect-ratio: 3 / 2;
    object-fit: cover;
}

/* ---------- Outlet cards (same look as categories) ---------- */
.st-key-outlet_section { max-width: 1100px; width: 100%; margin: 2rem auto 1.5rem; }
.st-key-outlet_section h3,
.st-key-outlet_section [data-testid="stCaptionContainer"],
.st-key-outlet_section [data-testid="stCaptionContainer"] p,
.st-key-outlet_section [class*="st-key-card_home_shop_"] { text-align: center; }
.st-key-outlet_section [data-testid="stHeadingWithActionElements"] { justify-content: center; }
.st-key-outlet_section [data-testid="stHeaderActionElements"] { display: none; }
.st-key-outlet_section [class*="st-key-card_home_shop_"] h3 {
    font-size: 1.15rem !important; margin-top: .25rem;
}
.st-key-outlet_section [data-testid="stImage"] img {
    width: 100%; aspect-ratio: 3 / 2; object-fit: cover;
}
.shop-ph {
    width: 100%; aspect-ratio: 3 / 2; border-radius: 14px;
    display: grid; place-items: center;
    background: linear-gradient(135deg, #F3DDB7, #E3C28A);
    color: #6B4414; font-family: 'Bricolage Grotesque', sans-serif;
    font-weight: 800; font-size: 3rem;
}

/* ---------- Footer ---------- */
.campus-footer {
    text-align: center;
    color: var(--muted);
    padding: 1.2rem 0 .5rem;
    font-size: .9rem;
    line-height: 1.7;
}
.campus-footer b {
    font-family: 'Bricolage Grotesque', sans-serif;
    color: var(--ink);
    font-size: 1rem;
}

/* ---------- Mobile (keep this LAST so it wins) ---------- */
@media (max-width: 640px) {
    /* start below Streamlit's top bar, with a solid background */
    .block-container { padding-top: 3.4rem !important; padding-bottom: 2rem; }
    [data-testid="stHeader"] { background: var(--paper) !important; }
    h1 { font-size: 1.9rem !important; }
    h3 { font-size: 1.2rem !important; }

    /* hero: tighter, Latest arrival card first */
    .st-key-home_hero { padding: 1.4rem var(--gutter) 1.8rem; gap: .9rem !important; }
    .st-key-home_hero h1 { font-size: 2rem !important; }
    .st-key-home_hero [data-testid="stHorizontalBlock"]:not(.st-key-card_feature *) {
        gap: 1.2rem !important;
    }
    .st-key-home_hero [data-testid="stHorizontalBlock"]:not(.st-key-card_feature *)
        > [data-testid="stColumn"]:nth-child(2) {
        order: -1;
    }
    .hero-stat { gap: .8rem; padding: .7rem 1rem .7rem .9rem; }
    .hero-stat-num { font-size: 2.6rem; }
    .st-key-search_section { padding: 1.2rem 1rem; border-radius: 20px; }

    /* ---- search: search full width, category + availability side by side ---- */
    .st-key-search_section [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: .7rem !important;
    }
    .st-key-search_section [data-testid="stColumn"] {
        min-width: 0 !important;
        flex: 0 0 calc(50% - .35rem) !important;
        width: calc(50% - .35rem) !important;
    }
    .st-key-search_section [data-testid="stColumn"]:first-child {
        flex: 0 0 100% !important;
        width: 100% !important;
    }
    .st-key-search_section [data-baseweb="input"],
    .st-key-search_section [data-baseweb="select"] > div { min-height: 3rem; }
    .st-key-search_section input { font-size: 16px !important; } /* stops iOS zoom-on-focus */
    .st-key-search_section [data-baseweb="select"] * { font-size: .92rem; }

    /* categories + outlets: 2 cards per row */
    .st-key-cat_section [data-testid="stHorizontalBlock"],
    .st-key-outlet_section [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important; gap: .7rem !important;
    }
    .st-key-cat_section [data-testid="stColumn"],
    .st-key-outlet_section [data-testid="stColumn"] {
        flex: 0 0 calc(50% - .35rem) !important;
        min-width: calc(50% - .35rem) !important;
        width: calc(50% - .35rem) !important;
    }

    /* food cards: keep photo and details side by side */
    [class*="st-key-card_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
    [class*="st-key-card_"] [data-testid="stColumn"] { min-width: 0 !important; }
    [class*="st-key-pin_sm_"] { width: 100%; max-width: 140px; }
    [class*="st-key-card_"] [data-testid="stImage"] { width: 100% !important; }
    [class*="st-key-card_"] [data-testid="stImage"] img { width: 100% !important; height: auto; }

    /* ---- food cards: bigger photo, cleaner text ---- */
    [class*="st-key-card_"] { padding: .2rem; }
    [class*="st-key-card_"] [data-testid="stHorizontalBlock"] {
        gap: .85rem !important;
        align-items: center !important;
    }
    [class*="st-key-card_"] [data-testid="stColumn"]:first-child {
        flex: 0 0 38% !important;
        width: 38% !important;
    }
    [class*="st-key-card_"] [data-testid="stColumn"]:last-child {
        flex: 1 1 0 !important;
        width: auto !important;
    }
    [class*="st-key-pin_sm_"] { max-width: none; }
    [class*="st-key-card_"] [data-testid="stImage"] img {
        aspect-ratio: 1 / 1;
        object-fit: cover;
        border-radius: 14px;
    }
    [class*="st-key-card_"] [data-testid="stMarkdownContainer"] p {
        font-size: .95rem;
        line-height: 1.35;
        margin-bottom: .15rem;
    }
    [class*="st-key-card_"] [data-testid="stCaptionContainer"] p {
        font-size: .78rem;
        line-height: 1.3;
    }
    [class*="st-key-card_"] .stButton > button { min-height: 42px; }

    [data-testid="stPopoverBody"] { min-width: 0; width: 86vw; }
    .stButton > button { min-height: 44px; }
}
</style>
""")

# ==================================================
# 2. LOAD DATA
# ==================================================

def load_data():

    shops = canteen_db.read_df("SELECT * FROM shops ORDER BY rowid")
    foods = canteen_db.read_df("SELECT * FROM food_items ORDER BY rowid")

    foods["price"] = pd.to_numeric(
        foods["price"], errors="coerce"
    )

    foods["is_new"] = (
        foods["is_new"]
        .astype(str)
        .str.lower()
        .isin(["true", "1", "yes"])
    )

    foods["availability"] = (
        foods["availability"].astype(str)
    )

    return shops, foods


shops, foods = load_data()

food_details = foods.merge(
    shops,
    on="shop_id",
    how="left"
)

# ==================================================
# 3. SESSION STATE + IMAGE / LOCATION HELPERS
# ==================================================

if "favourites" not in st.session_state:
    st.session_state.favourites = set()

def resolve_image(path):
    """Return a real image path, ignoring case and backslashes, or None."""
    if not isinstance(path, str) or not path.strip():
        return None
    path = path.replace("\\", "/")
    if os.path.exists(path):
        return path
    folder, name = os.path.split(path)
    folder = folder or "."
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            if f.lower() == name.lower():
                return os.path.join(folder, f)
    return None

@st.cache_data
def load_square_food_image(image_path):
    with Image.open(image_path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        return ImageOps.fit(image, (320, 320))


@st.cache_data
def load_category_image(image_path):
    with Image.open(image_path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        return ImageOps.fit(image, (600, 400))


def render_location_content(food):
    st.subheader(food["food_name"])
    st.markdown(f"**{food['shop_name']}**")
    st.caption(f"{food['building']} · {food['floor']}")
    st.info(
        food["location_description"],
        icon=":material/location_on:"
    )


def food_image_with_location(food, key, size="sm", fallback="No image"):
    """Food photo that opens its location instantly when clicked.

    Uses st.popover, which opens in the browser without re-running the app,
    so there is no loading or page refresh.
    """
    image_path = resolve_image(food.get("image_path", ""))
    has_image = image_path is not None

    if not has_image:
        st.caption(fallback)
        with st.container(key=f"nopin_{size}_{key}"):
            with st.popover(
                "Location",
                icon=":material/location_on:",
                width="stretch"
            ):
                render_location_content(food)
        return

    with st.container(key=f"pin_{size}_{key}"):
        st.image(
            load_square_food_image(image_path),
            width=140 if size == "sm" else "stretch",
            alt=f"{food['food_name']} from {food['shop_name']}; click to view location"
        )
        with st.popover(
            "Show location",
            icon=":material/location_on:",
            width="stretch"
        ):
            render_location_content(food)


# ==================================================
# 4. FOOD CARD FUNCTIONS
# ==================================================

def show_food_cards(data):

    if data.empty:
        st.info("No matching food items found.")
        return

    for _, food in data.iterrows():

        with st.container(
            border=True,
            key=f"card_food_{food['food_id']}_{data.index.get_loc(_)}"
        ):

            image_col, details_col = st.columns(
                [1, 2.8],
                gap="small",
                vertical_alignment="center"
            )

            with image_col:
                food_image_with_location(
                    food,
                    key=f"{food['food_id']}_{data.index.get_loc(_)}",
                    size="sm",
                    fallback="Image coming soon"
                )

            with details_col:
                st.markdown(f"**{food['food_name']}**")
                st.caption(
                    f"{food['shop_name']} · {food['building']} · {food['floor']}"
                )
                if pd.notna(food["price"]):
                    st.markdown(
                        f"₹{food['price']:.0f} · {food['category']}"
                    )

                status_colors = {
                    "Available": "green",
                    "Limited": "orange",
                    "Sold Out": "red"
                }
                availability = str(food["availability"])
                st.badge(
                    availability,
                    color=status_colors.get(availability, "gray")
                )

                if bool(food["is_new"]):
                    st.badge("New", icon=":material/auto_awesome:", color="violet")

                food_id = str(food["food_id"])
                is_favourite = food_id in st.session_state.favourites
                if st.button(
                    "Saved" if is_favourite else "Save",
                    key=f"fav_{food_id}_{data.index.get_loc(_)}",
                    icon=(
                        ":material/favorite:"
                        if is_favourite
                        else ":material/favorite_border:"
                    )
                ):
                    if is_favourite:
                        st.session_state.favourites.remove(food_id)
                    else:
                        st.session_state.favourites.add(food_id)
                    st.rerun()


def show_food_grid(data, key_prefix, max_items=None):

    if data.empty:
        st.info("No matching food items found.", icon=":material/search_off:")
        return

    items = data.head(max_items) if max_items is not None else data

    with st.grid("auto", min_column_width=270, gap="small"):
        for _, food in items.iterrows():

            with st.container(
                border=True,
                height="stretch",
                key=f"card_{key_prefix}_{food['food_id']}"
            ):
                image_col, details_col = st.columns(
                    [1, 1.7],
                    gap="small",
                    vertical_alignment="center"
                )

                with image_col:
                    food_image_with_location(
                        food,
                        key=f"{key_prefix}_{food['food_id']}",
                        size="sm",
                        fallback="No image"
                    )

                with details_col:
                    if bool(food["is_new"]):
                        st.badge("New", color="violet")

                    st.markdown(f"**{food['food_name']}**")
                    st.caption(
                        f"{food['shop_name']} · {food['building']}"
                    )
                    if pd.notna(food["price"]):
                        st.markdown(f"**₹{food['price']:.0f}**")

                    st.badge(
                        str(food["availability"]),
                        color={
                            "Available": "green",
                            "Limited": "orange",
                            "Sold Out": "red"
                        }.get(str(food["availability"]), "gray")
                    )

                    food_id = str(food["food_id"])
                    is_favourite = food_id in st.session_state.favourites
                    if st.button(
                        "Saved" if is_favourite else "Save",
                        key=f"{key_prefix}_fav_{food_id}",
                        icon=(
                            ":material/favorite:"
                            if is_favourite
                            else ":material/favorite_border:"
                        ),
                        width="stretch"
                    ):
                        if is_favourite:
                            st.session_state.favourites.remove(food_id)
                        else:
                            st.session_state.favourites.add(food_id)
                        st.rerun()


# ==================================================
# 5. SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("Smart Canteen", icon=":material/restaurant:")

st.sidebar.caption(
    "CHRIST University | Student Portal"
)

page = st.sidebar.radio(
    "Explore",
    [
        "Home",
        "My Favourites"
    ]
)

# section links that follow the scroll position (Home only)
if page == "Home":
    st.sidebar.html(
        """
        <div class="sb-nav-title">On this page</div>
        <nav class="sb-nav">
          <a class="sb-nav-link" href="#sec-latest">Latest arrival</a>
          <a class="sb-nav-link" href="#sec-search">Search food</a>
          <a class="sb-nav-link" href="#sec-categories">Categories</a>
          <a class="sb-nav-link" href="#sec-outlets">Campus outlets</a>
        </nav>
        """
    )

dark_mode = st.sidebar.toggle("Dark mode", key="dark_mode")

if dark_mode:
    st.html("""
    <style>
    html:root {
        --ink: #F6EADF;
        --paper: #160E0A;
        --card: #241811;
        --soft: #1E140E;
        --line: #3C291E;
        --text: #EADCCF;
        --muted: #B6A292;
        --accent: #E3AE5A;
        --accent-deep: #E3AE5A;
        --hover: #34230F;
        --shadow: 0 1px 2px rgba(0,0,0,.4), 0 10px 26px -14px rgba(0,0,0,.7);
    }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #120A07 0%, #1F110A 100%); }
    .st-key-home_hero {
        background:
            radial-gradient(circle at 88% 0%, rgba(227,174,90,.22), transparent 40%),
            linear-gradient(120deg, #1A0E08 0%, #2E1A10 55%, #45291A 100%);
    }
    .st-key-home_hero .st-key-card_feature {
        background:
            radial-gradient(circle at 100% 0%, rgba(227,174,90,.28), transparent 52%),
            linear-gradient(135deg, #33201A 0%, #241811 100%);
        border: 1px solid rgba(227,174,90,.40) !important;
    }
    .st-key-home_hero .st-key-card_feature [data-testid="stMarkdownContainer"] strong { color: #F2BE6A; }
    .shop-ph {
        background: linear-gradient(135deg, #4A3320, #33241A);
        color: #F2BE6A;
    }
    </style>
    """)

st.sidebar.caption("Discover food. Find shops. Save time.")

# ==================================================
# 6. HOME  (one scrolling page)
#    Latest arrival -> Search -> Categories -> Campus outlets
# ==================================================

if page == "Home":

    new_foods = food_details[food_details["is_new"]]
    available_foods = food_details[
        food_details["availability"].eq("Available")
    ]
    featured_food = new_foods.iloc[0] if not new_foods.empty else None

    # ---------- 1. LATEST ARRIVAL (hero) ----------
    st.html('<div id="sec-latest" class="anchor"></div>')

    with st.container(key="home_hero"):
        st.caption("CHRIST University  ·  Campus dining")

        hero_copy, hero_feature = st.columns(
            [1.15, 1],
            gap="large",
            vertical_alignment="center"
        )

        with hero_copy:
            st.badge(
                "Made for your campus break",
                icon=":material/restaurant:",
                color="green"
            )
            st.title("Satisfy your hunger on campus.")
            st.write(
                "From quick snacks to comforting meals, discover what's cooking "
                "and where to find it."
            )
            st.caption("Fresh finds from the shops around you.")
            st.html(
                f'''
                <div class="hero-stat">
                    <span class="hero-stat-num">{len(shops)}</span>
                    <span class="hero-stat-text">
                        canteens on the CHRIST University campus.<br>
                        Every one of them, in one place.
                    </span>
                </div>
                '''
            )

        with hero_feature:
            with st.container(border=True, key="card_feature"):
                if featured_food is not None:
                    st.caption("Latest arrival  ·  Tap the photo for location")
                    photo_col, info_col = st.columns(
                        [1, 1.1],
                        gap="medium",
                        vertical_alignment="center"
                    )

                    with photo_col:
                        food_image_with_location(
                            featured_food,
                            key="featured",
                            size="lg"
                        )

                    with info_col:
                        st.badge("New", icon=":material/auto_awesome:", color="violet")
                        st.subheader(featured_food["food_name"])
                        st.caption(
                            f"{featured_food['shop_name']} · "
                            f"{featured_food['building']} · {featured_food['floor']}"
                        )
                        if pd.notna(featured_food["price"]):
                            st.markdown(f"**₹{featured_food['price']:.0f}**")
                else:
                    st.caption("No new arrivals yet.")

    # ---------- 2. SEARCH (search + category + availability in one row) ----------
    st.html('<div id="sec-search" class="anchor"></div>')

    with st.container(key="search_section"):
        st.subheader("What are you craving today?", icon=":material/search:")
        st.caption("Search any dish or canteen, or filter by category and availability")

        s_col, c_col, a_col = st.columns(
            [3, 1.3, 1.3], gap="medium", vertical_alignment="bottom"
        )
        with s_col:
            search = st.text_input(
                "Search campus food",
                placeholder="Try dosa, burger, juice or a canteen name",
                label_visibility="collapsed",
            )
        with c_col:
            category_filter = st.selectbox(
                "Category",
                ["All Categories"] + sorted(foods["category"].dropna().unique().tolist()),
                key="home_cat_filter",
            )
        with a_col:
            status_filter = st.selectbox(
                "Availability",
                ["All", "Available", "Sold Out"],
                key="home_status_filter",
            )

        if search or category_filter != "All Categories" or status_filter != "All":
            results = food_details.copy()

            if search:
                food_matches = results["food_name"].str.contains(
                    search, case=False, na=False, regex=False
                )
                shop_matches = results["shop_name"].str.contains(
                    search, case=False, na=False, regex=False
                )
                results = results[food_matches | shop_matches]

            if category_filter != "All Categories":
                results = results[results["category"] == category_filter]

            if status_filter != "All":
                results = results[results["availability"] == status_filter]

            st.caption(f"{len(results)} matching dishes")
            show_food_grid(results, key_prefix="home_search")

    # ---------- 3. CATEGORIES ----------
    category_images = {
        "Breakfast": "assets/category_images/breakfast.jpg",
        "Lunch": "assets/category_images/lunch.jpg",
        "Snacks": "assets/category_images/snacks.jpg",
        "Beverages": "assets/category_images/bevarages.jpg",
    }

    if "selected_category" not in st.session_state:
        st.session_state.selected_category = None

    st.html('<div id="sec-categories" class="anchor"></div>')

    with st.container(key="cat_section"):
        st.subheader("Explore our categories")
        columns = st.columns(4, gap="medium")
        for i, category in enumerate(category_images):
            with columns[i]:
                with st.container(border=True, key=f"card_cat_{i}"):
                    image_path = resolve_image(category_images[category])
                    if image_path:
                        st.image(
                            load_category_image(image_path),
                            width="stretch",
                            alt=f"{category} dishes"
                        )
                    else:
                        st.caption("Image coming soon")

                    st.subheader(category)

                    count = foods["category"].eq(category).sum()
                    st.caption(f"{count} food items")

                    is_selected = st.session_state.selected_category == category
                    if st.button(
                        "Hide items" if is_selected else "View items",
                        key=f"cat_btn_{i}",
                        width="stretch",
                        type="primary" if is_selected else "secondary",
                    ):
                        # click again to close, otherwise open this category
                        st.session_state.selected_category = (
                            None if is_selected else category
                        )
                        st.rerun()

    selected_category = st.session_state.selected_category
    if selected_category:
        category_items = food_details[
            food_details["category"] == selected_category
        ]

        header_col, close_col = st.columns([5, 1], vertical_alignment="center")
        with header_col:
            st.subheader(
                f"{selected_category} ({len(category_items)} items)",
                icon=":material/restaurant_menu:"
            )
        with close_col:
            if st.button("Close", key="cat_close", icon=":material/close:"):
                st.session_state.selected_category = None
                st.rerun()

        show_food_grid(category_items, key_prefix=f"cat_{selected_category}")

    # ---------- 4. CAMPUS OUTLETS ----------
    if "selected_shop" not in st.session_state:
        st.session_state.selected_shop = None

    st.html('<div id="sec-outlets" class="anchor"></div>')

    with st.container(key="outlet_section"):
        st.subheader("Explore campus outlets", icon=":material/storefront:")
        st.caption("Tap View menu to see what a canteen serves")

        shop_rows = list(shops.iterrows())
        for start in range(0, len(shop_rows), 4):
            cols = st.columns(4, gap="medium")
            for col, (_, shop) in zip(cols, shop_rows[start:start + 4]):
                shop_key = str(shop["shop_id"])
                shop_menu = food_details[
                    food_details["shop_id"].astype(str) == shop_key
                ]
                is_open = st.session_state.selected_shop == shop_key

                with col:
                    with st.container(border=True, key=f"card_home_shop_{shop_key}"):
                        # optional photo: assets/shop_images/<shop_id>.jpg
                        shop_image = next((p for ext in ("jpg", "jpeg", "png")if (p := resolve_image(f"assets/shop_images/{shop_key}.{ext}"))),None,)
                        if shop_image:
                            st.image(
                                load_category_image(shop_image),
                                width="stretch",
                                alt=f"{shop['shop_name']} canteen"
                            )
                        else:
                            initial = html.escape(str(shop["shop_name"])[:1].upper())
                            st.html(f'<div class="shop-ph">{initial}</div>')

                        st.subheader(shop["shop_name"])
                        st.caption(
                            f"{shop['building']} · {shop['floor']} · "
                            f"{len(shop_menu)} dishes"
                        )

                        if st.button(
                            "Hide menu" if is_open else "View menu",
                            key=f"shop_btn_{shop_key}",
                            width="stretch",
                            type="primary" if is_open else "secondary",
                        ):
                            st.session_state.selected_shop = None if is_open else shop_key
                            st.session_state.scroll_menu = not is_open
                            st.rerun()

    # ---------- Menu of the clicked shop (hidden until clicked) ----------
    selected_shop = st.session_state.selected_shop
    if selected_shop is not None:
        chosen = shops[shops["shop_id"].astype(str) == selected_shop]
        if not chosen.empty:
            shop = chosen.iloc[0]
            shop_menu = food_details[
                food_details["shop_id"].astype(str) == selected_shop
            ]

            st.html('<div id="shop-menu" class="anchor"></div>')
            head_col, close_col = st.columns([5, 1], vertical_alignment="center")
            with head_col:
                st.subheader(
                    f"{shop['shop_name']} menu",
                    icon=":material/restaurant_menu:"
                )
            with close_col:
                if st.button("Close", key="shop_close", icon=":material/close:"):
                    st.session_state.selected_shop = None
                    st.rerun()
            st.caption(f"{shop['building']} · {shop['floor']} · {len(shop_menu)} dishes")

            if shop_menu.empty:
                st.caption("No dishes added yet.")
            else:
                show_food_grid(shop_menu, key_prefix=f"menu_{selected_shop}")

            # scroll down to the menu right after the button is clicked
            if st.session_state.pop("scroll_menu", False):
                components.html(
                    f"""
                    <script>
                    /* {selected_shop} {time.time()} */
                    setTimeout(function () {{
                      const el = window.parent.document.getElementById("shop-menu");
                      if (el) el.scrollIntoView({{ behavior: "smooth", block: "start" }});
                    }}, 150);
                    </script>
                    """,
                    height=0,
                )

    # ---------- Popular bites ----------
    st.subheader("Popular campus bites", icon=":material/local_fire_department:")
    if not available_foods.empty:
        show_food_grid(available_foods, key_prefix="home_available", max_items=4)
    else:
        st.caption("There are no available dishes to show right now.")

    # ---------- Scroll-spy: highlights the sidebar link for the section in view ----------
    components.html(
        """
        <script>
        (function () {
          const win = window.parent, doc = win.document;
          const IDS = ["sec-latest", "sec-search", "sec-categories", "sec-outlets"];

          if (win.__canteenSpy) {
            doc.removeEventListener("scroll", win.__canteenSpy.onScroll, true);
            doc.removeEventListener("click", win.__canteenSpy.onClick, true);
            win.clearInterval(win.__canteenSpy.timer);
          }

          function update() {
            let current = IDS[0];
            for (const id of IDS) {
              const el = doc.getElementById(id);
              if (el && el.getBoundingClientRect().top <= 140) current = id;
            }
            doc.querySelectorAll(".sb-nav-link").forEach(a =>
              a.classList.toggle("active", a.getAttribute("href") === "#" + current));
          }

          function onClick(e) {
            const a = e.target.closest && e.target.closest('a[href^="#"]');
            if (!a) return;
            const el = doc.getElementById(a.getAttribute("href").slice(1));
            if (!el) return;
            e.preventDefault();
            el.scrollIntoView({ behavior: "smooth", block: "start" });
            if (a.classList.contains("sb-nav-link") && win.innerWidth <= 640) {
              const btn = doc.querySelector(
                '[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarHeader"] button');
              if (btn) btn.click();
            }
          }

          doc.addEventListener("scroll", update, true);
          doc.addEventListener("click", onClick, true);
          win.__canteenSpy = { onScroll: update, onClick: onClick, timer: win.setInterval(update, 400) };
          update();
        })();
        </script>
        """,
        height=0,
    )


# ==================================================
# 7. MY FAVOURITES
# ==================================================

elif page == "My Favourites":

    st.title("My favourite food")

    favourite_items = food_details[
        food_details["food_id"].astype(str).isin(
            st.session_state.favourites
        )
    ]

    if not favourite_items.empty:

        show_food_cards(favourite_items)

    else:

        st.info(
            "You haven't saved any favourites yet. "
            "Explore food and add your favourites!"
        )


# ==================================================
# 8. FOOTER
# ==================================================

st.divider()

st.markdown(
    """
    <div class="campus-footer">
    <b>Smart Campus Canteen</b><br>
    CHRIST University &nbsp;|&nbsp; Student Food Discovery Platform
    </div>
    """,
    unsafe_allow_html=True
)
