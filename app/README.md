# app – "Skulle en jordbävning här bli dödlig?"

Streamlit-app (VG-kravet). Klicka på en plats på kartan, välj magnitud, djup, klockslag och datum,
och se modellens sannolikhet att jordbävningen dödar minst en människa.

## Starta

Från projektmappen, i VS Code-terminalen:

```
uv pip install -r requirements.txt
streamlit run app/app.py
```

Appen behöver `models/a06_final_model.joblib` (från A06) och mappen `data/app/` (från A07).
Båda ligger på GitHub, så du behöver inte köra notebooks för att starta appen.

## Filer

| Fil | Vad den gör |
|---|---|
| `app.py` | Gränssnittet: karta, reglage, resultat (Streamlit + folium) |
| `risk.py` | Logiken: räknar features för en plats och ger modellens sannolikhet |
