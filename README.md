# Which earthquakes kill people?

Individual project in *Statistisk programmering och maskininlärning*.

**Question:** given only what is known the moment an earthquake happens (where, how strong, how deep, when), can a model tell whether it will kill at least one person?

**Answer in short:** yes, better than the U.S. Geological Survey's own alert system PAGER at the same number of alerts. Magnitude and how many people live within 50 km matter most. A simple logistic regression beat gradient boosting.

| Start here | |
|---|---|
| 📄 **`RAPPORT.ipynb`** | The report (in Swedish): data, cleaning, EDA, statistical tests, model comparison, interpretation, limitations. Runs top to bottom in about a minute. |
| 🌍 **`app/app.py`** | Streamlit app: pick any place on Earth and see the risk. |
| 📑 **`INDEX.md`** | What every notebook does, what it reads and writes, and whether it is used in the final model. |

---

## Quick start (report + app, ~5 minutes)

The report and the app only need small files that are already in this repository (`data/report/`, `data/app/`, `models/`). You do **not** need to download any data.

### 1. Install the tools (once)
You need **[Git](https://git-scm.com/download/win)**, **[VS Code](https://code.visualstudio.com/)** with the extensions **Python** and **Jupyter** (Microsoft), and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**. Install uv from PowerShell:
```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Get the project
Put it **outside OneDrive**, e.g. in `C:\Users\<your name>\source\`:
```
git clone https://github.com/MountSmith/earthquake-impact.git
cd earthquake-impact
```
(Or in VS Code: `Ctrl+Shift+P` → **Git: Clone**.) When VS Code asks whether you trust the authors, click **Yes**.

### 3. Build the Python environment
In VS Code: **Terminal → New Terminal**, then:
```
uv venv
uv pip install -r requirements-lock.txt
```
`uv venv` creates `.venv` with Python 3.12 (it reads `.python-version`). `requirements-lock.txt` has the exact versions used; `requirements.txt` has the same packages without versions.

*Without uv:* install Python 3.12, then `py -3.12 -m venv .venv` and `.venv\Scripts\pip install -r requirements-lock.txt`.

### 4. Read the report
Open `RAPPORT.ipynb`, choose **Select Kernel → Python Environments → .venv**, click **Run All**.

### 5. Start the app
```
streamlit run app/app.py
```
The app opens in the browser at http://localhost:8501. Stop it with `Ctrl+C` in the terminal.
(The first time, Streamlit asks for an e-mail address: just press Enter.)

In the app you can search for a place, click the map, or pick one of the 1,012 deadly earthquakes since 1975. You get the probability that someone dies, whether the model would raise an alert, what pushed the risk up or down, a rule-based tsunami warning, and the earthquake history of the location.

---

## Full rebuild (all data from the original sources)

Only needed if you want to recreate everything. The raw data is **not in git** (several GB). Each notebook downloads what it needs into `data/raw/` and saves results in `data/processed/`. Run them in this order (kernel `.venv`, **Run All**):

| # | Notebook | What it does | Needs |
|---|---|---|---|
| 1 | `00_setup_check` | Checks Python, packages and internet | – |
| 2 | `S03_noaa_significant` | NOAA's significant earthquakes: deaths, damage (the target) | – |
| 3 | `S22_worldbank` | World Bank indicators per country and year (API) | S03 |
| 4 | `A01_match_usgs_noaa` | Downloads the USGS catalogue (523,578 earthquakes M4+, 1975–today, API) and matches it with NOAA | S03 |
| 5 | `S05_usgs_pager` | Evaluates USGS PAGER alerts (benchmark) | A01 |
| 6 | `S11_global_cmt` | Global CMT fault types, matched to USGS | A01 |
| 7 | `S29_usgs_vs30` | Ground stiffness (Vs30) per earthquake | A01 |
| 8 | `A03_country_coast_time` | Country, land/sea, distance to coast (Natural Earth), local time, World Bank values | A01, S22 |
| 9 | `A02_population_all_quakes` | Population within 10–100 km of every earthquake (GHSL maps 1975–2025, downloaded and deleted one at a time). **The longest step.** | A01, A03 |
| 10 | `A04_final_table` | Final table: merges everything, cleaning decisions, target, history feature | all above |
| 11 | `A05_eda` | Exploratory data analysis and statistical tests | A04 |
| 12 | `A06_models` | Seven approaches compared, final model saved to `models/` | A04 |
| 13 | `A07_app_data` | Small files for the app (`data/app/`) and the report (`data/report/`) | A04, A06 |

Source evaluations that were not used in the final model: `S12_noaa_tsunami`, `S20_ghsl_population` (replaced by A02), `S24_corruption_cpi`. The evaluation of all ~30 candidate sources is in `Datainsamling_jordbavningar.xlsx`.

You need a few GB of free disk space while A02 runs. The USGS catalogue can also be downloaded on its own: `python src/fetch_usgs.py`.

## Folder structure

| Folder | What goes there | In git? |
|---|---|---|
| `RAPPORT.ipynb` | The report | ✅ |
| `notebooks/` | One notebook per data source (`S..`) or analysis step (`A..`) | ✅ |
| `app/` | The Streamlit app (`app.py` = interface, `risk.py` = logic) | ✅ |
| `models/` | The final model (`a06_final_model.joblib`) | ✅ |
| `data/app/`, `data/report/` | Small files for the app and the report | ✅ |
| `data/raw/` | Data exactly as downloaded | ❌ too big |
| `data/processed/` | Cleaned and combined data | ❌ too big |
| `src/` | Reusable Python code (`fetch_usgs.py`) | ✅ |
| `docs/` | Written results, e.g. the source evaluation | ✅ |

## Naming rules

| Prefix | Meaning | Example |
|---|---|---|
| `00_` | Setup and checks | `00_setup_check.ipynb` |
| `S<Index>_` | Evaluation of **one data source**; the number is the source's Index in the Excel source list | `S03_noaa_significant.ipynb` |
| `A<nn>_` | Analysis that combines sources, numbered in run order | `A04_final_table.ipynb` |
| files in `data/processed/` | Start with the notebook that created them | `A04_final_table.parquet` |

## Data sources

USGS ComCat and PAGER (public domain) · NOAA NCEI Significant Earthquake Database · GHSL population grids (European Commission JRC, CC BY 4.0) · Natural Earth (public domain) · World Bank Open Data (CC BY 4.0) · Global CMT Project · USGS global Vs30 · map tiles in the app: Esri World Street Map, search: OpenStreetMap Nominatim.

*Student project – not a warning system.*
