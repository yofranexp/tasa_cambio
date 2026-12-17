import pandas as pd
from pathlib import Path

df = pd.read_csv(Path(__file__).parent / "raw" / "usdt-ves-historical.csv", comment="#")
print(df.head(10)); print(df.tail(5)); print(df.dtypes)
df["captured_at"] = pd.to_datetime(df["captured_at"], utc=True, format="mixed")
for s, g in df.groupby("source"):
    print(f"\n== {s}: {len(g)} filas | {g.captured_at.min()} -> {g.captured_at.max()}")
    print(g[["buy_rate", "sell_rate"]].describe().T)
    # densidad por mes
    print(g.set_index("captured_at").resample("ME").size().to_string())
