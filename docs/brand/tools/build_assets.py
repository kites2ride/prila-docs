"""Render the SVG masters into every platform asset Prila ships.

Usage: python build_assets.py <svg_dir> <workspace_root>
"""
import json
import os
import re
import shutil
import sys
import tempfile

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import svg_to_png  # noqa: E402

SVG = os.path.abspath(sys.argv[1])
ROOT = os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="prila-brand-")
_cache = {}


def aspect(name):
    vb = re.search(r'viewBox="([^"]+)"', open(os.path.join(SVG, name), encoding="utf-8").read()).group(1)
    _, _, w, h = map(float, vb.split())
    return w / h


def master(name, height, radius="0"):
    """High-res RGBA render of an SVG master (cached)."""
    key = (name, height, radius)
    if key not in _cache:
        w = round(height * aspect(name))
        out = os.path.join(TMP, "%s-%d-%s.png" % (name, height, radius.replace("%", "p")))
        svg_to_png(os.path.join(SVG, name), out, w, height, radius=radius)
        _cache[key] = Image.open(out).convert("RGBA")
    return _cache[key]


def save(img, path, size=None, rgb=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if size:
        img = img.resize(size, Image.LANCZOS)
    if rgb:  # iOS app icons must not contain alpha
        bg = Image.new("RGB", img.size, (11, 11, 18))
        bg.paste(img, mask=img.split()[3])
        img = bg
    img.save(path, optimize=True)


def scaled(name, base_h, dest_dir, file_name, hi=None):
    """Flutter resolution-aware variants: 1x, 2.0x/, 3.0x/."""
    m = master(name, hi or base_h * 4)
    for f, sub in ((1, ""), (2, "2.0x"), (3, "3.0x")):
        h = base_h * f
        w = round(h * aspect(name))
        save(m, os.path.join(dest_dir, sub, file_name), (w, h))


def flutter_app(app, pilot):
    base = os.path.join(ROOT, app)
    brand = os.path.join(base, "assets", "brand")
    # wipe old brand assets (JPG references + placeholder SVGs)
    if os.path.isdir(brand):
        shutil.rmtree(brand)
    scaled("prila-wordmark-light.svg", 48, brand, "prila-wordmark-light.png")
    scaled("prila-wordmark-dark.svg", 48, brand, "prila-wordmark-dark.png")
    scaled("prila-lockup-dark.svg", 96, brand, "prila-lockup-dark.png")
    scaled("prila-mark.svg", 128, brand, "prila-mark.png", hi=1024)
    if pilot:
        scaled("prila-pilot-badge.svg", 32, brand, "prila-pilot-badge.png", hi=264)

    # ---- Android launcher (legacy + adaptive) and launch image
    res = os.path.join(base, "android", "app", "src", "main", "res")
    icon_svg = "prila-pilot-icon.svg" if pilot else "prila-app-icon.svg"
    legacy = master(icon_svg, 1024, radius="22.5%" if pilot else "0")
    fg = master("adaptive-fg-pilot.svg" if pilot else "adaptive-fg-customer.svg", 1024)
    mark = master("prila-mark.svg", 1024)
    for dpi, f in (("mdpi", 1), ("hdpi", 1.5), ("xhdpi", 2), ("xxhdpi", 3), ("xxxhdpi", 4)):
        save(legacy, os.path.join(res, "mipmap-" + dpi, "ic_launcher.png"), (round(48 * f),) * 2)
        save(fg, os.path.join(res, "mipmap-" + dpi, "ic_launcher_foreground.png"), (round(108 * f),) * 2)
        save(mark, os.path.join(res, "drawable-" + dpi, "launch_mark.png"), (round(120 * f),) * 2)

    # ---- iOS AppIcon + LaunchImage
    ios = os.path.join(base, "ios", "Runner", "Assets.xcassets")
    square = master("prila-pilot-icon.svg" if pilot else "prila-app-icon-square.svg", 1024)
    contents = json.load(open(os.path.join(ios, "AppIcon.appiconset", "Contents.json"), encoding="utf-8"))
    for im in contents["images"]:
        if "filename" not in im:
            continue
        pt = float(im["size"].split("x")[0])
        sc = int(im["scale"].rstrip("x"))
        px = round(pt * sc)
        save(square, os.path.join(ios, "AppIcon.appiconset", im["filename"]), (px, px), rgb=True)
    for f, n in ((1, "LaunchImage.png"), (2, "LaunchImage@2x.png"), (3, "LaunchImage@3x.png")):
        save(mark, os.path.join(ios, "LaunchImage.imageset", n), (120 * f, 120 * f))
    print("built", app)


def admin():
    pub = os.path.join(ROOT, "prila-admin", "public")
    brand = os.path.join(pub, "brand")
    if os.path.isdir(brand):
        shutil.rmtree(brand)
    os.makedirs(brand)
    for n in ("prila-wordmark-light.svg", "prila-wordmark-dark.svg", "prila-mark.svg",
              "prila-app-icon.svg", "prila-lockup-light.svg"):
        shutil.copy(os.path.join(SVG, n), os.path.join(brand, n))
    icon = master("prila-app-icon.svg", 1024)
    save(icon, os.path.join(pub, "favicon-32.png"), (32, 32))
    save(master("prila-app-icon-square.svg", 1024), os.path.join(pub, "apple-touch-icon.png"), (180, 180), rgb=True)
    print("built admin")


def docs():
    d = os.path.join(ROOT, "docs", "brand")
    ref = os.path.join(d, "reference")
    os.makedirs(ref, exist_ok=True)
    for n in os.listdir(d):
        p = os.path.join(d, n)
        if n.endswith(".jpg"):
            shutil.move(p, os.path.join(ref, n))
        elif n.endswith(".svg"):
            os.remove(p)
    svg_out = os.path.join(d, "svg")
    if os.path.isdir(svg_out):
        shutil.rmtree(svg_out)
    shutil.copytree(SVG, svg_out)
    png = os.path.join(d, "png")
    os.makedirs(png, exist_ok=True)
    for n in sorted(os.listdir(SVG)):
        if n.startswith("adaptive-"):
            continue
        h = 1024 if aspect(n) <= 1.01 else 512
        save(master(n, h), os.path.join(png, n.replace(".svg", ".png")))
    print("built docs")


flutter_app("prila-customer-app", pilot=False)
flutter_app("prila-pilot-app", pilot=True)
admin()
docs()
shutil.rmtree(TMP, ignore_errors=True)
