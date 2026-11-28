"""Cinematic frame renderer + sound design. Driven by layout.build() output and the narration timeline."""
import math, bisect, random, json
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
from .common import *

rng = random.Random(21)
def ease(p): p = max(0.0, min(1.0, p)); return 1 - (1 - p) ** 3
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def shade(c, k): return tuple(int(clamp(v * k, 0, 255)) for v in c)

def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    top = np.array([8, 12, 30]); bot = np.array([14, 22, 52])
    g = top[None, None, :] * (1 - y[..., None]) + bot[None, None, :] * y[..., None]
    g = g * (1 - 0.30 * x ** 2 - 0.15 * ((y - 0.5) * 2) ** 2)[..., None]
    return Image.fromarray(np.clip(g, 0, 255).astype("uint8"), "RGB")

def glow_sprite(r, col):
    s = r * 4; yy, xx = np.mgrid[0:s, 0:s]; d = np.sqrt((xx - s / 2) ** 2 + (yy - s / 2) ** 2) / (s / 2)
    arr = np.zeros((s, s, 4), dtype="uint8"); arr[..., 0], arr[..., 1], arr[..., 2] = col
    arr[..., 3] = (np.clip(1 - d, 0, 1) ** 2.4 * 255).astype("uint8"); return Image.fromarray(arr, "RGBA")

SPR = {(r, n): glow_sprite(r, c) for r in (5, 8, 12) for n, c in (("t", TEAL), ("a", AMBER), ("w", (200, 225, 255)))}
PARTS = [dict(x=rng.uniform(0, W), y=rng.uniform(0, H), v=rng.uniform(10, 45), r=rng.choice((5, 8, 12)), c=rng.choice("ttttaw"), ph=rng.uniform(0, 6)) for _ in range(130 if LAND else 110)]

_L = {}
def tlayer(txt, size, fill=(255, 255, 255), glow=TEAL, kind="bold", blur=16, stroke=0, cache=True):
    key = (txt, size, fill, glow, kind, blur, stroke)
    if cache and key in _L: return _L[key]
    f = font(kind, size); lines = txt.split("\n"); pad = 60
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1))); ws = [tmp.textlength(l, font=f) for l in lines]; lh = int(size * 1.25)
    im = Image.new("RGBA", (int(max(ws)) + 2 * pad, lh * len(lines) + 2 * pad), (0, 0, 0, 0)); g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d, gd = ImageDraw.Draw(im), ImageDraw.Draw(g)
    for i, l in enumerate(lines):
        x = (im.width - ws[i]) / 2; y = pad + i * lh
        gd.text((x, y), l, font=f, fill=tuple(glow) + (255,), stroke_width=max(2, size // 22))
        d.text((x, y), l, font=f, fill=tuple(fill) + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    g = g.filter(ImageFilter.GaussianBlur(blur)); g = Image.alpha_composite(g, g); out = Image.alpha_composite(g, im)
    if cache: _L[key] = out
    return out

def put(frame, layer, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01: return
    if abs(scale - 1) > 0.002: layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BILINEAR)
    if alpha < 0.99:
        a = layer.getchannel("A").point(lambda v: int(v * alpha)); layer = layer.copy(); layer.putalpha(a)
    frame.paste(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)

_G = {}
def glass(w, h, col, r=40, alpha=55):
    w, h = int(w), int(h); key = (w, h, col, r, alpha)
    if key in _G: return _G[key]
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), radius=r, fill=tuple(col) + (alpha,), outline=(235, 250, 255, 170), width=4)
    d.rounded_rectangle((46, 42, 30 + w - 16, 30 + min(h // 3, 70)), radius=max(8, r - 12), fill=(255, 255, 255, 22))
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.rounded_rectangle((30, 30, 30 + w, 30 + h), radius=r, outline=tuple(col) + (255,), width=9); g = g.filter(ImageFilter.GaussianBlur(14))
    _G[key] = Image.alpha_composite(g, im); return _G[key]

def card_layer(w, h, col, head, body="", hs=38, bs=30, items=None):
    w, h = int(w), int(h); key = ("c", w, h, col, head, body, hs, bs, tuple(items) if items else None)
    if key in _G: return _G[key]
    im = glass(w, h, col, r=36, alpha=60).copy(); d = ImageDraw.Draw(im); x = 64; y = 58
    hf = font("bold", hs)
    for ln in wrap(d, head, hf, w - 68): d.text((x, y), ln, font=hf, fill=light(col, 0.35)); y += int(hs * 1.22)
    y += 8; bf = font("med", bs)
    if body:
        for ln in wrap(d, body, bf, w - 68): d.text((x, y), ln, font=bf, fill=(228, 238, 255)); y += int(bs * 1.35)
    for it in items or []:
        d.ellipse((x, y + bs * 0.42, x + 14, y + bs * 0.42 + 14), fill=col)
        for ln in wrap(d, it, bf, w - 68 - 30): d.text((x + 30, y), ln, font=bf, fill=(228, 238, 255)); y += int(bs * 1.35)
        y += 14
    _G[key] = im; return im

def make_streaks():
    S_ = 1700; im = Image.new("RGBA", (S_, S_), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r2 = random.Random(5)
    for i in range(50):
        rad = r2.uniform(150, 800); a0 = r2.uniform(0, 360); span = r2.uniform(30, 120)
        col = (61, 214, 198, 210) if i % 3 else (255, 150, 60, 210)
        box = (S_ / 2 - rad, S_ / 2 - rad * r2.uniform(0.5, 1.0), S_ / 2 + rad, S_ / 2 + rad * r2.uniform(0.5, 1.0))
        d.arc(box, a0, a0 + span, fill=col, width=r2.randint(3, 11))
    return Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(14)), im.filter(ImageFilter.GaussianBlur(1.5)))

def make_shield():
    pts = [(0, -250), (150, -190), (150, -60), (105, 60), (0, 140), (-105, 60), (-150, -60), (-150, -190)]
    pts = [(260 + x * 1.55, 330 + y * 1.55) for x, y in pts]
    im = Image.new("RGBA", (520, 660), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line(pts + [pts[0]], fill=(255, 90, 60, 255), width=14, joint="curve")
    g = im.filter(ImageFilter.GaussianBlur(18)); g = Image.alpha_composite(g, g)
    inner = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(inner).line(pts + [pts[0]], fill=(255, 235, 215, 255), width=4, joint="curve")
    return Image.alpha_composite(g, Image.alpha_composite(im, inner))

def make_net():
    r2 = random.Random(3); pts = [(r2.uniform(20, W - 20), r2.uniform(60, H * 0.82)) for _ in range(46)]; edges = set()
    for i, (x, y) in enumerate(pts):
        for j in sorted(range(len(pts)), key=lambda j: (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2)[1:4]: edges.add((min(i, j), max(i, j)))
    return pts, sorted(edges)

SUB = dict(y=905, h=150, fs=56, maxw=1700, ch=58) if LAND else dict(y=1400, h=330, fs=68, maxw=960, ch=22)

class Engine:
    def __init__(self, scenes, timeline):
        self.scenes = scenes; self.tl = timeline; self.sc = timeline["scenes"]
        self.total = timeline["total"]; self.nfr = int(round(self.total * FPS))
        self.bg = make_bg(); self.streak = make_streaks(); self.shield = make_shield(); self.net = make_net()
        self.coins = [dict(x=rng.uniform(0, 1), t0=rng.uniform(0, 2.4), v=rng.uniform(260, 420), sp=rng.uniform(4, 9)) for _ in range(40)]
        self.els = []
        for si, sc in enumerate(scenes):
            out = []
            for e in sc["els"]:
                e = dict(e); e["t0"] = self.P(si, *e["t"]); e["tu"] = self.P(si, *e["until"]) if e.get("until") else None
                if e.get("flip"): e["tf"] = self.P(si, *e["flip"])
                if e.get("items"): e["items"] = [(tx, self.P(si, *tt)) for tx, tt in e["items"]]
                out.append(e)
            self.els.append(out)
        self.subs = []
        for s in self.sc:
            for p in s["phrases"]:
                cs = chunk_text(p["text"], SUB["ch"]); tot = sum(len(c) + 1 for c in cs); t = p["s"]
                for c in cs:
                    dt = (p["e"] - p["s"]) * (len(c) + 1) / tot; self.subs.append((t, t + dt, sub_strip(c, W, SUB["h"], SUB["fs"], SUB["maxw"]))); t += dt
        self.sub_t = [s[0] for s in self.subs]; self.starts = [s["start"] for s in self.sc]

    def P(self, si, ph, fr=0.0):
        p = self.sc[si]["phrases"][ph]; return p["s"] + fr * (p["e"] - p["s"])

    def sfx_events(self):
        ev = []
        for els in self.els:
            for e in els:
                if e.get("sfx"): ev.append((e["t0"], e["sfx"]))
                if e["type"] == "tag": ev.append((e["tf"], "ping"))
                if e["type"] == "coins": ev += [(e["t0"] + 0.5 + k * 0.6, "coin") for k in range(5)]
        return ev

    def draw_el(self, f, t, e):
        if t < e["t0"]: return
        tu = e["tu"]; a_out = 1.0 if tu is None else 1 - ease((t - tu) / 0.35)
        if a_out <= 0: return
        tl = t - e["t0"]; a = min(ease(tl / 0.45), a_out); typ = e["type"]; slide = 26 * (1 - ease(tl / 0.45))
        if typ == "title":
            k = ease(tl / 0.6)
            put(f, tlayer(e["txt"], e["size"], e["fill"], e["glow"], e.get("kind", "bold"), blur=e.get("blur", 18)), e["x"], e["y"] + slide, scale=1.25 - 0.25 * k, alpha=a)
        elif typ == "card":
            put(f, card_layer(e["w"], e["h"], e["col"], e["head"], e.get("body", ""), e.get("hs", 38), e.get("bs", 30)), e["x"], e["y"] + slide, alpha=a)
        elif typ == "list":
            its = [tx for tx, ti in e["items"] if t >= ti]
            put(f, card_layer(e["w"], e["h"], e["col"], e["head"], "", e.get("hs", 54), e.get("bs", 32), items=its), e["x"], e["y"] + slide, alpha=a)
        elif typ == "chip":
            put(f, glass(e["w"], e["h"], e["col"], r=e["h"] // 2, alpha=50), e["x"], e["y"] + slide, alpha=a)
            put(f, tlayer(e["txt"], fit_size(e["txt"], e["w"] - 50, e.get("size", 30), 0.62), (255, 255, 255), e["col"], "semi", blur=5), e["x"], e["y"] + slide, alpha=a)
        elif typ == "stat":
            q = ease(tl / 1.0)
            txt = e["txt"] if e.get("txt") else f'{e.get("pre", "")}{e["val"] * q:.{e.get("dec", 0)}f}{e.get("suf", "")}'
            final = e["txt"] if e.get("txt") else f'{e.get("pre", "")}{e["val"]:.{e.get("dec", 0)}f}{e.get("suf", "")}'
            put(f, glass(e["w"], e["h"], e["col"], r=36, alpha=45), e["x"], e["y"] + slide, alpha=a)
            put(f, tlayer(txt, fit_size(final, e["w"] - 40, 100, 0.64), (255, 255, 255), e["col"], blur=14, cache=False), e["x"], e["y"] - 24 + slide, alpha=a)
            put(f, tlayer(e["label"], fit_size(e["label"], e["w"] - 40, 26, 0.58), (205, 225, 255), e["col"], "semi", blur=4), e["x"], e["y"] + e["h"] * 0.31 + slide, alpha=a)
        elif typ == "tag":
            flipped = t >= e["tf"]; col = GREEN if flipped else (255, 120, 80)
            put(f, glass(560, 330, col, r=46, alpha=55), e["x"], e["y"] + slide, alpha=a)
            if not flipped:
                put(f, tlayer(e["old"], fit_size(e["old"], 470, 170, 0.62), (255, 195, 165), (255, 90, 60), blur=14), e["x"] + int(4 * math.sin(t * 60)), e["y"] - 10 + slide, alpha=a)
            else:
                q = clamp((t - e["tf"]) / 0.25); sc = 1 + 0.25 * math.sin(q * math.pi)
                put(f, tlayer(e["new"], fit_size(e["new"], 470, 180, 0.62), (205, 255, 225), GREEN, blur=16), e["x"], e["y"] - 10, scale=sc, alpha=a)
                ay = e["ay"] + 12 * math.sin((t - e["tf"]) * 6); s_ = e.get("asc", 1.0); ax = e["ax"]; d = ImageDraw.Draw(f)
                d.polygon([(ax + dx * s_, ay + dy * s_) for dx, dy in [(-38, -14), (38, -14), (38, 22), (68, 22), (0, 80), (-68, 22), (-38, 22)]], fill=(90, 235, 150), outline=(220, 255, 235))
            put(f, tlayer(e["label"], 28, (215, 235, 255), col, "semi", blur=5), e["x"], e["y"] + 115 + slide, alpha=a)
        elif typ == "coins":
            d = ImageDraw.Draw(f)
            for c in self.coins[: e["n"]]:
                tt = (t - e["t0"] - c["t0"]) % 2.4; y = 40 + c["v"] * tt; x = e["x0"] + c["x"] * (e["x1"] - e["x0"])
                if y < e["ybot"]:
                    w = max(4, int(24 * abs(math.cos(c["sp"] * tt)))); put(f, SPR[(12, "a")], x, y, alpha=0.8 * a)
                    d.ellipse((x - w, y - 24, x + w, y + 24), fill=(255, 196, 60), outline=(200, 140, 20), width=4)
        elif typ == "hbar":
            g = ease(tl / 0.9); ww = int(e["w"] * e["val"] / e["vmax"] * g); d = ImageDraw.Draw(f)
            put(f, tlayer(e["label"], e.get("lsize", 34), (215, 235, 255), e["col"], "semi", blur=5), e["x"] - 230, e["y"] + e["h"] / 2, alpha=a)
            d.rounded_rectangle((e["x"], e["y"], e["x"] + e["w"], e["y"] + e["h"]), radius=e["h"] // 2, fill=(20, 30, 58))
            if ww > e["h"]: d.rounded_rectangle((e["x"], e["y"], e["x"] + ww, e["y"] + e["h"]), radius=e["h"] // 2, fill=shade(e["col"], 0.9))
            put(f, tlayer(e["text"], e.get("vsize", 70), (255, 255, 255), e["col"], blur=10), e["x"] + e["w"] + 100, e["y"] + e["h"] / 2, alpha=a)
        elif typ == "bar3d":
            g = ease(tl / 0.9); h = int(e["val"] / e["vmax"] * e["hmax"] * g); w = int(e["w"]); x = int(e["x"]); base = e["base"]
            if h >= 14:
                d = ImageDraw.Draw(f); dx, dy = int(w * 0.33), -int(w * 0.22); col = e["col"]
                d.polygon([(x + w, base - h), (x + w + dx, base - h + dy), (x + w + dx, base + dy), (x + w, base)], fill=shade(col, 0.55))
                d.rectangle((x, base - h, x + w, base), fill=shade(col, 0.82)); d.rectangle((x + 8, base - h + 6, x + 26, base - 6), fill=shade(col, 1.05))
                d.polygon([(x, base - h), (x + dx, base - h + dy), (x + w + dx, base - h + dy), (x + w, base - h)], fill=shade(col, 1.25))
                ed = (230, 250, 255); d.line([(x, base - h), (x + w, base - h), (x + w + dx, base - h + dy)], fill=ed, width=3)
                d.line([(x, base - h), (x, base)], fill=ed, width=3); d.line([(x + w, base - h), (x + w, base)], fill=ed, width=3)
                vt = e.get("vtxt") or (f'{e["val"]:g}')
                put(f, tlayer(vt, min(92, max(36, int(w * 0.5))), (255, 255, 255), col, blur=12), x + w / 2 + dx / 2, base - h - 70, alpha=g)
            put(f, tlayer(e["name"], e.get("nsize", 30), (215, 235, 255), e["col"], "semi", blur=5), x + w / 2 + w * 0.15, base + 30 + 28 * (e["name"].count("\n") + 1), alpha=g)
        elif typ == "shield":
            sc_ = e.get("scale", 1.0)
            put(f, self.shield, e["x"], e["y"], scale=sc_, alpha=a * (0.85 + 0.15 * math.sin(t * 5)))
            put(f, tlayer(e["txt"], e.get("tsize", 66), (255, 255, 255), (255, 80, 60)), e["x"], e["y"] + 10 * sc_, alpha=a)
        elif typ == "tnode":
            d = ImageDraw.Draw(f); vert = e.get("vertical")
            if e["prev"] is not None:
                if vert: d.line([(e["x"], e["prev"]), (e["x"], e["prev"] + (e["y"] - e["prev"]) * ease(tl / 0.7))], fill=(120, 150, 200), width=6)
                else: d.line([(e["prev"], e["y"]), (e["prev"] + (e["x"] - e["prev"]) * ease(tl / 0.7), e["y"])], fill=(120, 150, 200), width=6)
            q = ease((tl - 0.3) / 0.4); r = 22
            put(f, SPR[(12, "a")], e["x"], e["y"], scale=2.2, alpha=q); d.ellipse((e["x"] - r, e["y"] - r, e["x"] + r, e["y"] + r), fill=e["col"], outline=(255, 255, 255), width=4)
            l1 = tlayer(e["top"], e.get("tsize", 40), (255, 255, 255), e["col"], "semi", blur=6); l2 = tlayer(e["bottom"], e.get("bsize", 28), (205, 225, 255), e["col"], "med", blur=4)
            if vert:
                put(f, l1, e["x"] + 50 - 60 + l1.width / 2, e["y"] - 22, alpha=q); put(f, l2, e["x"] + 50 - 60 + l2.width / 2, e["y"] + 40 + (l2.height - 120) / 2, alpha=q)
            else:
                put(f, l1, e["x"], e["y"] - 70, alpha=q); put(f, l2, e["x"], e["y"] + 55 + l2.height / 2 - 30, alpha=q)
        elif typ == "row":
            d = ImageDraw.Draw(f); put(f, SPR[(12, "t" if e["col"] == GREEN else "a")], e["x"] + 22, e["y"], scale=2.6, alpha=a)
            d.ellipse((e["x"], e["y"] - 22, e["x"] + 44, e["y"] + 22), fill=e["col"])
            l1 = tlayer(e["label"], 50 if LAND else 52, (255, 255, 255), e["col"], "semi", blur=6)
            if e.get("vertical"):
                l2 = tlayer(e["text"], 38, (180, 200, 235), BLUE, "reg", blur=3)
                put(f, l1, e["x"] + 80 - 60 + l1.width / 2, e["y"] - 4, alpha=a); put(f, l2, e["x"] + 80 - 60 + l2.width / 2, e["y"] + 58, alpha=a)
            else:
                l2 = tlayer(e["text"], 40, (180, 200, 235), BLUE, "reg", blur=3)
                put(f, l1, e["x"] + 80 - 60 + l1.width / 2, e["y"], alpha=a); put(f, l2, e["x"] + 600 - 60 + l2.width / 2, e["y"], alpha=a)
        elif typ == "src":
            lay = tlayer(e["txt"], 24, (150, 170, 210), (40, 60, 110), "reg", blur=2)
            cx = (80 - 60 + lay.width / 2) if LAND else CX
            put(f, lay, cx, SRC_Y, alpha=min(1.0, tl / 1.0) * 0.9 * a_out)

    def frame(self, fi):
        t = fi / FPS; si = max(0, bisect.bisect_right(self.starts, t) - 1); ts = self.sc[si]["start"]; te = self.sc[si]["end"]
        sc = self.scenes[si]; f = self.bg.copy()
        for p in PARTS:
            y = (p["y"] - p["v"] * t) % (H + 80) - 40; x = p["x"] + 14 * math.sin(t * 0.8 + p["ph"]); put(f, SPR[(p["r"], p["c"])], x, y, alpha=0.5)
        if sc.get("streak"):
            st = self.streak.rotate((t - ts) * 20, resample=Image.BILINEAR); put(f, st, CX, 420 if LAND else 640, scale=(1.0 if LAND else 0.75) + 0.05 * math.sin((t - ts) * 1.6), alpha=0.7)
        if sc.get("mood") == "danger":
            f = Image.blend(f, Image.new("RGB", (W, H), (70, 8, 18)), 0.36 * ease((t - ts) / 0.6))
            d = ImageDraw.Draw(f); pts, edges = self.net
            for i, j in edges: d.line([pts[i], pts[j]], fill=(120, 34, 44), width=2)
            for n, (x, y) in enumerate(pts): put(f, SPR[(8, "a")], x, y, scale=1 + 0.4 * (0.5 + 0.5 * math.sin(t * 3 + n)), alpha=0.6)
        for e in self.els[si]: self.draw_el(f, t, e)
        z = 1 + 0.035 * ((t - ts) / max(0.1, te - ts))
        if z > 1.001:
            cw, ch = W / z, H / z; f = f.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BILINEAR)
        if len(self.starts) > 1:
            d0 = min(abs(t - s) for s in self.starts[1:])
            if d0 < 0.12: f = Image.blend(f, Image.new("RGB", (W, H), (4, 6, 14)), 0.85 * (1 - d0 / 0.12))
        k = bisect.bisect_right(self.sub_t, t) - 1
        if k >= 0 and t < self.subs[k][1]: s = self.subs[k][2]; f.paste(s, (0, SUB["y"]), s)
        return f

SRC_Y = 872 if LAND else 1365

def make_mix(eng, voice_path, out_path):
    sr = 24000; voice, _ = sf.read(voice_path); n = len(voice); tt = np.arange(n) / sr; bed = np.zeros(n)
    chords = [(110, 164.81, 220, 277.18, 329.63), (87.31, 130.81, 174.61, 220, 261.63), (98, 146.83, 196, 246.94, 293.66), (110, 164.81, 207.65, 261.63, 329.63)]
    for i, s in enumerate(eng.sc):
        a0, a1 = max(0, s["start"] - 0.8), min(n / sr, s["end"] + 0.8); i0, i1 = int(a0 * sr), int(a1 * sr); seg = np.arange(i1 - i0) / sr
        env = np.clip(seg / 0.8, 0, 1) * np.clip(((a1 - a0) - seg) / 0.8, 0, 1)
        for fq, am in zip(chords[i % 4], (.5, .35, .3, .2, .15)): bed[i0:i1] += am * np.sin(2 * np.pi * fq * (tt[i0:i1])) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.08 * tt[i0:i1])) * env
    bed *= 0.05; r = np.random.RandomState(3)
    def ev(t0, sig):
        i = int(t0 * sr); j = min(n, i + len(sig))
        if 0 <= i < n: bed[i:j] += sig[: j - i]
    def whoosh(dur=0.7, amp=0.16):
        m = int(dur * sr); x = np.convolve(r.randn(m), np.ones(60) / 60, mode="same"); return x * np.sin(np.pi * np.linspace(0, 1, m)) ** 2 * amp * 4
    def ping(fq, dur=0.35, amp=0.07):
        m = int(dur * sr); q = np.arange(m) / sr; return amp * np.sin(2 * np.pi * fq * q) * np.exp(-q * 9)
    for s in eng.sc[1:]: ev(max(0, s["start"] - 0.25), whoosh())
    for t0, k in eng.sfx_events():
        if k == "ping": ev(t0, ping(988, 0.5, 0.08)); ev(t0, ping(1480, 0.5, 0.05))
        elif k == "coin": ev(t0, ping(1760 + 100 * int(t0 * 7 % 4), 0.25, 0.05))
        elif k == "alert": ev(t0, ping(660, 0.3, 0.12)); ev(t0 + 0.25, ping(660, 0.3, 0.12))
        elif k == "chime":
            for fq in (523, 659, 784): ev(t0, ping(fq, 1.0, 0.06))
    mix = voice + bed; mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
    sf.write(out_path, mix.astype("float32"), sr)
