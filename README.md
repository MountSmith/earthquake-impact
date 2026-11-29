# Which earthquakes kill people?

Individual project in *Statistical Programming and Machine Learning*.

**Question:** given only what is known the moment an earthquake happens (where, how strong, how deep, when), can a model tell whether it will kill at least one person?

**Answer in short:** yes, better than the U.S. Geological Survey's own alert system PAGER at the same number of alerts. Magnitude and how many people live within 50 km matter most. A simple logistic regression beat gradient boosting.

## How to use this repository

1. **Read [`REPORT.ipynb`](REPORT.ipynb).** It tells the whole story, from question to data, cleaning, EDA, statistical tests, models, interpretation and limitations, and it answers most questions about the project. It runs top to bottom in about a minute.
2. **Look something up in [`INDEX.md`](INDEX.md).** It shows the folder structure, what every notebook does, a keyword index (e.g. "PR-AUC", "VIF", "cross-validation") pointing to the right notebook and section, and where each course criterion is met.
3. **Go into a notebook for the details.** The notebooks in `notebooks/` are numbered in run order. Each one starts with what it does and why, and ends with a summary.
4. **Unsure about a statistical method?** [`notebooks/00_statistics_explained.ipynb`](notebooks/00_statistics_explained.ipynb) explains every test used (p-value, effect size, Mann–Whitney, chi², Spearman, Kruskal–Wallis, Cohen's kappa, VIF) in plain words with earthquake examples. The other notebooks link to it where a method is used.
5. **Try the app** in [`app/`](app/): pick any place on Earth and see the risk.

**Text convention:** <font color="red"><em>red italic text</em></font> in the notebooks explains the method: what is done and why, in plain words. Black text is the content: results, tables, interpretations and conclusions. (GitHub does not show colours, so there the explanations appear in italics.)

---

## Quick start (report + app, about 5 minutes)

The report and the app only need small files that are already in this repository (`data/report/`, `data/app/`, `models/`). No data has to be downloaded.

### 1. Install the tools (once)
**[Git](https://git-scm.com/downloads)**, **[VS Code](https://code.visualstudio.com/)** with the **Python** and **Jupyter** extensions (Microsoft), and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**. On Windows, install uv from PowerShell:
```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Get the project
```
git clone https://github.com/MountSmith/earthquake-impact.git
cd earthquake-impact
```
Keep it outside OneDrive (e.g. `C:\Users\<name>\source\`). When VS Code asks whether you trust the authors, click **Yes**.

### 3. Build the Python environment
In VS Code: **Terminal → New Terminal**, then:
```
uv venv
uv pip install -r requirements-lock.txt
```
`uv venv` creates `.venv` with Python 3.12 (it reads `.python-version`). `requirements-lock.txt` has the exact versions used; `requirements.txt` lists the same packages without versions.

*Without uv:* install Python 3.12, then `py -3.12 -m venv .venv` and `.venv\Scripts\pip install -r requirements-lock.txt`.

### 4. Read the report
Open `REPORT.ipynb`, choose **Select Kernel → Python Environments → .venv**, and click **Run All**.

### 5. Start the app
```
streamlit run app/app.py
```
The app opens in the browser at http://localhost:8501. Stop it with `Ctrl+C` in the terminal. (The first time, Streamlit asks for an e-mail address: just press Enter.)

---

## Full rebuild (all data from the original sources)

Only needed to recreate everything from scratch. The raw data is **not in git** (several GB). Each notebook downloads what it needs into `data/raw/` and saves its results in `data/processed/`. Run the notebooks in this order (kernel `.venv`, **Run All**):

| # | Notebook | Time |
|---|---|---|
| 1 | `notebooks/01_setup_check` | < 1 min |
| 2 | `notebooks/02_S03_noaa_significant` | ~1 min |
| 3 | `notebooks/03_S22_worldbank` | ~1 min |
| 4 | `notebooks/04_A01_match_usgs_noaa` | ~3 min |
| 5 | `notebooks/05_S05_usgs_pager` | < 1 min |
| 6 | `notebooks/06_S11_global_cmt` | ~2 min |
| 7 | `notebooks/07_S12_noaa_tsunami` | < 1 min |
| 8 | `notebooks/08_S20_ghsl_population` | ~25 min |
| 9 | `notebooks/09_A03_country_coast_time` | ~1 min |
| 10 | `notebooks/10_A02_population_all_quakes` | ~12 min |
| 11 | `notebooks/11_A04_final_table` | ~1 min |
| 12 | `notebooks/12_A05_eda` | ~1 min |
| 13 | `notebooks/13_A06_models` | ~2 min |
| 14 | `notebooks/14_A07_app_data` | ~2 min |
| 15 | `REPORT.ipynb` | < 1 min |

What each notebook does is described in [INDEX.md](INDEX.md). A few GB of free disk space are needed while S20 and A02 run. The USGS catalogue can also be downloaded on its own with `python src/fetch_usgs.py`.

## Data sources

USGS ComCat and PAGER (public domain) · NOAA NCEI Significant Earthquake and Tsunami Databases · GHSL population grids (European Commission JRC, CC BY 4.0) · Natural Earth (public domain) · World Bank Open Data (CC BY 4.0) · Global CMT Project · App map tiles: Esri World Street Map; place search: OpenStreetMap Nominatim.

*Student project – not a warning system.*
