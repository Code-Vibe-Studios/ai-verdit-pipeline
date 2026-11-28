import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aiverdict.common import *
from aiverdict import layout as LY, engine as EN
mode = sys.argv[1]; spec = json.load(open("tests/sample_spec.json"))
lay = LY.build(spec[mode]["scenes"], spec["sources"]); print("WARN", LY.WARN)
t = 0.3; tl = {"scenes": []}
for sc in lay:
    s0 = t; ph = []
    for p in sc["ph"]: ph.append({"s": t, "e": t + 3.0, "text": p["text"]}); t += 3.1
    t += 0.5; tl["scenes"].append({"start": s0, "end": t, "phrases": ph})
tl["total"] = t; eng = EN.Engine(lay, tl)
from PIL import Image
frames = []
for si, s in enumerate(tl["scenes"]):
    ft = s["phrases"][-1]["s"] + 2.6; im = eng.frame(int(ft * FPS)); im.save(f"prev_{mode}_{si}.png"); frames.append(im)
cols = 3 if mode == "landscape" else 5; sc_ = 0.34 if mode == "landscape" else 0.3
tw, th = int(W * sc_), int(H * sc_); rows = (len(frames) + cols - 1) // cols
m = Image.new("RGB", (tw * cols, th * rows))
for i, f in enumerate(frames): m.paste(f.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
m.save(f"montage_{mode}.png"); print(m.size)
