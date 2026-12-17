"""
Analisis de series de tiempo USDT/VES (Binance P2P) - estacionalidad intradia, semanal y mensual
y backtest de la estrategia "vender USDT de noche -> recomprar en la manana".
Fuente: usdt.com.ve (CC-BY-4.0), snapshots cada 5 min, mediana de ofertas de vendedores verificados.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).parent
OUT = BASE / "output"
OUT.mkdir(exist_ok=True)
TZ = "America/Caracas"
R = {}  # resultados para el informe


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z**2 / n
    c = p + z**2 / (2 * n)
    m = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return ((c - m) / d, (c + m) / d)


# ---------------------------------------------------------------- 1. carga
df = pd.read_csv(BASE / "raw" / "usdt-ves-historical.csv", comment="#")
df = df[df.source == "binance"].copy()
df["t"] = pd.to_datetime(df.captured_at, utc=True, format="mixed").dt.tz_convert(TZ)
df = df.set_index("t").sort_index()[["buy_rate", "sell_rate"]]
# limpieza de picos absurdos: fuera de +-8% de la mediana movil de 2h
med = df.rolling("2h").median()
ok = ((df / med - 1).abs() < 0.08).all(axis=1)
R["snapshots_total"] = int(len(df))
R["snapshots_descartados_outlier"] = int((~ok).sum())
df = df[ok]

# barras horarias (mediana de cada hora)
h = df.resample("1h").median()
h["mid"] = (h.buy_rate + h.sell_rate) / 2
h["spread_pct"] = (h.buy_rate / h.sell_rate - 1) * 100
cob = h.mid.notna().groupby(h.index.date).sum()
dias_ok = set(cob[cob >= 20].index)
R["periodo"] = f"{h.index.min():%Y-%m-%d} a {h.index.max():%Y-%m-%d}"
R["dias_totales"] = int(len(cob))
R["dias_con_>=20h"] = int(len(dias_ok))
R["spread_mediana_pct"] = round(float(h.spread_pct.median()), 3)

# ---------------------------------------------------------------- 2. tendencia
d = h.mid.resample("1D").median().dropna()
lr = np.log(d).diff().dropna()
R["precio_inicio"] = round(float(d.iloc[0]), 2)
R["precio_fin"] = round(float(d.iloc[-1]), 2)
R["subida_total_pct"] = round(float((d.iloc[-1] / d.iloc[0] - 1) * 100), 1)
R["deriva_diaria_media_pct"] = round(float(lr.mean() * 100), 3)
R["deriva_diaria_mediana_pct"] = round(float(lr.median() * 100), 3)
R["prob_dia_sube"] = round(float((lr > 0).mean() * 100), 1)
R["vol_diaria_pct"] = round(float(lr.std() * 100), 3)

fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(d.index, d.values, color="#10B981")
ax.set_title("USDT/VES Binance P2P - mediana diaria (Bs/USDT)")
ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(OUT / "01_tendencia.png", dpi=120); plt.close(fig)

# ---------------------------------------------------------------- 3. perfil intradia
hh = h.copy()
hh["fecha"] = hh.index.date
hh = hh[hh.fecha.isin(dias_ok)]
# (a) relativo a la mediana centrada de 24h -> elimina la tendencia
roll = h.mid.rolling(25, center=True, min_periods=18).median()
hh["rel_detrend"] = (hh.mid / roll.reindex(hh.index) - 1) * 100
# (b) relativo al precio de las 00:00 de ese dia -> lo que vive el operador (incluye tendencia)
hh["hora"] = hh.index.hour
perfil = hh.groupby("hora").rel_detrend.agg(["mean", "median", "std", "count"])
perfil["se"] = perfil["std"] / np.sqrt(perfil["count"])
perfil.to_csv(OUT / "perfil_intradia.csv")
R["perfil_intradia_detrend_media_pct"] = {int(k): round(float(v), 3) for k, v in perfil["mean"].items()}
R["amplitud_perfil_pct"] = round(float(perfil["mean"].max() - perfil["mean"].min()), 3)

fig, ax = plt.subplots(figsize=(10, 4))
ax.bar(perfil.index, perfil["mean"], yerr=1.96 * perfil["se"], color="#3B82F6", alpha=.8, capsize=3)
ax.axhline(0, color="k", lw=.8)
ax.set_xticks(range(24)); ax.set_xlabel("Hora Venezuela"); ax.set_ylabel("% vs tendencia")
ax.set_title("Patron intradia promedio (sin tendencia), IC 95%")
ax.grid(alpha=.3, axis="y")
fig.tight_layout(); fig.savefig(OUT / "02_perfil_intradia.png", dpi=120); plt.close(fig)

# hora del maximo / minimo diario (precio crudo y sin tendencia)
def hora_extremos(col):
    g = hh.dropna(subset=[col]).groupby("fecha")[col]
    return g.idxmax().map(lambda t: t.hour), g.idxmin().map(lambda t: t.hour)

mx_raw, mn_raw = hora_extremos("mid")
mx_dt, mn_dt = hora_extremos("rel_detrend")
tabla_ext = pd.DataFrame({
    "P(max)_crudo_%": mx_raw.value_counts(normalize=True).reindex(range(24), fill_value=0) * 100,
    "P(min)_crudo_%": mn_raw.value_counts(normalize=True).reindex(range(24), fill_value=0) * 100,
    "P(max)_sin_tend_%": mx_dt.value_counts(normalize=True).reindex(range(24), fill_value=0) * 100,
    "P(min)_sin_tend_%": mn_dt.value_counts(normalize=True).reindex(range(24), fill_value=0) * 100,
}).round(1)
tabla_ext.to_csv(OUT / "hora_maximo_minimo.csv")
R["hora_max_mas_probable_crudo"] = {"hora": int(tabla_ext["P(max)_crudo_%"].idxmax()), "prob_%": float(tabla_ext["P(max)_crudo_%"].max())}
R["hora_min_mas_probable_crudo"] = {"hora": int(tabla_ext["P(min)_crudo_%"].idxmax()), "prob_%": float(tabla_ext["P(min)_crudo_%"].max())}
R["hora_max_mas_probable_sin_tend"] = {"hora": int(tabla_ext["P(max)_sin_tend_%"].idxmax()), "prob_%": float(tabla_ext["P(max)_sin_tend_%"].max())}
R["hora_min_mas_probable_sin_tend"] = {"hora": int(tabla_ext["P(min)_sin_tend_%"].idxmax()), "prob_%": float(tabla_ext["P(min)_sin_tend_%"].max())}
R["prob_max_entre_22_y_03_crudo_%"] = round(float(tabla_ext.loc[[22, 23, 0, 1, 2, 3], "P(max)_crudo_%"].sum()), 1)

fig, ax = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
ax[0].bar(range(24), tabla_ext["P(max)_crudo_%"], color="#EF4444"); ax[0].set_title("Hora del MAXIMO del dia (precio real)")
ax[1].bar(range(24), tabla_ext["P(min)_crudo_%"], color="#10B981"); ax[1].set_title("Hora del MINIMO del dia (precio real)")
for a in ax:
    a.set_xticks(range(0, 24, 2)); a.set_xlabel("Hora Venezuela"); a.grid(alpha=.3, axis="y")
ax[0].set_ylabel("% de los dias")
fig.tight_layout(); fig.savefig(OUT / "03_hora_max_min.png", dpi=120); plt.close(fig)

# ---------------------------------------------------------------- 4. backtest noche -> manana
# vender USDT a la hora N (recibes sell_rate), recomprar a la hora M del dia siguiente (pagas buy_rate)
COSTOS = {"sin_costos": 0.0, "pago_movil_0.3": 0.003, "realista_0.3+spread_0.5": 0.008}
noches = [20, 21, 22, 23, 24, 25, 26, 27]  # 24..27 = 00..03 del dia siguiente
mananas = [5, 6, 7, 8, 9, 10, 11, 12]
fechas = sorted(dias_ok)
sell = h.sell_rate
buy = h.buy_rate

registros = []
for f in fechas:
    d0 = pd.Timestamp(f).tz_localize(TZ)
    for N in noches:
        ts = d0 + pd.Timedelta(hours=N)
        if ts not in sell.index or np.isnan(sell.get(ts, np.nan)):
            continue
        for M in mananas:
            tb = d0 + pd.Timedelta(hours=24 + M)
            if tb not in buy.index or np.isnan(buy.get(tb, np.nan)):
                continue
            registros.append((f, d0.weekday(), N, M, sell[ts] / buy[tb] - 1))
bt = pd.DataFrame(registros, columns=["fecha", "dow", "N", "M", "ret_bruto"])
R["noches_evaluadas"] = int(bt.fecha.nunique())


def resumen(g, c):
    net = (1 + g.ret_bruto) / (1 + c) - 1
    n = len(net); k = int((net > 0).sum())
    lo, hi = wilson(k, n)
    return pd.Series({"n": n, "prob_ganar_%": 100 * k / n, "ic95_lo_%": 100 * lo, "ic95_hi_%": 100 * hi,
                      "ret_medio_%": 100 * net.mean(), "ret_mediano_%": 100 * net.median(),
                      "peor_%": 100 * net.min(), "mejor_%": 100 * net.max()})

grids = {}
for nombre, c in COSTOS.items():
    g = bt.groupby(["N", "M"]).apply(lambda x: resumen(x, c), include_groups=False)
    g.to_csv(OUT / f"backtest_grid_{nombre}.csv")
    grids[nombre] = g
    best = g.sort_values("ret_medio_%", ascending=False).iloc[0]
    R[f"mejor_par_{nombre}"] = {"vender_hora": int(best.name[0] % 24), "comprar_hora": int(best.name[1]),
                                **{k: round(float(v), 3) for k, v in best.items()}}
    # caso que propone el usuario: vender 1am, comprar 8am
    u = g.loc[(25, 8)]
    R[f"caso_1am_8am_{nombre}"] = {k: round(float(v), 3) for k, v in u.items()}
    u = g.loc[(22, 8)]
    R[f"caso_10pm_8am_{nombre}"] = {k: round(float(v), 3) for k, v in u.items()}

# heatmap probabilidad de ganar (con pago movil)
g = grids["pago_movil_0.3"]["prob_ganar_%"].unstack()
fig, ax = plt.subplots(figsize=(9, 5))
im = ax.imshow(g.values, cmap="RdYlGn", vmin=20, vmax=80, aspect="auto")
ax.set_yticks(range(len(g.index))); ax.set_yticklabels([f"{n % 24:02d}:00" for n in g.index])
ax.set_xticks(range(len(g.columns))); ax.set_xticklabels([f"{m:02d}:00" for m in g.columns])
ax.set_ylabel("Vendes USDT (noche)"); ax.set_xlabel("Recompras USDT (manana siguiente)")
for i in range(g.shape[0]):
    for j in range(g.shape[1]):
        ax.text(j, i, f"{g.values[i, j]:.0f}%", ha="center", va="center", fontsize=8)
ax.set_title("Probabilidad de ganar (neto de 0,3% Pago Movil)")
fig.colorbar(im); fig.tight_layout(); fig.savefig(OUT / "04_heatmap_prob_ganar.png", dpi=120); plt.close(fig)

# validacion fuera de muestra: elegir el mejor par en la 1a mitad, medirlo en la 2a
corte = fechas[len(fechas) // 2]
c = COSTOS["pago_movil_0.3"]
g1 = bt[bt.fecha < corte].groupby(["N", "M"]).apply(lambda x: resumen(x, c), include_groups=False)
par = g1["ret_medio_%"].idxmax()
g2 = resumen(bt[(bt.fecha >= corte) & (bt.N == par[0]) & (bt.M == par[1])], c)
R["fuera_de_muestra"] = {"par_elegido_1a_mitad": f"{par[0] % 24:02d}:00 -> {par[1]:02d}:00",
                         "ret_medio_1a_mitad_%": round(float(g1.loc[par, "ret_medio_%"]), 3),
                         "prob_ganar_1a_mitad_%": round(float(g1.loc[par, "prob_ganar_%"]), 1),
                         "ret_medio_2a_mitad_%": round(float(g2["ret_medio_%"]), 3),
                         "prob_ganar_2a_mitad_%": round(float(g2["prob_ganar_%"]), 1)}

# limite teorico: adivino perfecto (vende en el maximo nocturno 20-03, compra en el minimo 05-12)
perf = []
for f in fechas:
    d0 = pd.Timestamp(f).tz_localize(TZ)
    s = sell[d0 + pd.Timedelta(hours=20): d0 + pd.Timedelta(hours=27)].max()
    b = buy[d0 + pd.Timedelta(hours=29): d0 + pd.Timedelta(hours=36)].min()
    if pd.notna(s) and pd.notna(b):
        perf.append(s / b / 1.003 - 1)
perf = pd.Series(perf)
R["adivino_perfecto"] = {"ret_medio_%": round(float(perf.mean() * 100), 3), "prob_ganar_%": round(float((perf > 0).mean() * 100), 1)}

# capital necesario para 5 y 10 USD/dia, probabilidad de lograrlo en una noche cualquiera
mejor = R["mejor_par_pago_movil_0.3"]
sub = bt[(bt.N == (mejor["vender_hora"] if mejor["vender_hora"] >= 20 else mejor["vender_hora"] + 24)) & (bt.M == mejor["comprar_hora"])]
net = (1 + sub.ret_bruto) / 1.003 - 1
cap = {}
for C in [300, 500, 800, 1000, 2000, 5000]:
    pnl = C * net
    cap[C] = {"ganancia_media_usd": round(float(pnl.mean()), 2), "P(>=5usd)_%": round(float((pnl >= 5).mean() * 100), 1),
              "P(>=10usd)_%": round(float((pnl >= 10).mean() * 100), 1), "P(perder)_%": round(float((pnl < 0).mean() * 100), 1),
              "peor_noche_usd": round(float(pnl.min()), 2), "suma_periodo_usd": round(float(pnl.sum()), 2)}
R["capital_vs_meta_mejor_par"] = cap

# ---------------------------------------------------------------- 5. dia de la semana
nombres = ["Lun", "Mar", "Mie", "Jue", "Vie", "Sab", "Dom"]
lr_dow = lr.groupby(lr.index.weekday).agg(["mean", "count", lambda x: (x > 0).mean()])
lr_dow.columns = ["sube_media_%", "n", "prob_sube"]
lr_dow["sube_media_%"] *= 100; lr_dow["prob_sube"] *= 100
lr_dow.index = [nombres[i] for i in lr_dow.index]
R["subida_por_dia_semana"] = lr_dow.round(3).to_dict(orient="index")
bt_dow = bt[(bt.N == 25) & (bt.M == 8)].groupby("dow").apply(lambda x: resumen(x, 0.003), include_groups=False)
bt_dow.index = [nombres[i] + " noche" for i in bt_dow.index]
R["estrategia_1am_8am_por_noche"] = bt_dow[["n", "prob_ganar_%", "ret_medio_%"]].round(2).to_dict(orient="index")
hh["dow"] = hh.index.weekday
rango = hh.groupby("fecha").agg(maxi=("mid", "max"), mini=("mid", "min"), dow=("dow", "first"))
rango["rango_%"] = (rango.maxi / rango.mini - 1) * 100
rd = rango.groupby("dow")["rango_%"].mean(); rd.index = [nombres[i] for i in rd.index]
R["rango_intradia_medio_%_por_dia"] = rd.round(3).to_dict()

fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(lr_dow.index, lr_dow["sube_media_%"], color="#F59E0B")
ax.set_title("Subida media del USDT por dia de la semana (%)"); ax.grid(alpha=.3, axis="y")
fig.tight_layout(); fig.savefig(OUT / "05_dia_semana.png", dpi=120); plt.close(fig)

# ---------------------------------------------------------------- 6. ciclo mensual (quincenas)
tramo = pd.cut(lr.index.day, [0, 5, 13, 16, 27, 31], labels=["1-5", "6-13", "14-16 (quincena)", "17-27", "28-31 (fin mes)"])
lr_m = lr.groupby(tramo, observed=True).agg(["mean", "count", lambda x: (x > 0).mean()])
lr_m.columns = ["sube_media_%", "n", "prob_sube"]
lr_m["sube_media_%"] *= 100; lr_m["prob_sube"] *= 100
R["subida_por_tramo_mes"] = lr_m.round(3).to_dict(orient="index")
R["subida_por_mes_%"] = {f"{k:%Y-%m}": round(float(v), 2) for k, v in (d.resample("ME").last() / d.resample("ME").first() - 1).mul(100).items()}

(OUT / "resultados.json").write_text(json.dumps(R, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(json.dumps(R, indent=2, ensure_ascii=False, default=str))
