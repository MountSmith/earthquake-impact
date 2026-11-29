# app – "Would an earthquake here be deadly?"

Streamlit app. Choose a place (search, click the map, or pick a real deadly earthquake), set magnitude, depth and time of day, and see the model's probability that the earthquake kills at least one person.

## Start

From the project folder:

```
streamlit run app/app.py
```

The app needs `models/a06_final_model.joblib` (from A06) and the folder `data/app/` (from A07). Both are in the repository, so no notebooks have to be run first. Installation: see the main [README](../README.md).

## Files

| File | What it does |
|---|---|
| `app.py` | The interface: map, inputs, results (Streamlit + folium) |
| `risk.py` | The logic: computes the model's features for any location and returns the calibrated probability, the alarm decision, each feature's contribution and the rule-based tsunami warning |
