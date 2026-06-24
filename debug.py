# debug.py
import pandas as pd
from calendar_loader import get_demo_data
from categorizer import categorize_events

df = get_demo_data()
df = categorize_events(df)
print("Total eventos:", len(df))
print("Tipos das colunas:")
print(df.dtypes)
print("\nPrimeiras linhas:")
print(df[["title","start","category"]].head())
print("\nStart min/max:", df["start"].min(), "→", df["start"].max())

# Simula o que o Store faz (serializa e deserializa)
json_data = df.to_json(date_format="iso", orient="records")
df2 = pd.read_json(json_data, orient="records")
df2["start"] = pd.to_datetime(df2["start"], utc=True).dt.tz_localize(None)
print("\nApós serialização, start min/max:", df2["start"].min(), "→", df2["start"].max())

# Simula o filtro com as datas da screenshot
start_date = "2026-05-01"
end_date   = "2026-06-30"
df3 = df2[df2["start"] >= pd.Timestamp(start_date)]
df3 = df3[df3["start"] <= pd.Timestamp(end_date).replace(hour=23, minute=59, second=59)]
print(f"\nApós filtro {start_date} → {end_date}: {len(df3)} eventos")