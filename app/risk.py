"""
risk.py – the logic behind the app (no Streamlit here, so it can be tested on its own).

What the file does:
1. Loads the model from A06 and the small data files from A07 (once).
2. For a chosen location + magnitude + depth + time of day + date: computes the SAME features
   the model was trained on in A06 (make_features).
3. Returns the model's probability, whether it would raise an alarm, and how much each feature pushed the risk up or down.

Differences from training (important to know):
- Population comes from a coarser map (~9 km cells instead of ~1 km) and refers to 2025.
- Borders and coasts are simplified to ~1 km accuracy.
- Country development = the latest known value, not the value in the year of the earthquake.
"""
from dataclasses import dataclass
from pathlib import Path
import json
import math

import numpy as np
import pandas as pd
import joblib
import shapely

# --- Paths -------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]           # app/risk.py → the project folder
APP_DATA = PROJECT_ROOT / "data" / "app"
MODEL_FILE = PROJECT_ROOT / "models" / "a06_final_model.joblib"

# --- Same rules as in A02–A04 ------------------------------------------------------
KM_PER_DEGREE = 111.32         # 1 degree of latitude ≈ 111.32 km (flat-map distance, as in A02)
EARTH_RADIUS_KM = 6371.0
MAX_SEA_KM = 300               # A03: an earthquake at sea gets the nearest country within 300 km
HISTORY_KM, HISTORY_YEARS = 100, 20   # A04: earlier M5.5+ within 100 km in the previous 20 years
NIGHT_HOURS = (22, 6)          # A03: night = 22:00–06:00 local time

# Display names of the model's features
FEATURE_LABELS = {
    "magnitude": "Magnitude",
    "log_depth": "Depth",
    "log10_pop_50km": "People within 50 km",
    "log10_pop_10km": "People within 10 km",
    "coast_km": "Distance from coast",
    "log_prev_quakes": "Earlier large earthquakes nearby",
    "child_mortality": "Child mortality (country development)",
    "log10_gdp": "GDP per person",
    "is_night": "Night",
}

# Tsunami warning: a simple RULE, not the model. Based on the thresholds in the Pacific Tsunami Warning Center's
# messages: a shallow earthquake (≤ 100 km) under the sea or near the coast, with a large enough magnitude.
TSUNAMI_MAX_DEPTH_KM = 100
TSUNAMI_MAX_INLAND_KM = 50      # an epicentre at most 50 km inland counts as "near the coast"
TSUNAMI_LEVELS = [              # (minimum magnitude, level, text)
    (7.9, "danger", "Hazardous tsunami possible across the ocean basin (> 1,000 km)."),
    (7.6, "danger", "Hazardous tsunami possible along coasts within 300 km."),
    (7.1, "warning", "Hazardous local tsunami possible along coasts within 100 km."),
    (6.5, "info", "A very small chance of a local tsunami."),
]


def tsunami_warning(magnitude, depth_km, coast_km_signed):
    # Returns (level, text) or None. coast_km_signed: + = inland, − = offshore (same as A03).
    if depth_km > TSUNAMI_MAX_DEPTH_KM or coast_km_signed > TSUNAMI_MAX_INLAND_KM:
        return None                                                       # too deep or too far inland
    for min_mag, level, text in TSUNAMI_LEVELS:
        if magnitude >= min_mag:
            return level, text
    return None


def geocode(query, timeout=10):
    # Look up a place (city, country, address) with OpenStreetMap's free Nominatim service.
    # Returns (lat, lon, name in English) or None. Needs internet; called only when searching.
    import requests                                                       # imported here: only needed when searching
    r = requests.get("https://nominatim.openstreetmap.org/search",
                     params={"q": query, "format": "json", "limit": 1, "accept-language": "en"},
                     headers={"User-Agent": "earthquake-impact student project"}, timeout=timeout)
    r.raise_for_status()
    hits = r.json()
    if not hits:
        return None
    return float(hits[0]["lat"]), float(hits[0]["lon"]), hits[0]["display_name"]


def haversine_km(lat1, lon1, lat2, lon2):
    # Distance in km along the Earth's surface (all values in degrees). Works for numbers and numpy arrays.
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def to_segments(geoms, owners):
    # Same idea as A03: split lines/polygon edges into short straight pieces (segments),
    # so the "nearest coast/country" is fast to find. owners = who each shape belongs to.
    parts, part_owner = shapely.get_parts(geoms, return_index=True)      # MultiPolygon → individual parts
    if shapely.get_type_id(parts[0]) in (3, 6):                           # polygon → use the edges (rings)
        parts, ring_part = shapely.get_rings(parts, return_index=True)
        part_owner = part_owner[ring_part]
    coords, idx = shapely.get_coordinates(parts, return_index=True)
    same = idx[:-1] == idx[1:]                                            # only point pairs within the same line
    segs = shapely.linestrings(np.stack([coords[:-1][same], coords[1:][same]], axis=1))
    return segs, np.asarray(owners)[part_owner[idx[:-1][same]]]


def nearest_km(lat, lon, segs, tree):
    # Nearest segment to a point and the distance to it in km. Returns (segment index, km).
    pt = shapely.Point(lon, lat)
    i = int(tree.nearest(pt))                                             # nearest in degrees (fast)
    line = shapely.shortest_line(pt, segs[i])                            # shortest line point → segment
    (x0, y0), (x1, y1) = shapely.get_coordinates(line)
    return i, float(haversine_km(y0, x0, y1, x1))


def read_geojson(path):
    # Read a GeoJSON file into (list of geometries, list of properties). Does not need geopandas.
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    geoms = np.array([shapely.geometry.shape(f["geometry"]) for f in data["features"]])
    props = [f.get("properties") or {} for f in data["features"]]
    return geoms, props


@dataclass
class RiskData:
    # Everything the app needs, loaded once. Created with RiskData.load().
    bundle: dict                  # the model + calibration + threshold (from A06)
    pop: np.ndarray               # population per cell (rows = north→south, columns = west→east)
    pop_west: float
    pop_north: float
    pop_res: float                # cell size in degrees
    pop_epoch: int
    country_geoms: np.ndarray
    country_iso3: np.ndarray
    country_name: dict            # iso3 → name
    country_tree: shapely.STRtree
    border_segs: np.ndarray
    border_owner: np.ndarray
    border_tree: shapely.STRtree
    coast_segs: np.ndarray
    coast_tree: shapely.STRtree
    indicators: pd.DataFrame      # one row per country (iso3 as index)
    catalog: pd.DataFrame         # M5.5+ earthquakes: time, latitude, longitude
    deadly: pd.DataFrame          # deadly earthquakes (shown on the map)

    @classmethod
    def load(cls, app_data=APP_DATA, model_file=MODEL_FILE):
        missing = [p.name for p in [model_file, app_data / "population_2025.npz", app_data / "countries.geojson",
                                    app_data / "coast.geojson", app_data / "country_indicators.csv",
                                    app_data / "m55_catalog.csv", app_data / "deadly_quakes.csv"] if not p.exists()]
        if missing:
            raise FileNotFoundError("Missing: " + ", ".join(missing) + ". Run A06 and A07 first.")

        bundle = joblib.load(model_file)
        npz = np.load(app_data / "population_2025.npz")

        # Countries: polygons for "is the point on land?" + border segments for the "nearest country" at sea
        c_geoms, c_props = read_geojson(app_data / "countries.geojson")
        iso3 = np.array([p["iso3"] for p in c_props])
        b_segs, b_owner = to_segments(c_geoms, iso3)

        # Coastlines: segments for the distance to the coast
        k_geoms, _ = read_geojson(app_data / "coast.geojson")
        k_segs, _ = to_segments(k_geoms, np.arange(len(k_geoms)))

        catalog = pd.read_csv(app_data / "m55_catalog.csv", parse_dates=["time"])
        deadly = pd.read_csv(app_data / "deadly_quakes.csv", parse_dates=["time"])
        return cls(bundle=bundle, pop=npz["pop"], pop_west=float(npz["west"]), pop_north=float(npz["north"]),
                   pop_res=float(npz["res"]), pop_epoch=int(npz["epoch"]),
                   country_geoms=c_geoms, country_iso3=iso3,
                   country_name={p["iso3"]: p["name"] for p in c_props},
                   country_tree=shapely.STRtree(c_geoms),
                   border_segs=b_segs, border_owner=b_owner, border_tree=shapely.STRtree(b_segs),
                   coast_segs=k_segs, coast_tree=shapely.STRtree(k_segs),
                   indicators=pd.read_csv(app_data / "country_indicators.csv").set_index("iso3"),
                   catalog=catalog, deadly=deadly)

    # --- Search without internet: country names ----------------------------------------
    def find_country(self, query):
        # Find a country whose name contains the search text. Returns (lat, lon, name) or None.
        q = query.strip().lower()
        names = [self.country_name.get(iso3, "").lower() for iso3 in self.country_iso3]
        exact = [i for i, n in enumerate(names) if q and n == q]              # exact name first ("Niger" ≠ "Nigeria")
        partial = [i for i, n in enumerate(names) if q and q in n]            # then part of the name
        for i in exact + partial:
            pt = self.country_geoms[i].representative_point()                # a point guaranteed to lie inside the country
            return pt.y, pt.x, self.country_name[self.country_iso3[i]]
        return None

    # --- Population ---------------------------------------------------------------
    def population_within(self, lat, lon, radius_km):
        # Number of people whose cell centre is within radius_km. Flat map, as in A02.
        res = self.pop_res
        n_rows, n_cols = self.pop.shape
        r = int((self.pop_north - lat) // res)                            # row number of the epicentre
        c = int((lon - self.pop_west) // res)                             # column number
        coslat = max(math.cos(math.radians(lat)), 0.01)                   # 0.01 avoids division by zero at the poles
        dr = int(math.ceil(radius_km / KM_PER_DEGREE / res)) + 1          # how many rows the radius corresponds to
        dc = min(int(math.ceil(radius_km / (KM_PER_DEGREE * coslat) / res)) + 1, n_cols // 2)
        rows = np.arange(max(r - dr, 0), min(r + dr + 1, n_rows))
        cols = np.arange(c - dc, c + dc + 1)
        # Distance (km) from the cell centres to the epicentre
        dy = (self.pop_north - (rows + 0.5) * res - lat) * KM_PER_DEGREE
        dx = (self.pop_west + (cols + 0.5) * res - lon) * KM_PER_DEGREE * coslat
        inside = dy[:, None] ** 2 + dx[None, :] ** 2 <= radius_km ** 2
        piece = self.pop[np.ix_(rows, cols % n_cols)]                     # % n_cols: wrap around the date line (180°)
        return float(piece[inside].sum())

    # --- Country, coast ---------------------------------------------------------------
    def country_and_coast(self, lat, lon):
        # Returns (iso3 or None, country name, on land?, distance to coast in km with sign: + inland, − offshore)
        pt = shapely.Point(lon, lat)
        hits = self.country_tree.query(pt, predicate="intersects")        # which country polygons contain the point?
        on_land = len(hits) > 0
        if on_land:
            iso3 = self.country_iso3[hits[0]]
        else:                                                              # at sea: nearest country within 300 km
            i, km = nearest_km(lat, lon, self.border_segs, self.border_tree)
            iso3 = self.border_owner[i] if km <= MAX_SEA_KM else None
        _, coast_km = nearest_km(lat, lon, self.coast_segs, self.coast_tree)
        signed = coast_km if on_land else -coast_km
        return iso3, self.country_name.get(iso3, "-"), on_land, signed

    # --- History -----------------------------------------------------------------------
    def previous_quakes(self, lat, lon, when):
        # Number of M5.5+ within 100 km in the 20 years BEFORE 'when' (same rule as A04)
        when = pd.Timestamp(when)
        start = when - pd.DateOffset(years=HISTORY_YEARS)
        cat = self.catalog[(self.catalog["time"] >= start) & (self.catalog["time"] < when)]
        d = haversine_km(lat, lon, cat["latitude"].to_numpy(), cat["longitude"].to_numpy())
        return int((d <= HISTORY_KM).sum())

    def nearby_deadly(self, lat, lon, radius_km=200):
        # Deadly earthquakes 1975–2026 within radius_km, nearest first (history of the location in the app)
        d = haversine_km(lat, lon, self.deadly["latitude"].to_numpy(), self.deadly["longitude"].to_numpy())
        out = self.deadly.assign(km=d.round(0))
        return out[out["km"] <= radius_km].sort_values("km")

    # --- Features (same as make_features in A06) ---------------------------------------
    def features(self, lat, lon, magnitude, depth_km, local_hour, when):
        # Returns (features for the model as a one-row table, raw values to show in the app)
        iso3, country, on_land, coast_signed = self.country_and_coast(lat, lon)
        ind = self.indicators.loc[iso3] if iso3 in self.indicators.index else pd.Series(dtype=float)
        raw = {
            "country": country, "iso3": iso3, "on_land": on_land,
            "pop_10km": self.population_within(lat, lon, 10),
            "pop_50km": self.population_within(lat, lon, 50),
            "coast_km_signed": coast_signed,
            "prev_m55_100km_20y": self.previous_quakes(lat, lon, when),
            "child_mortality": float(ind.get("child_mortality", np.nan)),
            "gdp_per_capita": float(ind.get("gdp_per_capita", np.nan)),
            "indicator_year": ind.get("latest_year", np.nan),
            "is_night": local_hour >= NIGHT_HOURS[0] or local_hour < NIGHT_HOURS[1],
        }
        X = pd.DataFrame([{
            "magnitude": magnitude,
            "log_depth": np.log1p(max(depth_km, 0)),                          # A04 clips depth at 0
            "log10_pop_50km": np.log10(raw["pop_50km"] + 1),
            "log10_pop_10km": np.log10(raw["pop_10km"] + 1),
            "coast_km": float(np.clip(coast_signed, -300, 300)),
            "log_prev_quakes": np.log1p(raw["prev_m55_100km_20y"]),
            "child_mortality": raw["child_mortality"],                        # NaN → the model fills in the median
            "log10_gdp": np.log10(raw["gdp_per_capita"]) if raw["gdp_per_capita"] > 0 else np.nan,
            "is_night": float(raw["is_night"]),
            "fault_thrust": 0.0, "fault_normal": 0.0, "fault_strike-slip": 0.0,  # unknown fault type
        }])
        return X[self.bundle["features"]], raw

    # --- Prediction ---------------------------------------------------------------------
    def predict(self, X):
        # Returns a dict: uncalibrated score, calibrated probability, alarm yes/no, contribution per feature.
        b = self.bundle
        p_raw = float(b["model"].predict_proba(X)[:, 1][0])
        if b.get("cutoff") is not None and X["magnitude"].iat[0] < b["cutoff"]:
            p_raw = 0.0                                                       # same rule as in A06 (approach G)
        p_cal = float(b["calibrator"].predict([p_raw])[0])
        return {"p_raw": p_raw, "p_cal": p_cal, "alarm": p_raw >= b["threshold"],
                "threshold": float(b["threshold"]), "contributions": self.contributions(X)}

    def contributions(self, X):
        # Logistic regression only: log-odds = intercept + Σ (coefficient × standardised value).
        # Each term shows how much a feature pushes the risk up (+) or down (−) compared with an "average" earthquake.
        model = self.bundle["model"]
        steps = getattr(model, "named_steps", {})
        lr = steps.get("model")
        if lr is None or not hasattr(lr, "coef_"):
            return None                                                       # tree model: no simple decomposition
        z = steps["scale"].transform(steps["impute"].transform(X))[0]         # fill missing → standardise
        out = pd.DataFrame({"feature": X.columns, "contribution": lr.coef_[0] * z})
        out["label"] = out["feature"].map(FEATURE_LABELS).fillna(out["feature"])
        out.attrs["intercept"] = float(lr.intercept_[0])
        return out.sort_values("contribution")
