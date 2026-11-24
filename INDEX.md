# Index – notebooks and files

An overview of every notebook in the project: what it does, what it reads and writes, and whether its result is used in the final model. Run order and installation are in [README.md](README.md).

**Naming:** `S<nn>` = evaluation of one data source (the number is the source's index in `Datainsamling_jordbavningar.xlsx`). `A<nn>` = analysis step that combines sources, numbered in run order.

## Report and app

| File | What it is |
|---|---|
| [`RAPPORT.ipynb`](RAPPORT.ipynb) | **The report.** The whole project as one story: question, data, cleaning, EDA, statistical tests, model comparison, interpretation, limitations. Reads only `data/report/` and `models/`, so it runs in about a minute. |
| [`app/app.py`](app/app.py) | Streamlit app: pick a place, magnitude, depth and time of day, and see the probability that someone dies. |
| [`app/risk.py`](app/risk.py) | The app's logic: computes the model's features for any point on Earth, the calibrated probability and each feature's contribution, plus the rule-based tsunami warning. |

## Setup

| Notebook | What it does | Reads | Writes |
|---|---|---|---|
| [`00_setup_check`](notebooks/00_setup_check.ipynb) | Checks the Python environment, packages and internet access, and creates the data folders | – | `data/raw/`, `data/processed/` |

## Data sources (S)

| Notebook | Source | What it does | Result | Used in final model |
|---|---|---|---|---|
| [`S03_noaa_significant`](notebooks/S03_noaa_significant.ipynb) | NOAA Significant Earthquake Database (API) | Downloads all significant earthquakes with deaths and damage | **Keep** – the target (deaths) | ✅ Target |
| [`S05_usgs_pager`](notebooks/S05_usgs_pager.ipynb) | USGS PAGER alerts | Evaluates USGS's own alert colours against real deaths (weighted kappa 0.44) | **Keep as benchmark** | ✅ Benchmark in A06 |
| [`S11_global_cmt`](notebooks/S11_global_cmt.ipynb) | Global CMT catalogue | Downloads fault types (thrust, normal, strike-slip) and matches them to USGS | **Maybe** – weak signal, mainly M7+ | Tree models only |
| [`S12_noaa_tsunami`](notebooks/S12_noaa_tsunami.ipynb) | NOAA Tsunami Database (API) | Separates tsunami deaths from shaking deaths | **Keep for cleaning** – decides `deathsTotal` as target | ✅ Target definition |
| [`S20_ghsl_population`](notebooks/S20_ghsl_population.ipynb) | GHSL population grids (EU JRC) | First test of population within 10–100 km, on NOAA earthquakes | **Keep** – core feature | ✅ via A02 |
| [`S22_worldbank`](notebooks/S22_worldbank.ipynb) | World Bank Indicators (API) | Downloads GDP, urbanisation, life expectancy and child mortality per country and year | **Keep** – explains how many die | ✅ via A03 |
| [`S24_corruption_cpi`](notebooks/S24_corruption_cpi.ipynb) | Transparency International CPI | Tests whether corruption adds information beyond GDP | **Drop** – no extra signal | ❌ |
| [`S29_usgs_vs30`](notebooks/S29_usgs_vs30.ipynb) | USGS Global Vs30 | Tests whether soft ground makes earthquakes deadlier | **Drop as explanation** – opposite direction; land/sea flag kept (via A03) | Tree models only |

## Analysis (A)

| Notebook | What it does | Reads | Writes |
|---|---|---|---|
| [`A01_match_usgs_noaa`](notebooks/A01_match_usgs_noaa.ipynb) | Downloads the USGS catalogue (523,578 earthquakes M4+, 1975–2026) and matches NOAA records to it on time, distance and magnitude (97.8 % matched, 99.9 % of deaths covered) | S03 | `A01_matched_usgs_noaa.parquet` |
| [`A02_population_all_quakes`](notebooks/A02_population_all_quakes.ipynb) | Population within 10, 25, 50 and 100 km of every earthquake, from the GHSL map nearest in time (11 maps, ~5 GB, processed one at a time) | A01, A03 | `A02_population_per_quake.parquet` |
| [`A03_country_coast_time`](notebooks/A03_country_coast_time.ipynb) | Country, land or sea, distance to the coast (Natural Earth), local solar time, and World Bank values for every earthquake | A01, S22 | `A03_country_coast_time.parquet` |
| [`A04_final_table`](notebooks/A04_final_table.ipynb) | Merges everything into one table; cleaning (volcanic and mining events, leakage columns, negative depth); target definition; history feature (earlier M5.5+ within 100 km, 20 years); data dictionary | A01–A03, S03, S11, S29 | `A04_final_table.parquet` (523,578 × 46) |
| [`A05_eda`](notebooks/A05_eda.ipynb) | Exploratory data analysis: imbalance, time, map, effect sizes (Mann–Whitney, chi²), magnitude × population, correlations, aftershock check, severity (Kruskal–Wallis, Spearman) | A04 | – |
| [`A06_models`](notebooks/A06_models.ipynb) | Compares seven approaches (baseline, magnitude only, logistic regression with/without weights, gradient boosting with weights / undersampling / M5.5+ cutoff) with grouped cross-validation, a time-based final test 2016–2026 and the PAGER benchmark; interpretation, assumptions, calibration | A04 | `models/a06_final_model.joblib`, `A06_predictions.parquet` |
| [`A07_app_data`](notebooks/A07_app_data.ipynb) | Packs small files for the app (population grid, borders, coast, country indicators, earthquake catalogues) and a slim table for the report | A04, A06, S22, Natural Earth | `data/app/`, `data/report/` |

## Data folders

| Folder | Content | In git |
|---|---|---|
| `data/raw/` | Downloads exactly as received | No (several GB) |
| `data/processed/` | Results of S- and A-notebooks | No (large) |
| `data/app/` | Small files the app needs (~22 MB) | Yes |
| `data/report/` | Slim table the report needs | Yes |
| `models/` | The final model | Yes |
