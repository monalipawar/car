"""
AutoNova — Car Records & Search
Part of App Universe. Streamlit + Python only, JSON local persistence,
free NHTSA vPIC API (no key required) for live car search.
"""

import streamlit as st
import requests
import json
import os
import random
from datetime import date

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AutoNova",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_FILE = "autonova_data.json"
VPIC_BASE = "https://vpic.nhtsa.dot.gov/api/vehicles"

THEMES = {
    "Nebula Purple": {"primary": "#a78bfa", "secondary": "#f472b6", "accent": "#818cf8"},
    "Solar Orange": {"primary": "#fb923c", "secondary": "#fbbf24", "accent": "#f87171"},
    "Aurora Green": {"primary": "#34d399", "secondary": "#22d3ee", "accent": "#a3e635"},
    "Cosmic Blue": {"primary": "#60a5fa", "secondary": "#818cf8", "accent": "#38bdf8"},
    "Galaxy Pink": {"primary": "#f472b6", "secondary": "#c084fc", "accent": "#fb7185"},
}

# ---------------------------------------------------------------------------
# CURATED RECORD HOLDERS
# (No free API tracks these — this is a hand-curated, factual dataset.)
# ---------------------------------------------------------------------------
RECORD_HOLDERS = [
    {
        "category": "Fastest Production Car",
        "car": "SSC Tuatara",
        "detail": "295.8 mph (476.0 km/h) verified two-way average, 2022.",
        "emoji": "💨",
    },
    {
        "category": "Best-Selling Car of All Time",
        "car": "Toyota Corolla",
        "detail": "Over 50 million units sold worldwide since 1966.",
        "emoji": "🏆",
    },
    {
        "category": "Most Expensive Car Ever Sold",
        "car": "1955 Mercedes-Benz 300 SLR Uhlenhaut Coupe",
        "detail": "Sold privately for €135 million (~$143M) in 2022.",
        "emoji": "💎",
    },
    {
        "category": "Most Powerful Production Car",
        "car": "Rimac Nevera",
        "detail": "1,914 hp — quickest production car 0-60 mph at 1.74 seconds.",
        "emoji": "⚡",
    },
    {
        "category": "Longest-Running Model Nameplate",
        "car": "Chevrolet Suburban",
        "detail": "In continuous production since 1935 — over 85 years.",
        "emoji": "⏳",
    },
    {
        "category": "Best-Selling SUV",
        "car": "Toyota RAV4",
        "detail": "Consistently the world's top-selling SUV in recent years.",
        "emoji": "🚙",
    },
    {
        "category": "Best-Selling EV",
        "car": "Tesla Model Y",
        "detail": "The best-selling electric vehicle globally as of recent years.",
        "emoji": "🔋",
    },
    {
        "category": "Highest Production Volume (Single Model, All-Time)",
        "car": "Volkswagen Beetle",
        "detail": "Over 21.5 million units produced between 1938 and 2003.",
        "emoji": "🐞",
    },
    {
        "category": "Fastest Accelerating Production Car (0-60 mph)",
        "car": "Rimac Nevera",
        "detail": "0-60 mph in 1.74 seconds — the current production record.",
        "emoji": "🚀",
    },
    {
        "category": "Longest Production Run of a Single Generation",
        "car": "Morgan 4/4",
        "detail": "In production since 1936, making it the longest-produced car model still made.",
        "emoji": "🕰️",
    },
]

# ---------------------------------------------------------------------------
# LOCAL PERSISTENCE (favorites + search history)
# ---------------------------------------------------------------------------
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"favorites": [], "search_history": [], "theme": "Nebula Purple"}


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


if "data" not in st.session_state:
    st.session_state.data = load_data()

data = st.session_state.data

# ---------------------------------------------------------------------------
# NHTSA vPIC HELPERS
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def get_all_makes():
    try:
        r = requests.get(f"{VPIC_BASE}/GetAllMakes?format=json", timeout=10)
        r.raise_for_status()
        return sorted([m["Make_Name"] for m in r.json().get("Results", [])])
    except Exception:
        return []


@st.cache_data(ttl=3600)
def get_models_for_make_year(make, year):
    try:
        url = f"{VPIC_BASE}/GetModelsForMakeYear/make/{make}/modelyear/{year}?format=json"
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return sorted({m["Model_Name"] for m in r.json().get("Results", [])})
    except Exception:
        return []


@st.cache_data(ttl=3600)
def decode_wmi_or_specs(make, model, year):
    """Pull vehicle type / body class / manufacturer info via vPIC."""
    try:
        url = f"{VPIC_BASE}/GetModelsForMakeYear/make/{make}/modelyear/{year}?format=json"
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        results = r.json().get("Results", [])
        match = next((m for m in results if m["Model_Name"].lower() == model.lower()), None)
        if not match:
            return None

        canon_url = (
            f"{VPIC_BASE}/GetCanadianVehicleSpecifications/?year={year}"
            f"&make={make}&model={model}&units=metric&format=json"
        )
        specs_r = requests.get(canon_url, timeout=10)
        specs = []
        if specs_r.status_code == 200:
            specs = specs_r.json().get("Results", [])

        return {"basic": match, "specs": specs}
    except Exception:
        return None


# ---------------------------------------------------------------------------
# CAR OF THE DAY (seeded by date so it's stable all day)
# ---------------------------------------------------------------------------
def get_car_of_the_day():
    seed = int(date.today().strftime("%Y%m%d"))
    rng = random.Random(seed)
    return rng.choice(RECORD_HOLDERS)


# ---------------------------------------------------------------------------
# STYLING
# ---------------------------------------------------------------------------
theme = THEMES[data.get("theme", "Nebula Purple")]

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700;800&display=swap');

html, body, [class*="css"] {{
    font-family: 'Outfit', sans-serif;
}}

.stApp {{
    background: radial-gradient(ellipse at top, #1a1333 0%, #0a0714 60%, #05030a 100%);
    background-attachment: fixed;
}}

.stApp::before {{
    content: "";
    position: fixed;
    top: 0; left: 0; right: 0; bottom: 0;
    background-image:
        radial-gradient(1px 1px at 20% 30%, white, transparent),
        radial-gradient(1px 1px at 60% 70%, white, transparent),
        radial-gradient(2px 2px at 80% 10%, white, transparent),
        radial-gradient(1px 1px at 40% 90%, white, transparent),
        radial-gradient(1px 1px at 90% 40%, white, transparent),
        radial-gradient(1px 1px at 10% 60%, white, transparent);
    background-size: 200px 200px;
    opacity: 0.4;
    pointer-events: none;
    z-index: 0;
}}

.glass-card {{
    background: rgba(255, 255, 255, 0.05);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 18px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}}

.glass-card:hover {{
    transform: translateY(-3px);
    box-shadow: 0 12px 40px rgba(0, 0, 0, 0.4);
}}

.record-title {{
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: {theme['secondary']};
    font-weight: 600;
    margin-bottom: 0.3rem;
}}

.record-car {{
    font-size: 1.4rem;
    font-weight: 800;
    background: linear-gradient(90deg, {theme['primary']}, {theme['accent']});
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.4rem;
}}

.record-detail {{
    color: rgba(255,255,255,0.75);
    font-size: 0.95rem;
    line-height: 1.4;
}}

.hero-title {{
    font-size: 2.6rem;
    font-weight: 800;
    background: linear-gradient(90deg, {theme['primary']}, {theme['secondary']}, {theme['accent']});
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.2rem;
}}

.hero-sub {{
    color: rgba(255,255,255,0.55);
    font-size: 1.05rem;
    margin-bottom: 1.5rem;
}}

.cotd-badge {{
    display: inline-block;
    background: linear-gradient(90deg, {theme['primary']}, {theme['accent']});
    color: #0a0714;
    font-weight: 700;
    font-size: 0.75rem;
    padding: 3px 10px;
    border-radius: 20px;
    margin-bottom: 0.6rem;
    letter-spacing: 0.5px;
}}

section[data-testid="stSidebar"] {{
    background: rgba(10, 7, 20, 0.85);
    border-right: 1px solid rgba(255,255,255,0.08);
}}

.stButton>button {{
    background: linear-gradient(90deg, {theme['primary']}, {theme['accent']});
    color: #0a0714;
    font-weight: 700;
    border: none;
    border-radius: 10px;
    padding: 0.5rem 1.2rem;
}}

.stTextInput>div>div>input, .stSelectbox>div>div {{
    background: rgba(255,255,255,0.06) !important;
    color: white !important;
    border-radius: 10px !important;
}}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🏎️ AutoNova")
    st.markdown("---")

    cotd = get_car_of_the_day()
    st.markdown('<span class="cotd-badge">CAR OF THE DAY</span>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="glass-card">
            <div style="font-size:1.8rem;">{cotd['emoji']}</div>
            <div class="record-title">{cotd['category']}</div>
            <div class="record-car">{cotd['car']}</div>
            <div class="record-detail">{cotd['detail']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.markdown("##### 🎨 Theme")
    chosen_theme = st.selectbox(
        "Color theme", list(THEMES.keys()),
        index=list(THEMES.keys()).index(data.get("theme", "Nebula Purple")),
        label_visibility="collapsed",
    )
    if chosen_theme != data.get("theme"):
        data["theme"] = chosen_theme
        save_data(data)
        st.rerun()

    if data.get("favorites"):
        st.markdown("---")
        st.markdown("##### ⭐ Favorites")
        for fav in data["favorites"][-5:]:
            st.markdown(f"- {fav}")

# ---------------------------------------------------------------------------
# MAIN — HERO
# ---------------------------------------------------------------------------
st.markdown('<div class="hero-title">AutoNova</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-sub">Record-holding cars, curated — plus live search on any make & model.</div>',
    unsafe_allow_html=True,
)

tab1, tab2 = st.tabs(["🏆 Record Holders", "🔍 Search Any Car"])

# ---------------------------------------------------------------------------
# TAB 1 — RECORD HOLDERS GRID
# ---------------------------------------------------------------------------
with tab1:
    cols = st.columns(2)
    for i, record in enumerate(RECORD_HOLDERS):
        with cols[i % 2]:
            st.markdown(
                f"""
                <div class="glass-card">
                    <div style="font-size:1.6rem;">{record['emoji']}</div>
                    <div class="record-title">{record['category']}</div>
                    <div class="record-car">{record['car']}</div>
                    <div class="record-detail">{record['detail']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ---------------------------------------------------------------------------
# TAB 2 — LIVE SEARCH (NHTSA vPIC)
# ---------------------------------------------------------------------------
with tab2:
    st.markdown("Look up real vehicle data — manufacturer, body class, vehicle type — via NHTSA's free public database.")

    makes = get_all_makes()
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        if makes:
            make = st.selectbox("Make", makes, index=makes.index("TOYOTA") if "TOYOTA" in makes else 0)
        else:
            make = st.text_input("Make (e.g. TOYOTA)", "TOYOTA")

    with col3:
        year = st.number_input("Year", min_value=1980, max_value=date.today().year + 1, value=2022, step=1)

    models = get_models_for_make_year(make, year) if make else []
    with col2:
        if models:
            model = st.selectbox("Model", models)
        else:
            model = st.text_input("Model", "")

    search_clicked = st.button("🔍 Search", use_container_width=False)

    if search_clicked and make and model:
        with st.spinner("Querying NHTSA vPIC..."):
            result = decode_wmi_or_specs(make, model, year)

        if not result:
            st.error("Couldn't find data for that combination. Try a different year or model.")
        else:
            basic = result["basic"]
            st.markdown(
                f"""
                <div class="glass-card">
                    <div class="record-car">{year} {make.title()} {model.title()}</div>
                    <div class="record-detail">
                        Make ID: {basic.get('Make_ID', '—')}<br>
                        Model ID: {basic.get('Model_ID', '—')}<br>
                        Vehicle Type ID: {basic.get('VehicleTypeId', '—')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            specs = result.get("specs", [])
            if specs:
                st.markdown("##### Canadian Spec Database Match")
                for row in specs[:1]:
                    spec_items = row.get("Specs", [])
                    spec_cols = st.columns(3)
                    for idx, spec in enumerate(spec_items):
                        with spec_cols[idx % 3]:
                            st.markdown(
                                f"""
                                <div class="glass-card" style="padding:0.8rem 1rem;">
                                    <div class="record-title" style="font-size:0.7rem;">{spec.get('Name','')}</div>
                                    <div style="color:white;font-weight:600;">{spec.get('Value','—')}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
            else:
                st.info("No detailed spec-sheet match in the Canadian spec database for this exact model/year — basic vehicle record shown above.")

            fav_label = f"{year} {make.title()} {model.title()}"
            if st.button(f"⭐ Save to favorites"):
                if fav_label not in data["favorites"]:
                    data["favorites"].append(fav_label)
                    data["search_history"].append(fav_label)
                    save_data(data)
                    st.success("Saved!")
                    st.rerun()

    st.caption("Data source: NHTSA vPIC API (vpic.nhtsa.dot.gov) — free, public, no key required. Performance stats like horsepower/top speed aren't part of this database; the Record Holders tab covers those with curated, verified figures.")
