"""
data_manager.py
Gestor de persistencia y balance general para operaciones de cambio de divisas.
Compatible y extendido con la lógica de data/divisas.csv provista por el usuario.
Incluye control de concurrencia mediante threading.Lock y rutas ancladas.
"""

from datetime import datetime
from pathlib import Path
import threading
from typing import Dict, Union
import pandas as pd

# Anclar la ruta al directorio raiz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DIVISAS_CSV = DATA_DIR / "divisas.csv"

_LOCK = threading.Lock()


def inicializar_almacenamiento():
    """Asegura que el directorio data exista."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def registrar_operacion_divisa(
    tipo: str,
    tasa_bs: float,
    monto: float,
    metodo: str = "PagoMovil",
    nota: str = "",
    diferencial_bs: float = 0.0,
    ganancia_usdt: float = 0.0,
) -> pd.DataFrame:
    """
    Registra una operación (Compra, Venta o Arbitraje Completo) y la guarda en data/divisas.csv.
    Utiliza control de concurrencia thread-safe.
    """
    inicializar_almacenamiento()
    total_bs = round(tasa_bs * monto, 2)
    fecha_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    nueva_fila = pd.DataFrame([{
        "Fecha": fecha_str,
        "Tipo": tipo,
        "Metodo": metodo,
        "Tasa": round(tasa_bs, 2),
        "Monto": round(monto, 2),
        "Total (Bs)": total_bs,
        "Diferencial (Bs)": round(diferencial_bs, 2),
        "Ganancia (USDT)": round(ganancia_usdt, 4),
        "Nota": nota,
    }])

    with _LOCK:
        if DIVISAS_CSV.exists() and DIVISAS_CSV.stat().st_size > 0:
            try:
                df_prev = pd.read_csv(DIVISAS_CSV)
                for col in nueva_fila.columns:
                    if col not in df_prev.columns:
                        df_prev[col] = None
                df_total = pd.concat([df_prev, nueva_fila], ignore_index=True)
            except Exception:
                df_total = nueva_fila
        else:
            df_total = nueva_fila

        # Escritura atómica / segura
        temp_file = DIVISAS_CSV.with_suffix(".tmp")
        df_total.to_csv(temp_file, index=False)
        temp_file.replace(DIVISAS_CSV)

    return df_total


def obtener_historial_operaciones() -> pd.DataFrame:
    """Carga todas las operaciones registradas de forma thread-safe."""
    inicializar_almacenamiento()
    with _LOCK:
        if not DIVISAS_CSV.exists() or DIVISAS_CSV.stat().st_size == 0:
            return pd.DataFrame(columns=[
                "Fecha", "Tipo", "Metodo", "Tasa", "Monto", "Total (Bs)", "Diferencial (Bs)", "Ganancia (USDT)", "Nota"
            ])
        try:
            df = pd.read_csv(DIVISAS_CSV)
            return df
        except Exception:
            return pd.DataFrame()


def balance_general_divisas() -> Dict[str, Union[float, str, int]]:
    """
    Calcula el balance acumulado entre compras, ventas y arbitrajes completos de divisas.
    Valida la existencia de columnas y maneja de forma segura las operaciones.
    """
    inicializar_almacenamiento()
    with _LOCK:
        if not DIVISAS_CSV.exists() or DIVISAS_CSV.stat().st_size == 0:
            return {
                "status": "vacio",
                "mensaje": "No hay operaciones registradas aún.",
                "total_operaciones": 0,
                "USD_Comprados": 0.0,
                "Tasa_Prom_Compra_Bs": 0.0,
                "USDT_Vendidos": 0.0,
                "Tasa_Prom_Venta_Bs": 0.0,
                "Sobrante_Bs": 0.0,
                "Diferencia_USD": 0.0,
                "Ganancia_Total_USDT": 0.0,
            }

        try:
            df = pd.read_csv(DIVISAS_CSV)
        except Exception:
            return {"status": "error", "mensaje": "Error al leer el archivo de divisas."}

    # Asegurar columnas minimas para evitar KeyError
    for col in ["Tipo", "Monto", "Total (Bs)", "Tasa"]:
        if col not in df.columns:
            df[col] = 0.0 if col != "Tipo" else "Desconocido"

    compras = df[df["Tipo"].str.contains("Compra", case=False, na=False)]
    ventas = df[df["Tipo"].str.contains("Venta", case=False, na=False)]
    arbitrajes = df[df["Tipo"].str.contains("Arbitraje", case=False, na=False)]

    # Las compras directas suman a compras
    monto_compras = float(compras["Monto"].sum()) if not compras.empty else 0.0
    bs_compras = float(compras["Total (Bs)"].sum()) if not compras.empty else 0.0

    # Las ventas directas suman a ventas
    monto_ventas = float(ventas["Monto"].sum()) if not ventas.empty else 0.0
    bs_ventas = float(ventas["Total (Bs)"].sum()) if not ventas.empty else 0.0

    # En Arbitraje Completo: Se vendió físico (capital USD) y se compró USDT (capital + ganancia)
    monto_arbitrajes_usd = float(arbitrajes["Monto"].sum()) if not arbitrajes.empty else 0.0
    bs_arbitrajes = float(arbitrajes["Total (Bs)"].sum()) if not arbitrajes.empty else 0.0

    ganancia_total_usdt = 0.0
    if "Ganancia (USDT)" in df.columns:
        ganancia_total_usdt = float(pd.to_numeric(df["Ganancia (USDT)"], errors="coerce").fillna(0).sum())

    total_usd_comprados = monto_compras + monto_arbitrajes_usd + (ganancia_total_usdt if not arbitrajes.empty else 0.0)
    total_bs_gastados = bs_compras + bs_arbitrajes

    total_usdt_vendidos = monto_ventas + monto_arbitrajes_usd
    total_bs_recibidos = bs_ventas + bs_arbitrajes

    tasa_prom_compra = (total_bs_gastados / total_usd_comprados) if total_usd_comprados > 0 else 0.0
    tasa_prom_venta = (total_bs_recibidos / total_usdt_vendidos) if total_usdt_vendidos > 0 else 0.0

    sobrante_bs = total_bs_recibidos - total_bs_gastados
    diferencia_divisas = total_usd_comprados - total_usdt_vendidos

    return {
        "status": "ok",
        "total_operaciones": len(df),
        "USD_Comprados": round(total_usd_comprados, 2),
        "Tasa_Prom_Compra_Bs": round(tasa_prom_compra, 2),
        "USDT_Vendidos": round(total_usdt_vendidos, 2),
        "Tasa_Prom_Venta_Bs": round(tasa_prom_venta, 2),
        "Sobrante_Bs": round(sobrante_bs, 2),
        "Diferencia_USD": round(diferencia_divisas, 2),
        "Ganancia_Total_USDT": round(ganancia_total_usdt, 4),
    }


def limpiar_historial():
    """Borra el archivo CSV de operaciones de forma thread-safe."""
    with _LOCK:
        if DIVISAS_CSV.exists():
            DIVISAS_CSV.unlink()
