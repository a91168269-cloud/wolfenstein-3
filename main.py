import os
import sys
import math
from kivy.core.image import Image as CoreImage
BASE = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))

EXT_DIR = "/storage/emulated/0/Android/data/org.wolfenstein.wolfenstein3/files"
try:
    os.makedirs(os.path.join(EXT_DIR, "textures"), exist_ok=True)
    os.makedirs(os.path.join(EXT_DIR, "sounds"), exist_ok=True)
except Exception:
    pass

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Ellipse
from kivy.core.text import Label as CoreLabel
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp

world_map = [
    "111111111111111111111111111111",
    "100000100000000400000001600001",
    "100000100000000400000001600001",
    "100100000100000000040001606601",
    "100000100000000400000001600001",
    "111011111112221144404441660661",
    "100000000002020150000051000001",
    "100000000002020150050051006601",
    "100100000002020150000051000001",
    "100000000002020155505551660661",
    "111111111112021100000001600001",
    "100000000002020000010001600001",
    "100100100002020100000001600001",
    "100000000002020111101111660661",
    "111011111112021133303331000001",
    "100000000000000130000031066601",
    "100000000000000130000031000001",
    "100100000100000130000031660661",
    "100000000000000000000031600001",
    "100000000100000130000031600001",
    "100100000000000130000031600001",
    "100000000000000130000031666661",
    "100000000000000133303331600001",
    "111111011111111111101111600001",
    "600000000000600000000000000001",
    "606660006660606660006660666601",
    "600000000000000000000000000001",
    "606660006660606660006660666601",
    "600000000000600000000000000001",
    "666666666666666666666666666661"
]
props = [
    (2.5, 2.5, "p"), (4.5, 2.5, "c"), (8.5, 2.5, "p"), (17.5, 2.5, "c"), (20.5, 3.5, "p"),
    (11.5, 6.5, "t"), (13.5, 6.5, "t"), (11.5, 11.5, "t"), (13.5, 11.5, "t"),
    (17.5, 7.5, "t"), (21.5, 7.5, "t"), (4.5, 16.5, "p"), (8.5, 19.5, "c"),
    (18.5, 16.5, "p"), (21.5, 16.5, "p"), (18.5, 20.5, "p"), (21.5, 20.5, "p"),
    (26.5, 2.5, "t"), (26.5, 11.5, "p"), (26.5, 19.5, "c"), (4.5, 26.5, "t"), (15.5, 26.5, "c"), (24.5, 26.5, "t")
]

def load_tex(fn):
    ext_p = os.path.join(EXT_DIR, "textures", fn)
    if os.path.exists(ext_p):
        return CoreImage(ext_p).texture
    return CoreImage(os.path.join(BASE, "textures", fn)).texture

def load_snd(fn, fallback=None):
    for root in (EXT_DIR, BASE):
        for folder in ("sounds", "sounds2"):
            p = os.path.join(root, folder, fn)
            snd = SoundLoader.load(p + ".wav") or SoundLoader.load(p + ".mp3")
            if snd:
                return snd
    return fallback

class WolfGame(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.in_menu = True
        self.touch_mode = True
        self.shift_lock = False
        self.lbl_cache = {}
        self.keys = set()
        self.joy_axes = [0.0, 0.0, 0.0, 0.0]
        self.last_mx, self.last_my = None, None
        self.move_touch, self.move_kx, self.move_ky = None, 0.0, 0.0
        self.look_touch, self.look_kx, self.look_ky = None, 0.0, 0.0
        self.fire_touch, self.auto_cd = None, 0.0
        self.bgm = load_snd("bgm")
        if self.bgm:
            self.bgm.loop, self.bgm.volume = True, 0.6
            self.bgm.play()
        s_def = load_snd("shoot")
        self.snds = {
            0: load_snd("punch", s_def), 1: s_def, 2: load_snd("sg_shoot", s_def),
            3: load_snd("smg_shoot", s_def), 4: load_snd("rpg_shoot", s_def), 5: load_snd("mg_shoot", s_def)
        }
        self.snd_win = load_snd("win")
        self.snd_hurt = load_snd("hurt")
        self.snd_rel = load_snd("reload")
        self.snd_cock = load_snd("cock")
        names = ("fist", "gun", "sg", "smg", "rpg", "mg")
        self.tex = {i: (load_tex(n + ".png"), load_tex(n + "_fire.png"), load_tex(n + "_reload.png"), load_tex(n + "_cock.png")) for i, n in enumerate(names)}
        self.reset_game()
        Window.bind(
            on_key_down=self.on_key_down, on_key_up=self.on_key_up,
            mouse_pos=self.on_mouse_pos, on_joy_axis=self.on_joy_axis,
            on_joy_button_down=self.on_joy_btn_down, on_joy_button_up=self.on_joy_btn_up
        )
        Clock.schedule_interval(self.update, 1.0 / 60.0)

    def reset_game(self):
        self.px, self.py, self.pa, self.pitch = 1.5, 1.5, 0.0, 0.0
        self.player_hp, self.hurt_flash, self.shoot_flash, self.win_played = 100, 0, 0, False
        self.cur_w, self.rel_t, self.cock_t = 1, 0, 0
        self.w_max = (999, 8, 6, 25, 1, 100)
        self.w_ammo = list((999, 8, 6, 25, 1, 100))
        self.w_cocked = list((True, True, True, True, True, True))
        self.enemies = [
            {"x": 4.5, "y": 3.5, "hp": 60, "b": False, "cd": 0.0},
            {"x": 18.5, "y": 3.5, "hp": 60, "b": False, "cd": 0.0},
            {"x": 12.5, "y": 8.5, "hp": 60, "b": False, "cd": 0.0},
            {"x": 19.5, "y": 7.5, "hp": 75, "b": False, "cd": 0.0},
            {"x": 6.5, "y": 17.5, "hp": 60, "b": False, "cd": 0.0},
            {"x": 13.5, "y": 18.5, "hp": 75, "b": False, "cd": 0.0},
            {"x": 26.5, "y": 8.5, "hp": 80, "b": False, "cd": 0.0},
            {"x": 8.5, "y": 26.5, "hp": 80, "b": False, "cd": 0.0},
            {"x": 21.5, "y": 26.5, "hp": 90, "b": False, "cd": 0.0},
            {"x": 20.0, "y": 20.0, "hp": 260, "b": True, "cd": 0.0}
        ]
    def get_ui(self):
        b = min(Window.width, Window.height)
        sr, fr, sh = max(75.0, b * 0.17), max(62.0, b * 0.14), dp(60)
        mx, my, lx, ly = sr + 35 + sh, sr + 45 + sh, Window.width - sr - 35 - sh, sr + 45 + sh
        fx, fy = Window.width - fr - 35 - sh, ly + sr + fr + 35
        rx, ry, rr = fx - fr * 2.0, fy - fr * 0.45, fr * 0.65
        cx, cy = fx - fr * 1.65, fy + fr * 1.15
        wx, wy = fx - fr * 0.25, fy + fr * 1.85
        return sr, sr * 0.42, fr, mx, my, lx, ly, fx, fy, rx, ry, cx, cy, wx, wy, rr

    def switch_weapon(self, idx=None):
        if self.rel_t == 0 and self.cock_t == 0:
            self.cur_w = (idx % 6) if idx is not None else ((self.cur_w + 1) % 6)
            self.shoot_flash = 0

    def trigger_reload(self):
        w = self.cur_w
        if self.rel_t > 0 or self.cock_t > 0: return
        if w == 0:
            self.rel_t = 25; return
        if self.w_ammo[w] < self.w_max[w]:
            r_times = (25, 40, 55, 48, 65, 75)
            self.rel_t, self.w_ammo[w], self.w_cocked[w] = r_times[w], self.w_max[w], False
            if self.snd_rel: self.snd_rel.stop(); self.snd_rel.play()

    def trigger_cock(self):
        w = self.cur_w
        if self.rel_t == 0 and self.cock_t == 0:
            if w == 0:
                self.cock_t = 22; return
            if self.w_cocked[w] and self.w_ammo[w] > 0:
                self.w_ammo[w] -= 1
            self.cock_t, self.w_cocked[w] = 24, self.w_ammo[w] > 0
            if self.snd_cock: self.snd_cock.stop(); self.snd_cock.play()

    def start_fire_action(self, uid="pc"):
        if self.player_hp <= 0:
            self.reset_game()
        else:
            self.fire_touch = uid
            self.fire()
            self.auto_cd = 0.06 if self.cur_w == 5 else 0.12

    def on_key_down(self, win, key, scancode, codepoint, modifier):
        self.touch_mode = False
        self.keys.add(key)
        if self.in_menu:
            if key in (13, 32, 271):
                self.in_menu = False
                self.reset_game()
                self.shift_lock = True
                Window.show_cursor = False
                Window.grab_mouse = True
                self.last_mx = None
            return True
        if key == 27:
            self.in_menu = True
            self.fire_touch = None
            self.shift_lock = False
            Window.show_cursor = True
            Window.grab_mouse = False
            return True
        if key in (303, 304):
            self.shift_lock = not self.shift_lock
            Window.show_cursor = not self.shift_lock
            Window.grab_mouse = self.shift_lock
            self.last_mx = None
            return True
        if key == 32: self.start_fire_action("key")
        elif key == 114: self.trigger_reload()
        elif key == 99: self.trigger_cock()
        elif key in (9, 102): self.switch_weapon()
        elif 49 <= key <= 54: self.switch_weapon(key - 49)
        return True

    def on_key_up(self, win, key, scancode):
        self.keys.discard(key)
        if key == 32 and self.fire_touch == "key":
            self.fire_touch = None
        return True

    def on_mouse_pos(self, win, pos):
        if not self.in_menu and not self.touch_mode and self.shift_lock:
            cx, cy = Window.width * 0.5, Window.height * 0.5
            if self.last_mx is not None:
                dx, dy = pos[0] - self.last_mx, pos[1] - self.last_my
                if abs(dx) < Window.width * 0.4 and abs(dy) < Window.height * 0.4:
                    self.pa += dx * 0.0045
                    max_p = Window.height * 0.45
                    self.pitch = max(-max_p, min(max_p, self.pitch - dy * 1.1))
            if abs(pos[0] - cx) > Window.width * 0.25 or abs(pos[1] - cy) > Window.height * 0.25:
                try:
                    Window._win.set_mouse_pos(int(cx), int(cy))
                    self.last_mx, self.last_my = cx, cy
                    return
                except Exception:
                    pass
            self.last_mx, self.last_my = pos[0], pos[1]

    def on_joy_axis(self, win, stickid, axisid, value):
        self.touch_mode = False
        v = value / 32767.0
        if abs(v) < 0.18: v = 0.0
        if axisid < 4: self.joy_axes[axisid] = max(-1.0, min(1.0, v))
        elif axisid == 5:
            if v > 0.5 and self.fire_touch is None: self.start_fire_action("joy")
            elif v <= 0.5 and self.fire_touch == "joy": self.fire_touch = None

    def on_joy_btn_down(self, win, stickid, buttonid):
        self.touch_mode = False
        if self.in_menu:
            self.in_menu = False
            self.reset_game()
            return
        if buttonid in (0, 5, 7): self.start_fire_action("joy")
        elif buttonid in (2, 3): self.trigger_reload()
        elif buttonid == 1: self.trigger_cock()
        elif buttonid in (4, 6): self.switch_weapon()

    def on_joy_btn_up(self, win, stickid, buttonid):
        if buttonid in (0, 5, 7) and self.fire_touch == "joy":
            self.fire_touch = None

    def on_touch_down(self, touch):
        is_mouse = getattr(touch, "device", "") == "mouse"
        if not is_mouse:
            self.touch_mode = True
        W, H = Window.width, Window.height
        if self.in_menu:
            if abs(touch.x - W / 2) < 160 and abs(touch.y - H * 0.36) < 55:
                self.in_menu = False
                self.reset_game()
                if is_mouse:
                    self.shift_lock = True
                    Window.show_cursor = False
                    Window.grab_mouse = True
                    self.last_mx = None
            return True
        if is_mouse and not self.touch_mode:
            self.start_fire_action(touch.uid)
            return True
        sr, _, fr, mx, my, lx, ly, fx, fy, rx, ry, cx, cy, wx, wy, rr = self.get_ui()
        if math.hypot(touch.x - fx, touch.y - fy) < fr * 1.25:
            self.start_fire_action(touch.uid); return True
        if math.hypot(touch.x - rx, touch.y - ry) < rr * 1.35:
            self.trigger_reload(); return True
        if math.hypot(touch.x - cx, touch.y - cy) < rr * 1.35:
            self.trigger_cock(); return True
        if math.hypot(touch.x - wx, touch.y - wy) < rr * 1.35:
            self.switch_weapon(); return True
        if math.hypot(touch.x - mx, touch.y - my) < sr * 1.45 and self.move_touch is None:
            self.move_touch = touch.uid; self.set_stick(touch.x, touch.y, True); return True
        if math.hypot(touch.x - lx, touch.y - ly) < sr * 1.45 and self.look_touch is None:
            self.look_touch = touch.uid; self.set_stick(touch.x, touch.y, False); return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.uid == self.move_touch: self.set_stick(touch.x, touch.y, True); return True
        if touch.uid == self.look_touch: self.set_stick(touch.x, touch.y, False); return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.uid == self.fire_touch: self.fire_touch = None
        if touch.uid == self.move_touch: self.move_touch, self.move_kx, self.move_ky = None, 0.0, 0.0
        if touch.uid == self.look_touch: self.look_touch, self.look_kx, self.look_ky = None, 0.0, 0.0
        return super().on_touch_up(touch)

    def set_stick(self, tx, ty, is_m):
        sr, _, _, mx, my, lx, ly, _, _, _, _, _, _, _, _, _ = self.get_ui()
        cx, cy = (mx, my) if is_m else (lx, ly)
        dx, dy, mr = tx - cx, ty - cy, sr * 0.85
        d = math.hypot(dx, dy)
        if d > mr: dx, dy = dx / d * mr, dy / d * mr
        if is_m: self.move_kx, self.move_ky = dx / mr, dy / mr
        else: self.look_kx, self.look_ky = dx / mr, dy / mr

    def fire(self):
        w = self.cur_w
        if self.rel_t > 0 or self.cock_t > 0: return
        if w > 0:
            if self.w_ammo[w] <= 0:
                self.fire_touch = None; self.trigger_reload(); return
            if not self.w_cocked[w]:
                self.fire_touch = None; self.trigger_cock(); return
            self.w_ammo[w] -= 1
            if w == 2: self.w_cocked[2] = False
        self.shoot_flash = 3 if w == 5 else (4 if w == 3 else 7)
        snd = self.snds[w]
        if snd: snd.stop(); snd.play()
        max_d = (2.3, 7.5, 4.8, 6.8, 14.5, 8.5)[w]
        spread = (0.45, 0.25, 0.45, 0.30, 0.22, 0.35)[w]
        dmg = (35, 25, 85, 18, 140, 22)[w]
        hits = []
        for e in self.enemies:
            if e["hp"] > 0:
                dx, dy = e["x"] - self.px, e["y"] - self.py
                dist = math.hypot(dx, dy)
                ang = (math.atan2(dy, dx) - self.pa + math.pi) % (2 * math.pi) - math.pi
                if abs(ang) < spread and dist < max_d:
                    hits.append((dist, e))
        hits.sort(key=lambda h: h[0])
        if w == 4 and hits:
            bx, by = hits[0][1]["x"], hits[0][1]["y"]
            targets = [(0, e) for e in self.enemies if e["hp"] > 0 and math.hypot(e["x"] - bx, e["y"] - by) < 2.8]
        else:
            targets = hits if w == 2 else hits[:1]
        for _, target in targets:
            target["hp"] = max(0, target["hp"] - dmg)
            if target["b"] and target["hp"] == 0 and not self.win_played:
                self.win_played = True
                if self.snd_win: self.snd_win.play()

    def txt(self, t, x, y, sz=18, col=(1, 1, 1, 1)):
        key = (t, sz)
        tex = self.lbl_cache.get(key)
        if tex is None:
            if len(self.lbl_cache) > 250: self.lbl_cache.clear()
            lbl = CoreLabel(text=t, font_size=sz, bold=True); lbl.refresh()
            tex = lbl.texture
            self.lbl_cache[key] = tex
        Color(*col); Rectangle(texture=tex, pos=(x - tex.width / 2, y - tex.height / 2), size=tex.size)

    def get_zone(self):
        if self.py >= 24: return "UNDERGROUND TUNNELS"
        if self.px >= 24: return "BUNKER REACTOR"
        if self.px > 15 and self.py < 6: return "ARMORY"
        if self.px > 15 and 6 <= self.py <= 11: return "SECRET LAB"
        if 11 <= self.px <= 14 and 5 <= self.py <= 14: return "GRAND STAIRS"
        if self.px >= 16 and self.py >= 14: return "BOSS OFFICE"
        return "CASTLE HALL"

    def update(self, dt):
        W, H = Window.width, Window.height
        if self.in_menu:
            self.canvas.clear()
            with self.canvas:
                Color(0.08, 0.08, 0.13); Rectangle(pos=(0, 0), size=(W, H))
                Color(0.65, 0.12, 0.12); Rectangle(pos=(W / 2 - 220, H * 0.56), size=(440, 110))
                Color(0.14, 0.14, 0.20); Rectangle(pos=(W / 2 - 214, H * 0.56 + 6), size=(428, 98))
                self.txt("WOLFENSTEIN 3", W / 2, H * 0.65, 36, (1, 0.25, 0.25, 1))
                self.txt("V1.2 BUNKER EXPANSION", W / 2, H * 0.59, 16, (0.9, 0.85, 0.4, 1))
                Color(0.85, 0.15, 0.15); Rectangle(pos=(W / 2 - 140, H * 0.36 - 42), size=(280, 84))
                self.txt("PLAY", W / 2, H * 0.36, 30, (1, 1, 1, 1))
                self.txt("WASD: MOVE | SHIFT: SHIFTLOCK | R: RELOAD | C: BOLT", W / 2, H * 0.18, 14, (0.75, 0.75, 0.85, 1))
            return

        if self.player_hp > 0:
            if self.fire_touch is not None and self.cur_w in (3, 5):
                self.auto_cd -= dt
                if self.auto_cd <= 0:
                    self.auto_cd = 0.06 if self.cur_w == 5 else 0.11
                    self.fire()
            kb_fwd = (1.0 if (119 in self.keys or 273 in self.keys) else 0.0) - (1.0 if (115 in self.keys or 274 in self.keys) else 0.0)
            kb_strf = (1.0 if 100 in self.keys else 0.0) - (1.0 if 97 in self.keys else 0.0)
            kb_look = (1.0 if (275 in self.keys or 101 in self.keys) else 0.0) - (1.0 if (276 in self.keys or 113 in self.keys) else 0.0)
            lk = max(-1.0, min(1.0, self.look_kx + kb_look + self.joy_axes[2]))
            lk_y = max(-1.0, min(1.0, self.look_ky - self.joy_axes[3]))
            mk_y = max(-1.0, min(1.0, self.move_ky + kb_fwd - self.joy_axes[1]))
            mk_x = max(-1.0, min(1.0, self.move_kx + kb_strf + self.joy_axes[0]))
            self.pa += lk * 2.8 * dt
            max_p = H * 0.45
            self.pitch = max(-max_p, min(max_p, self.pitch - lk_y * H * 0.9 * dt))
            fwd, strf = mk_y * 3.8 * dt, mk_x * 3.0 * dt
            nx, ny = self.px + math.cos(self.pa) * fwd - math.sin(self.pa) * strf, self.py + math.sin(self.pa) * fwd + math.cos(self.pa) * strf
            if world_map[int(self.py)][int(nx)] == "0": self.px = nx
            if world_map[int(ny)][int(self.px)] == "0": self.py = ny
            for e in self.enemies:
                if e["hp"] <= 0: continue
                dx, dy = self.px - e["x"], self.py - e["y"]
                dist = math.hypot(dx, dy)
                if 1.1 < dist < 6.5:
                    spd = (1.6 if e["b"] else 1.25) * dt
                    ex, ey = e["x"] + dx / dist * spd, e["y"] + dy / dist * spd
                    if world_map[int(e["y"])][int(ex)] == "0": e["x"] = ex
                    if world_map[int(ey)][int(e["x"])] == "0": e["y"] = ey
                e["cd"] = max(0.0, e["cd"] - dt)
                if dist <= 1.25 and e["cd"] == 0.0:
                    e["cd"], self.player_hp, self.hurt_flash = 1.1, max(0, self.player_hp - (20 if e["b"] else 10)), 6
                    if self.snd_hurt: self.snd_hurt.stop(); self.snd_hurt.play()

        hz = H / 2 + self.pitch
        self.canvas.clear()
        with self.canvas:
            Color(0.11, 0.11, 0.18); Rectangle(pos=(0, hz), size=(W, max(0.0, H - hz)))
            Color(0.22, 0.22, 0.22); Rectangle(pos=(0, 0), size=(W, max(0.0, hz)))
            fov, rays, zb = math.pi / 3, 75, []
            rw = W / rays
            for i in range(rays):
                ra = (self.pa - fov / 2) + (i / rays) * fov
                d, ht, sa, ca = 0.0, "0", math.sin(ra), math.cos(ra)
                while ht == "0" and d < 20:
                    d += 0.07
                    ht = world_map[max(0, min(29, int(self.py + sa * d)))][max(0, min(29, int(self.px + ca * d)))]
                d *= math.cos(ra - self.pa); zb.append(d)
                wh = min(H * 2, H / (d + 0.001)); sh = max(0.15, min(0.95, 1.0 - d * 0.05))
                if ht == "2": col = (sh * 0.35, sh * 0.65, sh * 0.95)
                elif ht == "3": col = (sh * 0.95, sh * 0.78, sh * 0.2)
                elif ht == "4": col = (sh * 0.3, sh * 0.85, sh * 0.45)
                elif ht == "5": col = (sh * 0.75, sh * 0.35, sh * 0.9)
                elif ht == "6": col = (sh * 0.15, sh * 0.85, sh * 0.85)
                else: col = (sh, sh * 0.42, sh * 0.42)
                Color(*col); Rectangle(pos=(i * rw, hz - wh / 2), size=(rw + 1, wh))
            sp = [(math.hypot(x - self.px, y - self.py), x, y, t, 0) for x, y, t in props] + [(math.hypot(e["x"] - self.px, e["y"] - self.py), e["x"], e["y"], "boss" if e["b"] else "guard", e["hp"]) for e in self.enemies if e["hp"] > 0]
            for sd, sx, sy, st, shp in sorted(sp, key=lambda s: s[0], reverse=True):
                sang = (math.atan2(sy - self.py, sx - self.px) - self.pa + math.pi) % (2 * math.pi) - math.pi
                if abs(sang) < fov / 1.4 and sd > 0.35:
                    scx = (0.5 + sang / fov) * W; ri = int(scx // rw)
                    if 0 <= ri < rays and sd < zb[ri]:
                        sz = H / sd * 0.65
                        if st == "p": Color(0.75, 0.75, 0.8); Rectangle(pos=(scx - sz * 0.16, hz - sz * 0.7), size=(sz * 0.32, sz * 1.4))
                        elif st == "c": Color(1, 0.85, 0.1); Rectangle(pos=(scx - sz * 0.12, hz - sz * 0.45), size=(sz * 0.24, sz * 0.28))
                        elif st == "t": Color(1, 0.55, 0); Ellipse(pos=(scx - sz * 0.12, hz + sz * 0.12), size=(sz * 0.24, sz * 0.28))
                        elif st == "guard": Color(0.2, 0.35, 0.7); Rectangle(pos=(scx - sz * 0.25, hz - sz * 0.45), size=(sz * 0.5, sz * 0.45)); Color(0.95, 0.75, 0.55); Ellipse(pos=(scx - sz * 0.18, hz), size=(sz * 0.36, sz * 0.36)); self.txt(f"GUARD: {shp}", scx, hz + sz * 0.42, 15, (1, 0.6, 0.2, 1))
                        elif st == "boss": Color(0.95, 0.95, 0.95); Rectangle(pos=(scx - sz / 3, hz - sz / 2), size=(sz * 0.66, sz / 2)); Color(1, 0.8, 0.6); Ellipse(pos=(scx - sz / 4, hz), size=(sz / 2, sz / 2)); self.txt(f"OLD SKIBIDI: {shp}", scx, hz + sz / 2 + 24, 18, (1, 0.25, 0.25, 1))
            if self.hurt_flash > 0: Color(0.9, 0.1, 0.1, 0.35); Rectangle(pos=(0, 0), size=(W, H)); self.hurt_flash -= 1
            if not any(e["b"] and e["hp"] > 0 for e in self.enemies): self.txt("BOSS DEFEATED! YOU WIN!", W / 2, H - 105, 26, (0, 1, 0.5, 1))
            elif self.player_hp <= 0: self.txt("WASTED! FIRE / SPACE TO RESTART", W / 2, H / 2 + 50, 24, (1, 0.2, 0.2, 1))
            self.txt(f"HP: {self.player_hp} | {self.get_zone()}", W / 2, H - 28, 18, (0.2, 1, 0.4, 1) if self.player_hp > 35 else (1, 0.25, 0.25, 1))
            if self.rel_t > 0: self.rel_t -= 1
            if self.cock_t > 0: self.cock_t -= 1
            if self.shoot_flash > 0: self.shoot_flash -= 1
            w = self.cur_w
            gsz = min(W, H) * 0.58
            t_idle, t_fr, t_rl, t_ck = self.tex[w]
            gtex = t_ck if self.cock_t > 0 else (t_rl if self.rel_t > 0 else (t_fr if self.shoot_flash > 0 else t_idle))
            Color(1, 1, 1, 1); Rectangle(texture=gtex, pos=(W / 2 - gsz / 2, 0), size=(gsz, gsz))
            w_name = ("FISTS", "PISTOL", "SHOTGUN", "MP40 SMG", "RPG-7", "MINIGUN")[w]
            st_txt = "CHAMBERING..." if self.cock_t > 0 else ("RELOADING..." if self.rel_t > 0 else (w_name if w == 0 else ("PRESS C (BOLT)!" if not self.w_cocked[w] else f"{w_name}: {self.w_ammo[w]}/{self.w_max[w]}")))
            self.txt(st_txt, W / 2, H - 55, 16, (1, 0.85, 0.2, 1))
            self.txt("+", W / 2, H / 2, 28, (0, 1, 0.5, 1))
            if self.touch_mode:
                sr, kr, fr, mx, my, lx, ly, fx, fy, rx, ry, cx, cy, wx, wy, rr = self.get_ui()
                for jx, jy, kx, ky, lb in ((mx, my, self.move_kx, self.move_ky, "MOVE"), (lx, ly, self.look_kx, self.look_ky, "LOOK")):
                    Color(1, 1, 1, 0.22); Ellipse(pos=(jx - sr, jy - sr), size=(sr * 2, sr * 2))
                    Color(1, 1, 1, 0.72); Ellipse(pos=(jx + kx * sr * 0.85 - kr, jy + ky * sr * 0.85 - kr), size=(kr * 2, kr * 2))
                    self.txt(lb, jx, jy - sr - 18, 15, (1, 1, 1, 0.7))
                Color(0.85, 0.15, 0.15, 0.78); Ellipse(pos=(fx - fr, fy - fr), size=(fr * 2, fr * 2)); self.txt("FIRE", fx, fy, 20)
                Color(0.85, 0.65, 0.10, 0.82); Ellipse(pos=(rx - rr, ry - rr), size=(rr * 2, rr * 2)); self.txt("R", rx, ry, 20)
                Color(0.20, 0.55, 0.90, 0.85); Ellipse(pos=(cx - rr, cy - rr), size=(rr * 2, rr * 2)); self.txt("C", cx, cy, 20)
                Color(0.20, 0.75, 0.35, 0.85); Ellipse(pos=(wx - rr, wy - rr), size=(rr * 2, rr * 2)); self.txt("W", wx, wy, 20)

class WolfApp(App):
    def build(self): return WolfGame()

if __name__ == "__main__": WolfApp().run()
