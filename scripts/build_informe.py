"""Convierte informe/informe.md en informe/informe.pdf.

Pasos: Markdown -> HTML, LaTeX ($...$ y $$...$$) -> MathML, y Edge/Chrome sin
ventana imprime el HTML a PDF. Necesita `pip install markdown latex2mathml`
y Microsoft Edge o Google Chrome instalados.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown
from latex2mathml.converter import convert

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "informe" / "informe.md"
HTML = ROOT / "informe" / "informe.html"
PDF = ROOT / "informe" / "informe.pdf"

CSS = """
@page { size: A4; margin: 2cm 2.1cm; }
body { font-family: 'Cambria', 'Georgia', serif; font-size: 10.5pt; line-height: 1.42; color: #111; }
h1 { font-size: 17pt; line-height: 1.2; margin: 0 0 6pt; text-align: center; }
h2 { font-size: 13pt; margin: 14pt 0 4pt; border-bottom: 1px solid #999; padding-bottom: 2pt; }
h3 { font-size: 11pt; margin: 10pt 0 3pt; page-break-after: avoid; }
h2 { page-break-after: avoid; }
p { margin: 0 0 6pt; text-align: justify; }
ul, ol { margin: 0 0 6pt; padding-left: 18pt; }
li { margin-bottom: 2pt; }
table { border-collapse: collapse; margin: 6pt auto 10pt; font-size: 9.5pt; page-break-inside: avoid; }
th, td { border-bottom: 1px solid #bbb; padding: 2.5pt 7pt; text-align: left; }
th { border-bottom: 1.5px solid #111; border-top: 1.5px solid #111; }
code { font-family: Consolas, monospace; font-size: 9pt; }
figure { margin: 8pt 0 10pt; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; max-height: 8.2cm; }
figcaption { font-size: 9pt; color: #333; text-align: justify; margin-top: 3pt; }
math { font-size: 1.05em; }
math[display="block"] { margin: 6pt 0; }
.meta { text-align: center; }
"""


def render_math(text: str):
    """Saca las fórmulas antes de Markdown (para que no toque _ ni *)."""
    store = []

    def keep(latex, block):
        latex = re.sub(r"\{\\rm\s+([^}]*)\}", r"\\mathrm{\1}", latex)
        latex = latex.replace(r"\big(", "(").replace(r"\big)", ")")
        store.append(convert(latex.strip(), display="block" if block else "inline"))
        return f"MATHTOKEN{len(store) - 1}END"

    text = re.sub(r"\$\$(.+?)\$\$", lambda m: keep(m.group(1), True), text, flags=re.S)
    text = re.sub(r"(?<!\\)\$(.+?)(?<!\\)\$", lambda m: keep(m.group(1), False), text)
    return text, store


def main():
    text = SRC.read_text(encoding="utf-8")
    text, store = render_math(text)
    text = re.sub(r"(?m)^  - ", "    - ", text)  # Markdown de Python pide 4 espacios en listas anidadas
    body = markdown.markdown(text, extensions=["tables"])
    # figuras: <p><img alt="Figura N. ..."></p> -> <figure> con pie
    body = re.sub(r'<p><img alt="([^"]*)" src="([^"]*)" ?/?></p>',
                  lambda m: f'<figure><img src="{m.group(2)}" alt="{re.sub(r"MATHTOKEN[0-9]+END", "", m.group(1))}">'
                            f'<figcaption>{m.group(1)}</figcaption></figure>',
                  body)
    for i, mml in enumerate(store):
        body = body.replace(f"MATHTOKEN{i}END", mml)
    body = body.replace("<p><strong>Mateo", '<p class="meta"><strong>Mateo', 1)
    HTML.write_text(f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Informe</title>'
                    f"<style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")

    candidates = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  shutil.which("chromium") or "", shutil.which("google-chrome") or ""]
    browser = next((c for c in candidates if c and Path(c).exists()), None)
    if browser is None:
        sys.exit(f"No se encontró Edge ni Chrome. El HTML quedó en {HTML}; imprímalo a PDF a mano.")
    subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, timeout=120,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"PDF escrito en {PDF}")


if __name__ == "__main__":
    main()
