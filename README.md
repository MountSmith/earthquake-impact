# Earthquake impact prediction

Group project in *Statistisk programmering och maskininlärning*.
Goal: predict the human and economic impact of an earthquake (deaths, damage) from where it happens, how strong it is, and who lives nearby.

## Setup (Windows)

You need **[uv](https://docs.astral.sh/uv/getting-started/installation/)** (installs Python and packages) and **[VS Code](https://code.visualstudio.com/)**. Git comes later.

1. Open **Command Prompt** (Windows key → type `cmd`) and go to this folder:
   ```
   cd %USERPROFILE%\source\earthquake-impact
   ```
2. Create the project's Python toolbox (a folder called `.venv`). uv reads `.python-version` and downloads Python 3.12 if you don't have it:
   ```
   uv venv
   ```
3. Install the packages from `requirements.txt` (takes a few minutes):
   ```
   uv pip install -r requirements.txt
   ```
4. In VS Code: **File → Open Folder** and choose this folder. Install the extensions **Python** and **Jupyter** (both by Microsoft).
5. Open `notebooks/00_setup_check.ipynb`, click **Select Kernel** (top right) → **Python Environments** → **.venv**. Then click **Run All**.

*Without uv:* install Python 3.12 and run `py -3.12 -m venv .venv`, then `.venv\Scripts\pip install -r requirements.txt`.

## Folder structure

| Folder | What goes there |
|---|---|
| `notebooks/` | One notebook per data source or task (see naming rules below) |
| `data/raw/` | Data exactly as downloaded (not in git) |
| `data/processed/` | Cleaned and combined data (not in git) |
| `src/` | Reusable Python code |
| `app/` | The Streamlit app |
| `.venv/` | The project's Python toolbox (created by `uv venv`, not in git) |

## Notebook naming

| Prefix | Meaning | Example |
|---|---|---|
| `00_` | Setup and checks | `00_setup_check.ipynb` |
| `S<Index>_` | Evaluation of **one data source**. The number is the source's **Index in the Excel file** (Sheet1), always two digits. | `S02_usgs_comcat.ipynb`, `S03_noaa_significant.ipynb` |
| `A<nn>_` | Analysis that combines sources (matching, EDA, models). Numbered in run order. | `A01_match_usgs_noaa.ipynb` |

Rules:
- An Index in the Excel file is **never changed or reused**, even if a source is dropped (mark it *Drop* instead). Otherwise notebook names would point to the wrong source.
- Use lowercase and underscores in names, no spaces or å/ä/ö.
- One owner per notebook, to avoid two people editing the same file.
