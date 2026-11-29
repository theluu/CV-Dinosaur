"""Khủng long T-Rex vẽ bằng cairo: chân có khớp, đuôi đung đưa, hàm há theo miệng người chơi."""
import math

from gfx import TAU, circle, ellipse, fill, lin, line, poly, quad, stroke

SKINS = [
    dict(id="rex", name="Rex", body="#4caf50", dark="#2e7d32", belly="#d4ecb4", pattern="spots", acc=None),
    dict(id="blaze", name="Blaze", body="#ef6c3a", dark="#a8381a", belly="#ffd9b0", pattern="stripes", acc="sunglasses"),
    dict(id="frost", name="Frost", body="#5aa9e6", dark="#2c6aa3", belly="#e6f3ff", pattern="spots", acc="scarf"),
    dict(id="ninja", name="Ninja", body="#454d5c", dark="#1f242d", belly="#9aa3b5", pattern="none", acc="headband"),
    dict(id="goldie", name="Goldie", body="#f2b632", dark="#b07a14", belly="#fff3c9", pattern="spots", acc="crown"),
    dict(id="rosie", name="Rosie", body="#e77fae", dark="#ad4a7b", belly="#ffe3ef", pattern="stripes", acc="bow"),
    dict(id="bob", name="Bob", body="#9b7b62", dark="#5e4633", belly="#ecd9c4", pattern="stripes", acc="cap"),
]


def skin_by_id(sid):
    return next((s for s in SKINS if s["id"] == sid), SKINS[0])


def _leg(c, hx, hy, a1, a2, col):
    L1 = L2 = 13
    kx, ky = hx + math.sin(a1) * L1, hy + math.cos(a1) * L1
    ax, ay = kx + math.sin(a2) * L2, ky + math.cos(a2) * L2
    ellipse(c, (hx + kx) / 2, (hy + ky) / 2, 7, L1 / 2 + 4, -a1); fill(c, col)
    line(c, kx, ky, ax, ay); stroke(c, col, 5.5)
    line(c, ax - 3, ay, ax + 7, ay); stroke(c, col, 4)
    line(c, ax + 7, ay, ax + 10, ay + 1); stroke(c, "#f5f0e0", 1.5)


def _body_path(c, ts):
    c.new_path()
    c.move_to(-50, -36 + ts)
    quad(c, -28, -46, -6, -45)
    c.curve_to(6, -47, 10, -51, 12, -56)
    c.line_to(22, -52)
    c.curve_to(21, -44, 22, -34, 17, -24)
    c.curve_to(12, -14, -6, -13, -13, -20)
    quad(c, -28, -29, -50, -33 + ts)
    c.close_path()


def _skull_path(c):
    c.new_path()
    c.move_to(9, -56); c.curve_to(9, -66, 20, -70, 30, -68); c.line_to(38, -65)
    quad(c, 43, -63, 42, -57); c.line_to(41, -54); c.line_to(16, -51.5); c.close_path()


def _transform(c, x, gy, o):
    c.translate(x, gy)
    if o.get("scale"):
        c.scale(o["scale"], o["scale"])
    sq = o.get("squash", 1.0)
    if o.get("duck"):
        c.scale(1.15, 0.64)
    else:
        c.scale(1 / math.sqrt(sq), sq)


def draw_dino(c, x, gy, o):
    """o: skin, phase, air, duck, mouth (0..1), dead, squash, t, blink, scale"""
    s, ph, t = o["skin"], o.get("phase", 0.0), o.get("t", 0.0)
    m = max(0.0, min(1.0, o.get("mouth", 0.0)))
    air, dead = o.get("air", False), o.get("dead", False)
    c.save()
    _transform(c, x, gy, o)
    run = not air and not dead
    bob = -abs(math.sin(ph)) * 2.4 if run else 0
    hip_y = -24 + bob
    if dead:
        n1, n2, f1, f2 = 0.3, 0.1, -0.2, -0.3
    elif air:
        n1, n2, f1, f2 = 0.6, -0.5, 0.15, -0.8
    else:
        n1 = 0.62 * math.sin(ph); n2 = n1 - 0.15 - 0.85 * max(0, math.cos(ph))
        f1 = 0.62 * math.sin(ph + math.pi); f2 = f1 - 0.15 - 0.85 * max(0, math.cos(ph + math.pi))
    _leg(c, -1, hip_y, f1, f2, s["dark"])

    c.translate(0, bob)
    ts = math.sin(t * 3 + ph * 0.25) * 3 + (-3 if air else 0)
    _body_path(c, ts)
    fill(c, lin(0, -56, 0, -14, [s["body"], s["dark"]]), preserve=True)
    c.save(); c.clip()
    ellipse(c, 10, -26, 10, 12, -0.3); fill(c, s["belly"])
    if s["pattern"] == "spots":
        for sx, sy, rx, ry in ((-6, -42, 4, 2.4), (3, -44, 3, 2), (-20, -40, 3, 1.8), (-33, -38, 2.4, 1.5), (8, -48, 2.2, 1.6)):
            ellipse(c, sx, sy, rx, ry)
        fill(c, (0, 0, 0, 0.22))
    elif s["pattern"] == "stripes":
        for sx in (-34, -24, -14, -4, 6):
            line(c, sx, -48, sx - 3, -36)
        stroke(c, (0, 0, 0, 0.22), 2.5)
    ellipse(c, -8, -43, 14, 2.5, -0.05); fill(c, (1, 1, 1, 0.18))
    c.restore()
    _body_path(c, ts); stroke(c, (0, 0, 0, 0.35), 1.1)

    arm = -0.4 if air else math.sin(ph) * 0.3
    c.move_to(15, -36); c.line_to(21, -31 + arm * 4); c.line_to(25, -34 + arm * 4); stroke(c, s["dark"], 3.5)

    if s["acc"] == "scarf":
        ellipse(c, 16, -49, 7, 4, -0.5); fill(c, "#e53935")
        c.move_to(12, -48); quad(c, 2, -46 + math.sin(t * 10) * 3, -8, -44 + math.sin(t * 12) * 4)
        c.line_to(-6, -40); quad(c, 2, -42, 12, -44); fill(c, "#e53935")

    # hàm dưới xoay quanh khớp (16,-52)
    ang = m * 0.6 + (0.35 if dead else 0)
    hx, hy = 16, -52
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(px, py):
        return hx + (px - hx) * ca - (py - hy) * sa, hy + (px - hx) * sa + (py - hy) * ca
    if ang > 0.04:
        x1, y1 = rot(38, -50); x2, y2 = rot(18, -48)
        poly(c, [(hx, hy), (40, -54), (x1, y1), (x2, y2)]); fill(c, "#6b1a24")
        tx, ty = rot(30, -51)
        ellipse(c, (tx + 22) / 2, (ty - 51) / 2 + 1, 6, 2, ang / 2); fill(c, "#e07a8a")
    c.save()
    c.translate(hx, hy); c.rotate(ang); c.translate(-hx, -hy)
    c.move_to(14, -53); c.line_to(39, -54); quad(c, 41, -49, 36, -47.5); c.line_to(18, -46); quad(c, 13, -47, 14, -53)
    fill(c, s["dark"])
    ellipse(c, 26, -47.6, 9, 1.4); fill(c, s["belly"])
    if ang > 0.04:
        tx = 22.0
        while tx <= 36:
            poly(c, [(tx, -53.5), (tx + 1.5, -56.5), (tx + 3, -53.5)]); tx += 4.5
        fill(c, "#fffbea")
    c.restore()
    _skull_path(c)
    fill(c, lin(0, -70, 0, -51, [s["body"], s["dark"]]), preserve=True)
    stroke(c, (0, 0, 0, 0.35), 1)
    if ang > 0.04:
        tx = 22.0
        while tx <= 38:
            poly(c, [(tx, -54), (tx + 1.5, -50.5), (tx + 3, -54)]); tx += 4.5
        fill(c, "#fffbea")
    ellipse(c, 26, -66, 9, 1.8, 0.1); fill(c, (1, 1, 1, 0.22))
    ellipse(c, 39, -63, 1.4, 0.9); fill(c, (0, 0, 0, 0.5))
    if dead:
        line(c, 23, -64, 29, -58); line(c, 29, -64, 23, -58); stroke(c, "#1b1b1b", 2)
    elif o.get("blink"):
        line(c, 23, -61, 30, -61); stroke(c, "#1b1b1b", 1.6)
    else:
        ellipse(c, 26.5, -61, 3.6, 3.3); fill(c, "#ffffff")
        circle(c, 27.6, -61, 2); fill(c, "#1b1b1b")
        circle(c, 28.3, -61.8, 0.7); fill(c, "#ffffff")
    c.move_to(22, -65); quad(c, 27, -67, 31, -65); stroke(c, (0, 0, 0, 0.45), 1.6)

    acc = s["acc"]
    if acc == "sunglasses":
        from gfx import round_rect
        round_rect(c, 21, -64, 13, 6, 2.5); fill(c, "#111111")
        line(c, 21, -62, 11, -60); stroke(c, "#111111", 1.5)
        c.rectangle(24, -63, 4, 1.2); fill(c, (1, 1, 1, 0.5))
    elif acc == "headband":
        c.move_to(11, -64); quad(c, 22, -71, 33, -67.5); c.line_to(33, -64.5); quad(c, 22, -68, 11, -61); fill(c, "#e53935")
        c.move_to(11, -63); quad(c, 2, -66 + math.sin(t * 11) * 3, -6, -62 + math.sin(t * 13) * 3)
        c.line_to(-5, -59); quad(c, 2, -61, 11, -61); fill(c, "#e53935")
    elif acc == "crown":
        poly(c, [(17, -67), (17, -77), (21, -72), (24.5, -79), (28, -72), (32, -77), (32, -67)])
        fill(c, lin(0, -80, 0, -67, ["#fff3a0", "#e0a800"]))
        circle(c, 24.5, -70.5, 1.6); fill(c, "#e53935")
    elif acc == "bow":
        poly(c, [(20, -68), (13, -74), (13, -64)]); poly(c, [(20, -68), (27, -74), (27, -64)]); fill(c, "#ff4f9a")
        circle(c, 20, -68.5, 2.4); fill(c, "#d6337a")
    elif acc == "cap":
        ellipse(c, 22, -67, 11, 6, 0, math.pi, TAU); c.rectangle(11, -67.5, 22, 2.5); fill(c, "#1e6fd9")
        ellipse(c, 36, -66.5, 8, 2, 0.1); fill(c, "#1557ad")
        circle(c, 22, -73, 1.4); fill(c, "#ffffff")
    c.restore()

    c.save()
    _transform(c, x, gy, o)
    _leg(c, 3, hip_y, n1, n2, s["body"])
    c.restore()


def dino_boxes(x, gy, duck):
    """hộp va chạm, dễ dãi vài px"""
    if duck:
        return [(x - 14, gy - 29, x + 20, gy - 2), (x + 12, gy - 42, x + 44, gy - 31)]
    return [(x - 11, gy - 45, x + 18, gy - 2), (x + 11, gy - 66, x + 38, gy - 49)]
