"""Rasterise an SVG (or HTML) with headless Chrome.

render.py svg <in.svg> <out.png> <width> <height> [bg]
render.py html <in.html> <out.png> <width> <height>
"""
import os
import subprocess
import sys
import tempfile

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def shoot(html_path, out, w, h):
    out = os.path.abspath(out)
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--default-background-color=00000000",
                        "--user-data-dir=" + prof,
                        "--window-size=%d,%d" % (w, h), "--screenshot=" + out,
                        "file:///" + os.path.abspath(html_path).replace("\\", "/")],
                       check=True, capture_output=True, timeout=120)


def svg_to_png(svg, out, w, h, bg="transparent", radius="0"):
    svg = os.path.abspath(svg)
    html = out + ".html"
    with open(html, "w", encoding="utf-8") as f:
        f.write('<!doctype html><html><head><style>html,body{margin:0;padding:0;background:%s;}'
                'img{display:block;width:%dpx;height:%dpx;border-radius:%s;}</style></head><body>'
                '<img src="file:///%s"></body></html>' % (bg, w, h, radius, svg.replace("\\", "/")))
    shoot(html, out, w, h)
    os.remove(html)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "svg":
        svg_to_png(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]),
                   sys.argv[6] if len(sys.argv) > 6 else "transparent")
    else:
        shoot(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
