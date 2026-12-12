"""Ejecuta todos los notebooks de principio a fin, en orden, y guarda las salidas en el mismo archivo.

Uso (desde la raíz del proyecto):  python scripts/run_all.py
"""
import pathlib
import sys
import time
import nbformat
from nbclient import NotebookClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
ORDER = ["semana2_circuito_juguete.ipynb", "semana3_replicacion.ipynb", "semana4_ruido_iones.ipynb"]

for name in ORDER:
    path = ROOT / "notebooks" / name
    t = time.time()
    book = nbformat.read(path, as_version=4)
    NotebookClient(book, timeout=3600, kernel_name="python3", resources={"metadata": {"path": str(path.parent)}}).execute()
    nbformat.write(book, path)
    print(f"OK  {name}  ({time.time() - t:.0f} s)", flush=True)
print("Todos los notebooks corrieron sin errores.")
sys.exit(0)
