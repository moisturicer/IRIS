"""Put the CSS, JS and fonts inside one index.html that opens on its own.

Only needed after editing src/. Fonts come from the frontend's node_modules:
    python prototypes/unilink-ui/build.py <path to node_modules>
"""
import base64
import sys
from pathlib import Path

here = Path(__file__).parent
modules = Path(sys.argv[1] if len(sys.argv) > 1 else here.parents[1] / "frontend" / "node_modules")
FONTS = [
    ("Inter Variable", "100 900", "@fontsource-variable/inter/files/inter-latin-wght-normal.woff2"),
    ("EB Garamond", "600", "@fontsource/eb-garamond/files/eb-garamond-latin-600-normal.woff2"),
]
faces = "".join(
    f'@font-face{{font-family:"{name}";font-weight:{weight};font-display:swap;'
    f'src:url(data:font/woff2;base64,{base64.b64encode((modules / path).read_bytes()).decode()}) format("woff2")}}\n'
    for name, weight, path in FONTS
)
read = lambda name: (here / "src" / name).read_text(encoding="utf-8")
html = (
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width,initial-scale=1">\n<link rel="icon" href="data:,">\n'
    f"<title>UniLink prototype</title>\n<style>\n{faces}{read('app.css')}</style>\n</head>\n<body>\n"
    '<nav id="proto" class="proto" aria-label="Prototype screens"></nav><div id="app"></div>\n'
    f"<script>\n{read('data.js')}{read('app.js')}</script>\n</body>\n</html>\n"
)
(here / "index.html").write_text(html, encoding="utf-8", newline="\n")
print("index.html", len(html) // 1024, "KB")
