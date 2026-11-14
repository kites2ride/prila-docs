"""Prila brand generator: builds vector masters (pure paths, no fonts) for the
wordmarks, swoosh mark, lockups and app icons.

Usage: python gen.py <out_dir> <poppins_font_dir>
"""
import math
import os
import sys

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

OUT = sys.argv[1]
FONTS = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

INK = "#0E0E12"      # near-black ink for light backgrounds
PAPER = "#FFFFFF"
BG_DARK = "#0B0B12"  # = PrilaColors.dark.background

# ---------------------------------------------------------------- helpers
W = 16.0   # stroke weight (units); baseline y=100, x-height top y=40
H = W / 2
SLANT = -12.0  # degrees (shapely skew: tops lean right)
BX = 1.1       # bowls slightly wider than tall


def stroke(points, cap="flat"):
    return LineString(points).buffer(H, cap_style=cap, join_style="round", quad_segs=24)


def ring(cx, cy, r_center, xs=1.0):
    g = Point(cx, cy).buffer(r_center + H, quad_segs=48).difference(
        Point(cx, cy).buffer(r_center - H, quad_segs=48))
    return affinity.scale(g, xs, 1.0, origin=(cx, cy)) if xs != 1.0 else g


def quad(p0, c, p1, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, c, p1 = map(np.array, (p0, c, p1))
    return [tuple(v) for v in ((1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p1)]


def cubic(p0, c1, c2, p1, n=40):
    t = np.linspace(0, 1, n)[:, None]
    p0, c1, c2, p1 = map(np.array, (p0, c1, c2, p1))
    return [tuple(v) for v in ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1
                               + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p1)]


def soften(g, r=2.0):
    """Round convex corners (morphological opening) like the reference terminals."""
    return g.buffer(-r, join_style="round", quad_segs=16).buffer(r, join_style="round", quad_segs=16)


def italic(g):
    return affinity.skew(g, xs=SLANT, origin=(0, 100))


def ring_path(coords):
    pts = list(coords)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    s = "M%.2f %.2f" % pts[0]
    s += "".join("L%.2f %.2f" % p for p in pts[1:])
    return s + "Z"


def geom_path(g):
    polys = [g] if isinstance(g, Polygon) else list(getattr(g, "geoms", []))
    out = []
    for p in polys:
        if p.is_empty or not isinstance(p, Polygon):
            continue
        out.append(ring_path(p.exterior.coords))
        out.extend(ring_path(i.coords) for i in p.interiors)
    return "".join(out)


def tx(g, s, dx, dy):
    return affinity.translate(affinity.scale(g, s, s, origin=(0, 0)), dx, dy)


# ------------------------------------------------------------- font text
def text_geom(text, font_file, size, tracking=0.0, skew_deg=0.0):
    """Outline text with fontTools -> shapely geometry (y-down, baseline at 0)."""
    font = TTFont(font_file)
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    sc = size / upm
    x = 0.0
    shapes = []
    hmtx = font["hmtx"]
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None:
            continue
        pen = RecordingPen()
        gs[gname].draw(pen)
        contours, cur, last = [], [], None
        for op, args in pen.value:
            if op == "moveTo":
                cur = [args[0]]; last = args[0]
            elif op == "lineTo":
                cur.append(args[0]); last = args[0]
            elif op == "qCurveTo":
                ctrl, end = list(args[:-1]), args[-1]
                for i, c in enumerate(ctrl):
                    e = ((c[0] + ctrl[i + 1][0]) / 2, (c[1] + ctrl[i + 1][1]) / 2) if i < len(ctrl) - 1 else end
                    cur.extend(quad(last, c, e, 10)[1:]); last = e
            elif op == "curveTo":
                c1, c2, e = args
                cur.extend(cubic(last, c1, c2, e, 14)[1:]); last = e
            elif op in ("closePath", "endPath"):
                if len(cur) > 2:
                    contours.append(cur)
                cur = []
        g = None
        for c in contours:
            p = Polygon(c).buffer(0)
            g = p if g is None else g.symmetric_difference(p)
        if g is not None:
            shapes.append(affinity.translate(g, x, 0))
        x += hmtx[gname][0] + tracking * upm
    geom = affinity.scale(unary_union(shapes), sc, -sc, origin=(0, 0))  # y-down
    if skew_deg:
        geom = affinity.skew(geom, xs=skew_deg, origin=(0, 0))
    return geom


def lin(id_, x1, y1, x2, y2, stops):
    s = "".join('<stop offset="%.3f" stop-color="%s"%s/>' % (
        o, c[0] if isinstance(c, tuple) else c,
        (' stop-opacity="%s"' % c[1]) if isinstance(c, tuple) else "") for o, c in stops)
    return ('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%.2f" y1="%.2f" '
            'x2="%.2f" y2="%.2f">%s</linearGradient>' % (id_, x1, y1, x2, y2, s))


def svg_doc(vb, body, defs="", label="Prila"):
    x, y, w, h = vb
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%.2f %.2f %.2f %.2f" '
            'width="%.0f" height="%.0f" role="img" aria-label="%s">'
            '<title>%s</title><defs>%s</defs>%s</svg>\n' % (x, y, w, h, w * 4, h * 4, label, label, defs, body))


def bounds_of(*gs):
    return unary_union(gs).bounds


def write(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", name, len(content), "bytes")


# ------------------------------------------------------- italic wordmark
def italic_letters():
    p = unary_union([stroke([(8, 126), (8, 70)]), ring(8 + 22 * BX, 70, 22, BX)])
    r = stroke([(81, 100), (81, 66)] + quad((81, 66), (81, 48), (99, 48))[1:] + [(111, 48)])
    i_stem = stroke([(124, 100), (124, 40)])
    i_dot = Point(124, 21).buffer(9.5, quad_segs=32)
    l = stroke([(152, 14), (152, 82)] + quad((152, 82), (152, 92), (162, 92))[1:] + [(167, 92)])
    acx = 171 + 30 * BX
    a = unary_union([ring(acx, 70, 22, BX), stroke([(acx + 22 * BX, 40), (acx + 22 * BX, 100)])])
    L = {k: italic(soften(v)) for k, v in
         dict(p=p, r=r, i_stem=i_stem, i_dot=i_dot, l=l, a=a).items()}
    tw = 1.7
    T = unary_union([LineString([(250, 24), (256.5, 24)]).buffer(tw / 2, cap_style="flat"),
                     LineString([(253.25, 24), (253.25, 31.5)]).buffer(tw / 2, cap_style="flat")])
    M = LineString([(258.5, 31.5), (258.5, 24), (261.6, 28.8), (264.7, 24), (264.7, 31.5)]).buffer(
        tw / 2, cap_style="flat", join_style="mitre")
    L["tm"] = unary_union([T, M])
    return L


P_GRAD = [  # along p: descender (warm) -> bowl top-right (cool)
    (0.00, "#FF4A10"), (0.17, "#FF9800"), (0.30, "#FFBE00"), (0.45, "#FF3D8A"),
    (0.58, "#E81CC8"), (0.72, "#8B2CF5"), (0.86, "#2F5BFF"), (1.00, "#00C8FF")]
I_GRAD = [(0.0, "#FFC400"), (0.3, "#FF8A00"), (0.6, "#FF2D95"), (1.0, "#8B2CF5")]
DOT_GRAD = [(0.0, "#00D2FF"), (1.0, "#2F7BFF")]

L = italic_letters()
rila = unary_union([L["r"], L["i_stem"], L["i_dot"], L["l"], L["a"]])
minx, miny, maxx, maxy = bounds_of(L["p"], rila, L["tm"])
PAD = 4
VB = (minx - PAD, miny - PAD, maxx - minx + 2 * PAD, maxy - miny + 2 * PAD)
pb = L["p"].bounds
p_grad = lin("pG", pb[0] + 2, pb[3] - 2, pb[2] - 10, pb[1] + 2, P_GRAD)


def wordmark(ink, light_shade):
    defs = p_grad
    body = '<path fill="url(#pG)" d="%s"/>' % geom_path(L["p"])
    if light_shade:
        # Reference (light version): the bowl's lower-right melts into the ink colour.
        bowl = L["p"].intersection(italic(box(28, 0, 90, 140)))
        bb = bowl.bounds
        defs += lin("pS", bb[0] + 2, bb[1] + 6, bb[2], bb[3],
                    [(0.0, (ink, 0)), (0.42, (ink, 0.1)), (0.75, (ink, 0.75)), (1.0, (ink, 0.97))])
        body += '<path fill="url(#pS)" d="%s"/>' % geom_path(bowl)
    body += '<path fill="%s" d="%s"/>' % (ink, geom_path(rila))
    body += '<path fill="%s" d="%s"/>' % (ink, geom_path(L["tm"]))
    return svg_doc(VB, body, defs)


write("prila-wordmark-light.svg", wordmark(INK, True))
write("prila-wordmark-dark.svg", wordmark(PAPER, False))
mono = geom_path(unary_union([L["p"], rila, L["tm"]]))
write("prila-wordmark-mono-ink.svg", svg_doc(VB, '<path fill="%s" d="%s"/>' % (INK, mono)))
write("prila-wordmark-mono-white.svg", svg_doc(VB, '<path fill="%s" d="%s"/>' % (PAPER, mono)))

# ------------------------------------------------------------- tagline
TAG_FONT = os.path.join(FONTS, "Poppins-SemiBold.ttf")
tag = text_geom("The People’s Ride", TAG_FONT, 15.5, tracking=0.11, skew_deg=-10)
tb = tag.bounds
# span: right of the p descender -> right edge of the a (reference layout)
span_l = L["p"].intersection(box(-100, 118, 400, 124)).bounds[2] + 7
span_r = L["a"].bounds[2]
tag = affinity.translate(tag, (span_l + span_r) / 2 - (tb[0] + tb[2]) / 2, 125)
tb = tag.bounds
LINE_GAP, LINE_H = 8, 2.2
LINE_LEN = (tb[0] - LINE_GAP) - span_l


def tag_lines():
    yc = tb[1] + (tb[3] - tb[1]) * 0.56
    lx2, rx1 = tb[0] - LINE_GAP, tb[2] + LINE_GAP
    left = Polygon([(lx2 - LINE_LEN, yc), (lx2 - LINE_LEN + 3, yc - LINE_H / 2),
                    (lx2, yc - LINE_H / 2), (lx2, yc + LINE_H / 2), (lx2 - LINE_LEN + 3, yc + LINE_H / 2)])
    right = Polygon([(rx1, yc - LINE_H / 2), (rx1 + LINE_LEN - 3, yc - LINE_H / 2), (rx1 + LINE_LEN, yc),
                     (rx1 + LINE_LEN - 3, yc + LINE_H / 2), (rx1, yc + LINE_H / 2)])
    return left, right, yc


def lockup(i_variant, ink="#FFFFFF"):
    left, right, yc = tag_lines()
    lb, rb = left.bounds, right.bounds
    all_b = bounds_of(L["p"], rila, L["tm"], tag, left, right)
    vb = (all_b[0] - 6, all_b[1] - 6, all_b[2] - all_b[0] + 12, all_b[3] - all_b[1] + 12)
    defs = lin("tL", lb[0], yc, lb[2], yc, [(0, "#FFB000"), (0.6, "#FF2D95"), (1, "#E01CD0")])
    defs += lin("tR", rb[0], yc, rb[2], yc, [(0, "#8B2CF5"), (0.5, "#3B5BFF"), (1, "#00D2FF")])
    if i_variant:
        ib, db = L["i_stem"].bounds, L["i_dot"].bounds
        defs += lin("iG", ib[0], ib[3], ib[0] + 3, ib[1], I_GRAD)
        defs += lin("dG", db[0], db[3], db[2], db[1], DOT_GRAD)
        body = '<path fill="%s" d="%s"/>' % (ink, geom_path(unary_union([L["p"], L["r"], L["l"], L["a"]])))
        body += '<path fill="url(#iG)" d="%s"/>' % geom_path(L["i_stem"])
        body += '<path fill="url(#dG)" d="%s"/>' % geom_path(L["i_dot"])
    else:
        defs += p_grad
        body = '<path fill="url(#pG)" d="%s"/>' % geom_path(L["p"])
        body += '<path fill="%s" d="%s"/>' % (ink, geom_path(rila))
    body += '<path fill="%s" d="%s"/>' % (ink, geom_path(L["tm"]))
    body += '<path fill="%s" d="%s"/>' % (ink, geom_path(tag))
    body += '<path fill="url(#tL)" d="%s"/>' % geom_path(left)
    body += '<path fill="url(#tR)" d="%s"/>' % geom_path(right)
    return svg_doc(vb, body, defs, "Prila — The People’s Ride")


write("prila-lockup-dark.svg", lockup(False))
write("prila-lockup-light.svg", lockup(False, INK))
write("prila-lockup-i-dark.svg", lockup(True))


# ----------------------------------------- upright multicolour wordmark
def upright_multicolor():
    p = soften(unary_union([stroke([(8, 126), (8, 70)]), ring(30, 70, 22)]))
    r = soften(stroke([(77, 100), (77, 68)] + quad((77, 68), (77, 48), (97, 48))[1:] + [(104, 48)]))
    i_stem = soften(stroke([(122, 100), (122, 42)]))
    i_dot = Point(122, 21).buffer(10, quad_segs=32)
    l = soften(stroke([(150, 10), (150, 80)] + quad((150, 80), (150, 92), (162, 92))[1:] + [(178, 92)]))
    a = soften(unary_union([ring(193, 70, 22), stroke([(215, 48), (215, 100)])]))
    parts = [("p", p, [(0, "#4E9A0E"), (1, "#C9E60A")], "v"),
             ("r", r, [(0, "#7A2CF5"), (1, "#FF1493")], "v"),
             ("i", i_stem, [(0, "#0A3FD8"), (1, "#0A84FF")], "v"),
             ("d", i_dot, [(0, "#0A84FF"), (1, "#16A6FF")], "v"),
             ("l", l, [(0, "#FF5A00"), (1, "#FFB300")], "v"),
             ("a", a, [(0, "#5B1CFF"), (0.6, "#9B1CF0"), (1, "#FF1493")], "h")]
    defs, body = "", ""
    shadow = l.intersection(a.buffer(5)).difference(a)
    for key, g, stops, d in parts:
        b = g.bounds
        defs += lin("m" + key, b[0], b[3], b[0], b[1], stops) if d == "v" else \
            lin("m" + key, b[0], b[1], b[2], b[3], stops)
    for key, g, _, _ in parts:
        body += '<path fill="url(#m%s)" d="%s"/>' % (key, geom_path(g))
        if key == "l" and not shadow.is_empty:
            body += '<path fill="#000" fill-opacity="0.28" d="%s"/>' % geom_path(shadow)
    b = unary_union([g for _, g, _, _ in parts]).bounds
    vb = (b[0] - 4, b[1] - 4, b[2] - b[0] + 8, b[3] - b[1] + 8)
    return svg_doc(vb, body, defs)


write("prila-wordmark-multicolor.svg", upright_multicolor())


# ------------------------------------------------------------- swoosh mark
# 1000-unit design space; each blade = outer edge + inner edge (cubic
# beziers) meeting at sharp tips, plus a darker inner "face" band for depth.
def path_pts(segs):
    pts = []
    for s in segs:
        c = cubic(*s, n=48)
        pts.extend(c if not pts else c[1:])
    return pts


def blade(outer, inner):
    return Polygon(path_pts(outer) + path_pts(inner)[1:]).buffer(0)


def rev(segs):
    return [(s[3], s[2], s[1], s[0]) for s in reversed(segs)]


def face(outer, inner, t):
    ri = rev(inner)
    mid = [tuple(tuple(a[k] + (b[k] - a[k]) * t for k in range(2)) for a, b in zip(si, so))
           for si, so in zip(ri, outer)]
    return Polygon(path_pts(mid) + path_pts(inner)[1:]).buffer(0)


G_O = [((300, 565), (335, 400), (520, 200), (705, 168)),
       ((705, 168), (835, 146), (930, 212), (942, 322))]
G_I = [((942, 322), (898, 268), (812, 246), (700, 270)),
       ((700, 270), (548, 302), (385, 425), (300, 565))]
B_O = [((598, 400), (420, 450), (262, 560), (256, 690)),
       ((256, 690), (250, 810), (430, 822), (672, 702))]
B_I = [((672, 702), (520, 744), (420, 738), (408, 655)),
       ((408, 655), (396, 566), (476, 470), (598, 400))]
K_O = [((745, 368), (890, 390), (990, 498), (972, 612)),
       ((972, 612), (952, 735), (770, 842), (505, 844))]
K_I = [((505, 844), (688, 776), (800, 702), (822, 612)),
       ((822, 612), (842, 520), (812, 428), (745, 368))]
GREEN, BLUE, PINK = blade(G_O, G_I), blade(B_O, B_I), blade(K_O, K_I)
GREEN_F, BLUE_F, PINK_F = face(G_O, G_I, 0.42), face(B_O, B_I, 0.36), face(K_O, K_I, 0.36)

BLADES = [
    ("g", GREEN, [(0, "#7BDB12"), (0.55, "#A6F01A"), (1, "#D4FF3A")]),
    ("gf", GREEN_F, [(0, "#0E7A12"), (1, "#3DAA14")]),
    ("b", BLUE, [(0, "#3434FF"), (0.45, "#1683FF"), (1, "#10DAFF")]),
    ("bf", BLUE_F, [(0, "#2A1FD0"), (0.6, "#1248E8"), (1, "#1A7BFF")]),
    ("k", PINK, [(0, "#C514C9"), (0.4, "#FF2E9C"), (1, "#FF3BE0")]),
    ("kf", PINK_F, [(0, "#FF8A3A"), (0.5, "#F0287E"), (1, "#A40E9E")]),
]
BLADE_VEC = {
    "g": ((600, 330), (720, 160)),
    "gf": ((420, 420), (900, 280)),
    "b": ((560, 780), (280, 520)),
    "bf": ((560, 730), (520, 420)),
    "k": ((520, 850), (930, 430)),
    "kf": ((600, 790), (790, 400)),
}
MARK_B = unary_union([GREEN, BLUE, PINK]).bounds


def mark_body(prefix="", s=1.0, dx=0.0, dy=0.0):
    defs, body = "", ""
    for key, g, stops in BLADES:
        (x1, y1), (x2, y2) = BLADE_VEC[key]
        defs += lin(prefix + key, x1 * s + dx, y1 * s + dy, x2 * s + dx, y2 * s + dy, stops)
        body += '<path fill="url(#%s%s)" d="%s"/>' % (prefix, key, geom_path(tx(g, s, dx, dy)))
    return defs, body


def mark_fit(box_size, margin):
    bw, bh = MARK_B[2] - MARK_B[0], MARK_B[3] - MARK_B[1]
    s = (box_size - 2 * margin) / max(bw, bh)
    dx = (box_size - bw * s) / 2 - MARK_B[0] * s
    dy = (box_size - bh * s) / 2 - MARK_B[1] * s
    return s, dx, dy


s, dx, dy = mark_fit(512, 8)
d, b = mark_body("", s, dx, dy)
write("prila-mark.svg", svg_doc((0, 0, 512, 512), b, d))


def app_icon(rounded):
    s, dx, dy = mark_fit(1024, 170)
    d, b = mark_body("", s, dx, dy + 6)
    rx = 224 if rounded else 0
    bg = '<rect width="1024" height="1024" rx="%d" fill="%s"/>' % (rx, BG_DARK)
    d += ('<radialGradient id="fl" cx="512" cy="905" r="300" gradientUnits="userSpaceOnUse" '
          'gradientTransform="translate(0 905) scale(1 0.12) translate(0 -905)">'
          '<stop offset="0" stop-color="#7A3CFF" stop-opacity="0.55"/>'
          '<stop offset="0.5" stop-color="#FF2D95" stop-opacity="0.18"/>'
          '<stop offset="1" stop-color="#FF2D95" stop-opacity="0"/></radialGradient>')
    floor = '<rect x="150" y="860" width="724" height="90" fill="url(#fl)"/>'
    return svg_doc((0, 0, 1024, 1024), bg + floor + b, d)


write("prila-app-icon.svg", app_icon(True))
write("prila-app-icon-square.svg", app_icon(False))

# ----------------------------------------------------------- pilot icon
CONIC = [  # angle (deg, clockwise from 12 o'clock), colour
    (0, "#FFD000"), (40, "#FF8A00"), (80, "#FF2D2D"), (110, "#FF1FA0"),
    (140, "#B01CFF"), (160, "#2E6BFF"), (180, "#7A2CFF"), (215, "#B01CFF"),
    (245, "#FF1FA0"), (275, "#FF7A00"), (305, "#FFD000"), (330, "#5BE81A"), (360, "#FFD000")]


def hex2rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def conic_color(deg):
    deg %= 360
    for (a0, c0), (a1, c1) in zip(CONIC, CONIC[1:]):
        if a0 <= deg <= a1:
            t = (deg - a0) / (a1 - a0)
            r0, r1 = hex2rgb(c0), hex2rgb(c1)
            return "#%02X%02X%02X" % tuple(round(r0[i] + (r1[i] - r0[i]) * t) for i in range(3))
    return CONIC[-1][1]


FRAME_OUTER = box(58, 58, 966, 966).buffer(-150).buffer(150, quad_segs=32)
FRAME_W = 13


def conic_frame(cx=512, cy=512, segments=240):
    frame = FRAME_OUTER.difference(FRAME_OUTER.buffer(-FRAME_W, quad_segs=32))
    paths, R, step = [], 2048, 360.0 / segments
    for k in range(segments):
        a0, a1 = math.radians(k * step - 0.6), math.radians((k + 1) * step + 0.6)
        wedge = Polygon([(cx, cy), (cx + R * math.sin(a0), cy - R * math.cos(a0)),
                         (cx + R * math.sin(a1), cy - R * math.cos(a1))])
        piece = frame.intersection(wedge)
        if not piece.is_empty:
            paths.append('<path fill="%s" d="%s"/>' % (conic_color(k * step + step / 2), geom_path(piece)))
    return "".join(paths)


def pilot_word(size, cx, cy):
    word = text_geom("PILOT", os.path.join(FONTS, "Poppins-Bold.ttf"), size, tracking=0.24, skew_deg=-10)
    wb = word.bounds
    # tracking adds trailing space after T: centre on ink bounds
    return affinity.translate(word, cx - (wb[0] + wb[2]) / 2, cy - (wb[1] + wb[3]) / 2)


def wings(wb, scale=1.0):
    cy = (wb[1] + wb[3]) / 2
    bars = []
    for ln, off in [(92, -24), (74, 0), (56, 24)]:
        ln, off = ln * scale, off * scale
        y0, y1 = cy + off - 6 * scale, cy + off + 6 * scale
        sk = 4 * scale
        rx = wb[0] - 24 * scale
        lx = wb[2] + 24 * scale
        bars += [Polygon([(rx - ln + sk, y0), (rx + sk, y0), (rx, y1), (rx - ln, y1)]),
                 Polygon([(lx + sk, y0), (lx + ln + sk, y0), (lx + ln, y1), (lx, y1)])]
    return unary_union(bars)


def pilot_icon():
    defs = ('<filter id="glow" x="-10%" y="-10%" width="120%" height="120%">'
            '<feGaussianBlur stdDeviation="14"/></filter>')
    body = '<rect width="1024" height="1024" fill="#000000"/>'
    frame_svg = conic_frame()
    body += '<g filter="url(#glow)" opacity="0.9">%s</g>' % frame_svg + frame_svg
    s, dx, dy = mark_fit(1024, 215)
    d, b = mark_body("", s, dx, dy - 96)
    defs += d
    body += b
    # PILOT pill: dome sitting in the bottom of the frame, clipped by it
    interior = FRAME_OUTER.buffer(-FRAME_W - 5, quad_segs=32)
    dome = box(84, 744, 940, 1100).buffer(-130).buffer(130, quad_segs=32)
    pill = interior.intersection(dome)
    pb_ = pill.bounds
    defs += lin("pl", 0, pb_[1], 0, pb_[3], [(0, "#B81CF0"), (0.35, "#7A1CF5"), (1, "#2A0E7A")])
    defs += lin("ple", pb_[0], 0, pb_[2], 0,
                [(0, ("#FFFFFF", 0)), (0.5, ("#FF8AE8", 0.85)), (1, ("#FFFFFF", 0))])
    body += '<path fill="url(#pl)" d="%s"/>' % geom_path(pill)
    rim = pill.difference(affinity.translate(pill, 0, 4)).intersection(box(0, 0, 1024, pb_[1] + 40))
    body += '<path fill="url(#ple)" d="%s"/>' % geom_path(rim)
    word = pilot_word(92, 512, pb_[1] + 78)
    body += '<path fill="#FFFFFF" d="%s"/>' % geom_path(word)
    w = wings(word.bounds)
    bb = w.bounds
    defs += lin("wg", 0, bb[1], 0, bb[3], [(0, "#FFE04A"), (1, "#FF8A00")])
    body += '<path fill="url(#wg)" d="%s"/>' % geom_path(w)
    return svg_doc((0, 0, 1024, 1024), body, defs, "Prila Pilot")


write("prila-pilot-icon.svg", pilot_icon())


def pilot_badge():
    """Stand-alone 'PILOT' pill for lockups (splash, headers)."""
    pw, ph = 560, 132
    word = pilot_word(70, pw / 2, ph / 2)
    w = wings(word.bounds, 0.72)
    pill = box(0, 0, pw, ph).buffer(-ph / 2 + 0.01).buffer(ph / 2 - 0.01, quad_segs=32)
    defs = lin("pl", 0, 0, 0, ph, [(0, "#B81CF0"), (0.4, "#7A1CF5"), (1, "#3A10A8")])
    bb = w.bounds
    defs += lin("wg", 0, bb[1], 0, bb[3], [(0, "#FFE04A"), (1, "#FF8A00")])
    body = '<path fill="url(#pl)" d="%s"/>' % geom_path(pill)
    body += '<path fill="#FFFFFF" d="%s"/>' % geom_path(word)
    body += '<path fill="url(#wg)" d="%s"/>' % geom_path(w)
    return svg_doc((0, 0, pw, ph), body, defs, "Pilot")


write("prila-pilot-badge.svg", pilot_badge())


def adaptive_fg(pilot):
    if not pilot:
        s, dx, dy = mark_fit(1024, 270)
        defs, body = mark_body("", s, dx, dy)
    else:
        s, dx, dy = mark_fit(1024, 335)
        defs, body = mark_body("", s, dx, dy - 72)
        pw, ph = 430, 104
        px, py = 512 - pw / 2, 628
        pill = box(px, py, px + pw, py + ph).buffer(-ph / 2 + 0.01).buffer(ph / 2 - 0.01, quad_segs=32)
        defs += lin("pl", 0, py, 0, py + ph, [(0, "#B81CF0"), (0.4, "#7A1CF5"), (1, "#3A10A8")])
        body += '<path fill="url(#pl)" d="%s"/>' % geom_path(pill)
        word = pilot_word(56, 512, py + ph / 2)
        body += '<path fill="#FFFFFF" d="%s"/>' % geom_path(word)
    return svg_doc((0, 0, 1024, 1024), body, defs)


write("adaptive-fg-customer.svg", adaptive_fg(False))
write("adaptive-fg-pilot.svg", adaptive_fg(True))
print("done")
