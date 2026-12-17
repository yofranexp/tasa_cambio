"""
scripts/optimal_lot_analysis.py
Analisis cuantitativo de valores optimos de capital ($500, $800, $1000, $1500)
y diferenciales de tasa frente a la cotizacion en vivo de Binance P2P (1076.40 Bs/USDT).
"""

import json
from pathlib import Path
import sys

# Agregar raiz al sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.arbitrage_engine import calcular_arbitraje_fisico_a_usdt


def analizar_lotes_y_diferenciales():
    tasa_p2p = 1076.40
    capitales = [300.0, 500.0, 800.0, 1000.0, 1500.0, 2000.0]
    diferenciales = [
        {"nombre": "Mínimo Breakeven", "diff": 3.24},
        {"nombre": "Margen Mínimo Aceptable", "diff": 35.0},
        {"nombre": "Margen Moderado", "diff": 70.0},
        {"nombre": "Margen Óptimo Competitivo", "diff": 100.0},
        {"nombre": "Caso Actual Usuario", "diff": 123.60},
        {"nombre": "Margen Objetivo Alto", "diff": 150.0},
        {"nombre": "Margen Extraordinario", "diff": 200.0},
    ]

    matriz_resultados = []

    for cap in capitales:
        for d in diferenciales:
            diff = d["diff"]
            tasa_fisico = tasa_p2p + diff

            # Calculo con Pago Movil (0.3% comision)
            res_pm = calcular_arbitraje_fisico_a_usdt(
                monto_usd_fisico=cap,
                tasa_venta_fisico_bs=tasa_fisico,
                tasa_compra_usdt_p2p=tasa_p2p,
                comision_bancaria_pct=0.30,
            )

            # Calculo con Mismo Banco (0.0% comision)
            res_mb = calcular_arbitraje_fisico_a_usdt(
                monto_usd_fisico=cap,
                tasa_venta_fisico_bs=tasa_fisico,
                tasa_compra_usdt_p2p=tasa_p2p,
                comision_bancaria_pct=0.00,
            )

            matriz_resultados.append({
                "capital_usd": cap,
                "diferencial_nombre": d["nombre"],
                "diferencial_bs": diff,
                "tasa_fisico": tasa_fisico,
                "tasa_p2p": tasa_p2p,
                "bs_brutos": res_pm["bs_brutos_recibidos"],
                # Pago Movil
                "usdt_neto_pm": res_pm["ganancia_neta_usdt"],
                "bs_neto_pm": res_pm["ganancia_neta_bs"],
                "roi_pm": res_pm["roi_pct"],
                # Mismo Banco
                "usdt_neto_mb": res_mb["ganancia_neta_usdt"],
                "bs_neto_mb": res_mb["ganancia_neta_bs"],
                "roi_mb": res_mb["roi_pct"],
            })

    output_path = Path("data/analisis_lotes_optimos.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(matriz_resultados, f, indent=2, ensure_ascii=False)

    print("Cálculo de lotes óptimos guardado exitosamente en data/analisis_lotes_optimos.json")
    return matriz_resultados


if __name__ == "__main__":
    analizar_lotes_y_diferenciales()
