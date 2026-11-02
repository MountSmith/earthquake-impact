# Earthquake impact prediction

Group project in *Statistisk programmering och maskininlärning*.
Goal: predict the human and economic impact of an earthquake (deaths, damage) from how strong it is, where it happens and who lives nearby.

**Status:** data evaluation. We are checking which data sources are usable; no machine-learning models have been trained yet. Results so far: [docs/source_evaluation.md](docs/source_evaluation.md).

---

## 1. Get the project (once)

You need **[Git](https://git-scm.com/download/win)**, **[VS Code](https://code.visualstudio.com/)** (with the extensions **Python** and **Jupyter** by Microsoft) and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**.
Install uv from PowerShell:
```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Put the project **outside OneDrive** (not on the Desktop or in Documents), for example in `C:\Users\<your name>\source\`:

- **In VS Code:** `Ctrl+Shift+P` → **Git: Clone** → paste `https://github.com/MountSmith/earthquake-impact.git` → choose the `source` folder → **Open**.
- **Or in a terminal:** `git clone https://github.com/MountSmith/earthquake-impact.git`

When VS Code asks whether you trust the authors, click **Yes** (otherwise the Python extension is switched off).

## 2. Build the Python environment (once)

In VS Code: **Terminal → New Terminal**. The terminal opens in the project folder. Run:
```
uv venv
uv pip install -r requirements.txt
```
`uv venv` creates the `.venv` folder and downloads Python 3.12 if needed (it reads `.python-version`).
For the **exact** package versions we used, install `requirements-lock.txt` instead of `requirements.txt` (if it exists).

Then open `notebooks/00_setup_check.ipynb`, choose **Select Kernel → Python Environments → .venv** and click **Run All**. Everything should show ✅.

*Without uv:* install Python 3.12 and run `py -3.12 -m venv .venv` and `.venv\Scripts\pip install -r requirements.txt`.

## 3. Recreate the data and results

The data is **not in git** (too big). Each notebook downloads what it needs and saves it in `data/`. Notebooks share data through these files, so each one only needs to be run **once per computer**. Run them in this order (kernel `.venv`, **Run All**):

| # | Notebook | What it does | Needs | Time |
|---|---|---|---|---|
| 1 | `00_setup_check` | Checks Python, packages and internet | – | < 1 min |
| 2 | `S03_noaa_significant` | Downloads NOAA's significant earthquakes (deaths, damage) | – | ~1 min |
| 3 | `S20_ghsl_population` | Population within 10–100 km of each NOAA earthquake (11 population maps, ~5 GB downloaded and deleted one at a time) | S03 | ~25 min |
| 4 | `S22_worldbank` | World Bank indicators per country and year | S03 (+ S20) | ~2 min |
| 5 | `A01_match_usgs_noaa` | Downloads the full USGS catalogue (523,578 earthquakes M4+, 1975–today) and matches it with NOAA | S03 | ~5 min |
| 6 | `S05_usgs_pager` | Evaluates USGS PAGER alerts (benchmark) | A01 | < 1 min |
| 7 | `S12_noaa_tsunami` | Downloads NOAA tsunamis, separates tsunami deaths | S03 (+ S20, A01) | ~1 min |
| 8 | `S11_global_cmt` | Downloads Global CMT fault types and matches them to USGS | A01 | ~2 min |

You need a few GB of free disk space while S20 runs; afterwards `data/` takes about 60 MB.
The USGS catalogue can also be downloaded on its own: `python src/fetch_usgs.py` (same files as A01).

## Folder structure

| Folder | What goes there |
|---|---|
| `notebooks/` | One notebook per data source or task (see naming rules below) |
| `data/raw/` | Data exactly as downloaded (not in git) |
| `data/processed/` | Cleaned and combined data (not in git) |
| `src/` | Reusable Python code (`fetch_usgs.py`) |
| `docs/` | Written results, e.g. the source evaluation |
| `app/` | The Streamlit app (later) |
| `.venv/` | The project's Python environment (created by `uv venv`, not in git) |

## Naming rules

| Prefix | Meaning | Example |
|---|---|---|
| `00_` | Setup and checks | `00_setup_check.ipynb` |
| `S<Index>_` | Evaluation of **one data source**. The number is the source's **Index in the Excel source list**, always two digits. | `S03_noaa_significant.ipynb` |
| `A<nn>_` | Analysis that combines sources, numbered in run order | `A01_match_usgs_noaa.ipynb` |
| files in `data/processed/` | Start with the notebook that created them | `S20_population_per_quake.parquet` |

- An Index in the Excel file is **never changed or reused**, even if a source is dropped (mark it *Drop* instead).
- Lowercase and underscores, no spaces or å/ä/ö. One owner per notebook, to avoid two people editing the same file.
- Planned next analysis notebooks: `A02` population for all USGS earthquakes, `A03` country from coordinates, `A04_eda`.
