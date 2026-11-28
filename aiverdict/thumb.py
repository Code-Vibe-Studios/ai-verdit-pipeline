"""1280x720 thumbnail: big glowing hook text + verdict colour bar."""
import random
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from .common import font, TEAL, AMBER, RED, GREEN, TONES

def make(text, verdict_word, tone, out):
    W, H = 1280, 720
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    g = np.array([8, 12, 30])[None, None, :] * (1 - y[..., None]) + np.array([20, 34, 78])[None, None, :] * y[..., None]
    g = g * (1 - 0.3 * x ** 2)[..., None]; im = Image.fromarray(np.clip(g, 0, 255).astype("uint8")).convert("RGBA"); r = random.Random(7)
    d = ImageDraw.Draw(im)
    for _ in range(90):
        px, py, pr = r.uniform(0, W), r.uniform(0, H), r.choice((2, 3, 4)); d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(160, 220, 255, 120))
    col = TONES.get(tone, AMBER); words = text.upper().split(); lines = [" ".join(words[:2]), " ".join(words[2:])] if len(words) > 2 else [" ".join(words)]
    lines = [l for l in lines if l]; size = 190 if max(len(l) for l in lines) <= 8 else 150 if max(len(l) for l in lines) <= 12 else 110
    f = font("bold", size)
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow); top = 120
    for i, l in enumerate(lines):
        w = gd.textlength(l, font=f); gd.text(((W - w) / 2, top + i * int(size * 1.15)), l, font=f, fill=TEAL + (255,), stroke_width=8)
    glow = glow.filter(ImageFilter.GaussianBlur(22)); im = Image.alpha_composite(Image.alpha_composite(im, glow), glow); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        w = d.textlength(l, font=f); d.text(((W - w) / 2, top + i * int(size * 1.15)), l, font=f, fill=(235, 252, 255), stroke_width=4, stroke_fill=(0, 20, 40))
    vf = font("bold", 78); vt = f"VERDICT: {verdict_word.upper()}"; vw = d.textlength(vt, font=vf)
    bx0, by0 = (W - vw) / 2 - 40, H - 170
    d.rounded_rectangle((bx0, by0, bx0 + vw + 80, by0 + 120), radius=60, fill=(10, 16, 36, 235), outline=col + (255,), width=8)
    d.text((bx0 + 40, by0 + 14), vt, font=vf, fill=col)
    im.convert("RGB").save(out, quality=92)
