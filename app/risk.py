"""
risk.py – logiken bakom appen (ingen Streamlit här, så att den går att testa för sig).

Vad filen gör:
1. Läser in modellen från A06 och de små datafilerna från A07 (en gång).
2. För en vald plats + magnitud + djup + klockslag + datum: räknar fram SAMMA features
   som modellen tränades på i A06 (make_features).
3. Ger modellens sannolikhet, om den larmar, och hur mycket varje feature drog upp eller ned.

Skillnader mot träningen (viktigt att känna till):
- Befolkningen kommer från en grövre karta (~9 km rutor i stället för ~1 km) och gäller år 2025.
- Gränser och kuster är förenklade till ~1 km noggrannhet.
- Landets utveckling = senaste kända värdet, inte värdet det år jordbävningen sker.
"""
from dataclasses import dataclass
from pathlib import Path
import json
import math

import numpy as np
import pandas as pd
import joblib
import shapely

# --- Sökvägar ----------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]           # app/risk.py → projektmappen
APP_DATA = PROJECT_ROOT / "data" / "app"
MODEL_FILE = PROJECT_ROOT / "models" / "a06_final_model.joblib"

# --- Samma regler som i A02–A04 ----------------------------------------------------
KM_PER_DEGREE = 111.32         # 1 breddgrad ≈ 111,32 km (platt-karta-avstånd, som i A02)
EARTH_RADIUS_KM = 6371.0
MAX_SEA_KM = 300               # A03: jordbävning i havet får närmaste land inom 300 km
HISTORY_KM, HISTORY_YEARS = 100, 20   # A04: tidigare M5.5+ inom 100 km de senaste 20 åren
NIGHT_HOURS = (22, 6)          # A03: natt = 22:00–06:00 lokal tid

# Engelska namn på modellens features (appen är på engelska)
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
    "vs30": "Ground stiffness (Vs30)",
}

# Tsunamivarning: en enkel REGEL, inte modellen. Bygger på trösklarna i Pacific Tsunami Warning Centers
# meddelanden: grund jordbävning (≤ 100 km) under havet eller nära kusten, och tillräckligt stor magnitud.
TSUNAMI_MAX_DEPTH_KM = 100
TSUNAMI_MAX_INLAND_KM = 50      # epicentrum högst 50 km inåt land räknas som "nära kusten"
TSUNAMI_LEVELS = [              # (lägsta magnitud, nivå, text)
    (7.9, "danger", "Hazardous tsunami possible across the ocean basin (> 1,000 km)."),
    (7.6, "danger", "Hazardous tsunami possible along coasts within 300 km."),
    (7.1, "warning", "Hazardous local tsunami possible along coasts within 100 km."),
    (6.5, "info", "A very small chance of a local tsunami."),
]


def tsunami_warning(magnitude, depth_km, coast_km_signed):
    # Ger (nivå, text) eller None. coast_km_signed: + = inåt land, − = ute till havs (samma som A03).
    if depth_km > TSUNAMI_MAX_DEPTH_KM or coast_km_signed > TSUNAMI_MAX_INLAND_KM:
        return None                                                       # för djup eller för långt inåt land
    for min_mag, level, text in TSUNAMI_LEVELS:
        if magnitude >= min_mag:
            return level, text
    return None


def geocode(query, timeout=10):
    # Sök upp en plats (stad, land, adress) med OpenStreetMaps gratistjänst Nominatim.
    # Ger (lat, lon, namn på engelska) eller None. Kräver internet; anropas bara när man söker.
    import requests                                                       # importeras här: behövs bara vid sökning
    r = requests.get("https://nominatim.openstreetmap.org/search",
                     params={"q": query, "format": "json", "limit": 1, "accept-language": "en"},
                     headers={"User-Agent": "earthquake-impact student project"}, timeout=timeout)
    r.raise_for_status()
    hits = r.json()
    if not hits:
        return None
    return float(hits[0]["lat"]), float(hits[0]["lon"]), hits[0]["display_name"]


def haversine_km(lat1, lon1, lat2, lon2):
    # Avstånd i km längs jordytan (alla värden i grader). Fungerar för tal och för numpy-listor.
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def to_segments(geoms, owners):
    # Samma idé som i A03: dela linjer/polygonkanter i korta raka bitar (segment),
    # så att "närmaste kust/land" går snabbt att hitta. owners = vem varje form tillhör.
    parts, part_owner = shapely.get_parts(geoms, return_index=True)      # MultiPolygon → enskilda delar
    if shapely.get_type_id(parts[0]) in (3, 6):                           # polygon → använd kanterna (ringarna)
        parts, ring_part = shapely.get_rings(parts, return_index=True)
        part_owner = part_owner[ring_part]
    coords, idx = shapely.get_coordinates(parts, return_index=True)
    same = idx[:-1] == idx[1:]                                            # bara punktpar inom samma linje
    segs = shapely.linestrings(np.stack([coords[:-1][same], coords[1:][same]], axis=1))
    return segs, np.asarray(owners)[part_owner[idx[:-1][same]]]


def nearest_km(lat, lon, segs, tree):
    # Närmaste segment till en punkt och avståndet dit i km. Ger (segmentets index, km).
    pt = shapely.Point(lon, lat)
    i = int(tree.nearest(pt))                                             # närmast i grader (snabbt)
    line = shapely.shortest_line(pt, segs[i])                            # kortaste linjen punkt → segment
    (x0, y0), (x1, y1) = shapely.get_coordinates(line)
    return i, float(haversine_km(y0, x0, y1, x1))


def read_geojson(path):
    # Läs en GeoJSON-fil till (lista med geometrier, lista med egenskaper). Kräver inte geopandas.
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    geoms = np.array([shapely.geometry.shape(f["geometry"]) for f in data["features"]])
    props = [f.get("properties") or {} for f in data["features"]]
    return geoms, props


@dataclass
class RiskData:
    # Allt appen behöver, inläst en gång. Skapas med RiskData.load().
    bundle: dict                  # modellen + kalibrering + tröskel (från A06)
    pop: np.ndarray               # befolkning per ruta (rader = norr→söder, kolumner = väst→öst)
    pop_west: float
    pop_north: float
    pop_res: float                # rutans storlek i grader
    pop_epoch: int
    country_geoms: np.ndarray
    country_iso3: np.ndarray
    country_name: dict            # iso3 → namn
    country_tree: shapely.STRtree
    border_segs: np.ndarray
    border_owner: np.ndarray
    border_tree: shapely.STRtree
    coast_segs: np.ndarray
    coast_tree: shapely.STRtree
    indicators: pd.DataFrame      # en rad per land (iso3 som index)
    catalog: pd.DataFrame         # M5.5+ jordbävningar: time, latitude, longitude
    deadly: pd.DataFrame          # dödliga jordbävningar (visas på kartan)

    @classmethod
    def load(cls, app_data=APP_DATA, model_file=MODEL_FILE):
        missing = [p.name for p in [model_file, app_data / "population_2025.npz", app_data / "countries.geojson",
                                    app_data / "coast.geojson", app_data / "country_indicators.csv",
                                    app_data / "m55_catalog.csv", app_data / "deadly_quakes.csv"] if not p.exists()]
        if missing:
            raise FileNotFoundError("Saknas: " + ", ".join(missing) + ". Kör A06 och A07 först.")

        bundle = joblib.load(model_file)
        npz = np.load(app_data / "population_2025.npz")

        # Länder: polygoner för "ligger punkten på land?" + kantsegment för "närmaste land" ute till havs
        c_geoms, c_props = read_geojson(app_data / "countries.geojson")
        iso3 = np.array([p["iso3"] for p in c_props])
        b_segs, b_owner = to_segments(c_geoms, iso3)

        # Kustlinjer: segment för avstånd till kusten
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

    # --- Sökning utan internet: landsnamn ----------------------------------------------
    def find_country(self, query):
        # Hitta ett land vars namn innehåller söktexten. Ger (lat, lon, namn) eller None.
        q = query.strip().lower()
        names = [self.country_name.get(iso3, "").lower() for iso3 in self.country_iso3]
        exact = [i for i, n in enumerate(names) if q and n == q]              # först exakt namn ("Niger" ≠ "Nigeria")
        partial = [i for i, n in enumerate(names) if q and q in n]            # sedan del av namnet
        for i in exact + partial:
            pt = self.country_geoms[i].representative_point()                # en punkt som garanterat ligger i landet
            return pt.y, pt.x, self.country_name[self.country_iso3[i]]
        return None

    # --- Befolkning ---------------------------------------------------------------
    def population_within(self, lat, lon, radius_km):
        # Antal människor vars ruta har sin mittpunkt inom radius_km. Platt karta, som i A02.
        res = self.pop_res
        n_rows, n_cols = self.pop.shape
        r = int((self.pop_north - lat) // res)                            # radnummer för epicentrum
        c = int((lon - self.pop_west) // res)                             # kolumnnummer
        coslat = max(math.cos(math.radians(lat)), 0.01)                   # 0.01 undviker division med noll vid polerna
        dr = int(math.ceil(radius_km / KM_PER_DEGREE / res)) + 1          # hur många rader radien motsvarar
        dc = min(int(math.ceil(radius_km / (KM_PER_DEGREE * coslat) / res)) + 1, n_cols // 2)
        rows = np.arange(max(r - dr, 0), min(r + dr + 1, n_rows))
        cols = np.arange(c - dc, c + dc + 1)
        # Mittpunkternas avstånd (km) till epicentrum
        dy = (self.pop_north - (rows + 0.5) * res - lat) * KM_PER_DEGREE
        dx = (self.pop_west + (cols + 0.5) * res - lon) * KM_PER_DEGREE * coslat
        inside = dy[:, None] ** 2 + dx[None, :] ** 2 <= radius_km ** 2
        piece = self.pop[np.ix_(rows, cols % n_cols)]                     # % n_cols: gå runt datumlinjen (180°)
        return float(piece[inside].sum())

    # --- Land, kust ------------------------------------------------------------------
    def country_and_coast(self, lat, lon):
        # Ger (iso3 eller None, landets namn, på land?, avstånd till kust i km med tecken: + inåt land, − ut till havs)
        pt = shapely.Point(lon, lat)
        hits = self.country_tree.query(pt, predicate="intersects")        # vilka landspolygoner innehåller punkten?
        on_land = len(hits) > 0
        if on_land:
            iso3 = self.country_iso3[hits[0]]
        else:                                                              # i havet: närmaste land inom 300 km
            i, km = nearest_km(lat, lon, self.border_segs, self.border_tree)
            iso3 = self.border_owner[i] if km <= MAX_SEA_KM else None
        _, coast_km = nearest_km(lat, lon, self.coast_segs, self.coast_tree)
        signed = coast_km if on_land else -coast_km
        return iso3, self.country_name.get(iso3, "-"), on_land, signed

    # --- Historik ----------------------------------------------------------------------
    def previous_quakes(self, lat, lon, when):
        # Antal M5.5+ inom 100 km under de 20 åren FÖRE 'when' (samma regel som A04)
        when = pd.Timestamp(when)
        start = when - pd.DateOffset(years=HISTORY_YEARS)
        cat = self.catalog[(self.catalog["time"] >= start) & (self.catalog["time"] < when)]
        d = haversine_km(lat, lon, cat["latitude"].to_numpy(), cat["longitude"].to_numpy())
        return int((d <= HISTORY_KM).sum())

    def nearby_deadly(self, lat, lon, radius_km=200):
        # Dödliga jordbävningar 1975–2026 inom radius_km, närmast först (historik på platsen i appen)
        d = haversine_km(lat, lon, self.deadly["latitude"].to_numpy(), self.deadly["longitude"].to_numpy())
        out = self.deadly.assign(km=d.round(0))
        return out[out["km"] <= radius_km].sort_values("km")

    # --- Features (samma som make_features i A06) -------------------------------------
    def features(self, lat, lon, magnitude, depth_km, local_hour, when):
        # Ger (features för modellen som en tabell med en rad, råa värden att visa i appen)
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
            "log_depth": np.log1p(max(depth_km, 0)),                          # A04 klipper djup vid 0
            "log10_pop_50km": np.log10(raw["pop_50km"] + 1),
            "log10_pop_10km": np.log10(raw["pop_10km"] + 1),
            "coast_km": float(np.clip(coast_signed, -300, 300)),
            "log_prev_quakes": np.log1p(raw["prev_m55_100km_20y"]),
            "child_mortality": raw["child_mortality"],                        # NaN → modellen fyller i medianen
            "log10_gdp": np.log10(raw["gdp_per_capita"]) if raw["gdp_per_capita"] > 0 else np.nan,
            "is_night": float(raw["is_night"]),
            "vs30": np.nan,                                                   # används inte av den valda modellen
            "fault_thrust": 0.0, "fault_normal": 0.0, "fault_strike-slip": 0.0,  # okänd förkastningstyp
        }])
        return X[self.bundle["features"]], raw

    # --- Förutsägelse ------------------------------------------------------------------
    def predict(self, X):
        # Ger en dict: okalibrerad poäng, kalibrerad sannolikhet, larm ja/nej, bidrag per feature.
        b = self.bundle
        p_raw = float(b["model"].predict_proba(X)[:, 1][0])
        if b.get("cutoff") is not None and X["magnitude"].iat[0] < b["cutoff"]:
            p_raw = 0.0                                                       # samma regel som i A06 (angreppssätt G)
        p_cal = float(b["calibrator"].predict([p_raw])[0])
        return {"p_raw": p_raw, "p_cal": p_cal, "alarm": p_raw >= b["threshold"],
                "threshold": float(b["threshold"]), "contributions": self.contributions(X)}

    def contributions(self, X):
        # Bara för logistisk regression: log-odds = intercept + Σ (koefficient × standardiserat värde).
        # Varje term visar hur mycket en feature drar upp (+) eller ned (−) jämfört med en "genomsnittlig" jordbävning.
        model = self.bundle["model"]
        steps = getattr(model, "named_steps", {})
        lr = steps.get("model")
        if lr is None or not hasattr(lr, "coef_"):
            return None                                                       # trädmodell: ingen enkel uppdelning
        z = steps["scale"].transform(steps["impute"].transform(X))[0]         # fyll saknade → standardisera
        out = pd.DataFrame({"feature": X.columns, "contribution": lr.coef_[0] * z})
        out["label"] = out["feature"].map(FEATURE_LABELS).fillna(out["feature"])
        out.attrs["intercept"] = float(lr.intercept_[0])
        return out.sort_values("contribution")
