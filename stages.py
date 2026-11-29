"""Màn chơi: bầu trời, nền parallax, mặt đất, chướng ngại vật, hạt hiệu ứng (giống bản web)."""
import math
import random

from gfx import (TAU, blit, circle, ellipse, fill, lin, line, mix, poly, quad, rad, rgb, round_rect, src, stroke,
                 surface, vgrad)

W, H, GROUND_Y, TW = 960, 400, 330, 1920
LH = GROUND_Y + 6

STAGES = [
    dict(id="meadow", name="Đồng cỏ", sky=["#4ea6e8", "#9fd4f7", "#e6f6ff"], body="sun", body_color="#fff6c4", body_pos=(760, 78), body_r=30,
         cloud="#ffffff", clouds=7,
         far=dict(kind="mountains", colors=["#7fa3c8", "#a9c3dd"], snow=True, base=236, amp=110, peaky=0.7),
         mid=dict(kind="hills", colors=["#5fa84d", "#86c768"], base=292, amp=26, trees="round", tree_colors=["#2f7d32", "#4f9f3f"], tree_n=26),
         ground=dict(kind="grass", top=["#86cf5f", "#5c9e3c"], soil=["#a47a4a", "#6f4d2c"]),
         haze=(225, 240, 250, 0.55), obstacles=["rock", "stump", "bush", "log"], flyer=["#7d5ba6", "#4e3477"], particles="leaves"),
    dict(id="desert", name="Sa mạc", sky=["#f39a4f", "#fbc97f", "#fff0cf"], body="sun", body_color="#fff2b0", body_pos=(700, 96), body_r=40,
         cloud="#fff3e0", clouds=3,
         far=dict(kind="mesas", colors=["#c96f45", "#e09468"], base=250, amp=90),
         mid=dict(kind="dunes", colors=["#dca464", "#efc583"], base=296, amp=22, trees="cactus", tree_colors=["#5f8a3c", "#4b7330"], tree_n=10),
         ground=dict(kind="sand", top=["#f3d08f", "#e2b26b"], soil=["#e0ae68", "#c48c4b"]),
         haze=(255, 225, 180, 0.5), obstacles=["cactus", "cactus", "cactus", "rock"], flyer=["#a0522d", "#6b3317"], particles="dust"),
    dict(id="jungle", name="Rừng rậm", sky=["#5fb7a0", "#a7dcc4", "#e5f7ec"], body="sun", body_color="#fffbe0", body_pos=(620, 70), body_r=26,
         cloud="#f2fff8", clouds=5,
         far=dict(kind="mountains", colors=["#4f8f7c", "#77ad99"], base=240, amp=120, peaky=0.35),
         mid=dict(kind="hills", colors=["#2e6b3a", "#3f8a48"], base=290, amp=30, trees="palm", tree_colors=["#1f5c2c", "#3d8b3d"], tree_n=22),
         ground=dict(kind="moss", top=["#4f9a3a", "#2f6e26"], soil=["#5a3d26", "#38261a"]),
         haze=(210, 240, 225, 0.5), obstacles=["log", "stump", "bush", "rock"], flyer=["#3b7a8c", "#1e4d5a"], particles="fireflies"),
    dict(id="snow", name="Núi tuyết", sky=["#7fa8d8", "#bcd3ef", "#f1f6ff"], body="sun", body_color="#ffffff", body_pos=(740, 86), body_r=24,
         cloud="#ffffff", clouds=6,
         far=dict(kind="mountains", colors=["#8ea6c4", "#b7c8de"], snow=True, snow_line=0.25, base=236, amp=140, peaky=0.85),
         mid=dict(kind="hills", colors=["#dce8f5", "#f4f8fd"], base=294, amp=24, trees="pine", tree_colors=["#2f5d4a", "#3e7560"], tree_n=30, snow_trees=True),
         ground=dict(kind="snow", top=["#ffffff", "#dfeaf6"], soil=["#c9d9ea", "#9fb5cf"]),
         haze=(240, 246, 255, 0.6), obstacles=["ice", "ice", "rock", "stump"], snow_cap=True, flyer=["#5b6f8c", "#33435a"], particles="snow"),
    dict(id="volcano", name="Núi lửa", sky=["#1c0b16", "#5a1a22", "#c2412d"], body="moon", body_color="#ffb27a", body_pos=(760, 70), body_r=22, stars=True,
         cloud="#4a2a2e", clouds=5,
         far=dict(kind="volcano", colors=["#2d1a1e", "#4a2a2c"], base=250, amp=80, peaky=0.6),
         mid=dict(kind="hills", colors=["#1d1214", "#2e1c1e"], base=296, amp=22, trees="dead", tree_colors=["#120a0b", "#1b1012"], tree_n=12),
         ground=dict(kind="lava", top=["#3a2a2a", "#241a1b"], soil=["#1d1415", "#0e0a0a"]),
         haze=(230, 90, 40, 0.35), obstacles=["lavarock", "lavarock", "obsidian"], flyer=["#2a1a1a", "#120808"], particles="embers", dark=True),
    dict(id="night", name="Đêm sao", sky=["#070d24", "#18285a", "#3c4f8c"], body="moon", body_color="#f4f1e1", body_pos=(740, 80), body_r=26, stars=True,
         cloud="#3a4775", clouds=4,
         far=dict(kind="mountains", colors=["#1d2a52", "#2a3a6a"], base=240, amp=110, peaky=0.6),
         mid=dict(kind="hills", colors=["#14213f", "#1d2d52"], base=292, amp=26, trees="pine", tree_colors=["#0c1630", "#132044"], tree_n=24),
         ground=dict(kind="grass", top=["#2e4a5a", "#1d3340"], soil=["#1b2431", "#10161f"]),
         haze=(80, 100, 170, 0.35), obstacles=["cactus", "rock", "bush", "stump"], flyer=["#0f1730", "#05080f"], particles="fireflies", dark=True),
]
for _s in STAGES:
    _s["haze"] = (_s["haze"][0] / 255, _s["haze"][1] / 255, _s["haze"][2] / 255, _s["haze"][3])


def stage_by_id(sid):
    return next((s for s in STAGES if s["id"] == sid), STAGES[0])


# ------------------------------------------------------------------ dựng nền
def wave(r, base, amp, ns, peaky=0.0):
    comps = [(n, 0.4 + r.random(), r.random() * TAU) for n in ns]
    tot = sum(a for _, a, _ in comps)

    def f(x):
        v = 0.0
        for n, a, p in comps:
            sm = math.sin(TAU * n * x / TW + p)
            pk = 1 - 2 * abs(math.sin(math.pi * n * x / TW + p / 2))
            v += a * ((1 - peaky) * sm + peaky * pk)
        return base - amp * v / tot
    return f


def mesa_fn(r, base, amp):
    step = 4
    n = TW // step
    segs, x = [], 0.0
    while x < TW:
        w = 140 + r.random() * 260
        segs.append([x, w, 0 if r.random() < 0.35 else 0.35 + r.random() * 0.65])
        x += w
    segs[-1][1] = TW - segs[-1][0]
    hs = []
    for i in range(n + 1):
        px = i * step
        k = next((j for j, s in enumerate(segs) if s[0] <= px < s[0] + s[1]), len(segs) - 1)
        s, nx = segs[k], segs[(k + 1) % len(segs)]
        local, edge, h = px - s[0], 36, s[2]
        if local > s[1] - edge:
            h = s[2] + (nx[2] - s[2]) * (local - (s[1] - edge)) / edge
        hs.append(base - amp * h)
    return lambda xx: hs[max(0, min(n, int(round(xx / step))))]


def sil_path(c, f, bottom=LH, step=3):
    c.new_path()
    c.move_to(0, bottom)
    for x in range(0, TW + 1, step):
        c.line_to(x, f(x))
    c.line_to(TW, bottom)
    c.close_path()


def draw_tree(c, kind, x, y, s, cols, snowy=False):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    if kind == "round":
        c.rectangle(-2, -16, 4, 18); fill(c, "#6b4a2b")
        g = rad(-4, -30, 2, 0, -24, 16, [cols[1], cols[0]])
        for dx, dy, rr in ((0, -28, 12), (-8, -22, 9), (8, -22, 9), (0, -36, 8)):
            circle(c, dx, dy, rr)
        fill(c, g)
    elif kind == "pine":
        c.rectangle(-1.5, -8, 3, 10); fill(c, "#4a3423")
        for i in range(3):
            w, top, bot = 13 - i * 3, -18 - i * 9, -6 - i * 9
            poly(c, [(-w, bot), (0, top - 6), (w, bot)]); fill(c, cols[i % 2])
            if snowy:
                c.move_to(-w * 0.45, top + 3); c.line_to(0, top - 6); c.line_to(w * 0.45, top + 3); quad(c, 0, top, -w * 0.45, top + 3)
                fill(c, "#f7fbff")
    elif kind == "palm":
        c.move_to(0, 2); quad(c, 4, -20, -2, -42); stroke(c, "#6a4b2c", 3)
        for dx, dy in ((-20, -36), (18, -38), (-16, -50), (16, -52), (0, -56), (-24, -44), (24, -46)):
            c.move_to(-2, -42); quad(c, (dx - 2) / 2, dy - 8, dx, dy)
        stroke(c, cols[1], 4)
        circle(c, -2, -42, 4); fill(c, cols[0])
    elif kind == "cactus":
        line(c, 0, 2, 0, -34); stroke(c, cols[0], 6)
        c.move_to(0, -14); c.line_to(-8, -14); c.line_to(-8, -24)
        c.move_to(0, -20); c.line_to(7, -20); c.line_to(7, -30)
        stroke(c, cols[0], 4)
    elif kind == "dead":
        for a in ((0, 2, 1, -30), (0, -14, -10, -24), (1, -22, 9, -32), (-6, -20, -8, -30)):
            line(c, *a)
        stroke(c, cols[0], 3)
    c.restore()


def snowcap(c, f, ln, r):
    c.save()
    sil_path(c, f); c.clip()
    a, b = r.random() * TAU, r.random() * TAU
    c.move_to(0, 0)
    for x in range(0, TW + 1, 6):
        c.line_to(x, ln + 9 * math.sin(TAU * 40 * x / TW + a) + 5 * math.sin(TAU * 97 * x / TW + b))
    c.line_to(TW, 0); c.close_path()
    fill(c, vgrad(ln - 120, ln + 10, ["#ffffff", "#e4edf8"]))
    c.restore()


def draw_volcano(c, r):
    cx, base, top, half = TW * 0.32, LH, 70, 380
    c.move_to(cx - half, base); quad(c, cx - 80, top + 40, cx - 46, top); c.line_to(cx + 46, top)
    quad(c, cx + 80, top + 40, cx + half, base); c.close_path()
    fill(c, vgrad(top, base, ["#3a2224", "#1f1214"]))
    c.rectangle(cx - 160, top - 140, 320, 280)
    fill(c, rad(cx, top, 4, cx, top, 140, [(0.0, (1, 0.67, 0.24, 0.95)), (0.3, (1, 0.35, 0.12, 0.45)), (1.0, (1, 0.24, 0.08, 0))]))
    for dx, ln in ((-20, 120), (14, 170), (34, 90)):
        c.move_to(cx + dx, top + 2); quad(c, cx + dx * 2.2, top + ln * 0.5, cx + dx * 3.2 + (r.random() - 0.5) * 30, top + ln)
    stroke(c, (1, 0.43, 0.12, 0.8), 3)


def build_far(st, r, c):
    f = st["far"]
    if f["kind"] == "mesas":
        back, front = mesa_fn(r, f["base"] - 30, f["amp"] * 0.8), mesa_fn(r, f["base"] + 10, f["amp"])
    else:
        back = wave(r, f["base"] - f["amp"] * 0.3, f["amp"] * 0.85, [2, 3, 7, 13], f.get("peaky", 0))
        front = wave(r, f["base"], f["amp"] * 0.7, [3, 5, 11, 19], f.get("peaky", 0))
    sil_path(c, back); fill(c, f["colors"][1])
    if f.get("snow"):
        snowcap(c, back, f["base"] - f["amp"] * 0.3 - f["amp"] * (0.25 + f.get("snow_line", 0)), r)
    if f["kind"] == "volcano":
        draw_volcano(c, r)
    sil_path(c, front)
    fill(c, vgrad(f["base"] - f["amp"], LH, [f["colors"][0], f["colors"][0], "#000000" if st.get("dark") else f["colors"][0]]))
    if f.get("snow"):
        snowcap(c, front, f["base"] - f["amp"] * (0.35 + f.get("snow_line", 0)), r)
    if f["kind"] == "mesas":
        c.save(); sil_path(c, front); c.clip()
        y = f["base"] - f["amp"]
        while y < LH:
            line(c, 0, y, TW, y); y += 11
        stroke(c, (0.47, 0.2, 0.12, 0.25), 3, cap=0)
        c.restore()
    c.rectangle(0, 0, TW, LH)
    fill(c, vgrad(f["base"] - f["amp"] * 0.6, LH, [(0, 0, 0, 0), st["haze"]]))


def build_mid(st, r, c):
    m = st["mid"]
    f = wave(r, m["base"], m["amp"], [3, 4, 9, 15], 0.25 if m["kind"] == "dunes" else 0)
    trees = [(r.random() * TW, 0.7 + r.random() * 0.7, r.random()) for _ in range(m["tree_n"])]

    def draw_trees(back):
        for tx, ts, tk in trees:
            if (tk < 0.5) != back:
                continue
            for ox in (-TW, 0, TW):
                x = tx + ox
                if -60 <= x <= TW + 60:
                    draw_tree(c, m["trees"], x, f(max(0, min(TW, x))) + (6 if back else 4), ts * (0.85 if back else 1),
                              m["tree_colors"], m.get("snow_trees", False))
    draw_trees(True)
    sil_path(c, f)
    fill(c, vgrad(m["base"] - m["amp"], LH, [m["colors"][1], m["colors"][0]]))
    if m["kind"] == "dunes":
        c.save(); sil_path(c, f); c.clip()
        for _ in range(40):
            x = r.random() * TW
            y = f(x) + 8 + r.random() * 20
            c.move_to(x - 30, y); quad(c, x, y - 4, x + 30, y)
        stroke(c, (1, 0.94, 0.82, 0.35), 1.5)
        c.restore()
    draw_trees(False)
    c.rectangle(0, 0, TW, LH)
    fill(c, vgrad(m["base"] - m["amp"], LH, [(0, 0, 0, 0), rgb(st["haze"], 0.25)]))


def build_ground(st, r, c):
    g, GH = st["ground"], H - GROUND_Y
    c.rectangle(0, 0, TW, GH); fill(c, vgrad(0, GH, g["soil"]))
    y = 18
    while y < GH:
        p = r.random() * TAU
        c.move_to(0, y)
        for x in range(0, TW + 1, 12):
            c.line_to(x, y + 2.5 * math.sin(TAU * 12 * x / TW + p))
        y += 14
    stroke(c, (0, 0, 0, 0.08), 2)
    shade = (1, 1, 1) if st.get("dark") else (0, 0, 0)
    for _ in range(160):
        x, y, rx = r.random() * TW, 14 + r.random() * (GH - 14), 1 + r.random() * 3.5
        ellipse(c, x, y, rx, rx * 0.6); fill(c, (*shade, 0.06 + r.random() * 0.12))
        ellipse(c, x - rx * 0.3, y - rx * 0.25, rx * 0.4, rx * 0.25); fill(c, (1, 1, 1, 0.12))
    p1 = r.random() * TAU
    c.move_to(0, 0); c.line_to(TW, 0)
    for x in range(TW, -1, -8):
        c.line_to(x, 9 + 2.5 * math.sin(TAU * 60 * x / TW + p1))
    c.close_path()
    fill(c, vgrad(0, 12, g["top"]))
    kind = g["kind"]
    if kind in ("grass", "moss"):
        for col in g["top"]:
            for _ in range(450):
                x, h = r.random() * TW, 3 + r.random() * (6 if kind == "moss" else 9)
                c.move_to(x, 3); quad(c, x + 1, 3 - h * 0.5, x + (r.random() - 0.5) * 5, 3 - h)
            stroke(c, col, 1.4)
        if kind == "grass" and not st.get("dark"):
            for _ in range(50):
                circle(c, r.random() * TW, -2 - r.random() * 4, 1.6)
                fill(c, r.choice(["#ffffff", "#ffe066", "#ff8fb1", "#b39dff"]))
    elif kind == "sand":
        for _ in range(160):
            x, y = r.random() * TW, 14 + r.random() * (GH - 20)
            c.move_to(x - 14, y); quad(c, x, y - 3, x + 14, y)
        stroke(c, (0.63, 0.39, 0.16, 0.25), 1.2)
    elif kind == "snow":
        for _ in range(260):
            c.rectangle(r.random() * TW, r.random() * GH, 1.5, 1.5); fill(c, (1, 1, 1, 0.5 + r.random() * 0.5))
        for _ in range(40):
            ellipse(c, r.random() * TW, 16 + r.random() * 40, 30 + r.random() * 40, 4); fill(c, (0.51, 0.63, 0.78, 0.18))
    elif kind == "lava":
        for _ in range(46):
            x, y = r.random() * TW, 10 + r.random() * (GH - 16)
            pts = [(x, y)]
            for _k in range(4):
                x += 8 + r.random() * 16; y += (r.random() - 0.5) * 10; pts.append((x, y))
            col = (1, (100 + r.random() * 80) / 255, 0.12)
            for wdt, al in ((7, 0.15), (4, 0.3), (1 + r.random() * 2, 0.7 + r.random() * 0.3)):
                c.move_to(*pts[0])
                for p in pts[1:]:
                    c.line_to(*p)
                stroke(c, (*col, al), wdt)
    c.rectangle(0, 0, TW, 1.5); fill(c, (0, 0, 0, 0.12))


def build_cloud(color, scale):
    s, c = surface(180, 80, scale)
    for x, y, rr in ((50, 50, 24), (80, 36, 30), (112, 46, 24), (136, 54, 18), (30, 58, 16), (90, 58, 26)):
        circle(c, x, y, rr)
        fill(c, rad(x - rr * 0.3, y - rr * 0.4, rr * 0.2, x, y, rr, [(0.0, color), (0.85, color), (1.0, rgb(color, 0))]))
    c.set_operator(5)  # ATOP
    c.rectangle(0, 0, 180, 80)
    fill(c, vgrad(20, 80, [(0, 0, 0, 0), (0.24, 0.31, 0.47, 0.18)]))
    return s


_cache = {}


def stage_assets(st, scale=1.0):
    key = (st["id"], scale)
    if key in _cache:
        return _cache[key]
    seed = 7
    for ch in st["id"]:
        seed = (seed * 31 + ord(ch)) & 0xFFFFFFFF
    r = random.Random(seed)
    far, fc = surface(TW, LH, scale); build_far(st, r, fc)
    mid, mc = surface(TW, LH, scale); build_mid(st, r, mc)
    ground, gc = surface(TW, H - GROUND_Y, scale); build_ground(st, r, gc)
    sky, sc_ = surface(W, GROUND_Y + 2, scale); build_sky(st, sc_)
    A = dict(sky=sky, far=far, mid=mid, ground=ground, cloud=build_cloud(st["cloud"], scale), scale=scale,
             clouds=[(r.random() * (W + 300), 20 + r.random() * 140, 0.6 + r.random() * 0.8, 0.7 + r.random() * 0.3) for _ in range(st["clouds"])],
             stars=[(r.random() * W, r.random() * 230, 0.4 + r.random() * 1.3, r.random() * TAU) for _ in range(90)] if st.get("stars") else [])
    _cache[key] = A
    return A


def draw_world(c, st, A, scroll, time, alpha=1.0):
    if alpha < 1:
        c.push_group()
    blit(c, A["sky"], 0, 0, A["scale"])
    for x, y, rr, p in A["stars"]:
        circle(c, x, y, rr); fill(c, (1, 1, 1, 0.45 + 0.55 * math.sin(time * 2 + p) ** 2))
    span, sc = W + 300, A["scale"]
    for cx, cy, s, a in A["clouds"]:
        x = ((cx - scroll * 0.03 * s - time * 8 * s) % span) - 200
        c.save(); c.translate(x, cy); c.scale(s, s)
        blit(c, A["cloud"], 0, 0, sc, a)
        c.restore()
    for key, k, y in (("far", 0.12, 0), ("mid", 0.38, 0), ("ground", 1.0, GROUND_Y)):
        off = (scroll * k) % TW
        blit(c, A[key], -off, y, sc)
        if TW - off < W:
            blit(c, A[key], TW - off, y, sc)
    if alpha < 1:
        c.pop_group_to_source()
        c.paint_with_alpha(alpha)


def build_sky(st, c):
    c.rectangle(0, 0, W, GROUND_Y + 2); fill(c, vgrad(0, GROUND_Y, st["sky"]))
    bx, by = st["body_pos"]
    br = st["body_r"]
    c.rectangle(bx - br * 5, by - br * 5, br * 10, br * 10)
    fill(c, rad(bx, by, br * 0.6, bx, by, br * 5, [(1, 0.94, 0.75, 0.75) if st["body"] == "sun" else (1, 0.94, 0.86, 0.35), (1, 0.94, 0.78, 0)]))
    circle(c, bx, by, br); fill(c, st["body_color"])
    if st["body"] == "moon":
        for dx, dy, rr in ((-8, -6, 5), (7, 5, 4), (-2, 10, 3), (9, -9, 2.5)):
            circle(c, bx + dx, by + dy, rr * br / 26)
        fill(c, (0, 0, 0, 0.08))


def make_thumb(stage_list, w, h):
    """ảnh xem trước cho menu"""
    s, c = surface(w, h)
    sc = h / H
    for i, st in enumerate(stage_list):
        A = stage_assets(st, 0.35)
        c.save()
        x0, x1 = w * i / len(stage_list), w * (i + 1) / len(stage_list)
        c.rectangle(x0, 0, x1 - x0, h); c.clip()
        c.translate((w - W * sc) / 2, 0); c.scale(sc, sc)
        draw_world(c, st, A, 300, 0)
        c.restore()
    return s


# ------------------------------------------------------------------ chướng ngại vật
class Obstacle:
    def __init__(self, kind, x, st):
        self.kind, self.x, self.seed, self.snow, self.bonus = kind, float(x), random.random() * 1e9, bool(st.get("snow_cap")), 0
        if kind == "cactus":
            self.parts, off = [], 0
            for _ in range(random.choice([1, 1, 2, 2, 3])):
                big = random.random() < 0.35
                w = random.randint(28, 34) if big else random.randint(20, 26)
                h = random.randint(62, 78) if big else random.randint(40, 54)
                self.parts.append(dict(off=off, w=w, h=h, la=random.random() < 0.6, ra=random.random() < 0.6,
                                       lh=random.uniform(0.3, 0.5), rh=random.uniform(0.4, 0.6)))
                off += w + random.randint(0, 6)
            self.w, self.h = off, max(p["h"] for p in self.parts)
        elif kind in ("rock", "lavarock"):
            self.w, self.h = random.randint(36, 58), random.randint(26, 44)
            r, n = random.Random(self.seed), 9
            self.pts = []
            for i in range(n + 1):
                a = math.pi + math.pi * i / n
                k = 1 if i in (0, n) else 0.78 + r.random() * 0.32
                self.pts.append((self.w / 2 + math.cos(a) * self.w / 2 * k, -max(0, -math.sin(a)) * self.h * k))
        elif kind == "stump":
            self.w, self.h = random.randint(30, 38), random.randint(34, 50)
        elif kind == "log":
            self.w, self.h = random.randint(66, 86), random.randint(26, 30)
        elif kind == "bush":
            self.w, self.h = random.randint(42, 58), random.randint(30, 40)
        elif kind in ("ice", "obsidian"):
            self.spikes, off = [], 0.0
            for _ in range(random.randint(2, 4)):
                w, h = random.randint(14, 22), random.randint(34, 66)
                self.spikes.append((off, w, h)); off += w * 0.65
            self.w, self.h = off + self.spikes[-1][1] * 0.35, max(s[2] for s in self.spikes)
        elif kind == "ptero":
            self.w, self.h, self.flap = 56, 24, random.random() * TAU
            self.level = random.choice(["low", "mid", "mid", "high"])
            self.bottom = GROUND_Y - {"low": 14, "mid": 50, "high": 82}[self.level]
            self.bonus = random.choice([0, 0, 50, 90])

    def boxes(self):
        b, x = GROUND_Y, self.x
        if self.kind == "cactus":
            return [(x + p["off"] + 4, b - p["h"] + 4, x + p["off"] + p["w"] - 4, b) for p in self.parts]
        if self.kind == "ptero":
            return [(x + 8, self.bottom - self.h + 4, x + self.w - 6, self.bottom - 3)]
        if self.kind in ("ice", "obsidian"):
            return [(x + o + w * 0.25, b - h * 0.8, x + o + w * 0.75, b) for o, w, h in self.spikes]
        if self.kind in ("rock", "lavarock"):
            return [(x + 5, b - self.h + 5, x + self.w - 5, b)]
        return [(x + 4, b - self.h + 4, x + self.w - 4, b)]

    def draw(self, c, st, t):
        b, x, k = GROUND_Y, self.x, self.kind
        if k != "ptero":
            ellipse(c, x + self.w / 2 + 3, b + 2, self.w / 2 + 2, 3.5); fill(c, (0, 0, 0, 0.18))
        if k == "cactus":
            for p in self.parts:
                x0 = x + p["off"]; sw = round(p["w"] * 0.46); sx = x0 + (p["w"] - sw) / 2; top = b - p["h"]; aw = max(7, sw * 0.62)
                for side, hr, on in ((-1, p["lh"], p["la"]), (1, p["rh"], p["ra"])):
                    if not on:
                        continue
                    ay, up = top + p["h"] * hr, p["h"] * 0.28
                    ax = x0 if side < 0 else x0 + p["w"] - aw
                    ga = lin(ax, 0, ax + aw, 0, ["#2f6b2a", "#62b548", "#2a5d25"])
                    round_rect(c, ax, ay - up, aw, up + aw, aw / 2); fill(c, ga, preserve=True); stroke(c, "#25521f", 1)
                    if side < 0:
                        round_rect(c, ax + aw / 2, ay + aw * 0.1, sx - ax - aw / 2 + 2, aw * 0.8, aw * 0.4)
                    else:
                        round_rect(c, sx + sw - 2, ay + aw * 0.1, ax + aw / 2 - sx - sw + 2, aw * 0.8, aw * 0.4)
                    fill(c, ga)
                g = lin(sx, 0, sx + sw, 0, [(0.0, "#2f6b2a"), (0.45, "#6cbf4f"), (1.0, "#2a5d25")])
                round_rect(c, sx, top, sw, p["h"] + 1, [sw / 2, sw / 2, 2, 2]); fill(c, g, preserve=True); stroke(c, "#25521f", 1)
                for kk in (0.3, 0.7):
                    line(c, sx + sw * kk, top + 5, sx + sw * kk, b - 2)
                stroke(c, (0.08, 0.24, 0.08, 0.35), 1)
                yy = top + 8
                while yy < b - 4:
                    c.rectangle(sx - 1.5, yy, 2, 1); c.rectangle(sx + sw - 0.5, yy + 4, 2, 1); yy += 9
                fill(c, (1, 1, 0.9, 0.8))
                if self.snow:
                    ellipse(c, sx + sw / 2, top + 3, sw / 2 + 1, 4); fill(c, "#ffffff")
        elif k in ("rock", "lavarock"):
            lava = k == "lavarock"
            poly(c, [(x + px, b + py) for px, py in self.pts])
            stops = ["#4a3a3a", "#1c1414"] if lava else ["#6b7280", "#2f3440"] if st.get("dark") else ["#b8b2a6", "#6f685d"]
            fill(c, vgrad(b - self.h, b, stops), preserve=True)
            c.save(); c.clip_preserve(); stroke(c, (0, 0, 0, 0.3), 1.2)
            poly(c, [(x + self.w * 0.55, b - self.h), (x + self.w + 4, b - self.h * 0.4), (x + self.w, b), (x + self.w * 0.5, b)]); fill(c, (0, 0, 0, 0.18))
            ellipse(c, x + self.w * 0.35, b - self.h * 0.75, self.w * 0.2, self.h * 0.12, -0.3); fill(c, (1, 1, 1, 0.18))
            if lava:
                pulse = 0.6 + 0.4 * math.sin(t * 4 + self.seed)
                pts = [(0.2, 0.3), (0.4, 0.6), (0.6, 0.45), (0.8, 0.7)]
                for wdt, al in ((6, 0.2), (2, 0.7 + 0.3 * pulse)):
                    c.move_to(x + self.w * pts[0][0], b - self.h * pts[0][1])
                    for px, py in pts[1:]:
                        c.line_to(x + self.w * px, b - self.h * py)
                    line(c, x + self.w * 0.4, b - self.h * 0.6, x + self.w * 0.45, b - 2)
                    stroke(c, (1, (120 + 60 * pulse) / 255, 0.16, al), wdt)
            if self.snow:
                c.rectangle(x, b - self.h - 2, self.w, self.h * 0.28); fill(c, "#fbfdff")
            c.restore()
        elif k == "stump":
            w, h = self.w, self.h
            c.move_to(x - 5, b); quad(c, x + 2, b - 6, x + 3, b - h + 6); c.line_to(x + w - 3, b - h + 6); quad(c, x + w - 2, b - 6, x + w + 5, b); c.close_path()
            fill(c, lin(x, 0, x + w, 0, [(0.0, "#5a3b22"), (0.4, "#8b5e3a"), (1.0, "#4a2f1b")]))
            for kk in range(1, 5):
                xx = x + w * kk / 5; line(c, xx, b - h + 9, xx + 1, b - 3)
            stroke(c, (0.12, 0.06, 0.02, 0.4), 1)
            ellipse(c, x + w / 2, b - h + 6, w / 2 - 3, 5); fill(c, "#d9b382")
            for kk in (0.6, 0.3):
                ellipse(c, x + w / 2, b - h + 6, (w / 2 - 3) * kk, 5 * kk)
            stroke(c, "#a07a4c", 1)
            if self.snow:
                ellipse(c, x + w / 2, b - h + 4, w / 2 - 1, 5); fill(c, "#ffffff")
        elif k == "log":
            w, h = self.w, self.h
            round_rect(c, x, b - h, w - h / 2, h, h / 2); fill(c, vgrad(b - h, b, ["#9a6a40", "#6b4526", "#4a2f1b"]))
            for kk in range(3):
                yy = b - h + 7 + kk * 7; line(c, x + 8, yy, x + w - h, yy + 1)
            stroke(c, (0.16, 0.08, 0.02, 0.4), 1.2)
            ellipse(c, x + w - h / 2, b - h / 2, h / 2.6, h / 2); fill(c, "#d9b382")
            ellipse(c, x + w - h / 2, b - h / 2, h / 5, h / 4); stroke(c, "#a07a4c", 1)
            ellipse(c, x + w * 0.3, b - h + 1, 10, 3); fill(c, "#4f9a3a")
        elif k == "bush":
            r = random.Random(self.seed)
            for _ in range(7):
                bx, by, rr = x + 8 + r.random() * (self.w - 16), b - 8 - r.random() * (self.h - 16), 9 + r.random() * 7
                circle(c, bx, by, rr)
                fill(c, rad(bx - 3, by - 4, 1, bx, by, rr, ["#3d6b55", "#16302a"] if st.get("dark") else ["#7cc35a", "#2e6b2a"]))
            for _ in range(6):
                circle(c, x + 8 + r.random() * (self.w - 16), b - 6 - r.random() * (self.h - 12), 2)
            fill(c, "#d63a3a")
        elif k in ("ice", "obsidian"):
            ice = k == "ice"
            for o, w, h in self.spikes:
                sx = x + o
                stops = [(0.71, 0.88, 1, 0.95), (0.94, 0.98, 1, 0.98), (0.47, 0.71, 0.9, 0.95)] if ice else ["#1a1024", "#4a3360", "#0d0812"]
                poly(c, [(sx, b), (sx + w * 0.5, b - h), (sx + w, b)])
                fill(c, lin(sx, 0, sx + w, 0, stops), preserve=True)
                stroke(c, (0.35, 0.59, 0.82, 0.7) if ice else (0.78, 0.47, 1, 0.5), 1)
                line(c, sx + w * 0.45, b - h * 0.9, sx + w * 0.3, b - 3)
                stroke(c, (1, 1, 1, 0.9) if ice else (1, 0.59, 0.31, 0.6), 1)
        elif k == "ptero":
            draw_ptero(c, x + 28, self.bottom - 12, self.flap + t * 9, st["flyer"])


def draw_ptero(c, x, y, ph, cols):
    tip = math.sin(ph) * 20
    c.save(); c.translate(x, y)

    def wing(dx, col, k):
        c.move_to(-6 + dx, -1); quad(c, 2 + dx, -2 - tip * 0.5 * k, 14 + dx, -tip * k - 2)
        quad(c, 10 + dx, -tip * 0.3 * k + 2, 10 + dx, 3); c.close_path(); fill(c, col)
    wing(4, cols[1], 0.8)
    ellipse(c, 2, 0, 13, 5)
    poly(c, [(14, -1), (26, -3), (14, 3)])
    circle(c, -12, -3, 6)
    poly(c, [(-14, -2), (-32, 1), (-14, 1)])
    poly(c, [(-10, -6), (-2, -14), (-6, -5)])
    fill(c, cols[0])
    circle(c, -13, -4, 1.6); fill(c, "#ffd34d")
    wing(0, cols[0], 1)
    c.restore()


# ------------------------------------------------------------------ hạt hiệu ứng theo màn
AMBIENT_RATE = {"snow": 40, "leaves": 3, "dust": 12, "embers": 16, "fireflies": 4}


def spawn_ambient(kind):
    u = random.uniform
    if kind == "snow":
        return dict(kind=kind, x=u(0, W + 200), y=-10, vx=u(-90, -40), vy=u(30, 70), r=u(1, 3), life=12, p=u(0, TAU))
    if kind == "leaves":
        return dict(kind=kind, x=W + 10, y=u(40, 250), vx=u(-140, -70), vy=u(10, 40), r=u(3, 5), life=12, p=u(0, TAU),
                    col=random.choice(["#7cbf4a", "#e8b23a", "#d9773a"]))
    if kind == "dust":
        return dict(kind=kind, x=W + 10, y=u(GROUND_Y - 60, GROUND_Y - 2), vx=u(-420, -260), vy=u(-10, 10), r=u(0.8, 2), life=4, p=0)
    if kind == "embers":
        return dict(kind=kind, x=u(0, W), y=GROUND_Y + u(0, 20), vx=u(-60, -20), vy=u(-90, -40), r=u(1, 2.6), life=u(2.5, 5), p=u(0, TAU))
    if kind == "fireflies":
        return dict(kind=kind, x=u(0, W), y=u(150, GROUND_Y - 10), vx=u(-40, -15), vy=u(-10, 10), r=u(1.5, 2.5), life=u(4, 8), p=u(0, TAU))
    return None


def update_ambient(p, dt, t):
    p["x"] += p["vx"] * dt; p["y"] += p["vy"] * dt; p["life"] -= dt
    if p["kind"] in ("snow", "leaves"):
        p["x"] += math.sin(t * 2 + p["p"]) * 20 * dt
    if p["kind"] == "fireflies":
        p["vy"] += math.sin(t * 3 + p["p"]) * 20 * dt


def draw_ambient(c, p, t):
    k, x, y, r = p["kind"], p["x"], p["y"], p["r"]
    if k == "snow":
        circle(c, x, y, r); fill(c, (1, 1, 1, 0.9))
    elif k == "leaves":
        c.save(); c.translate(x, y); c.rotate(t * 3 + p["p"]); c.scale(1, max(0.05, abs(math.cos(t * 4 + p["p"]))))
        ellipse(c, 0, 0, r * 1.6, r * 0.8); fill(c, p["col"]); c.restore()
    elif k == "dust":
        c.rectangle(x, y, r * 6, r * 0.7); fill(c, (0.78, 0.59, 0.35, 0.55))
    else:
        a = 0.4 + 0.6 * math.sin(t * 5 + p["p"]) ** 2 if k == "fireflies" else min(1, p["life"])
        col = (1, 0.55, 0.16) if k == "embers" else (0.82, 1, 0.47)
        c.rectangle(x - r * 4, y - r * 4, r * 8, r * 8)
        fill(c, rad(x, y, 0, x, y, r * 4, [(*col, a), (*col, 0)]))
