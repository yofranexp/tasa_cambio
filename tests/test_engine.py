"""
tests/test_engine.py
Pruebas unitarias para validar las funciones financieras,
el servicio P2P y la persistencia en CSV.
"""

import unittest
from pathlib import Path
import sys

# Agregar ruta base
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.arbitrage_engine import (
    calcular_arbitraje_fisico_a_usdt,
    generar_tabla_sensibilidad_diferencial,
    generar_matriz_capital_vs_diferencial,
)
from core.p2p_service import consultar_tasas_p2p
from core.data_manager import (
    registrar_operacion_divisa,
    obtener_historial_operaciones,
    balance_general_divisas,
    limpiar_historial,
    DIVISAS_CSV,
)


class TestArbitrageEngine(unittest.TestCase):

    def test_arbitraje_rentable_diferencial_150(self):
        # Escenario: 100 USD en físico, P2P en 545 Bs/USDT, Físico vendido a 695 Bs/USD (+150 Bs)
        res = calcular_arbitraje_fisico_a_usdt(
            monto_usd_fisico=100.0,
            tasa_venta_fisico_bs=695.0,
            tasa_compra_usdt_p2p=545.0,
            comision_bancaria_pct=0.30,
        )

        self.assertTrue(res["es_rentable"])
        self.assertEqual(res["bs_brutos_recibidos"], 69500.0)
        self.assertEqual(res["costo_comision_banco_bs"], 208.5)
        self.assertEqual(res["bs_netos_disponibles"], 69291.5)
        
        # USDT = 69291.5 / 545 = 127.1404
        self.assertAlmostEqual(res["usdt_obtenidos"], 127.1404, places=2)
        self.assertAlmostEqual(res["ganancia_neta_usdt"], 27.1404, places=2)
        self.assertGreater(res["roi_pct"], 27.0)
        self.assertEqual(res["diferencia_tasas_bs"], 150.0)

    def test_arbitraje_breakeven(self):
        # Caso exacto de punto de equilibrio con 0% de comision bancaria
        res = calcular_arbitraje_fisico_a_usdt(
            monto_usd_fisico=100.0,
            tasa_venta_fisico_bs=500.0,
            tasa_compra_usdt_p2p=500.0,
            comision_bancaria_pct=0.0,
        )
        self.assertAlmostEqual(res["ganancia_neta_usdt"], 0.0, places=4)
        self.assertAlmostEqual(res["tasa_fisico_equilibrio"], 500.0, places=4)
        self.assertAlmostEqual(res["diferencia_minima_equilibrio_bs"], 0.0, places=4)

    def test_arbitraje_perdida(self):
        # Escenario donde se vende el físico por debajo del P2P
        res = calcular_arbitraje_fisico_a_usdt(
            monto_usd_fisico=100.0,
            tasa_venta_fisico_bs=500.0,
            tasa_compra_usdt_p2p=550.0,
            comision_bancaria_pct=0.30,
        )
        self.assertFalse(res["es_rentable"])
        self.assertLess(res["ganancia_neta_usdt"], 0.0)

    def test_tabla_sensibilidad(self):
        df_sens = generar_tabla_sensibilidad_diferencial(
            tasa_compra_usdt_p2p=500.0,
            monto_usd_fisico=100.0,
            diferenciales_test=[-50, 0, 50, 150],
            comision_bancaria_pct=0.3,
        )
        self.assertEqual(len(df_sens), 4)
        self.assertIn("Ganancia USDT", df_sens.columns)
        self.assertIn("ROI (%)", df_sens.columns)

    def test_matriz_capital(self):
        df_matriz = generar_matriz_capital_vs_diferencial(
            tasa_compra_usdt_p2p=500.0,
            capitales=[50.0, 100.0],
            diferenciales=[50.0, 150.0],
            comision_bancaria_pct=0.3,
        )
        self.assertEqual(df_matriz.shape, (2, 2))


import tempfile
import core.data_manager as dm

class TestDataManager(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.orig_csv = dm.DIVISAS_CSV
        dm.DIVISAS_CSV = Path(self.tmp_dir.name) / "test_divisas.csv"

    def tearDown(self):
        dm.DIVISAS_CSV = self.orig_csv
        self.tmp_dir.cleanup()

    def test_registro_y_balance(self):
        # 1. Registrar venta de físico
        registrar_operacion_divisa("Venta USD Físico", tasa_bs=695.0, monto=100.0, metodo="PagoMovil", nota="Test Venta")
        # 2. Registrar compra USDT
        registrar_operacion_divisa("Compra USDT", tasa_bs=545.0, monto=127.14, metodo="PagoMovil", nota="Test Compra", ganancia_usdt=27.14)

        df = obtener_historial_operaciones()
        self.assertEqual(len(df), 2)

        bal = balance_general_divisas()
        self.assertEqual(bal["status"], "ok")
        self.assertEqual(bal["total_operaciones"], 2)
        self.assertEqual(bal["USD_Comprados"], 127.14)
        self.assertEqual(bal["USDT_Vendidos"], 100.0)


class TestP2PService(unittest.TestCase):

    def test_consultar_tasas_fallback(self):
        # Debe retornar datos válidos incluso si no hay conexión a internet
        res = consultar_tasas_p2p(trade_type="BUY", pay_method="PagoMovil", rows=5, timeout=2)
        self.assertTrue(res["success"])
        self.assertGreater(len(res["anuncios"]), 0)
        self.assertGreater(res["mejor_tasa"], 0)
        self.assertIn("anuncios", res)


if __name__ == "__main__":
    unittest.main()
