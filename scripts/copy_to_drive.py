import shutil
from pathlib import Path

src = Path(r"C:\Users\Administrador\OneDrive - Ex-Clé S.A\Documentos\tasa_cambio")
dest = Path(r"C:\Users\Administrador\OneDrive - Ex-Clé S.A\tasa_cambio")

def ignore_patterns(path, names):
    return [n for n in names if n in ["__pycache__", ".git"] or n.endswith((".pyc", ".tmp"))]

if dest.exists():
    shutil.rmtree(dest)

shutil.copytree(src, dest, ignore=ignore_patterns)
print("Copiado con exito a:", dest)
print("Contenido copiado:", [p.name for p in dest.iterdir()])
