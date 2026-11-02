# Source evaluation – status 2026-11-02

**Summary:** the data holds. We have 523,578 earthquakes (USGS, M4+, 1975–2026) and can link deaths to 97.8 % of NOAA's significant earthquakes. Seven of 28 sources are evaluated. No ML yet – this is only an evaluation of whether the data is usable.

- **Population** near the epicentre decides **whether** an earthquake kills.
- **The country's development level** affects **how many** die.
- **Strong class imbalance:** only 1,019 of 523,578 earthquakes (0.19 %) were deadly.

## Every source answers the same six questions

1. Can we get it? 2. What's in it? 3. Does it cover our period and the whole world? 4. How much is missing? 5. Does it connect to USGS? 6. Does it tell us something about deaths and damage? → verdict **Keep / Maybe / Drop**.

## Evaluated sources

| Index | Source | Role | Verdict | What it gives us |
|---|---|---|---|---|
| S02 | USGS ComCat | Backbone | Keep | 523,578 earthquakes M4+ 1975–2026: time, place, depth, magnitude. Complete for M5+ over the whole period; M4–4.5 grows over time (better detection). |
| S03 | NOAA Significant Earthquakes | Target | Keep | Deaths and damage for 2,292 significant earthquakes since 1975. Death class known for 45 %, damage class for 80 %. An empty death count means no reported deaths. |
| S05 | USGS PAGER | **Benchmark – never used for training** | Keep | USGS's own alert (green–red) for 10,562 earthquakes, mostly 2010+. Weighted kappa 0.44; flags 86 % of quakes with 100+ deaths; misses 118 small deadly ones. |
| S11 | Global CMT | Feature | Maybe | Fault type for 88 % of M5.5+. Effect mainly for M7+ (thrust 37 % deadly vs 24–27 %) and tsunamis (56 % of tsunami quakes are thrust). Also a homogeneous magnitude Mw. |
| S12 | NOAA Tsunami | Target cleaning | Keep | 19 % of all earthquake deaths since 1975 are tsunami deaths (mostly Sumatra 2004). Explains deadly earthquakes far from people (74 % had a tsunami). |
| S20 | GHSL population | Feature | Keep | People within 10/25/50/100 km at the time of the quake. At M6–7: 15 % deadly in sparse areas vs 81 % in dense areas. |
| S22 | World Bank | Feature | Keep | GDP per capita, child mortality, life expectancy, urban share. Explains part of how many die (Spearman 0.18–0.25). Taiwan missing. |

## How the sources connect

USGS is the backbone; everything is linked to its earthquakes.

| Source | Link to USGS | Result |
|---|---|---|
| S03 NOAA | Time (≤ 5 min) + distance (≤ 100 km) + magnitude (± 1), best match wins (A01) | 97.8 % matched, 99.9 % of deaths covered |
| S12 Tsunami | Via NOAA's `tsunamiEventId` (exact) | 100 % |
| S05 PAGER | Same `usgs_id` | 100 % |
| S11 Global CMT | Time (≤ 60 s) + distance (≤ 100 km) | 98 % |
| S20 GHSL | Latitude + longitude + year (nearest 5-year map) | All earthquakes (so far computed for NOAA's) |
| S22 World Bank | Country + year (NOAA names → ISO3). USGS has no country field → needs country from coordinates (A03) | 97 % of NOAA earthquakes |

## Data volume

| Data | Rows | Size |
|---|---|---|
| USGS (52 yearly files) | 523,578 earthquakes | 25 MB Parquet |
| A01 combined table | 523,578 × 24 columns | 25 MB |
| GHSL, 11 maps | ≈ 924 million cells per map, ≈ 10 billion values | ≈ 5 GB downloaded, processed one map at a time, then deleted |
| Global CMT | 71,279 solutions | – |
| NOAA earthquakes | 4,094 (2,292 since 1975) | 0.7 MB |
| NOAA tsunamis | 1,664 (757 since 1975) | – |
| World Bank | 11,067 country-years, 217 countries | 2 MB |

## Decisions for the group

| Decision | Why it is needed | Proposal |
|---|---|---|
| 1. Count deaths with `deaths` or `deathsTotal`? | `deaths` = the earthquake itself, `deathsTotal` = everything incl. tsunami. Changes the death class for 33 of 2,292 earthquakes. | `deathsTotal` + tsunami deaths as a separate column |
| 2. Remove volcanic eruptions? | `deathsTotal` counts some eruptions as earthquake deaths: Mexico 1982 (El Chichón, 1,879), Rwanda 2002 (Nyiragongo, 1,001). | Remove them |
| 3. Classes and minimum magnitude | Only 0.19 % deadly; classes 2–4 have 44 / 99 / 56 earthquakes. From M5.5, 3.4 % are deadly. | Decide before the ML phase |
| 4. Which magnitude? | USGS mixes types (mb, ml, mw); Global CMT gives a homogeneous Mw for M5+. | ML phase |
| 5. Taiwan | Not in World Bank data (41 NOAA earthquakes). | Find a complementary source |
| 6. Shared repository | Move to the group's shared repo when ready. | – |

## Next steps

1. Evaluate: S24 Corruption Perceptions Index, S27 GEM seismic hazard map, S29 USGS Vs30 (soil), S13 ShakeMap, S15 GDACS.
2. Quick check (likely overlap): S04, S06, S07, S09, S10, S19, S21, S23, S25, S28.
3. Likely Drop, with a short reason: S08, S14, S16, S17, S18, S26.
4. Deepen: A02 population and density for all 523,578 earthquakes; A03 country from coordinates (new source: Natural Earth).
5. Only then the ML phase.
