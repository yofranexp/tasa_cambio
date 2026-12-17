"""
arbitrage_engine.py
Motor de cálculo financiero para arbitraje entre Dólares en Físico (Efectivo)
y USDT en Binance P2P vía Bolívares (Pago Móvil / Transferencia bancaria en Venezuela).
Incluye planificador de metas mensuales y recomendador inteligente de precios de venta.
"""

import math
from typing import Dict, List
import pandas as pd


def calcular_arbitraje_fisico_a_usdt(
    monto_usd_fisico: float,
    tasa_venta_fisico_bs: float,
    tasa_compra_usdt_p2p: float,
    comision_bancaria_pct: float = 0.3,  # 0.3% Pago Móvil interbancario estándar SUDEBAN
    comision_adicional_usd: float = 0.0,
) -> Dict:
    """
    Calcula el ciclo completo:
    1. Venta de USD físico por Bolívares (VES).
    2. Deducción de comisiones bancarias por Pago Móvil o transferencia.
    3. Compra de USDT en Binance P2P usando los Bolívares netos.
    4. Determinación de ganancia, ROI y punto de equilibrio (breakeven).
    """
    if monto_usd_fisico <= 0:
        raise ValueError("El monto de USD en físico debe ser mayor a 0.")
    if tasa_venta_fisico_bs <= 0 or tasa_compra_usdt_p2p <= 0:
        raise ValueError("Las tasas de cambio deben ser mayores a 0.")

    # 1. Bolívares brutos obtenidos por vender el efectivo
    bs_brutos_recibidos = monto_usd_fisico * tasa_venta_fisico_bs

    # 2. Costo bancario en Venezuela (Pago Móvil interbancario = 0.30%, mismo banco = 0.0%)
    costo_comision_banco_bs = bs_brutos_recibidos * (comision_bancaria_pct / 100.0)
    bs_netos_disponibles = max(0.0, bs_brutos_recibidos - costo_comision_banco_bs)

    # 3. USDT obtenidos en Binance P2P (como taker la comisión suele ser 0%)
    usdt_obtenidos = bs_netos_disponibles / tasa_compra_usdt_p2p

    # 4. Resultados netos
    ganancia_neta_usdt = usdt_obtenidos - monto_usd_fisico - comision_adicional_usd
    ganancia_neta_bs = ganancia_neta_usdt * tasa_compra_usdt_p2p
    roi_pct = (ganancia_neta_usdt / monto_usd_fisico) * 100.0

    # 5. Diferenciales
    diferencia_tasas_bs = tasa_venta_fisico_bs - tasa_compra_usdt_p2p
    diferencia_tasas_pct = (diferencia_tasas_bs / tasa_compra_usdt_p2p) * 100.0

    # 6. Punto de equilibrio (Breakeven)
    factor_banco = 1.0 - (comision_bancaria_pct / 100.0)
    if factor_banco > 0:
        tasa_fisico_equilibrio = tasa_compra_usdt_p2p / factor_banco
    else:
        tasa_fisico_equilibrio = tasa_compra_usdt_p2p

    diferencia_minima_equilibrio_bs = tasa_fisico_equilibrio - tasa_compra_usdt_p2p

    return {
        "monto_usd_fisico": monto_usd_fisico,
        "tasa_venta_fisico_bs": tasa_venta_fisico_bs,
        "tasa_compra_usdt_p2p": tasa_compra_usdt_p2p,
        "bs_brutos_recibidos": round(bs_brutos_recibidos, 2),
        "costo_comision_banco_bs": round(costo_comision_banco_bs, 2),
        "bs_netos_disponibles": round(bs_netos_disponibles, 2),
        "usdt_obtenidos": round(usdt_obtenidos, 4),
        "ganancia_neta_usdt": round(ganancia_neta_usdt, 4),
        "ganancia_neta_bs": round(ganancia_neta_bs, 2),
        "roi_pct": round(roi_pct, 2),
        "diferencia_tasas_bs": round(diferencia_tasas_bs, 2),
        "diferencia_tasas_pct": round(diferencia_tasas_pct, 2),
        "tasa_fisico_equilibrio": round(tasa_fisico_equilibrio, 2),
        "diferencia_minima_equilibrio_bs": round(diferencia_minima_equilibrio_bs, 2),
        "es_rentable": ganancia_neta_usdt > 0.0001,
        "comision_bancaria_pct": comision_bancaria_pct,
    }


def recomendar_precios_venta_fisico(tasa_p2p: float, comision_bancaria_pct: float = 0.30) -> List[Dict]:
    """
    Calcula los precios recomendados de venta de billetes físicos
    según la tasa de compra USDT en Binance P2P.
    """
    factor = 1.0 - (comision_bancaria_pct / 100.0)
    be = tasa_p2p / factor if factor > 0 else tasa_p2p

    niveles = [
        {"etiqueta": "Equilibrio (Break-even)", "target_roi": 0.0, "spread_add": be - tasa_p2p, "color": "gray"},
        {"etiqueta": "Mínimo Aceptable (+4% ROI)", "target_roi": 4.0, "spread_add": 45.0, "color": "blue"},
        {"etiqueta": "Óptimo Competitivo (+8.5% ROI)", "target_roi": 8.5, "spread_add": 95.0, "color": "green"},
        {"etiqueta": "Premium / Tu Meta (+11.5% ROI)", "target_roi": 11.5, "spread_add": 123.60, "color": "gold"},
        {"etiqueta": "Máximo Agresivo (+14% ROI)", "target_roi": 14.0, "spread_add": 150.0, "color": "purple"},
    ]

    sugerencias = []
    for n in niveles:
        if n["target_roi"] == 0.0:
            precio = round(be, 2)
            spread = round(precio - tasa_p2p, 2)
        else:
            # precio que genera ese ROI exacto considerando comision
            # ROI = (precio * factor / tasa_p2p - 1) * 100
            # precio = (1 + ROI/100) * tasa_p2p / factor
            precio = round(((1.0 + n["target_roi"] / 100.0) * tasa_p2p) / factor, 2)
            spread = round(precio - tasa_p2p, 2)

        sugerencias.append({
            "estrategia": n["etiqueta"],
            "precio_venta_sugerido_bs": precio,
            "diferencial_bs": spread,
            "roi_esperado_pct": n["target_roi"],
        })

    return sugerencias


def planificar_meta_mensual(
    meta_usd_mes: float,
    capital_lote_usd: float,
    tasa_fisico: float,
    tasa_p2p: float,
    comision_bancaria_pct: float = 0.30,
) -> Dict:
    """
    Determina cuántas veces al mes debes realizar la operación para alcanzar
    un objetivo de ingresos mensuales (ej. $150 o $250 USD netos).
    """
    res = calcular_arbitraje_fisico_a_usdt(
        monto_usd_fisico=capital_lote_usd,
        tasa_venta_fisico_bs=tasa_fisico,
        tasa_compra_usdt_p2p=tasa_p2p,
        comision_bancaria_pct=comision_bancaria_pct,
    )

    ganancia_por_vuelta = res["ganancia_neta_usdt"]
    if ganancia_por_vuelta <= 0:
        return {
            "status": "no_rentable",
            "mensaje": "Con estas tasas la operación no deja ganancias. Revisa el diferencial.",
        }

    vueltas_requeridas = math.ceil(meta_usd_mes / ganancia_por_vuelta)
    ganancia_total_proyectada = round(vueltas_requeridas * ganancia_por_vuelta, 2)
    ganancia_total_bs_proyectada = round(ganancia_total_proyectada * tasa_p2p, 2)

    # Estimacion de frecuencia y seguridad bancaria
    dias_del_mes = 30
    dias_entre_operaciones = round(dias_del_mes / vueltas_requeridas, 1)

    if vueltas_requeridas <= 4:
        evaluacion_riesgo = "🟢 RIESGO BANCARIO MUY BAJO (Excelente para SUDEBAN: 1 operación por semana o cada 10-15 días)"
    elif vueltas_requeridas <= 8:
        evaluacion_riesgo = "🟡 RIESGO BANCARIO MODERADO (2 operaciones por semana; requiere rotar o alternar cuentas bancarias)"
    else:
        evaluacion_riesgo = "🔴 RIESGO BANCARIO ELEVADO (Más de 2 operaciones por semana; alto riesgo de auditoría por AML)"

    return {
        "status": "ok",
        "meta_usd_mes": meta_usd_mes,
        "capital_lote_usd": capital_lote_usd,
        "ganancia_por_vuelta_usdt": round(ganancia_por_vuelta, 2),
        "vueltas_requeridas_mes": vueltas_requeridas,
        "dias_entre_operaciones": dias_entre_operaciones,
        "ganancia_total_proyectada_usdt": ganancia_total_proyectada,
        "ganancia_total_proyectada_bs": ganancia_total_bs_proyectada,
        "evaluacion_riesgo_bancario": evaluacion_riesgo,
    }


def generar_tabla_sensibilidad_diferencial(
    tasa_compra_usdt_p2p: float,
    monto_usd_fisico: float = 100.0,
    diferenciales_test: List[float] = None,
    comision_bancaria_pct: float = 0.3,
) -> pd.DataFrame:
    """
    Genera una tabla de sensibilidad variando la diferencia en Bs
    entre la venta del dólar físico y la compra de USDT.
    """
    if diferenciales_test is None:
        diferenciales_test = [-20.0, -5.0, 0.0, 5.0, 20.0, 50.0, 70.0, 100.0, 123.6, 150.0, 200.0]

    filas = []
    for diff in diferenciales_test:
        tasa_fisico = tasa_compra_usdt_p2p + diff
        if tasa_fisico <= 0:
            continue
        res = calcular_arbitraje_fisico_a_usdt(
            monto_usd_fisico=monto_usd_fisico,
            tasa_venta_fisico_bs=tasa_fisico,
            tasa_compra_usdt_p2p=tasa_compra_usdt_p2p,
            comision_bancaria_pct=comision_bancaria_pct,
        )
        filas.append({
            "Diferencia (Bs)": diff,
            "Tasa Físico (Bs/USD)": res["tasa_venta_fisico_bs"],
            "Tasa P2P (Bs/USDT)": res["tasa_compra_usdt_p2p"],
            "Bs Netos": res["bs_netos_disponibles"],
            "USDT Obtenido": res["usdt_obtenidos"],
            "Ganancia USDT": res["ganancia_neta_usdt"],
            "Ganancia Bs": res["ganancia_neta_bs"],
            "ROI (%)": res["roi_pct"],
            "Estado": "✅ Ganancia" if res["es_rentable"] else ("⚖️ Empate" if abs(res["ganancia_neta_usdt"]) < 0.01 else "❌ Pérdida"),
        })

    return pd.DataFrame(filas)


def generar_matriz_capital_vs_diferencial(
    tasa_compra_usdt_p2p: float,
    capitales: List[float] = None,
    diferenciales: List[float] = None,
    comision_bancaria_pct: float = 0.3,
) -> pd.DataFrame:
    """
    Genera una matriz comparativa cruzando montos de capital en USD ($50 a $2,000)
    contra distintos diferenciales en Bs.
    """
    if capitales is None:
        capitales = [300.0, 500.0, 800.0, 1000.0, 1500.0, 2000.0]
    if diferenciales is None:
        diferenciales = [20.0, 50.0, 70.0, 100.0, 123.6, 150.0, 200.0]

    datos = {}
    for cap in capitales:
        col_label = f"${cap:,.0f} USD"
        valores_col = []
        for diff in diferenciales:
            tasa_fisico = tasa_compra_usdt_p2p + diff
            res = calcular_arbitraje_fisico_a_usdt(
                monto_usd_fisico=cap,
                tasa_venta_fisico_bs=tasa_fisico,
                tasa_compra_usdt_p2p=tasa_compra_usdt_p2p,
                comision_bancaria_pct=comision_bancaria_pct,
            )
            valores_col.append(res["ganancia_neta_usdt"])
        datos[col_label] = valores_col

    df_matriz = pd.DataFrame(datos, index=[f"+{d:,.1f} Bs" if d > 0 else f"{d:,.1f} Bs" for d in diferenciales])
    df_matriz.index.name = "Diferencial (Bs)"
    return df_matriz
