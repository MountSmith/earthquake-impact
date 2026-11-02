"""
Download the USGS earthquake catalogue (ComCat) for a range of years.

USGS answers at most 20,000 earthquakes per request. This script therefore
asks "how many are there?" for each year first, and splits the year into
months when needed. Each year is saved as its own Parquet file, so the
download can be stopped and restarted: finished years are skipped
(the current year is always downloaded again, since it is still growing).

Usage (from the project folder, with the .venv active):

    python src/fetch_usgs.py
    python src/fetch_usgs.py --min-magnitude 4.5 --start 1990 --end 2025
    python src/fetch_usgs.py --force          # download everything again

Output: data/raw/S02_usgs/yearly/usgs_comcat_m<min-magnitude>_<year>.parquet
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd
import requests

USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1"
MAX_ROWS_PER_REQUEST = 20_000
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = PROJECT_ROOT / "data" / "raw" / "S02_usgs" / "yearly"


def usgs_get(endpoint: str, params: dict, tries: int = 4) -> requests.Response:
    """Call the USGS API and retry a few times if the server is busy."""
    for attempt in range(tries):
        try:
            response = requests.get(f"{USGS_URL}/{endpoint}", params=params, timeout=300)
            response.raise_for_status()
            return response
        except requests.RequestException as error:
            if attempt == tries - 1:
                raise
            wait = 10 * (attempt + 1)
            print(f"  ⚠️ {error} – trying again in {wait} s")
            time.sleep(wait)


def count_earthquakes(start: str, end: str, min_magnitude: float) -> int:
    """How many earthquakes USGS has between two dates."""
    params = {"starttime": start, "endtime": end, "minmagnitude": min_magnitude, "eventtype": "earthquake"}
    return int(usgs_get("count", params).text.strip())


def download_period(start: str, end: str, min_magnitude: float) -> pd.DataFrame:
    """All earthquakes between two dates, as a table (one row per earthquake)."""
    params = {"starttime": start, "endtime": end, "minmagnitude": min_magnitude,
              "eventtype": "earthquake", "orderby": "time-asc", "format": "geojson"}
    features = usgs_get("query", params).json()["features"]
    rows = []
    for f in features:
        p = f["properties"]
        lon, lat, depth = f["geometry"]["coordinates"]
        rows.append({
            "usgs_id": f["id"], "time_ms": p["time"], "latitude": lat, "longitude": lon,
            "depth_km": depth, "magnitude": p["mag"], "mag_type": p["magType"], "place": p["place"],
            "pager_alert": p.get("alert"), "significance": p.get("sig"), "tsunami_flag": p.get("tsunami"),
            "felt_reports": p.get("felt"), "max_mmi": p.get("mmi"), "status": p.get("status"),
        })
    return pd.DataFrame(rows)


def download_year(year: int, min_magnitude: float) -> pd.DataFrame:
    """One year of earthquakes; split into months if the year is too big for one request."""
    start, end = f"{year}-01-01", f"{year + 1}-01-01"
    n = count_earthquakes(start, end, min_magnitude)
    if n <= MAX_ROWS_PER_REQUEST:
        return download_period(start, end, min_magnitude)
    print(f"  {year}: {n:,} earthquakes > {MAX_ROWS_PER_REQUEST:,} → downloading month by month")
    months = pd.date_range(start, end, freq="MS")
    parts = [download_period(a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d"), min_magnitude)
             for a, b in zip(months[:-1], months[1:])]
    return pd.concat(parts, ignore_index=True)


def main() -> None:
    this_year = pd.Timestamp.today().year
    parser = argparse.ArgumentParser(description="Download the USGS earthquake catalogue year by year.")
    parser.add_argument("--min-magnitude", type=float, default=4.0)
    parser.add_argument("--start", type=int, default=1975, help="first year (default 1975)")
    parser.add_argument("--end", type=int, default=this_year, help="last year (default: this year)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR, help="output folder")
    parser.add_argument("--force", action="store_true", help="download years that already exist again")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    tag = f"m{args.min_magnitude:g}".replace(".", "")          # 4.0 → m4, 4.5 → m45
    started = time.time()
    total = 0

    for year in range(args.start, args.end + 1):
        file = args.out / f"usgs_comcat_{tag}_{year}.parquet"
        if file.exists() and not args.force and year != this_year:
            print(f"✓ {year}: already downloaded")
            continue
        t0 = time.time()
        table = download_year(year, args.min_magnitude)
        table.to_parquet(file, index=False)
        total += len(table)
        print(f"✅ {year}: {len(table):>6,} earthquakes ({time.time() - t0:.0f} s)")

    print(f"\nDone: {total:,} new earthquakes in {(time.time() - started) / 60:.1f} minutes → {args.out}")


if __name__ == "__main__":
    main()
