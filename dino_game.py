"""Khủng long chạy bộ - điều khiển bằng khuôn mặt (MediaPipe Face Landmarker), bản Python.

Giống bản web: menu chọn nhân vật / màn chơi / độ khó, nền parallax, hiệu ứng, âm thanh.
  Há miệng  -> nhảy (mỗi lần há = 1 lần nhảy; giữ miệng mở thì nhảy cao hơn)
  Cúi đầu   -> cúi người
  Phím: SPACE/↑ nhảy · ↓ cúi · P tạm dừng · ESC về menu · C hiệu chỉnh mặt · [ ] ngưỡng há miệng · Q thoát
Chạy:  python dino_game.py [--camera 1] [--scale 1.3]
"""
import argparse
import json
import math
import os
import random
import threading
import time

import cairo
import numpy as np

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from dino import SKINS, dino_boxes, draw_dino, skin_by_id  # noqa: E402
from gfx import (blit, circle, ellipse, fill, lin, mix, rad, rgb, round_rect, src, stroke, surface, text,  # noqa: E402
                 text_width, vgrad)
from stages import (AMBIENT_RATE, GROUND_Y, H, STAGES, W, Obstacle, draw_ambient, draw_world, make_thumb,  # noqa: E402
                    spawn_ambient, stage_assets, stage_by_id, update_ambient)

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(HERE, "settings.json")
SIDE = 280
WIN_W = W + SIDE
DINO_X, STEP = 120, 1 / 120
JOURNEY_EVERY = 800

LEVELS = [
    dict(id="easy", name="Dễ", desc="Chậm, chướng ngại thưa", start=300, max=700, accel=4, gap=(460, 860), fly_after=500, fly_chance=0.15),
    dict(id="normal", name="Thường", desc="Nhanh dần đều", start=360, max=900, accel=7, gap=(380, 760), fly_after=250, fly_chance=0.25),
    dict(id="hard", name="Khó", desc="Nhanh, nhiều thằn lằn bay", start=430, max=1050, accel=10, gap=(320, 680), fly_after=120, fly_chance=0.32),
    dict(id="insane", name="Siêu khó", desc="Chỉ dành cho cao thủ", start=520, max=1250, accel=14, gap=(280, 600), fly_after=0, fly_chance=0.38),
]
LEVEL_COLORS = {"easy": "#f7d04a", "normal": "#4caf50", "hard": "#ff7a3d", "insane": "#c25bff"}


def ease(t):
    return 1 - (1 - min(1.0, max(0.0, t))) ** 3


# ---------------------------------------------------------------- âm thanh (tự tổng hợp)
class Sfx:
    def __init__(self):
        self.ok = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 1, 512)
            self.sr, _, self.channels = pygame.mixer.get_init()
            self.ok = True
        except Exception:
            return
        self.sounds = {
            "jump": self._synth([(420, 0.16, "tri", 0.5, 2.1, 0)]),
            "land": self._synth([(110, 0.08, "sine", 0.35, 0.6, 0)]),
            "die": self._synth([(300, 0.4, "saw", 0.35, 0.25, 0), (90, 0.3, "square", 0.2, 0.5, 0.05)]),
            "point": self._synth([(880, 0.08, "square", 0.18, 1, 0), (1320, 0.12, "square", 0.18, 1, 0.08)]),
            "stage": self._synth([(f, 0.16, "tri", 0.3, 1, i * 0.09) for i, f in enumerate((523, 659, 784, 1047))]),
            "click": self._synth([(660, 0.05, "tri", 0.25, 1, 0)]),
        }

    def _synth(self, parts):
        sr = self.sr
        total = max(d + dl for _, d, _, _, _, dl in parts) + 0.03
        buf = np.zeros(int(total * sr))
        for f, d, wv, vol, sl, dl in parts:
            n = int(d * sr)
            t = np.arange(n) / sr
            freq = f * (sl ** (t / d))
            ph = 2 * np.pi * np.cumsum(freq) / sr
            if wv == "sine":
                w = np.sin(ph)
            elif wv == "square":
                w = np.sign(np.sin(ph)) * 0.6
            elif wv == "tri":
                w = 2 / np.pi * np.arcsin(np.sin(ph))
            else:
                w = 2 * ((ph / (2 * np.pi)) % 1) - 1
            env = np.minimum(1, t / 0.01) * np.exp(-t / d * 4.5)
            s = int(dl * sr)
            buf[s:s + n] += vol * w * env
        arr = (np.clip(buf, -1, 1) * 32767 * 0.8).astype(np.int16)
        if self.channels > 1:   # bộ trộn stereo cần mảng 2 chiều
            arr = np.ascontiguousarray(np.repeat(arr[:, None], self.channels, axis=1))
        return pygame.sndarray.make_sound(arr)

    def play(self, name):
        if self.ok:
            self.sounds[name].play()


# ---------------------------------------------------------------- trạng thái mặt
class Face:
    def __init__(self):
        self.ctrl = None
        self.present, self.jaw, self.pitch = False, 0.0, None
        self.neutral, self.jaw_base = None, None
        self.jaw_on, self.duck_delta = 0.40, 0.055
        self.open = False
        self.preview, self.fps, self.infer_ms = None, 0.0, 0.0

    @property
    def ready(self):
        return self.ctrl is not None and self.preview is not None

    @property
    def jaw_off(self):
        return max((self.jaw_base or 0) + 0.05, self.jaw_on * 0.4)

    @property
    def ducking(self):
        return self.present and self.neutral is not None and self.pitch is not None and self.pitch - self.neutral > self.duck_delta

    def update(self):
        if not self.ctrl:
            return
        st = self.ctrl.get()
        self.present, self.jaw, self.pitch = st["face"], st["jaw"], st["pitch"]
        self.fps, self.infer_ms = st["fps"], st["infer_ms"]
        if st["preview"] is not None:
            self.preview = st["preview"]
        if not self.present:
            self.open = False
        else:
            self.open = self.jaw > self.jaw_off if self.open else self.jaw > self.jaw_on
        self.ctrl.mouth_open, self.ctrl.ducking = self.open, self.ducking


# ---------------------------------------------------------------- game
class Game:
    def __init__(self, camera_index=0, scale=1.0, headless=False):
        self.camera_index, self.scale, self.headless = camera_index, scale, headless
        self.settings = {"skin": "rex", "stage": "meadow", "level": "normal", "hi": {}}
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                self.settings.update(json.load(f))
        except (OSError, ValueError):
            pass
        self.sfx = Sfx() if not headless else type("S", (), {"play": lambda *_: None})()
        self.face = Face()
        self.mode, self.paused, self.use_face = "menu", False, False
        self.time, self.since = 0.0, 0.0
        self.keys = {"jump": False, "held": False, "duck": False}
        self.pending_jump = self.pending_key = False
        self.prev_mouth, self.last_mouth_edge = False, 0.0
        self.calib = {"pitch": [], "jaw": [], "t": 0.0}
        self.status = ""
        self.waiting_camera = False
        self.hits = []
        self.drag = None
        self.run = None
        self.asset_scale = 1.0 if scale <= 1.0 else 2.0
        self.thumbs = {}
        self.reset_run()

    # ---- tiện ích
    def save(self):
        if self.headless:
            return
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=1)
        except OSError:
            pass

    def level(self):
        return next((lv for lv in LEVELS if lv["id"] == self.settings["level"]), LEVELS[1])

    def hi(self, lid=None):
        return int(self.settings["hi"].get(lid or self.settings["level"], 0))

    def stage_for(self, score):
        if self.settings["stage"] != "journey":
            return stage_by_id(self.settings["stage"])
        return STAGES[(score // JOURNEY_EVERY) % len(STAGES)]

    def score(self):
        return int(self.run["dist"] / 12)

    def set_mode(self, m):
        self.mode, self.since, self.paused = m, self.time, False

    def toast(self, s, col="#ffffff"):
        self.run["toasts"].append([s, col, 0.0])

    def reset_run(self):
        old = self.run
        self.run = dict(scroll=old["scroll"] if old else 0.0, speed=self.level()["start"], dist=0.0, obstacles=[], next_gap=700.0,
                        particles=[], ambient=old["ambient"] if old and old["stage"] is self.stage_for(0) else [], amb_acc=0.0, stage=self.stage_for(0), prev=None, fade=1.0,
                        shake=0.0, flash=0.0, over_t=0.0, milestone=0, toasts=[], new_best=False, hi=self.hi())
        self.dino = dict(y=0.0, vy=0.0, duck=False, phase=0.0, squash=1.0, mouth=0.0, dead=False, blink=0.0, blink_t=2.0, buffer=0.0)

    # ---- điều khiển
    def start_calibration(self):
        self.calib = {"pitch": [], "jaw": [], "t": 0.0}
        self.set_mode("calib")

    def start_game(self, use_face):
        self.use_face = use_face
        self.reset_run()
        if use_face and self.face.neutral is None:
            self.start_calibration()
        else:
            self.set_mode("ready")

    def request_face(self):
        self.sfx.play("click")
        if self.face.ready:
            self.start_game(True)
            return
        # camera được mở ở poll_camera vài khung sau, để dòng trạng thái kịp hiện trước khi chờ mở camera
        self.cam_delay = 3
        self.waiting_camera = True
        self.status = "Đang tải mô hình và mở camera… (cho phép quyền Camera nếu được hỏi)"

    def open_menu(self):
        self.set_mode("menu")
        self.reset_run()

    def gather_input(self):
        f = self.face
        mouth = self.use_face and f.present and f.open
        now = time.monotonic()
        if mouth and not self.prev_mouth and now - self.last_mouth_edge > 0.3:
            self.pending_jump, self.last_mouth_edge = True, now
        self.prev_mouth = mouth
        if self.keys["jump"]:
            self.pending_jump = self.pending_key = True
            self.keys["jump"] = False
        return dict(holding=mouth or self.keys["held"], duck=(self.use_face and f.ducking) or self.keys["duck"])

    def bot_input(self):
        r, jump, duck = self.run, False, False
        lead = r["speed"] * 0.2
        for o in r["obstacles"]:
            dx = o.x - (DINO_X + 22)
            if dx < -o.w or dx > lead + 40:
                continue
            if o.kind == "ptero":
                if o.level == "mid":
                    duck = True
                elif o.level == "low" and dx < lead:
                    jump = True
            elif -10 < dx < lead:
                jump = True
        return dict(jump=jump, holding=jump, duck=duck)

    # ---- vật lý
    def dust(self, n, x=DINO_X, power=1.0):
        col = self.run["stage"]["ground"]["top"][1]
        for _ in range(n):
            self.run["particles"].append(dict(x=x + random.uniform(-14, 20), y=GROUND_Y - 1, vx=random.uniform(-200, -40) * power,
                                              vy=random.uniform(-170, -40) * power, r=random.uniform(1.5, 3.5), life=random.uniform(0.3, 0.6), col=col))

    def do_jump(self):
        d = self.dino
        d["vy"], d["squash"], d["buffer"] = -900.0, 1.2, 0.0
        self.dust(8)
        self.sfx.play("jump")

    def tick(self, dt, inp, bot=None):
        self.time += dt
        if self.paused:
            return
        r, d, L, f = self.run, self.dino, self.level(), self.face
        demo = self.mode == "menu"
        playing = self.mode == "play"
        jump_now, self.pending_jump = self.pending_jump, False
        key_now, self.pending_key = self.pending_key, False

        if self.mode == "calib":
            if f.present and f.pitch is not None and f.jaw < 0.35:
                self.calib["pitch"].append(f.pitch); self.calib["jaw"].append(f.jaw); self.calib["t"] += dt
            if self.calib["t"] >= 1.5 or key_now:
                if self.calib["pitch"]:
                    f.neutral = float(np.median(self.calib["pitch"]))
                    f.jaw_base = float(np.median(self.calib["jaw"]))
                    f.jaw_on = min(0.6, max(0.3, f.jaw_base + 0.25))
                self.set_mode("ready"); self.sfx.play("stage")
            jump_now = False
        elif self.mode == "ready":
            if jump_now:
                self.set_mode("play"); playing = True
        elif self.mode == "over":
            r["over_t"] += dt
            if jump_now and r["over_t"] > 0.7:
                self.reset_run(); self.set_mode("play")
                r, d, playing = self.run, self.dino, True
            else:
                jump_now = False

        if demo:
            b = bot or self.bot_input()
            jump_now, inp = b["jump"], b
        moving = demo or playing
        if moving:
            r["speed"] = 400 if demo else min(L["max"], r["speed"] + L["accel"] * dt)
            r["scroll"] += r["speed"] * dt
            if not demo:
                r["dist"] += r["speed"] * dt
        elif self.mode != "over":
            r["scroll"] += 30 * dt

        on_ground = d["y"] <= 0 and d["vy"] >= 0
        if not d["dead"] and moving:
            if jump_now:
                if on_ground:
                    self.do_jump()
                else:
                    d["buffer"] = 0.12
            d["duck"] = inp["duck"] and on_ground
            if d["y"] > 0 or d["vy"] < 0:
                g = 6000 if inp["duck"] else (1900 if inp["holding"] and d["vy"] < 0 else 2600)
                d["vy"] += g * dt
                d["y"] -= d["vy"] * dt
                if d["y"] <= 0:
                    d["y"], d["vy"], d["squash"] = 0.0, 0.0, 0.8
                    self.dust(6, DINO_X, 0.6); self.sfx.play("land")
                    if d["buffer"] > 0:
                        self.do_jump()
            d["buffer"] = max(0.0, d["buffer"] - dt)
            if d["y"] <= 0:
                d["phase"] += dt * (7 + r["speed"] / 45)
        elif not d["dead"]:
            d["duck"] = False
        d["squash"] += (1 - d["squash"]) * min(1, dt * 14)
        d["blink_t"] -= dt
        if d["blink_t"] < 0:
            d["blink"], d["blink_t"] = 0.12, random.uniform(2, 5)
        d["blink"] = max(0.0, d["blink"] - dt)
        target = 0.7 if d["dead"] else (min(1, max(0, (f.jaw - 0.05) * 1.4)) if self.use_face and f.present
                                        else (0.8 if d["y"] > 0 and d["vy"] < 0 else 0))
        d["mouth"] += (target - d["mouth"]) * min(1, dt * 20)

        if moving:
            r["next_gap"] -= r["speed"] * dt
            if r["next_gap"] <= 0:
                st, sc = r["stage"], self.score()
                fly = random.random() < 0.2 if demo else (sc >= L["fly_after"] and random.random() < L["fly_chance"])
                o = Obstacle("ptero" if fly else random.choice(st["obstacles"]), W + 60, st)
                r["obstacles"].append(o)
                r["next_gap"] = random.uniform(*L["gap"]) + r["speed"] * 0.35 + o.w
            for o in r["obstacles"]:
                o.x -= (r["speed"] + o.bonus) * dt
            r["obstacles"] = [o for o in r["obstacles"] if o.x + o.w > -80]
            if not demo:
                db = dino_boxes(DINO_X, GROUND_Y - d["y"], d["duck"])
                if any(a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1] for o in r["obstacles"] for b in o.boxes() for a in db):
                    self.die()
                ms = self.score() // 100
                if ms > r["milestone"]:
                    r["milestone"] = ms; self.sfx.play("point"); self.toast(f"{ms * 100}!", "#ffd24d")
            want = self.stage_for(self.score())
            if want is not r["stage"]:
                r["prev"], r["stage"], r["fade"] = r["stage"], want, 0.0
                if not demo:
                    self.sfx.play("stage"); self.toast(want["name"], "#8ff0a4")
            if self.settings["stage"] == "journey" and not demo:
                nxt = self.stage_for(self.score() + 150)
                if nxt is not r["stage"] and not nxt.get("_warm"):
                    nxt["_warm"] = True
                    threading.Thread(target=stage_assets, args=(nxt, self.asset_scale), daemon=True).start()
        r["fade"] = min(1.0, r["fade"] + dt / 1.4)

        kind = r["stage"]["particles"]
        r["amb_acc"] += AMBIENT_RATE.get(kind, 0) * dt
        while r["amb_acc"] >= 1:
            r["amb_acc"] -= 1
            p = spawn_ambient(kind)
            if p:
                r["ambient"].append(p)
        for p in r["ambient"]:
            update_ambient(p, dt, self.time)
        r["ambient"] = [p for p in r["ambient"] if p["life"] > 0 and p["x"] > -40 and -40 < p["y"] < H + 20][-260:]
        for p in r["particles"]:
            p["x"] += p["vx"] * dt - (r["speed"] * dt * 0.3 if moving else 0)
            p["y"] += p["vy"] * dt
            p["vy"] += 700 * dt
            p["life"] -= dt
            if p["y"] > GROUND_Y:
                p["y"], p["vy"] = GROUND_Y, p["vy"] * -0.3
        r["particles"] = [p for p in r["particles"] if p["life"] > 0]
        r["shake"] = max(0.0, r["shake"] - dt * 30)
        r["flash"] = max(0.0, r["flash"] - dt * 2.5)
        for t in r["toasts"]:
            t[2] += dt
        r["toasts"] = [t for t in r["toasts"] if t[2] < 1.6]

    def die(self):
        r, d = self.run, self.dino
        d["dead"], d["vy"] = True, 0.0
        r["shake"], r["flash"], r["over_t"] = 12.0, 1.0, 0.0
        self.sfx.play("die")
        self.dust(16, DINO_X + 20, 1.4)
        sc = self.score()
        if sc > r["hi"]:
            r["new_best"], r["hi"] = True, sc
            self.settings["hi"][self.settings["level"]] = sc
            self.save()
        self.set_mode("over")

    # ---------------------------------------------------------------- vẽ
    def render(self, c):
        self.hits = []
        r, d = self.run, self.dino
        c.save()
        c.rectangle(0, 0, W, H); c.clip()
        if r["shake"] > 0:
            c.translate(random.uniform(-r["shake"], r["shake"]), random.uniform(-r["shake"], r["shake"]) * 0.6)
        st = r["stage"]
        if r["prev"] is not None and r["fade"] < 1:
            draw_world(c, r["prev"], stage_assets(r["prev"], self.asset_scale), r["scroll"], self.time)
            draw_world(c, st, stage_assets(st, self.asset_scale), r["scroll"], self.time, ease(r["fade"]))
        else:
            draw_world(c, st, stage_assets(st, self.asset_scale), r["scroll"], self.time)
        for p in r["ambient"]:
            if p["kind"] in ("fireflies", "leaves"):
                draw_ambient(c, p, self.time)
        for o in r["obstacles"]:
            o.draw(c, st, self.time)
        k = max(0.35, 1 - d["y"] / 220)
        ellipse(c, DINO_X + (8 if d["duck"] else 0), GROUND_Y + 2, 30 * k, 4 * k); fill(c, (0, 0, 0, 0.25 * k))
        draw_dino(c, DINO_X, GROUND_Y - d["y"], dict(skin=skin_by_id(self.settings["skin"]), phase=d["phase"], air=d["y"] > 0,
                                                    duck=d["duck"], mouth=d["mouth"], dead=d["dead"], squash=d["squash"],
                                                    t=self.time, blink=d["blink"] > 0))
        for p in r["particles"]:
            circle(c, p["x"], p["y"], p["r"]); fill(c, rgb(p["col"], min(1, p["life"] / 0.3) * 0.8))
        for p in r["ambient"]:
            if p["kind"] not in ("fireflies", "leaves"):
                draw_ambient(c, p, self.time)
        if not hasattr(self, "_vignette"):
            self._vignette, vc = surface(W, H, self.asset_scale)
            vc.rectangle(0, 0, W, H)
            fill(vc, rad(W / 2, H * 0.45, H * 0.35, W / 2, H * 0.5, W * 0.62, [(0, 0, 0, 0), (0, 0, 0, 0.32)]))
        blit(c, self._vignette, 0, 0, self.asset_scale)
        c.restore()
        if r["flash"] > 0:
            c.rectangle(0, 0, W, H); fill(c, (1, 1, 1, r["flash"] * 0.55))
        if self.mode != "menu":
            self.hud(c)
        self.sidebar(c)
        if self.mode == "menu":
            self.menu(c)

    def chip(self, c, x, y, s, bg=(0.04, 0.06, 0.12, 0.55)):
        w = text_width(c, s, 14) + 22
        round_rect(c, x, y, w, 26, 13); fill(c, bg)
        text(c, s, x + 11, y + 18, 14)
        return x + w + 8

    def hud(self, c):
        r, L, f = self.run, self.level(), self.face
        x = self.chip(c, 14, 12, L["name"])
        x = self.chip(c, x, 12, r["stage"]["name"])
        if self.use_face:
            s, bg = (("Không thấy mặt", (0.78, 0.16, 0.16, 0.8)) if not f.present else ("Há miệng: NHẢY", (0.16, 0.63, 0.31, 0.85)) if f.open
                     else ("Cúi đầu: CÚI", (0.16, 0.43, 0.78, 0.85)) if f.ducking else ("Sẵn sàng", (0.04, 0.06, 0.12, 0.55)))
            self.chip(c, x, 12, s, bg)
        self.hit(W - 112, 362, 98, 28, self.open_menu)
        round_rect(c, W - 112, 362, 98, 28, 14); fill(c, (0.04, 0.06, 0.12, 0.6))
        text(c, "Menu (Esc)", W - 63, 381, 13, align="center")
        text(c, f"{self.score():05d}", W - 18, 44, 34, align="right", shadow=True)
        text(c, f"KỶ LỤC {r['hi']:05d}", W - 18, 66, 15, (1, 1, 1, 0.85), align="right", shadow=True)
        for s, col, t in r["toasts"]:
            a = t / 0.2 if t < 0.2 else max(0.0, 1 - (t - 1.1) / 0.5)
            text(c, s, W / 2, 96 - t * 14, 30 + 8 * ease(t * 4), col, align="center", shadow=True, a=a)
        since = self.time - self.since
        if self.mode == "calib":
            self.panel(c, since, "Hiệu chỉnh", ["Nhìn thẳng vào camera và ngậm miệng…"], self.calib["t"] / 1.5, "Space để bỏ qua")
        elif self.mode == "ready":
            self.panel(c, since, "Sẵn sàng!", ["Há miệng để nhảy · Cúi đầu để cúi" if self.use_face else "Space / phím Lên để nhảy · phím Xuống để cúi"], None,
                       "Há miệng (hoặc Space) để bắt đầu" if self.use_face else "Bấm Space để bắt đầu", True)
        elif self.mode == "over":
            self.panel(c, since, "Kỷ lục mới!" if r["new_best"] else "Ối, va rồi!", [f"Điểm: {self.score()}     Kỷ lục: {r['hi']}"], None,
                       ("Há miệng / Space: chơi lại" if self.use_face else "Space: chơi lại") + " · Esc: menu", r["over_t"] > 0.7)
        elif self.paused:
            self.panel(c, since, "Tạm dừng", ["Bấm P để chơi tiếp"], None, "Esc: về menu")

    def panel(self, c, since, title, lines, progress, hint, pulse=False):
        k = ease(since * 3.5)
        pw, ph = 480, 92 + len(lines) * 30 + (26 if progress is not None else 0)
        x0, y0 = (W - pw) / 2, 92
        c.save()
        c.translate(W / 2, y0 + ph / 2); s = 0.92 + 0.08 * k; c.scale(s, s); c.translate(-W / 2, -(y0 + ph / 2))
        c.push_group()
        for i in range(6, 0, -1):
            round_rect(c, x0 - i, y0 - i + 8, pw + 2 * i, ph + 2 * i, 22 + i); fill(c, (0, 0, 0, 0.05))
        round_rect(c, x0, y0, pw, ph, 22); fill(c, vgrad(y0, y0 + ph, [(0.11, 0.15, 0.24, 0.94), (0.06, 0.09, 0.15, 0.94)]), preserve=True)
        stroke(c, (1, 1, 1, 0.12), 1)
        text(c, title, W / 2, y0 + 44, 30, "#8ff0a4", align="center")
        for i, ln in enumerate(lines):
            text(c, ln, W / 2, y0 + 76 + i * 30, 18, "#e9eef7", align="center", bold=False)
        y = y0 + 76 + len(lines) * 30 - 6
        if progress is not None:
            round_rect(c, x0 + 60, y, pw - 120, 10, 5); fill(c, (1, 1, 1, 0.12))
            round_rect(c, x0 + 60, y, max(10, (pw - 120) * min(1, progress)), 10, 5); fill(c, "#4cd471")
            y += 26
        col = (1, 0.82, 0.35, 0.55 + 0.45 * math.sin(self.time * 5) ** 2) if pulse else (0.78, 0.82, 0.9, 0.85)
        text(c, hint, W / 2, y + 10, 16, col, align="center")
        c.pop_group_to_source(); c.paint_with_alpha(k)
        c.restore()

    # ---- thanh bên
    def hit(self, x, y, w, h, fn):
        self.hits.append((x, y, w, h, fn))

    def slider(self, c, x, y, w, label, val, lo, hi_, fmt, key):
        text(c, f"{label}", x, y, 13, "#c3cde0", bold=False)
        text(c, fmt.format(val), x + w, y, 13, "#ffffff", align="right")
        ty = y + 12
        t = (val - lo) / (hi_ - lo)
        round_rect(c, x, ty - 3, w, 6, 3); fill(c, "#0d1320")
        round_rect(c, x, ty - 3, w * t, 6, 3); fill(c, "#4cd471")
        circle(c, x + w * t, ty, 7); fill(c, "#ffffff")
        self.hits.append((x - 6, ty - 10, w + 12, 20, ("slider", key, x, w, lo, hi_)))

    def sidebar(self, c):
        f = self.face
        x0 = W
        c.rectangle(x0, 0, SIDE, H); fill(c, "#0f1522")
        round_rect(c, x0 + 8, 8, SIDE - 16, H - 16, 16); fill(c, "#182133")
        px, py, pw, ph = x0 + 20, 18, 240, 180
        c.save()
        round_rect(c, px, py, pw, ph, 12); c.clip()
        c.rectangle(px, py, pw, ph); fill(c, "#0a0f19")
        if f.preview is not None:
            img = f.preview
            if img.shape[1] != pw:
                import cv2
                img = cv2.resize(img, (pw, ph))
            bgra = np.ascontiguousarray(np.dstack([img[..., 2], img[..., 1], img[..., 0], np.full(img.shape[:2], 255, np.uint8)]))
            s = cairo.ImageSurface.create_for_data(memoryview(bgra), cairo.FORMAT_ARGB32, pw, ph, pw * 4)
            c.set_source_surface(s, px, py); c.paint()
            if not f.present:
                c.rectangle(px, py, pw, ph); fill(c, (0, 0, 0, 0.45))
                text(c, "Không thấy mặt", px + pw / 2, py + ph / 2 + 6, 16, "#ff6b6b", align="center")
        else:
            msg = (f.ctrl.error if f.ctrl and f.ctrl.error else "Đang mở camera…" if f.ctrl else "Camera chưa bật")
            text(c, msg[:34], px + pw / 2, py + ph / 2 + 5, 13, "#93a0b8", align="center")
        c.restore()

        def meter(y, label, val, frac, th, on):
            text(c, label, px, y, 13, "#c3cde0", bold=False)
            text(c, val, px + pw, y, 13, "#ffffff", align="right")
            round_rect(c, px, y + 6, pw, 10, 5); fill(c, "#0d1320")
            if frac > 0:
                round_rect(c, px, y + 6, max(10, pw * frac), 10, 5)
                fill(c, lin(px, 0, px + pw, 0, ["#4cd471", "#2fb4ff"] if on else ["#f7b733", "#fc8f2f"]))
            c.rectangle(px + pw * th - 1.5, y + 6, 3, 10); fill(c, "#ff4d4d")
        meter(214, "Há miệng", f"{f.jaw:.2f}" if f.present else "–", min(1, f.jaw) if f.present else 0, f.jaw_on, f.open)
        dlt = f.pitch - f.neutral if f.pitch is not None and f.neutral is not None else None
        meter(248, "Cúi đầu", "–" if dlt is None else f"{dlt:+.3f}", 0 if dlt is None else max(0, min(1, dlt / 0.15)), f.duck_delta / 0.15, f.ducking)
        self.slider(c, px, 284, pw, "Ngưỡng há miệng  [ ]", f.jaw_on, 0.15, 0.8, "{:.2f}", "jaw_on")
        self.slider(c, px, 316, pw, "Độ nhạy cúi đầu", f.duck_delta, 0.02, 0.12, "{:.3f}", "duck_delta")
        round_rect(c, px, 342, pw, 28, 10); fill(c, "#222d44", preserve=True); stroke(c, "#2a3650", 1)
        text(c, "Hiệu chỉnh lại (C)", px + pw / 2, 361, 14, align="center")
        self.hit(px, 342, pw, 28, self.calibrate_clicked)
        info = f"MediaPipe · {f.fps:.0f} khung/s · {f.infer_ms:.0f} ms" if f.ready else "Space nhảy · Xuống cúi · P dừng · Esc menu"
        text(c, info, px + pw / 2, 386, 11, "#7d889c", align="center", bold=False)

    def calibrate_clicked(self):
        if self.face.ready and self.use_face and self.mode != "menu":
            self.start_calibration()

    # ---- menu
    def thumb(self, key, stage_list, w, h):
        if key not in self.thumbs:
            self.thumbs[key] = make_thumb(stage_list, w, h)
        return self.thumbs[key]

    def card(self, c, x, y, w, h, selected, fn):
        round_rect(c, x, y, w, h, 14)
        fill(c, "#22374a" if selected else "#212c43", preserve=True)
        stroke(c, "#4cd471" if selected else (1, 1, 1, 0.06), 2.5 if selected else 1)
        self.hit(x, y, w, h, fn)

    def check(self, c, x, y):
        circle(c, x, y, 10); fill(c, "#4cd471")
        c.move_to(x - 4.5, y); c.line_to(x - 1, y + 3.5); c.line_to(x + 5, y - 3.5); stroke(c, "#06240f", 2.2)

    def menu(self, c):
        c.rectangle(0, 0, WIN_W, H); fill(c, (0.03, 0.04, 0.08, 0.72))
        round_rect(c, 16, 6, WIN_W - 32, H - 12, 22)
        fill(c, vgrad(6, H, [(0.11, 0.15, 0.22, 0.97), (0.08, 0.11, 0.18, 0.97)]), preserve=True)
        stroke(c, (1, 1, 1, 0.08), 1)
        title = "Khủng long chạy bộ"
        tw = text_width(c, title, 30)
        text(c, title, WIN_W / 2, 40, 30, lin(WIN_W / 2 - tw / 2, 0, WIN_W / 2 + tw / 2, 0, ["#8ff0a4", "#ffd36b"]), align="center")
        sub = self.status or "Há miệng để nhảy · Cúi đầu để cúi · Space/phím Lên: nhảy · phím Xuống: cúi · P tạm dừng · Esc menu · Q thoát"
        text(c, sub, WIN_W / 2, 60, 13, "#ffc44d" if self.status else "#93a0b8", align="center", bold=False)

        def label(s, y):
            text(c, s, 52, y, 15, "#cfd8ea")
        label("Nhân vật", 86)
        cw, gap = 150, 12
        x0 = (WIN_W - (len(SKINS) * cw + (len(SKINS) - 1) * gap)) / 2
        for i, s in enumerate(SKINS):
            x, y, sel = x0 + i * (cw + gap), 94, s["id"] == self.settings["skin"]
            self.card(c, x, y, cw, 86, sel, lambda s=s: self.select("skin", s["id"]))
            if sel:   # nhân vật đang chọn thì nhảy và chạy; các con khác dùng ảnh vẽ sẵn cho nhẹ
                c.save(); round_rect(c, x + 6, y + 6, cw - 12, 60, 10); c.clip()
                c.rectangle(x, y, cw, 70); fill(c, rad(x + cw / 2, y + 20, 5, x + cw / 2, y + 30, 90, ["#34466b", "#1b2438"]))
                hop = max(0, math.sin(self.time * 3)) * 10
                ellipse(c, x + cw / 2 + 4, y + 62, 22, 3); fill(c, (0, 0, 0, 0.25))
                draw_dino(c, x + cw / 2 + 4, y + 62 - hop, dict(skin=s, phase=self.time * 11, air=hop > 1,
                                                               mouth=max(0, math.sin(self.time * 3)) * 0.8, t=self.time, scale=0.72))
                c.restore()
            else:
                key = ("skin", s["id"])
                if key not in self.thumbs:
                    ss, sc2 = surface(cw - 12, 60, self.asset_scale)
                    round_rect(sc2, 0, 0, cw - 12, 60, 10); sc2.clip()
                    sc2.rectangle(0, 0, cw, 70); fill(sc2, rad(cw / 2 - 6, 14, 5, cw / 2 - 6, 24, 90, ["#34466b", "#1b2438"]))
                    ellipse(sc2, cw / 2 - 2, 56, 22, 3); fill(sc2, (0, 0, 0, 0.25))
                    draw_dino(sc2, cw / 2 - 2, 56, dict(skin=s, phase=1.2, t=0.3, scale=0.72))
                    self.thumbs[key] = ss
                blit(c, self.thumbs[key], x + 6, y + 6, self.asset_scale)
            text(c, s["name"], x + cw / 2, y + 80, 13, align="center")
            if sel:
                self.check(c, x + cw - 14, y + 14)

        label("Màn chơi", 200)
        opts = [(s["id"], s["name"], [s]) for s in STAGES] + [("journey", f"Hành trình ({JOURNEY_EVERY} đ/màn)", STAGES)]
        for i, (sid, name, lst) in enumerate(opts):
            x, y, sel = x0 + i * (cw + gap), 208, sid == self.settings["stage"]
            self.card(c, x, y, cw, 76, sel, lambda sid=sid: self.select("stage", sid))
            c.save(); round_rect(c, x + 6, y + 6, cw - 12, 46, 9); c.clip()
            blit(c, self.thumb(sid, lst, cw - 12, 46), x + 6, y + 6)
            c.restore()
            text(c, name, x + cw / 2, y + 68, 12.5, align="center")
            if sel:
                self.check(c, x + cw - 14, y + 14)

        label("Độ khó", 304)
        lw = (len(SKINS) * cw + (len(SKINS) - 1) * gap - 3 * gap) / 4
        for i, lv in enumerate(LEVELS):
            x, y, sel = x0 + i * (lw + gap), 312, lv["id"] == self.settings["level"]
            self.card(c, x, y, lw, 38, sel, lambda lv=lv: self.select("level", lv["id"]))
            circle(c, x + 20, y + 19, 8); fill(c, LEVEL_COLORS[lv["id"]])
            text(c, lv["name"], x + 36, y + 18, 15)
            hi = self.hi(lv["id"])
            text(c, lv["desc"] + (f" · kỷ lục {hi}" if hi else ""), x + 36, y + 32, 11, "#93a0b8", bold=False)
            if sel:
                self.check(c, x + lw - 16, y + 19)

        bw, by = 290, 358
        bx = WIN_W / 2 - bw - 8
        round_rect(c, bx, by, bw, 32, 12); fill(c, vgrad(by, by + 32, ["#5ee083", "#33b457"]))
        text(c, "Chơi bằng khuôn mặt (F)", bx + bw / 2, by + 21, 16, "#06240f", align="center")
        self.hit(bx, by, bw, 32, self.request_face)
        bx2 = WIN_W / 2 + 8
        round_rect(c, bx2, by, bw, 32, 12); fill(c, "#222d44", preserve=True); stroke(c, "#2a3650", 1)
        text(c, "Chơi bằng bàn phím (K)", bx2 + bw / 2, by + 21, 16, align="center")
        self.hit(bx2, by, bw, 32, self.keyboard_clicked)

    def keyboard_clicked(self):
        self.sfx.play("click")
        self.start_game(False)

    def select(self, key, val):
        self.sfx.play("click")
        self.settings[key] = val
        self.save()
        if key == "stage":
            r = self.run
            r["prev"], r["stage"], r["fade"], r["ambient"] = r["stage"], self.stage_for(0), 0.0, []

    # ---------------------------------------------------------------- sự kiện
    def click(self, x, y):
        for hx, hy, hw, hh, fn in reversed(self.hits):
            if hx <= x <= hx + hw and hy <= y <= hy + hh:
                if isinstance(fn, tuple):
                    self.drag = fn
                    self.drag_to(x)
                else:
                    fn()
                return True
        return False

    def drag_to(self, x):
        _, key, sx, sw, lo, hi_ = self.drag
        v = lo + (hi_ - lo) * min(1, max(0, (x - sx) / sw))
        setattr(self.face, key, round(v, 3))

    def on_key(self, key, down):
        k = pygame
        if key in (k.K_SPACE, k.K_UP, k.K_w):
            if down and not self.keys["held"]:
                self.keys["jump"] = True
            self.keys["held"] = down
        elif key in (k.K_DOWN, k.K_s):
            self.keys["duck"] = down
        if not down:
            return True
        if key == k.K_q:
            return False
        if key in (k.K_ESCAPE, k.K_m):
            if self.mode != "menu":
                self.open_menu()
            else:
                return key != k.K_ESCAPE or True
        elif key == k.K_p and self.mode == "play":
            self.paused = not self.paused
        elif key == k.K_c:
            self.calibrate_clicked()
        elif key == k.K_LEFTBRACKET:
            self.face.jaw_on = max(0.15, round(self.face.jaw_on - 0.05, 2))
        elif key == k.K_RIGHTBRACKET:
            self.face.jaw_on = min(0.8, round(self.face.jaw_on + 0.05, 2))
        elif self.mode == "menu" and key == k.K_f:
            self.request_face()
        elif self.mode == "menu" and key in (k.K_k, k.K_RETURN):
            self.keyboard_clicked()
        return True

    def poll_camera(self):
        f = self.face
        if self.waiting_camera and f.ctrl is None:
            self.cam_delay -= 1
            if self.cam_delay <= 0:
                from face_control import FaceController
                f.ctrl = FaceController(self.camera_index).start()
            return
        f.update()
        if self.waiting_camera:
            if f.ctrl and f.ctrl.error:
                self.status, self.waiting_camera = f.ctrl.error + " – hãy chơi bằng bàn phím", False
            elif f.ready:
                self.status, self.waiting_camera = "", False
                if self.mode == "menu":
                    self.start_game(True)


# ---------------------------------------------------------------- vòng lặp chính
def run(args):
    pygame.init()
    scale = args.scale
    screen = pygame.display.set_mode((int(WIN_W * scale), int(H * scale)))
    pygame.display.set_caption("Khủng long chạy bộ – điều khiển bằng khuôn mặt")
    game = Game(args.camera, scale)
    surf, ctx = surface(WIN_W, H, scale)
    clock = pygame.time.Clock()
    acc, running = 0.0, True
    for st in STAGES:  # dựng trước ảnh xem trước của menu
        game.thumb(st["id"], [st], 138, 46)
    while running:
        dt = min(0.05, clock.tick(120) / 1000)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type in (pygame.KEYDOWN, pygame.KEYUP):
                if not game.on_key(e.key, e.type == pygame.KEYDOWN):
                    running = False
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                mx, my = e.pos[0] / scale, e.pos[1] / scale
                if not game.click(mx, my) and mx < W and game.mode != "menu":
                    game.keys["jump"] = True
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                game.drag = None
            elif e.type == pygame.MOUSEMOTION and game.drag:
                game.drag_to(e.pos[0] / scale)
        game.poll_camera()
        inp = game.gather_input()
        acc += dt
        while acc >= STEP:
            game.tick(STEP, inp)
            acc -= STEP
        game.render(ctx)
        surf.flush()
        img = pygame.image.frombuffer(surf.get_data(), (surf.get_width(), surf.get_height()), "BGRA")
        screen.blit(img, (0, 0))
        pygame.display.flip()
    if game.face.ctrl:
        game.face.ctrl.stop()
    pygame.quit()


def selftest(out_dir):
    """chạy không cửa sổ: chụp menu và từng màn chơi (bot tự chơi) ra file PNG"""
    os.makedirs(out_dir, exist_ok=True)
    random.seed(3)
    game = Game(headless=True)
    game.settings["hi"] = {}
    surf, ctx = surface(WIN_W, H)
    t0 = time.time()
    for _ in range(120):
        game.tick(STEP, dict(holding=False, duck=False))
    game.render(ctx); surf.write_to_png(os.path.join(out_dir, "menu.png"))
    frames, rt = 0, 0.0
    for st in STAGES:
        game.settings["stage"] = st["id"]
        game.start_game(False)
        game.keys["jump"] = True
        for i in range(60 * 5):
            b = game.bot_input()
            if b["jump"]:
                game.keys["jump"] = True
            inp = game.gather_input()
            inp["duck"] = b["duck"]
            for _ in range(2):
                game.tick(STEP, inp)
            if i % 4 == 0:
                t1 = time.time(); game.render(ctx); rt += time.time() - t1; frames += 1
            if game.mode == "over":
                break
        game.render(ctx); surf.write_to_png(os.path.join(out_dir, f"stage_{st['id']}.png"))
        print(st["id"], game.mode, game.score())
    game.die(); game.time += 1
    game.render(ctx); surf.write_to_png(os.path.join(out_dir, "over.png"))
    print(f"selftest ok trong {time.time() - t0:.1f}s, vẽ trung bình {rt / max(1, frames) * 1000:.1f} ms/khung")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0, help="chỉ số webcam (mặc định 0)")
    ap.add_argument("--scale", type=float, default=1.0, help="phóng to cửa sổ, ví dụ 1.3")
    ap.add_argument("--selftest", metavar="DIR", help="chạy thử không giao diện, lưu ảnh vào DIR")
    a = ap.parse_args()
    if a.selftest:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        selftest(a.selftest)
    else:
        run(a)
