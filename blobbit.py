#!/usr/bin/env python3
import json
import math
import random
import sys
import time
from pathlib import Path

from PyQt5 import QtCore, QtGui, QtWidgets

STATE_PATH = Path(__file__).with_name("blobbit_state.json")
LINES_PATH = Path(__file__).with_name("blobbit_lines.txt")
W = 160
H = 160
TICK_MS = 33

SKINS = {
    "mint": {
        "name": "Mint",
        "body": "#5FF0B8",
        "body_dark": "#1FA97A",
        "body_deep": "#12845E",
        "body_light": "#D8FFF1",
        "glow": "#7FFFD0",
        "cheek": "#FF9FB5",
        "eye": "#12352E",
    },
    "coral": {
        "name": "Coral",
        "body": "#FF8F7F",
        "body_dark": "#E05A52",
        "body_deep": "#B8423A",
        "body_light": "#FFE2DD",
        "glow": "#FFB0A4",
        "cheek": "#FFB0C2",
        "eye": "#3A1D1B",
    },
    "lilac": {
        "name": "Lilac",
        "body": "#B79CFF",
        "body_dark": "#7A63E0",
        "body_deep": "#5A45B8",
        "body_light": "#EFE8FF",
        "glow": "#D0C0FF",
        "cheek": "#FFB3CA",
        "eye": "#241C3A",
    },
    "aqua": {
        "name": "Aqua",
        "body": "#66D2FF",
        "body_dark": "#2A98E0",
        "body_deep": "#1C6FB3",
        "body_light": "#E2F7FF",
        "glow": "#A8E8FF",
        "cheek": "#FFB3C8",
        "eye": "#132A3A",
    },
    "sun": {
        "name": "Sun",
        "body": "#FFD45E",
        "body_dark": "#E6A81E",
        "body_deep": "#C47F10",
        "body_light": "#FFF6C9",
        "glow": "#FFE88A",
        "cheek": "#FFB3A8",
        "eye": "#3A2A10",
    },
}


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def qc(color, alpha=255):
    c = QtGui.QColor(color)
    c.setAlpha(alpha)
    return c


def blend(c1, c2, t):
    a = QtGui.QColor(c1)
    b = QtGui.QColor(c2)
    r = int(lerp(a.red(), b.red(), t))
    g = int(lerp(a.green(), b.green(), t))
    b_ = int(lerp(a.blue(), b.blue(), t))
    al = int(lerp(a.alpha(), b.alpha(), t))
    return QtGui.QColor(r, g, b_, al)


def load_lines():
    defaults = [
        "hi, i'm blobbit",
        "boop me :)",
        "you got this",
        "drink some water",
        "tiny blob, big dreams",
        "soft vibes only",
        "one small step at a time",
        "i'm just a blob",
    ]
    try:
        if LINES_PATH.exists():
            lines = [l.strip() for l in LINES_PATH.read_text().splitlines() if l.strip() and not l.strip().startswith("#")]
            if lines:
                return lines
    except Exception:
        pass
    return defaults


class Blobbit(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Blobbit")
        self.setFixedSize(W, H)
        self.setWindowFlags(
            QtCore.Qt.FramelessWindowHint
            | QtCore.Qt.WindowStaysOnTopHint
            | QtCore.Qt.Tool
        )
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
        self.setAttribute(QtCore.Qt.WA_NoSystemBackground, True)

        self.state = self.load_state()
        self.lines = load_lines()
        self.skin_name = self.state.get("skin", "mint")
        self.skin = SKINS.get(self.skin_name, SKINS["mint"])
        self.mood = float(self.state.get("mood", 75))
        self.energy = float(self.state.get("energy", 75))
        self.xp = int(self.state.get("xp", 0))
        self.level = int(self.state.get("level", 1))
        self.always_on_top = bool(self.state.get("always_on_top", True))
        self.chill = bool(self.state.get("chill", False))

        self.mode = "idle"
        self.last_interaction = time.time()
        self.last_save = time.time()
        self.last_line_reload = time.time()
        self.breath = 0.0
        self.bounce = 0.0
        self.squish = 1.0
        self.squish_v = 0.0
        self.wobble = 0.0
        self.blink = 0.0
        self.next_blink = time.time() + random.uniform(1.8, 3.8)
        self.particles = []
        self.bubble = None
        self.bubble_until = 0.0
        self.next_auto_say = time.time() + random.uniform(12.0, 25.0)
        self.click_times = []
        self.dragging = False
        self.drag_offset = QtCore.QPoint()
        self.press_pos = QtCore.QPoint()
        self.moved = False
        self.next_drift = time.time() + random.uniform(2.0, 4.0)
        self.face_dir = 0.0
        self.face_dir_v = 0.0
        self.sleeping = False
        self.glow_phase = 0.0
        self.idle_look = 0.0
        self.next_idle_look = time.time() + random.uniform(2.0, 4.0)

        self.apply_topmost()
        self.place_initial()
        self.build_menu()
        self.say(random.choice(self.lines), 2.8)

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(TICK_MS)

    def load_state(self):
        try:
            if STATE_PATH.exists():
                data = json.loads(STATE_PATH.read_text())
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    def save_state(self):
        self.state.update({
            "skin": self.skin_name,
            "mood": round(self.mood, 2),
            "energy": round(self.energy, 2),
            "xp": self.xp,
            "level": self.level,
            "x": self.x(),
            "y": self.y(),
            "always_on_top": self.always_on_top,
            "chill": self.chill,
        })
        try:
            STATE_PATH.write_text(json.dumps(self.state, indent=2))
        except Exception:
            pass

    def place_initial(self):
        screen = QtWidgets.QApplication.primaryScreen().availableGeometry()
        x = self.state.get("x")
        y = self.state.get("y")
        if isinstance(x, int) and isinstance(y, int):
            x = int(clamp(x, screen.left(), screen.right() - W))
            y = int(clamp(y, screen.top(), screen.bottom() - H))
        else:
            x = screen.right() - W - 60
            y = screen.bottom() - H - 80
        self.move(x, y)

    def apply_topmost(self):
        flags = self.windowFlags()
        if self.always_on_top:
            flags |= QtCore.Qt.WindowStaysOnTopHint
        else:
            flags &= ~QtCore.Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def build_menu(self):
        self.menu = QtWidgets.QMenu(self)
        skin_menu = self.menu.addMenu("Skin")
        for key, val in SKINS.items():
            act = skin_menu.addAction(val["name"])
            act.triggered.connect(lambda checked=False, n=key: self.set_skin(n))
        self.menu.addAction("Say something", self.say_random)
        self.menu.addAction("Reload lines file", self.reload_lines)
        self.menu.addAction("Toggle chill mode", self.toggle_chill)
        self.menu.addAction("Sleep / Wake", self.toggle_sleep)
        self.menu.addAction("Toggle always on top", self.toggle_top)
        self.menu.addSeparator()
        self.menu.addAction("Reset", self.reset_stats)
        self.menu.addAction("Quit", self.quit_app)

    def set_skin(self, name):
        self.skin_name = name
        self.skin = SKINS.get(name, SKINS["mint"])
        self.ping()
        self.say_random()
        self.save_state()
        self.update()

    def reload_lines(self):
        self.lines = load_lines()
        self.say("lines reloaded", 1.6)

    def toggle_chill(self):
        self.chill = not self.chill
        self.say("chill mode on" if self.chill else "chill mode off", 1.6)
        self.save_state()

    def toggle_sleep(self):
        if self.sleeping:
            self.wake()
        else:
            self.go_sleep()
        self.save_state()

    def toggle_top(self):
        self.always_on_top = not self.always_on_top
        self.apply_topmost()
        self.save_state()

    def reset_stats(self):
        self.mood = 75
        self.energy = 75
        self.xp = 0
        self.level = 1
        self.mode = "idle"
        self.sleeping = False
        self.say("fresh blob", 1.6)
        self.save_state()

    def quit_app(self):
        self.save_state()
        QtWidgets.QApplication.quit()

    def say(self, text, seconds=2.4):
        self.bubble = text
        self.bubble_until = time.time() + seconds

    def say_random(self):
        self.lines = load_lines() or self.lines
        if self.lines:
            self.say(random.choice(self.lines), random.uniform(2.2, 3.6))

    def ping(self):
        self.squish = 0.88
        self.squish_v = 0.0
        self.bounce = max(self.bounce, 5.0)

    def mousePressEvent(self, e):
        if e.button() == QtCore.Qt.LeftButton:
            self.press_pos = e.globalPos()
            self.drag_offset = e.globalPos() - self.frameGeometry().topLeft()
            self.dragging = False
            self.moved = False
        elif e.button() in (QtCore.Qt.RightButton, QtCore.Qt.MiddleButton):
            self.menu.exec_(e.globalPos())

    def mouseMoveEvent(self, e):
        if not (e.buttons() & QtCore.Qt.LeftButton):
            return
        delta = e.globalPos() - self.press_pos
        if abs(delta.x()) > 4 or abs(delta.y()) > 4:
            self.dragging = True
            self.moved = True
        if self.dragging:
            pos = e.globalPos() - self.drag_offset
            screen = QtWidgets.QApplication.primaryScreen().availableGeometry()
            nx = int(clamp(pos.x(), screen.left() - 30, screen.right() - 40))
            ny = int(clamp(pos.y(), screen.top() - 30, screen.bottom() - 40))
            self.move(nx, ny)
            self.mode = "startled"
            self.wobble = min(self.wobble + 0.25, 2.2)
            self.face_dir = clamp(delta.x() / 80.0, -1.0, 1.0)
            self.last_interaction = time.time()

    def mouseReleaseEvent(self, e):
        if e.button() != QtCore.Qt.LeftButton:
            return
        if self.moved:
            self.save_state()
            self.mode = "idle" if not self.sleeping else "sleepy"
            return
        self.handle_click()

    def mouseDoubleClickEvent(self, e):
        if e.button() != QtCore.Qt.LeftButton:
            return
        if self.sleeping:
            self.wake()
            return
        self.last_interaction = time.time()
        action = random.choice(["spin", "hop", "talk", "spin"])
        if action == "spin":
            self.wobble = 5.5
            self.spawn_particles(10)
        elif action == "hop":
            self.bounce = 16.0
        else:
            self.say_random()
        self.gain_xp(3)

    def handle_click(self):
        now = time.time()
        self.last_interaction = now
        if self.sleeping:
            self.wake()
            return
        self.click_times = [t for t in self.click_times if now - t < 1.2]
        self.click_times.append(now)
        self.squish = 0.72
        self.squish_v = 0.0
        self.bounce = 9.0
        self.mood = clamp(self.mood + 3, 0, 100)
        self.energy = clamp(self.energy - 0.8, 0, 100)
        self.gain_xp(2)
        self.spawn_particles(8)
        if len(self.click_times) >= 5:
            self.mode = "excited"
            self.wobble = 2.8
            self.spawn_particles(18)
            self.click_times = []
            self.gain_xp(5)
            self.say_random()
        else:
            self.mode = "happy"
            if random.random() < 0.35:
                self.say_random()

    def gain_xp(self, amount):
        self.xp += amount
        needed = 20 + (self.level - 1) * 10
        if self.xp >= needed:
            self.xp -= needed
            self.level += 1
            self.spawn_particles(20)
            self.mood = clamp(self.mood + 10, 0, 100)
            self.bounce = 12.0
            self.say(f"level up! lv.{self.level}", 2.0)

    def go_sleep(self):
        self.sleeping = True
        self.mode = "sleepy"
        self.say("zzz...", 2.0)

    def wake(self):
        self.sleeping = False
        self.mode = "happy"
        self.bounce = 8.0
        self.last_interaction = time.time()
        self.say_random()

    def spawn_particles(self, n):
        cx, cy = W * 0.5, H * 0.62
        colors = [self.skin["body_light"], self.skin["glow"], "#FFFFFF", self.skin["body"]]
        for _ in range(n):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(0.8, 3.8)
            self.particles.append({
                "x": cx + random.uniform(-16, 16),
                "y": cy + random.uniform(-12, 12),
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd - random.uniform(0.4, 2.0),
                "life": random.uniform(14, 26),
                "max": 26.0,
                "r": random.uniform(1.2, 3.0),
                "color": random.choice(colors),
            })

    def update_physics(self):
        now = time.time()
        self.glow_phase += 0.03

        if now - self.last_line_reload > 8:
            self.lines = load_lines() or self.lines
            self.last_line_reload = now

        if now >= self.next_blink:
            self.blink = 1.0
            self.next_blink = now + random.uniform(2.2, 4.8)
        self.blink = max(0.0, self.blink - 0.16)

        target = 1.0
        self.squish_v += (target - self.squish) * 0.24
        self.squish_v *= 0.74
        self.squish += self.squish_v
        self.squish = clamp(self.squish, 0.62, 1.28)

        self.bounce *= 0.86
        if abs(self.bounce) < 0.25:
            self.bounce = 0.0
        self.wobble *= 0.90
        if abs(self.wobble) < 0.04:
            self.wobble = 0.0

        speed = 0.05 if self.sleeping else (0.08 if self.mode != "excited" else 0.16)
        if self.chill and not self.sleeping:
            speed = 0.04
        self.breath += speed

        idle_for = now - self.last_interaction
        if idle_for > 90 and not self.sleeping:
            self.go_sleep()
        if self.sleeping:
            self.energy = clamp(self.energy + 0.03, 0, 100)
            self.mood = clamp(self.mood + 0.01, 0, 100)
        else:
            self.energy = clamp(self.energy - 0.0018, 0, 100)
            if idle_for > 20:
                self.mood = clamp(self.mood - 0.003, 0, 100)

        if not self.sleeping and self.mode in ("happy", "startled") and self.bounce < 1 and self.wobble < 0.2:
            self.mode = "idle"
        if not self.sleeping and self.mode == "excited" and self.wobble < 0.2:
            self.mode = "idle"

        if not self.sleeping and now >= self.next_auto_say and now >= self.bubble_until:
            if random.random() < 0.65:
                self.say_random()
            self.next_auto_say = now + random.uniform(18.0, 40.0)

        if now >= self.next_idle_look:
            self.idle_look = random.uniform(-1.0, 1.0) if random.random() < 0.7 else 0.0
            self.next_idle_look = now + random.uniform(1.8, 4.0)
        target_look = 0.0 if self.sleeping else self.idle_look
        if self.dragging:
            target_look = self.face_dir
        self.face_dir_v += (target_look - self.face_dir) * 0.12
        self.face_dir_v *= 0.75
        self.face_dir += self.face_dir_v
        self.face_dir = clamp(self.face_dir, -1.2, 1.2)

        alive = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.10
            p["vx"] *= 0.99
            p["life"] -= 1
            if p["life"] > 0:
                alive.append(p)
        self.particles = alive

        if not self.dragging and not self.sleeping and not self.chill:
            self.update_drift(now)

        if now - self.last_save > 10:
            self.save_state()
            self.last_save = now

    def update_drift(self, now):
        if now < self.next_drift:
            return
        screen = QtWidgets.QApplication.primaryScreen().availableGeometry()
        pos = self.pos()
        dx = random.randint(-30, 30)
        dy = random.randint(-16, 16)
        if random.random() < 0.15:
            dx = random.randint(-100, 100)
            dy = random.randint(-50, 50)
        nx = int(clamp(pos.x() + dx, screen.left(), screen.right() - W))
        ny = int(clamp(pos.y() + dy, screen.top(), screen.bottom() - H))
        self.move(nx, ny)
        self.idle_look = clamp(dx / 60.0, -1, 1)
        self.next_drift = now + random.uniform(2.8, 5.5)

    def body_points(self, cx, cy, rx, ry, wobble, squish):
        pts = []
        n = 52
        for i in range(n):
            a = (math.tau * i) / n
            r = 1.0
            r += 0.040 * math.sin(a * 2 + self.breath * 0.8)
            r += 0.028 * math.sin(a * 3 - self.breath * 0.5)
            r += 0.015 * math.sin(a * 5 + self.breath * 1.2)
            r += 0.04 * max(0, math.sin(a))
            r -= 0.02 * max(0, -math.sin(a))
            r += 0.03 * math.sin(a * 4 + self.breath * 2.0) * wobble
            width_mul = 1.0 + (1.0 - squish) * 0.55
            height_mul = squish
            px = cx + math.cos(a) * rx * r * width_mul
            py = cy + math.sin(a) * ry * r * height_mul
            pts.append(QtCore.QPointF(px, py))
        return pts

    def make_path(self, pts):
        path = QtGui.QPainterPath()
        if not pts:
            return path
        # smooth closed curve through points
        n = len(pts)
        def mid(a, b):
            return QtCore.QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
        start = mid(pts[-1], pts[0])
        path.moveTo(start)
        for i in range(n):
            p1 = pts[i]
            p2 = pts[(i + 1) % n]
            path.quadTo(p1, mid(p1, p2))
        path.closeSubpath()
        return path

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, True)

        s = self.skin
        breath = math.sin(self.breath) * (2.0 if not self.sleeping else 1.0)
        bounce = self.bounce
        squish = self.squish
        wobble = self.wobble
        cx = W * 0.5 + math.sin(self.breath * 1.2) * wobble * 1.8
        cy = H * 0.66 - bounce + breath * 0.3
        rx = 38
        ry = 34

        # blob only (transparent background)
        rim_path = self.make_path(self.body_points(cx + 1.5, cy + 2.5, rx * 1.02, ry * 1.02, wobble, squish))
        p.fillPath(rim_path, qc(s["body_deep"]))

        base_path = self.make_path(self.body_points(cx, cy, rx, ry, wobble, squish))
        p.fillPath(base_path, qc(s["body"]))

        shade_path = self.make_path(self.body_points(cx + 4, cy + 7, rx * 0.90, ry * 0.88, wobble * 0.7, squish))
        p.fillPath(shade_path, blend(qc(s["body"]), qc(s["body_dark"]), 0.35))

        belly_path = self.make_path(self.body_points(cx - 6, cy - 6, rx * 0.72, ry * 0.66, wobble * 0.4, squish))
        p.fillPath(belly_path, blend(qc(s["body"]), qc(s["body_light"]), 0.45))

        gloss_path = self.make_path(self.body_points(cx - 10, cy - 12, rx * 0.46, ry * 0.36, wobble * 0.2, squish))
        p.fillPath(gloss_path, blend(qc(s["body_light"]), QtGui.QColor("#FFFFFF"), 0.35))

        # highlight
        hx = cx - rx * 0.32
        hy = cy - ry * 0.40 + breath * 0.2
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(blend(qc(s["body_light"]), QtGui.QColor("#FFFFFF"), 0.85))
        p.drawEllipse(QtCore.QPointF(hx, hy - 1), 12, 8)
        p.setBrush(blend(qc(s["body_light"]), QtGui.QColor("#FFFFFF"), 0.65))
        p.drawEllipse(QtCore.QPointF(hx - 1, hy + 6), 5, 3)

        # rim light
        rim_light_path = self.make_path(self.body_points(cx - 1, cy - 1, rx * 0.98, ry * 0.98, wobble, squish))
        p.strokePath(rim_light_path, QtGui.QPen(blend(qc(s["body_light"]), QtGui.QColor("#FFFFFF"), 0.35), 1.2))

        # cheeks
        cheek_y = cy + 9 + breath * 0.2
        cheek_dx = 24
        cheek_color = blend(qc(s["cheek"]), qc(s["body"]), 0.18)
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(cheek_color)
        for side in (-1, 1):
            ccx = cx + side * cheek_dx + self.face_dir * 1.5
            p.drawEllipse(QtCore.QPointF(ccx, cheek_y), 7, 4.5)

        self.draw_eyes(p, s, cx, cy, breath)
        self.draw_mouth(p, s, cx, cy, breath)

        # particles
        for part in self.particles:
            a = clamp(part["life"] / part["max"], 0, 1)
            r = part["r"] * (0.4 + a)
            col = QtGui.QColor(part["color"])
            col.setAlpha(int(180 * a))
            p.setBrush(col)
            p.setPen(QtCore.Qt.NoPen)
            p.drawEllipse(QtCore.QPointF(part["x"], part["y"]), r, r)

        # speech bubble
        if self.bubble and time.time() < self.bubble_until:
            self.draw_bubble(p, cx, cy - ry - 18, self.bubble)

        p.end()

    def draw_eyes(self, p, s, cx, cy, breath):
        eye_y = cy - 4 + breath * 0.2
        eye_dx = 14
        look = self.face_dir * 2.8
        look_y = -0.8 if self.mode == "happy" else 0.0
        dark = blend(qc(s["eye"]), QtGui.QColor("#000000"), 0.15)

        if self.sleeping or self.blink > 0.5:
            pen = QtGui.QPen(dark, 2.2, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(QtCore.Qt.NoBrush)
            for side in (-1, 1):
                ex = cx + side * eye_dx
                path = QtGui.QPainterPath()
                path.moveTo(ex - 6, eye_y)
                path.quadTo(ex, eye_y + 4, ex + 6, eye_y)
                p.drawPath(path)
            return

        for side in (-1, 1):
            ex = cx + side * eye_dx
            ew, eh = 7.5, 9.5
            p.setPen(QtGui.QPen(blend(qc(s["eye"]), QtGui.QColor("#000000"), 0.1), 1.6))
            p.setBrush(QtGui.QColor("#FBFDFF"))
            p.drawEllipse(QtCore.QPointF(ex, eye_y), ew, eh)

            ix = ex + look * 0.6
            iy = eye_y + look_y + 1.5
            p.setPen(QtCore.Qt.NoPen)
            p.setBrush(qc(s["eye"]))
            p.drawEllipse(QtCore.QPointF(ix, iy), 4.5, 4.5)
            p.setBrush(QtGui.QColor("#0A0D10"))
            p.drawEllipse(QtCore.QPointF(ix, iy), 2.3, 2.3)
            p.setBrush(QtGui.QColor("#FFFFFF"))
            p.drawEllipse(QtCore.QPointF(ix - 2.1, iy - 2.6), 1.1, 1.1)
            p.setBrush(QtGui.QColor("#DCEFFF"))
            p.drawEllipse(QtCore.QPointF(ix + 1.4, iy + 1.3), 0.8, 0.8)

    def draw_mouth(self, p, s, cx, cy, breath):
        mouth_y = cy + 18 + breath * 0.2
        color = blend(qc(s["eye"]), QtGui.QColor("#000000"), 0.2)
        pen = QtGui.QPen(color, 2.0, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap)
        p.setPen(pen)
        if self.sleeping:
            p.setBrush(blend(qc(s["body_dark"]), QtGui.QColor("#8A3A4A"), 0.35))
            p.drawEllipse(QtCore.QPointF(cx, mouth_y + 2), 3.2, 3.8)
        elif self.mode == "excited":
            p.setPen(QtGui.QPen(color, 1.8))
            p.setBrush(QtGui.QColor("#2A1520"))
            p.drawEllipse(QtCore.QPointF(cx, mouth_y + 2), 7.5, 6.5)
            p.setPen(QtCore.Qt.NoPen)
            p.setBrush(QtGui.QColor("#E86C86"))
            p.drawEllipse(QtCore.QPointF(cx, mouth_y + 5), 4, 3)
        elif self.mood > 45:
            path = QtGui.QPainterPath()
            path.moveTo(cx - 8, mouth_y - 1)
            path.quadTo(cx, mouth_y + 7, cx + 8, mouth_y - 1)
            p.setBrush(QtCore.Qt.NoBrush)
            p.drawPath(path)
        elif self.mood > 20:
            p.drawLine(QtCore.QPointF(cx - 5, mouth_y + 1), QtCore.QPointF(cx + 5, mouth_y + 1))
        else:
            path = QtGui.QPainterPath()
            path.moveTo(cx - 7, mouth_y + 5)
            path.quadTo(cx, mouth_y - 2, cx + 7, mouth_y + 5)
            p.setBrush(QtCore.Qt.NoBrush)
            p.drawPath(path)

    def draw_bubble(self, p, x, y, text):
        font = QtGui.QFont()
        font.setPointSize(9)
        font.setBold(True)
        p.setFont(font)
        fm = QtGui.QFontMetrics(font)
        tw = min(150, fm.horizontalAdvance(text) + 18)
        # wrap simple if too long
        lines = []
        if fm.horizontalAdvance(text) > 150:
            words = text.split()
            cur = ""
            for w in words:
                test = (cur + " " + w).strip()
                if fm.horizontalAdvance(test) <= 132:
                    cur = test
                else:
                    if cur:
                        lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
        else:
            lines = [text]
        tw = max([fm.horizontalAdvance(l) for l in lines] + [40]) + 18
        th = 12 + len(lines) * (fm.height() + 1)
        bx = clamp(x - tw / 2, 6, W - tw - 6)
        by = clamp(y - th - 10, 4, H - 120)
        rect = QtCore.QRectF(bx, by, tw, th)

        # tail
        tail = QtGui.QPolygonF([
            QtCore.QPointF(clamp(x - 6, bx + 12, bx + tw - 12), by + th - 1),
            QtCore.QPointF(clamp(x + 6, bx + 12, bx + tw - 12), by + th - 1),
            QtCore.QPointF(clamp(x, bx + 14, bx + tw - 14), by + th + 8),
        ])
        bubble_color = QtGui.QColor("#FFFDF7")
        bubble_color.setAlpha(235)
        border = QtGui.QColor("#2A2A2A")
        border.setAlpha(220)

        p.setPen(QtGui.QPen(border, 1.4))
        p.setBrush(bubble_color)
        p.drawRoundedRect(rect, 9, 9)
        p.drawPolygon(tail)
        # cover tail border seam
        p.setPen(QtCore.Qt.NoPen)
        p.drawRect(QtCore.QRectF(clamp(x - 5, bx + 13, bx + tw - 13), by + th - 2, 10, 3))

        p.setPen(QtGui.QColor("#1E2A2A"))
        ytxt = by + 8 + fm.ascent()
        for line in lines:
            p.drawText(QtCore.QPointF(bx + 9, ytxt), line)
            ytxt += fm.height() + 1

    def tick(self):
        try:
            if not self.dragging:
                self.update_physics()
            else:
                self.breath += 0.05
                self.wobble *= 0.96
                self.glow_phase += 0.03
            self.update()
        except Exception:
            pass

    def closeEvent(self, e):
        self.save_state()
        super().closeEvent(e)


def main():
    app = QtWidgets.QApplication(sys.argv)
    w = Blobbit()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
