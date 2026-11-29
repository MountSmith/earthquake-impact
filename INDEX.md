# Index

**Start here:** [`REPORT.ipynb`](REPORT.ipynb) tells the whole story and runs in about a minute. The app is started with `streamlit run app/app.py` (installation in [README.md](README.md)).

This page lists where everything is: the folder structure, every notebook, a keyword index and where each course criterion is met.

## 1. Folder structure

```
REPORT.ipynb              The report (read this first)
INDEX.md                  This page
README.md                 Installation and how to run
app/                      Streamlit app: app.py (interface), risk.py (logic)
models/                   The final model (a06_final_model.joblib)
notebooks/                One notebook per step, numbered in run order:
  00_statistics_explained   Reference: every statistical method explained simply (not part of the pipeline)
  01_setup_check            Checks the environment
  02–08 (S..)               Download and evaluate one data source each
  09–11 (A01–A04)           Build the final table
  12–14 (A05–A07)           EDA, models, data for the app and report
src/fetch_usgs.py         Stand-alone download script for the USGS catalogue
data/app/, data/report/   Small files the app and the report read (in git)
data/raw/, data/processed/  Downloads and intermediate results (not in git, recreated by the notebooks)
```

**Text convention:** <font color="red"><em>red italic text</em></font> in the notebooks explains the method; black text is the content (results, interpretations). On GitHub the explanations appear in italics.

**Naming:** the first number is the run order. `S<nn>` = evaluation of one data source (nn = the source's number in the source assessment). `A<nn>` = analysis step, numbered in run order. Files in `data/processed/` start with the notebook that created them.

## 2. Notebooks

| # | Notebook | What it does | Reads | Writes |
|---|---|---|---|---|
| – | [`00_statistics_explained`](notebooks/00_statistics_explained.ipynb) | Explains p-value, effect size, Mann–Whitney, chi², Spearman, Kruskal–Wallis, Cohen's kappa and VIF with earthquake examples (reference, runs on its own) | `data/report/` | – |
| 1 | [`01_setup_check`](notebooks/01_setup_check.ipynb) | Checks Python, packages and internet; creates the data folders | – | `data/raw/`, `data/processed/` |
| 2 | [`02_S03_noaa_significant`](notebooks/02_S03_noaa_significant.ipynb) | Downloads NOAA's significant earthquakes (deaths, damage): **the target** | NOAA API | `S03_noaa/…csv` |
| 3 | [`03_S22_worldbank`](notebooks/03_S22_worldbank.ipynb) | Downloads GDP, urbanisation, life expectancy, child mortality per country and year | World Bank API, S03 | `S22_worldbank/…csv` |
| 4 | [`04_A01_match_usgs_noaa`](notebooks/04_A01_match_usgs_noaa.ipynb) | Downloads the USGS catalogue (524,857 earthquakes M4+, 1975–2026) and matches NOAA to it (97.8 % matched, 99.9 % of deaths) | USGS API, S03 | `A01_matched_usgs_noaa.parquet` |
| 5 | [`05_S05_usgs_pager`](notebooks/05_S05_usgs_pager.ipynb) | Evaluates USGS PAGER alert colours against real deaths (weighted kappa 0.44) → benchmark | A01 | – |
| 6 | [`06_S11_global_cmt`](notebooks/06_S11_global_cmt.ipynb) | Downloads fault types (thrust, normal, strike-slip) and matches them to USGS | GCMT files, A01 | `S11_fault_type_per_quake.parquet` |
| 7 | [`07_S12_noaa_tsunami`](notebooks/07_S12_noaa_tsunami.ipynb) | Separates tsunami deaths from shaking deaths → decides `deathsTotal` as the target | NOAA API, S03 | `S12_noaa_tsunami/…csv` |
| 8 | [`08_S20_ghsl_population`](notebooks/08_S20_ghsl_population.ipynb) | First test of population within 10–100 km, on NOAA's earthquakes | GHSL maps, S03 | `S20_population_per_quake.parquet` |
| 9 | [`09_A03_country_coast_time`](notebooks/09_A03_country_coast_time.ipynb) | Country, land or sea, distance to coast, local solar time, World Bank values for every earthquake | Natural Earth, A01, S22 | `A03_country_coast_time.parquet` |
| 10 | [`10_A02_population_all_quakes`](notebooks/10_A02_population_all_quakes.ipynb) | Population within 10–100 km of all 524,857 earthquakes (11 GHSL maps, ~5 GB). **Longest step (~12 min)** | GHSL maps, A01, A03 | `A02_population_per_quake.parquet` |
| 11 | [`11_A04_final_table`](notebooks/11_A04_final_table.ipynb) | Merges everything; cleaning; target; history feature; data dictionary | A01–A03, S03, S11 | `A04_final_table.parquet` |
| 12 | [`12_A05_eda`](notebooks/12_A05_eda.ipynb) | Exploratory data analysis and statistical tests | A04 | – |
| 13 | [`13_A06_models`](notebooks/13_A06_models.ipynb) | Seven approaches compared; final test 2016–2026; PAGER benchmark; interpretation; calibration | A04 | `models/a06_final_model.joblib`, `A06_predictions.parquet` |
| 14 | [`14_A07_app_data`](notebooks/14_A07_app_data.ipynb) | Small files for the app and the report | A04, A06, S22, Natural Earth | `data/app/`, `data/report/` |
| 15 | [`REPORT`](REPORT.ipynb) | The report | `data/report/`, `models/` | – |

## 3. Keyword index

| Topic | Where |
|---|---|
| **Accuracy, why not used** | REPORT §3a · A06 "The metric" |
| **Aftershocks** (check that history is not only aftershocks) | A05 §5 · REPORT §4 |
| **Alarm threshold** (best F1) | A06 §4 "Which approach wins?" |
| **API downloads** (own scripts) | S03 §1 · S12 §1 · S22 §1 · A01 §1 · A04 §3 · `src/fetch_usgs.py` |
| **Assumptions of logistic regression** | REPORT §5 "What the model assumes" · A06 §7a |
| **Baseline** | A06 §3 (approach A, B) · REPORT §5a |
| **Calibration** (isotonic) | A06 §7b · REPORT §6 "Can the probabilities be trusted?" |
| **Chi² test / Cramér's V** | 00_statistics_explained §3 · REPORT §4 · A05 §2a · A03 §9b · S11 §6 |
| **Class imbalance** | A01 §4 · A05 §1a · REPORT §3a · A06 §3 (weights, undersampling, cutoff) |
| **Class weights** | A06 §3 (approach C, E) |
| **Coast distance** | A03 §4–5, §9a |
| **Cohen's kappa** | 00_statistics_explained §6 · S05 §6 |
| **Correlation between features** (multicollinearity) | A05 §4 |
| **Country from coordinates** | A03 §3 |
| **Cross-validation** (grouped, StratifiedGroupKFold) | A06 §2, §4 · REPORT §5a |
| **Data dictionary** | A04 §5 |
| **Data leakage** (removed columns) | A04 §1 · A06 §1 · REPORT §2 |
| **Dropped sources** (corruption index, Vs30) | REPORT §1 "Sources that were tested and dropped" |
| **Effect size** (rank-biserial r) | 00_statistics_explained §1–2 · A05 "Statistical tests with a lot of data", §2a · REPORT §4 |
| **Fault type** | S11 |
| **Feature engineering** (log transforms, signed coast distance, history) | A06 §1 · A04 §3 · A03 §5 |
| **Final test 2016–2026** (time split) | A06 §2, §5 · REPORT §5b |
| **Gradient boosting** | A06 §3 (approach E, F, G), §6b–6c |
| **History feature** (earlier M5.5+ within 100 km) | A04 §3 · A05 §5 |
| **Kruskal–Wallis** | 00_statistics_explained §5 · A05 §6 |
| **Known earthquakes** (Haiti, Japan, Turkey …) | A06 §6d · REPORT §6 |
| **Linearity in the log-odds** | A06 §7a |
| **Local time / night** | A03 §6, §9b |
| **Log-odds** | REPORT §5 "How does logistic regression work?" |
| **Magnitude × population** (key figure) | A05 §3 · REPORT §3c · A02 §7 · A06 §6c |
| **Mann–Whitney U** | 00_statistics_explained §2 · REPORT §4 · A05 §2a · A02 §7 · S20 §6 · A03 §9b |
| **Matching USGS ↔ NOAA** | A01 §3 |
| **Missing values** | A03 §8 · A04 §5 · REPORT §2 · S03 §4 |
| **Mining tremors / volcanic events** (excluded from the target) | A04 §2a · REPORT §2 |
| **p-value** (and why effect size matters with big data) | 00_statistics_explained §1 · A05 "Statistical tests with a lot of data" |
| **Odds ratios** | A06 §6a · REPORT §6 |
| **PAGER** (benchmark) | S05 · A06 §5b · REPORT §5c |
| **Partial dependence** | A06 §6c |
| **Permutation importance** | A06 §6b |
| **Population within 10–100 km** | S20 · A02 |
| **PR-AUC / ROC-AUC / precision / recall** | A06 "The metric", §4–5 · REPORT §5 |
| **Spearman correlation** | 00_statistics_explained §4 · S03 §6 · S20 §6 · S22 §5 · A05 §4, §6 · REPORT §4 |
| **Target definition** (`deadly`, `deathsTotal`) | A04 §2b · S12 · REPORT §1 |
| **Tsunami** | S12 · app (tsunami rule) |
| **Undersampling** | A06 §3 (approach F) |
| **VIF** | 00_statistics_explained §7 · A06 §7a |
| **World Bank indicators** | S22 · A03 §7 |

## 4. Course criteria and where they are met

| Level | Criterion | Where |
|---|---|---|
| G | Clear and concise introduction to the data and the problem | REPORT: introduction, summary, §1 |
| G | Well-performed EDA | REPORT §3 · A05 (imbalance, time, map, effect sizes, interaction, correlations, aftershocks, severity) |
| G | Statistical tests where relevant | Explained simply in notebooks/00_statistics_explained · REPORT §4 (Mann–Whitney, chi², Spearman with effect sizes) · A05 §2a, §6 (Kruskal–Wallis) · S05 (Cohen's kappa) · S11 (chi²) |
| G | Well-justified preprocessing / cleaning | REPORT §2 (decision table) · A01 §3 (matching) · A04 §2 (volcanic, mining, leakage, negative depth) · A03 §7 (nearest-year rule) |
| G | Interpreted the model | REPORT §6 (odds ratios, known earthquakes, calibration) · A06 §6 (odds ratios, permutation importance, partial dependence) |
| G | Explain what the model assumes and how it works, for a non-technical audience | REPORT §5 "How does logistic regression work?" and "What the model assumes" · A06 §7a (checks: linearity, VIF, events per feature) |
| G | Easy-to-follow notebook, versioned in git | REPORT.ipynb (runs top to bottom), this repository |
| VG | Build an app | `app/` (Streamlit): location search, map, pick list of real earthquakes, probability, alarm, feature contributions, tsunami rule, local history |
| VG | Enrich the data with external sources / own API scripts | Six sources joined with own code: USGS API (A01, `src/fetch_usgs.py`), NOAA API (S03, S12), World Bank API (S22), GHSL rasters (S20, A02), Natural Earth (A03), Global CMT (S11). Enrichment almost tripled PR-AUC (0.19 → 0.52) |
| VG | Compare several approaches and convince why yours is best (baseline, cross-validation, same metric) | A06 §3–5: seven approaches incl. baseline and three imbalance strategies, same grouped 5-fold CV and PR-AUC for all, time-based final test, external benchmark (PAGER) · REPORT §5a–5c |
| VG | Runnable app with documented installation | README.md |
