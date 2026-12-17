"""
tests/test_streamlit_syntax.py
Prueba rapida de sintaxis y arbol de ejecucion de app.py sin bloqueo de sockets de sandbox.
"""

import ast
import unittest
from pathlib import Path


class TestStreamlitSyntax(unittest.TestCase):

    def test_streamlit_code_is_valid_python(self):
        root_dir = Path(__file__).parent.parent
        app_path = root_dir / "app.py"
        self.assertTrue(app_path.exists(), "app.py debe existir")

        with open(app_path, "r", encoding="utf-8") as f:
            code = f.read()

        parsed = ast.parse(code, filename="app.py")
        self.assertIsNotNone(parsed, "El código de app.py debe parsear correctamente")

    def test_streamlit_required_functions_exist(self):
        import app
        self.assertTrue(hasattr(app, "obtener_datos_p2p"))


if __name__ == "__main__":
    unittest.main()
