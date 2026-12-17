"""Intenta descargar historicos USDT/VES de fuentes publicas y guarda lo crudo en analisis_series/raw/."""
import requests
from pathlib import Path

RAW = Path(__file__).parent / "raw"
RAW.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

candidatos = {
    "usdt-ves-historical.csv": "https://www.usdt.com.ve/data/usdt-ves-historical.csv",
}

for nombre, url in candidatos.items():
    try:
        r = requests.get(url, headers=H, timeout=30)
        print(f"{url} -> {r.status_code} | {r.headers.get('content-type')} | {len(r.content)} bytes")
        if r.status_code == 200:
            (RAW / nombre).write_bytes(r.content)
    except Exception as e:
        print(f"{url} -> ERROR {e}")
