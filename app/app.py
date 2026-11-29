"""
app.py – the Streamlit app: "Would an earthquake here be deadly?"

Start from the project folder:   streamlit run app/app.py

How it works:
1. Choose a location: search for a city/country, click the map, type coordinates,
   or pick a real deadly earthquake from the list (this also fills in magnitude, depth and time of day).
2. risk.py computes the same features the model was trained on in A06.
3. The app shows the model's probability that the earthquake kills at least one person, whether the model
   would raise an alarm, what pushed the risk up or down, a tsunami warning (rule) and the history of the location.
"""
from datetime import date

import folium
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from risk import RiskData, geocode, tsunami_warning

st.set_page_config(page_title="Earthquake risk", page_icon="🌍", layout="wide")

C_SAFE, C_DEADLY = "#8c9aa5", "#c8452b"     # same colours as in A05/A06
DEATH_CLASS_TEXT = {1: "1–50", 2: "51–100", 3: "101–1,000", 4: "over 1,000"}   # NOAA's bins when the exact count is missing


# --- Load model and data once (cache_resource = keep in memory between clicks) -------------
@st.cache_resource(show_spinner="Loading model and map data …")
def load():
    return RiskData.load()


@st.cache_data(show_spinner=False)
def cached_geocode(query):
    # The same search gives the same answer → ask the internet only once per search text
    return geocode(query)


try:
    data = load()
except FileNotFoundError as err:
    st.error(f"{err}\n\nRun `A06_models.ipynb` and `A07_app_data.ipynb` first.")
    st.stop()


def deaths_text(q):
    # Number of deaths as text. If the exact count is missing, NOAA's bin is used (e.g. "1–50").
    if pd.notna(q["deathsTotal"]):
        return f"{q['deathsTotal']:,.0f}"
    return DEATH_CLASS_TEXT.get(q.get("death_class"), "unknown")


# The pick list: all deadly earthquakes, newest first. The label = what is shown in the dropdown.
deadly = data.deadly.sort_values("time", ascending=False).reset_index(drop=True)
deadly["label"] = [f"{q.time:%Y-%m-%d} · M{q.magnitude:.1f} · {q.country_name if isinstance(q.country_name, str) else q.place}"
                   f" · {deaths_text(q._asdict())} deaths" for q in deadly.itertuples()]
LABEL_TO_ROW = dict(zip(deadly["label"], deadly.index))

# --- Default values in session_state (memory between reruns) --------------------------------
# The widgets below use the same keys (key=…), so they read and write these values directly.
for key, value in {"lat": 37.2, "lon": 37.0, "magnitude": 7.8, "depth": 10, "hour": 4,
                   "when": date.today(), "zoom": 6, "picked": None, "message": None, "last_click": None}.items():
    st.session_state.setdefault(key, value)
# A map click from the previous run is applied HERE, before the latitude/longitude inputs are drawn.
# (Streamlit does not allow changing an input's value after the input has been drawn.)
if "clicked" in st.session_state:
    st.session_state["lat"], st.session_state["lon"] = st.session_state.pop("clicked")
    st.session_state["picked"] = None                       # own location → no longer a real earthquake


# --- Callbacks: run BEFORE the rerun, so they may change other widgets' values -------------
def on_search():
    # Search box: first OpenStreetMap (cities, addresses), otherwise country names from our own map (no internet).
    query = st.session_state["search"].strip()
    if not query:
        return
    try:
        hit = cached_geocode(query)
    except Exception:                                         # no internet or the service does not respond
        hit = None
    hit = hit or data.find_country(query)
    if hit is None:
        st.session_state["message"] = ("warning", f"Could not find “{query}”.")
        return
    st.session_state.update(lat=round(hit[0], 3), lon=round(hit[1], 3), zoom=7, picked=None,
                            message=("info", f"Found: {hit[2]}"))


def on_pick_quake():
    # Dropdown: move to the real earthquake and fill in its magnitude, depth, time of day and date.
    label = st.session_state["quake_pick"]
    if label is None:
        return
    q = deadly.loc[LABEL_TO_ROW[label]]
    st.session_state.update(
        lat=round(float(q["latitude"]), 3), lon=round(float(q["longitude"]), 3), zoom=7,
        magnitude=float(min(max(round(q["magnitude"], 1), 4.0), 9.5)),
        depth=int(min(max(round(q["depth_km"]), 0), 700)) if pd.notna(q.get("depth_km")) else 10,
        hour=int(q["local_hour"]) % 24 if pd.notna(q.get("local_hour")) else 12,
        when=q["time"].date(), picked=LABEL_TO_ROW[label], message=None)


def on_reset_date():
    st.session_state["when"] = date.today()


# --- Sidebar ---------------------------------------------------------------------------------
with st.sidebar:
    st.header("Location")
    st.text_input("Search for a place", key="search", on_change=on_search,
                  placeholder="e.g. Tokyo, Kathmandu, Chile", help="City, region or country. Press Enter.")
    st.selectbox("…or pick a real deadly earthquake (1975–2026)", list(deadly["label"]), index=None,
                 key="quake_pick", on_change=on_pick_quake, placeholder="Type to filter, e.g. 2023 or Turkey",
                 help="Moves the map there and fills in that earthquake's magnitude, depth and time of day.")
    if st.session_state["message"]:
        kind, text = st.session_state["message"]
        getattr(st, kind)(text)
    st.caption("…or click the map, or type coordinates:")
    c1, c2 = st.columns(2)
    lat = c1.number_input("Latitude", -90.0, 90.0, key="lat", format="%.3f")
    lon = c2.number_input("Longitude", -180.0, 180.0, key="lon", format="%.3f")

    st.header("Earthquake")
    magnitude = st.slider("Magnitude", 4.0, 9.5, step=0.1, key="magnitude",
                          help="Each step ≈ 32 times more energy.")
    depth_km = st.slider("Depth (km)", 0, 700, step=1, key="depth",
                         help="Shallow earthquakes (< 70 km) shake the surface the most.")
    local_hour = st.slider("Local time (hour)", 0, 23, key="hour", help="22–06 counts as night.")
    with st.expander("Advanced: date"):
        st.date_input("Date of the earthquake", key="when", min_value=date(1975, 1, 1), max_value=date.today())
        st.caption("The date only decides which earlier earthquakes are counted: M5.5+ within 100 km "
                   "during the 20 years **before** this date. Today = the situation now.")
        st.button("Reset to today", on_click=on_reset_date)
    show_deadly = st.checkbox("Show deadly earthquakes 1975–2026 on the map", value=True)

when = st.session_state["when"]

st.title("🌍 Would an earthquake here be deadly?")
st.caption("Model: logistic regression trained on 524,857 earthquakes (M4+, 1975–2026). "
           "Question: will the earthquake kill at least one person (including deaths from tsunamis, landslides and fires)?")

# --- Compute features, risk and tsunami warning ----------------------------------------------
X, raw = data.features(lat, lon, magnitude, depth_km, local_hour, when)
result = data.predict(X)
tsunami = tsunami_warning(magnitude, depth_km, raw["coast_km_signed"])

map_col, result_col = st.columns([3, 2])

# --- The map ---------------------------------------------------------------------------
with map_col:
    # Esri World Street Map: free, needs no API key and has English place names
    m = folium.Map(location=[lat, lon], zoom_start=st.session_state["zoom"], tiles="Esri.WorldStreetMap")
    if show_deadly:                                       # historical deadly earthquakes as red dots
        for q in deadly.itertuples():
            folium.CircleMarker([q.latitude, q.longitude], radius=max(2.0, 2 + q.magnitude - 4), color=C_DEADLY,
                                weight=0.5, fill=True, fill_opacity=0.4,
                                tooltip=q.label).add_to(m)
    folium.Circle([lat, lon], radius=50_000, color="#333", weight=1, fill=False,
                  tooltip="50 km: population is counted inside this circle").add_to(m)
    folium.Marker([lat, lon], tooltip=f"Selected location ({lat:.2f}, {lon:.2f})",
                  icon=folium.Icon(color="red" if result["alarm"] else "gray")).add_to(m)
    out = st_folium(m, height=560, use_container_width=True, returned_objects=["last_clicked"])

    # New click on the map → save the location and redraw the page.
    # st_folium remembers the LATEST click, so we compare with the click already handled.
    click = (out or {}).get("last_clicked")
    if click and click != st.session_state["last_click"]:
        st.session_state["last_click"] = click
        new_lon = ((click["lng"] + 180) % 360) - 180                       # keep longitude within −180…180
        st.session_state["clicked"] = (round(click["lat"], 3), round(new_lon, 3))
        st.session_state["message"] = None
        st.rerun()                                                           # redraw the page with the new location

# --- Result ------------------------------------------------------------------------------
with result_col:
    st.subheader(raw["country"] if raw["iso3"] else "Open ocean (no country within 300 km)")
    a, b = st.columns(2)
    a.metric("Probability someone dies", f"{result['p_cal']:.0%}" if result["p_cal"] >= 0.01 else "< 1%",
             help="Calibrated: among earthquakes 2016–2026 with the same model score, this share killed at least one person.")
    b.metric("Would the model alert?", "YES" if result["alarm"] else "No",
             help=f"Alert if the model score ≥ {result['threshold']:.3f} (the threshold with the best F1 in A06).")
    if result["alarm"]:
        st.error("The model would **raise an alert**: similar earthquakes have often been deadly.")
    else:
        st.success("The model would **not** raise an alert.")

    # Tsunami warning: a separate rule, not the model
    if tsunami:
        level, text = tsunami
        box = {"danger": st.error, "warning": st.warning, "info": st.info}[level]
        box(f"🌊 **Tsunami warning (rule, not the model):** {text}")

    # If a real earthquake is selected: show what actually happened
    if st.session_state["picked"] is not None:
        q = deadly.loc[st.session_state["picked"]]
        st.info(f"**What actually happened** ({q['time']:%Y-%m-%d}, {q['place']}): "
                f"{deaths_text(q)} deaths. Note: the model was trained on this earthquake, "
                "so this is not a fair test (that was the 2016–2026 test in A06).")

    st.markdown("**What the model sees here**")
    coast = raw["coast_km_signed"]
    cm = raw["child_mortality"]
    st.table(pd.DataFrame({
        "Input": ["People within 50 km", "Distance to coast", "Earlier M5.5+ within 100 km (20 years)",
                  "Child mortality (per 1,000 births)", "Night"],
        "Value": [f"{raw['pop_50km']:,.0f}",
                  f"{abs(coast):.0f} km {'inland' if coast >= 0 else 'offshore'}",
                  str(raw["prev_m55_100km_20y"]),
                  "missing (model uses the median)" if pd.isna(cm) else f"{cm:.0f} (year {int(raw['indicator_year'])})",
                  "yes" if raw["is_night"] else "no"],
    }).set_index("Input"))

# --- What pushed the risk up or down? ------------------------------------------------------
contrib = result["contributions"]
if contrib is not None:
    st.subheader("What pushed the risk up or down?")
    st.caption("Each bar is that input's contribution to the model's **log-odds**, compared with an average "
               "earthquake in the training data. Red = raises the risk, grey = lowers it. "
               "Log-odds = log(p / (1 − p)): 0 means 50%, every +1 multiplies the odds by about 2.7.")
    fig = go.Figure(go.Bar(x=contrib["contribution"], y=contrib["label"], orientation="h",
                           marker_color=[C_DEADLY if v > 0 else C_SAFE for v in contrib["contribution"]]))
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="Contribution to log-odds")
    st.plotly_chart(fig, width="stretch")

# --- History of the location --------------------------------------------------------------
st.subheader("Earthquake history at this location")
near = data.nearby_deadly(lat, lon, 200)
h1, h2 = st.columns(2)
h1.metric("Deadly earthquakes within 200 km since 1975", len(near))
h2.metric("M5.5+ earthquakes within 100 km, 20 years before the date", raw["prev_m55_100km_20y"])
if len(near):
    table = near.assign(Deaths=[deaths_text(q) for _, q in near.iterrows()],
                        Date=near["time"].dt.strftime("%Y-%m-%d"))
    st.dataframe(table[["Date", "magnitude", "Deaths", "km", "place"]]
                 .rename(columns={"magnitude": "Magnitude", "km": "Distance (km)", "place": "Place"}),
                 hide_index=True, width="stretch")

# --- Explanation and limitations -----------------------------------------------------------
with st.expander("How does the model work, and what should you be careful about?"):
    st.markdown(f"""
- **The model** is a logistic regression (A06, approach *{data.bundle['approach']}*). On the final test 2016–2026
  it reached PR-AUC {data.bundle['test_pr_auc']:.2f} (guessing gives 0.002) and beat USGS PAGER at the same number of alerts.
- **What matters most** is magnitude and how many people live nearby. Further inland and less developed countries
  raise the risk. Deep earthquakes and areas with many earlier earthquakes (where buildings are made safer) lower it.
- **Tsunamis:** deaths from tsunamis are included in what the model learned (NOAA counts all deaths). But the model
  does not know about tsunamis directly, and it has learned that offshore earthquakes are *usually* harmless.
  That is why the tsunami warning is a separate rule, based on the Pacific Tsunami Warning Center's thresholds.
- **Population** comes from GHSL 2025 in ~9 km cells (training used ~1 km). Within 50 km this matters little.
- **Country development** is the latest World Bank value.
- **Unknown to the model:** building quality, landslides, and whether the earthquake is an aftershock.
- This is a **student project**, not a warning system.
""")
