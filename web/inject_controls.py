"""Afegeix els controls tàctils (`touch_controls.html`) a l'`index.html` que genera pygbag.

Ús: `python web/inject_controls.py build/web/index.html`
"""
import sys
from pathlib import Path

MARKER = "touch-controls"


def inject(index_path):
    index = Path(index_path)
    html = index.read_text(encoding="utf-8")
    if MARKER in html:
        return  # ja posats: no es dupliquen
    snippet = (Path(__file__).parent / "touch_controls.html").read_text(encoding="utf-8")
    if "</body>" not in html:
        raise SystemExit(f"{index}: no hi ha </body>; la plantilla de pygbag ha canviat?")
    index.write_text(html.replace("</body>", snippet + "\n</body>", 1), encoding="utf-8")


if __name__ == "__main__":
    inject(sys.argv[1])
