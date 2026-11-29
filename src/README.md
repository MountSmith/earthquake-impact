# src

`fetch_usgs.py` is a stand-alone command-line script that downloads the USGS earthquake catalogue (M4+, 1975 to today) year by year through the USGS FDSN API. It produces the same files as step 1 of `notebooks/04_A01_match_usgs_noaa.ipynb`.

```
python src/fetch_usgs.py            # download missing years
python src/fetch_usgs.py --force    # download everything again
```
