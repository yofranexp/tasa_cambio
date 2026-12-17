"""
tests/test_app_compilation.py
Verifica la sintaxis, compilacion del AST y ejecucion de componentes clave de app.py.
"""

import ast
import unittest
from pathlib import Path


class TestAppCompilation(unittest.TestCase):

    def test_app_py_syntax(self):
        app_file = Path(__file__).parent.parent / "app.py"
        self.assertTrue(app_file.exists(), "app.py debe existir")

        with open(app_file, "r", encoding="utf-8") as f:
            code = f.read()

        # Validar arbol sintactico AST sin errores de sintaxis
        tree = ast.parse(code, filename="app.py")
        self.assertIsNotNone(tree)
        print("AST de app.py compilado sin errores.")

    def test_imports_and_core_modules(self):
        import core.arbitrage_engine as engine
        import core.data_manager as dm
        import core.p2p_service as p2p
        import streamlit
        import pandas
        import plotly

        self.assertIsNotNone(engine)
        self.assertIsNotNone(dm)
        self.assertIsNotNone(p2p)
        self.assertIsNotNone(streamlit)
        self.assertIsNotNone(pandas)
        self.assertIsNotNone(plotly)


if __name__ == "__main__":
    unittest.main()
