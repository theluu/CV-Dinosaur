"""Các hàm vẽ cairo giống Canvas 2D của trình duyệt (màu, đường cong, elip, gradient, chữ)."""
import math
import platform
import re

import cairo

TAU = math.pi * 2
FONT = {"Darwin": "Avenir Next", "Windows": "Segoe UI"}.get(platform.system(), "DejaVu Sans")


def rgb(col, a=None):
    """'#rrggbb' | 'rgba(r,g,b,a)' | (r,g,b[,a]) 0..1  ->  (r,g,b,a) 0..1"""
    if isinstance(col, tuple):
        r = col if len(col) == 4 else (*col, 1.0)
    elif col.startswith("#"):
        h = col[1:]
        r = (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, 1.0)
    else:
        v = [float(x) for x in re.findall(r"[\d.]+", col)]
        r = (v[0] / 255, v[1] / 255, v[2] / 255, v[3] if len(v) > 3 else 1.0)
    return r if a is None else (r[0], r[1], r[2], a)


def mix(c1, c2, t):
    a, b = rgb(c1), rgb(c2)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def src(c, col, a=None):
    if isinstance(col, cairo.Pattern):
        c.set_source(col)
    else:
        c.set_source_rgba(*rgb(col, a))


def fill(c, col, a=None, preserve=False):
    src(c, col, a)
    c.fill_preserve() if preserve else c.fill()


def stroke(c, col, width=1.0, a=None, cap=cairo.LINE_CAP_ROUND):
    src(c, col, a)
    c.set_line_width(width)
    c.set_line_cap(cap)
    c.stroke()


def quad(c, cx, cy, x, y):
    x0, y0 = c.get_current_point()
    c.curve_to(x0 + 2 / 3 * (cx - x0), y0 + 2 / 3 * (cy - y0), x + 2 / 3 * (cx - x), y + 2 / 3 * (cy - y), x, y)


def ellipse(c, cx, cy, rx, ry, rot=0.0, a0=0.0, a1=TAU):
    c.save()
    c.translate(cx, cy)
    c.rotate(rot)
    c.scale(max(abs(rx), 1e-3), max(abs(ry), 1e-3))
    c.new_sub_path()
    c.arc(0, 0, 1, a0, a1)
    c.restore()


def circle(c, x, y, r):
    c.new_sub_path()
    c.arc(x, y, max(r, 1e-3), 0, TAU)


def poly(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()


def line(c, x1, y1, x2, y2):
    c.move_to(x1, y1)
    c.line_to(x2, y2)


def round_rect(c, x, y, w, h, r):
    tl, tr, br, bl = (r, r, r, r) if not isinstance(r, (list, tuple)) else r
    m = min(w, h) / 2
    tl, tr, br, bl = (min(v, m) for v in (tl, tr, br, bl))
    c.new_sub_path()
    c.arc(x + w - tr, y + tr, tr, -math.pi / 2, 0)
    c.arc(x + w - br, y + h - br, br, 0, math.pi / 2)
    c.arc(x + bl, y + h - bl, bl, math.pi / 2, math.pi)
    c.arc(x + tl, y + tl, tl, math.pi, 3 * math.pi / 2)
    c.close_path()


def _stops(g, stops):
    n = len(stops)
    for i, s in enumerate(stops):
        # mỗi điểm dừng là một màu (chia đều) hoặc cặp (vị trí, màu)
        pos, col = s if isinstance(s, tuple) and len(s) == 2 else (i / max(1, n - 1), s)
        g.add_color_stop_rgba(pos, *rgb(col))
    return g


def lin(x0, y0, x1, y1, stops):
    return _stops(cairo.LinearGradient(x0, y0, x1, y1), stops)


def vgrad(y0, y1, stops):
    return lin(0, y0, 0, y1, stops)


def rad(x0, y0, r0, x1, y1, r1, stops):
    return _stops(cairo.RadialGradient(x0, y0, r0, x1, y1, r1), stops)


def surface(w, h, scale=1.0):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, int(math.ceil(w * scale))), max(1, int(math.ceil(h * scale))))
    c = cairo.Context(s)
    c.scale(scale, scale)
    return s, c


def blit(c, surf, x, y, scale=1.0, alpha=1.0):
    c.save()
    c.translate(x, y)
    if scale != 1.0:
        c.scale(1 / scale, 1 / scale)
    c.set_source_surface(surf, 0, 0)
    c.paint_with_alpha(alpha) if alpha < 1 else c.paint()
    c.restore()


def font(c, size, bold=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def text_width(c, s, size, bold=True):
    font(c, size, bold)
    return c.text_extents(s).x_advance


def text(c, s, x, y, size=16, col="#ffffff", align="left", bold=True, shadow=False, a=None):
    font(c, size, bold)
    w = c.text_extents(s).x_advance
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    if shadow:
        c.move_to(x + 1.5, y + 2)
        src(c, (0, 0, 0, 0.35 * (1 if a is None else a)))
        c.show_text(s)
    c.move_to(x, y)
    src(c, col, a)
    c.show_text(s)
    return w
