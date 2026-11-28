"""Shared constants, fonts and measuring helpers."""
import os, pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = pathlib.Path(os.environ.get("AIV_WORK", str(ROOT / "work")))
MODELS = pathlib.Path(os.environ.get("AIV_MODELS", str(ROOT / "models")))
WORK.mkdir(parents=True, exist_ok=True)
FPS = 30
ORIENT = os.environ.get("AIV_ORIENT", "landscape")  # landscape | portrait
LAND = ORIENT == "landscape"
W, H = (1920, 1080) if LAND else (1080, 1920)
CX = W // 2

TEAL = (61, 214, 198); AMBER = (255, 176, 32); RED = (255, 92, 108); GREEN = (74, 222, 128); BLUE = (110, 168, 255)
TEAL2 = (70, 190, 170); GREY = (150, 165, 200)
TONES = {"green": GREEN, "amber": AMBER, "red": RED, "blue": BLUE, "teal": TEAL, "grey": GREY}
def tone(name, default=TEAL): return TONES.get((name or "").lower(), default)

_F = {}
def font(kind, size):
    key = (kind, size)
    if key in _F: return _F[key]
    fd = ROOT / "assets" / "fonts"
    paths = {"bold": ["Poppins-Bold.ttf"], "semi": ["Poppins-SemiBold.ttf", "Poppins-Bold.ttf"],
             "reg": ["Inter-Regular.otf"], "med": ["Inter-Medium.otf", "Inter-Regular.otf"]}[kind]
    for p in paths:
        if (fd / p).exists():
            _F[key] = ImageFont.truetype(str(fd / p), size); return _F[key]
    _F[key] = ImageFont.load_default(); return _F[key]

_D = ImageDraw.Draw(Image.new("RGB", (1, 1)))
def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def chunk_text(text, maxch):
    out, cur = [], []
    for w in text.split():
        if cur and len(" ".join(cur + [w])) > maxch: out.append(" ".join(cur)); cur = [w]
        else: cur.append(w)
    if cur: out.append(" ".join(cur))
    if len(out) > 1 and len(out[-1].split()) == 1 and len(out[-2] + " " + out[-1]) <= maxch * 1.35:
        out[-2] += " " + out[-1]; out.pop()
    return out

def sub_strip(text, w, h, fs, maxw):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = font("bold", fs)
    lh = int(fs * 1.22); y = 6
    for ln in wrap(d, text, f, maxw)[:3]:
        tw = d.textlength(ln, font=f)
        d.text(((w - tw) / 2, y), ln, font=f, fill=(255, 255, 255, 255), stroke_width=max(4, fs // 10), stroke_fill=(0, 0, 0, 255))
        y += lh
    return im

def light(c, k=0.4): return tuple(int(v + (255 - v) * k) for v in c)

def measure_card(w, head, body="", hs=38, bs=30, items=None, min_h=0):
    """Height of a glass card (without the 30px glow margin) that fits its text."""
    hf, bf = font("bold", hs), font("med", bs); inner = w - 68
    h = 28 + len(wrap(_D, head, hf, inner)) * int(hs * 1.22) + 8
    if body: h += len(wrap(_D, body, bf, inner)) * int(bs * 1.35)
    for it in items or []: h += len(wrap(_D, it, bf, inner - 30)) * int(bs * 1.35) + 14
    return max(min_h, h + 30)

def fit_size(text, width, max_size, k=0.62):
    n = max((len(l) for l in text.split("\n")), default=1)
    return max(20, min(max_size, int(width / (k * max(1, n)))))

def nl(text, maxch):
    """Insert line breaks (for glow text layers) at about maxch characters."""
    out, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > maxch: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    if cur: out.append(cur)
    return "\n".join(out)
