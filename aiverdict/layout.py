"""Semantic scene spec -> phrases + positioned elements (landscape or portrait). Auto-sizes everything to the text."""
from .common import *

TOP, BOT = (210, 860) if LAND else (300, 1300)
SRC_Y = 872 if LAND else 1365
WARN = []

def E(typ, t, until=None, **kw): return dict(type=typ, t=t, until=until, **kw)

class B:
    """Scene builder: tracks narrated phrases."""
    def __init__(self): self.ph = []; self.els = []
    def say(self, text, spoken=None):
        self.ph.append({"text": text, "spoken": spoken}); return len(self.ph) - 1
    def add(self, *e): self.els.extend(e)

def _card(b, idx, x, y, w, h, col, head, body, hs, bs, until=None, sfx=None, frac=0.0):
    b.add(E("card", (idx, frac), until, x=x, y=y, w=w, h=h, col=col, head=head, body=body, hs=hs, bs=bs, **({"sfx": sfx} if sfx else {})))

def _titles(b, sc, first_item):
    """Big intro title (if the scene has an intro line), then small title at the top."""
    t = sc["title"].upper(); col = RED if sc.get("mood") == "danger" else BLUE
    small = nl(t, 44 if LAND else 24); sz = (62 if LAND else 54)
    if sc.get("intro"):
        big = nl(t, 22 if LAND else 14)
        b.add(E("title", (0, 0), (first_item, 0), txt=big, size=fit_size(big, (1500 if LAND else 940), 120 if LAND else 110, 0.66),
                x=CX, y=H * 0.42, fill=(255, 255, 255), glow=AMBER if sc.get("mood") == "danger" else TEAL))
        b.add(E("title", (first_item, 0), None, txt=small, size=sz, x=CX, y=110 if LAND else 175, fill=(235, 245, 255), glow=col, blur=12))
    else:
        b.add(E("title", (0, 0), None, txt=small, size=sz, x=CX, y=110 if LAND else 175, fill=(235, 245, 255), glow=col, blur=12))

def _notes(b, sc, y0, idxs):
    """Extra callout cards below the main content."""
    y = y0
    for n, i in zip(sc.get("notes", [])[:3], idxs):
        w = 1300 if LAND else 940; hs, bs = (36, 30) if LAND else (40, 32)
        h = measure_card(w, n["head"].upper(), n["body"], hs, bs, min_h=120)
        if y + h > (BOT + 10):
            WARN.append("notes dropped (no room): " + n["head"]); continue
        _card(b, i, CX, y + h / 2, w, h, tone(n.get("tone"), AMBER), n["head"].upper(), n["body"], hs, bs); y += h + 26
    return y

def _say_all(b, sc):
    first = 0
    if sc.get("intro"): b.say(sc["intro"]); first = 1
    idx = [b.say(it["say"], it.get("spoken")) for it in sc.get("items", [])]
    nidx = [b.say(n["say"], n.get("spoken")) for n in sc.get("notes", [])]
    if sc.get("outro"): b.say(sc["outro"])
    return first, idx, nidx

# ------------------------------------------------------------------ scene types
def hook(sc, others):
    b = B(); ids = [b.say(s) for s in sc["say"]]
    t = sc["title"].upper(); big = nl(t, 12 if not LAND else 20)
    b.add(E("title", (0, 0), None, txt=big, size=fit_size(big, 1500 if LAND else 940, 250 if LAND else 220, 0.66), x=CX, y=400 if LAND else 640,
            fill=(225, 252, 255), glow=TEAL))
    if sc.get("sub") and len(ids) > 1:
        sub = nl(sc["sub"].upper(), 40 if LAND else 20)
        b.add(E("title", (1, 0), None, txt=sub, size=fit_size(sub, 1700 if LAND else 940, 86 if LAND else 70, 0.6), x=CX, y=640 if LAND else 940,
                fill=(255, 255, 255), glow=AMBER))
    last = ids[-1]; tabs = [(o.get("tab") or o["title"])[:22].upper() for o in others][:6]
    n = len(tabs)
    for i, tx in enumerate(tabs):
        fr = 0.05 + 0.8 * i / max(1, n)
        if LAND:
            wch = 270; x = CX - (n * 290 - 20) / 2 + wch / 2 + i * 290
            b.add(E("chip", (last, fr), None, txt=tx, x=x, y=800, w=wch, h=72, col=[TEAL, GREEN, BLUE, AMBER, TEAL, GREEN][i], size=24))
        else:
            x = 300 if i % 2 == 0 else 780; y = 1120 + (i // 2) * 100
            b.add(E("chip", (last, fr), None, txt=tx, x=x, y=y, w=440, h=76, col=[TEAL, GREEN, BLUE, AMBER, TEAL, GREEN][i], size=26))
    return dict(ph=b.ph, els=b.els, streak=True, mood=None)

def cards(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    it = sc["items"][:4]; n = len(it)
    if LAND:
        hs, bs = (42, 34) if n <= 2 else (38, 30)
        if n <= 3:
            w = [1000, 780, 540][n - 1]; gap = 40; x0 = CX - (n * w + (n - 1) * gap) / 2 + w / 2
            h = max(measure_card(w, i["head"].upper(), i["body"], hs, bs, min_h=240) for i in it); yc = (TOP + BOT) / 2 - (60 if sc.get("notes") else 0)
            for k, (i, ix) in enumerate(zip(it, idx)):
                _card(b, ix, x0 + k * (w + gap), yc, w, h, tone(i.get("tone")), i["head"].upper(), i["body"], hs, bs, sfx="alert" if sc.get("mood") == "danger" and k == 0 else None)
            bottom = yc + h / 2
        else:
            w = 800; hh = [max(measure_card(w, a["head"].upper(), a["body"], hs, bs, min_h=170) for a in it[r * 2:r * 2 + 2]) for r in range(2)]
            y = TOP + 10; bottom = y
            for r in range(2):
                for c in range(2):
                    k = r * 2 + c
                    if k < n: _card(b, idx[k], CX - 420 + c * 840, y + hh[r] / 2, w, hh[r], tone(it[k].get("tone")), it[k]["head"].upper(), it[k]["body"], hs, bs)
                y += hh[r] + 40
            bottom = y - 40
    else:
        hs, bs = 46, 36; w = 940; hh = [measure_card(w, i["head"].upper(), i["body"], hs, bs, min_h=190) for i in it]
        total = sum(hh) + 34 * (n - 1) + (0 if not sc.get("notes") else 0); y = max(TOP, (TOP + BOT) / 2 - total / 2 - (90 if sc.get("notes") else 0))
        for k, i in enumerate(it):
            _card(b, idx[k], CX, y + hh[k] / 2, w, hh[k], tone(i.get("tone")), i["head"].upper(), i["body"], hs, bs, sfx="alert" if sc.get("mood") == "danger" and k == 0 else None); y += hh[k] + 34
        bottom = y - 34
    _notes(b, sc, bottom + 40, nidx)
    return dict(ph=b.ph, els=b.els, mood=sc.get("mood"))

def stats(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    it = sc["items"][:4]; n = len(it)
    if LAND:
        tw, th, gap = 340, 270, 60; x0 = CX - (n * tw + (n - 1) * gap) / 2 + tw / 2; yc = 450 if sc.get("notes") else 500
        pos = [(x0 + k * (tw + gap), yc) for k in range(n)]; bottom = yc + th / 2
    else:
        tw, th = 440, 300
        if n == 1: pos = [(CX, 700)]
        elif n == 2: pos = [(300, 760), (780, 760)]
        else: pos = [(300, 620), (780, 620), (300, 960), (780, 960)][:n] if n != 3 else [(300, 620), (780, 620), (CX, 960)]
        bottom = max(p[1] for p in pos) + th / 2
    for k, (i, ix) in enumerate(zip(it, idx)):
        e = dict(x=pos[k][0], y=pos[k][1], w=tw, h=th, label=i["label"], col=tone(i.get("tone")))
        if i.get("text"): e["txt"] = i["text"]
        else: e.update(pre=i.get("pre", ""), val=float(i["val"]), dec=int(i.get("dec", 0)), suf=i.get("suf", ""))
        if k < 2: e["sfx"] = "ping"
        b.add(E("stat", (ix, 0.15), None, **e))
    _notes(b, sc, bottom + 70, nidx)
    return dict(ph=b.ph, els=b.els, mood=sc.get("mood"))

def bars(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    it = sc["items"][:5]; n = len(it); vmax = max(float(i["val"]) for i in it)
    notes = sc.get("notes", [])[:3]
    if LAND:
        ax, aw = (90, 1200) if notes else (260, 1400); base, hmax = 760, 450; gap = 40
    else:
        ax, aw = 70, 940; base, hmax = 1090, 560; gap = 34
    w = int(min(210 if LAND else 180, (aw - (n - 1) * gap) / (1.33 * n))); foot = 1.33 * w; total = n * foot + (n - 1) * gap; x0 = ax + (aw - total) / 2
    for k, (i, ix) in enumerate(zip(it, idx)):
        b.add(E("bar3d", (ix, 0.3 if k == 0 else 0.0), None, x=x0 + k * (foot + gap), base=base, w=w, hmax=hmax, val=float(i["val"]), vmax=vmax, vtxt=i.get("vtxt"),
                name=nl(i["name"].upper(), 12 if not LAND else 16), col=tone(i.get("tone")), nsize=26 if not LAND else 30, **({"sfx": "ping"} if k < 3 else {})))
    if LAND:
        y = 250
        for nn, ni in zip(notes, nidx):
            h = measure_card(470, nn["head"].upper(), nn["body"], 34, 28, min_h=150)
            _card(b, ni, 1620, y + h / 2, 470, h, tone(nn.get("tone"), AMBER), nn["head"].upper(), nn["body"], 34, 28); y += h + 30
    else:
        y = base + 140
        for nn, ni in zip(notes, nidx):
            h = measure_card(940, nn["head"].upper(), nn["body"], 36, 30, min_h=120)
            if y + h > BOT + 40: WARN.append("bars note dropped: " + nn["head"]); continue
            _card(b, ni, CX, y + h / 2, 940, h, tone(nn.get("tone"), AMBER), nn["head"].upper(), nn["body"], 36, 30); y += h + 22
    return dict(ph=b.ph, els=b.els, mood=sc.get("mood"))

def timeline(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    it = sc["items"][:4]; n = len(it)
    if LAND:
        xs = [CX] if n == 1 else [340 + k * (1240 / (n - 1)) for k in range(n)]; y = 430
        for k, (i, ix) in enumerate(zip(it, idx)):
            b.add(E("tnode", (ix, 0), None, x=xs[k], y=y, prev=xs[k - 1] if k else None, top=i["top"].upper(), bottom=nl(i["bottom"], 24), col=tone(i.get("tone")), vertical=False, tsize=40, bsize=28))
        bottom = y + 140
    else:
        step = min(250, 760 / max(1, n)); x = 170
        for k, (i, ix) in enumerate(zip(it, idx)):
            y = 420 + k * step
            b.add(E("tnode", (ix, 0), None, x=x, y=y, prev=(420 + (k - 1) * step) if k else None, top=i["top"].upper(), bottom=nl(i["bottom"], 26), col=tone(i.get("tone")), vertical=True, tsize=44, bsize=32))
        bottom = 420 + (n - 1) * step + 200
    _notes(b, sc, bottom + (40 if LAND else 10), nidx)
    return dict(ph=b.ph, els=b.els, mood=sc.get("mood"))

def price(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    it = sc["items"][:2]; n = len(it)
    pos = ([(CX, 480)] if n == 1 else [(520, 480), (1400, 480)]) if LAND else ([(CX, 760)] if n == 1 else [(CX, 620), (CX, 1000)])
    bottom = max(p[1] for p in pos) + 165
    for k, (i, ix) in enumerate(zip(it, idx)):
        x, y = pos[k]
        b.add(E("tag", (ix, 0.0), None, x=x, y=y, label=i["label"].upper(), old=i["old"], new=i["new"], flip=(ix, 0.55),
                ax=(x if LAND else x + 215), ay=(y - 250 if LAND else y - 10), asc=1.0 if LAND else 0.6))
    b.add(E("coins", (idx[0], 0), None, x0=380 if LAND else 140, x1=1540 if LAND else 940, ybot=300 if LAND else 400, n=26))
    _notes(b, sc, bottom + 40, nidx)
    return dict(ph=b.ph, els=b.els, mood=sc.get("mood"))

def hbars(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    it = sc["items"][:4]; vmax = max(float(i["val"]) for i in it) * 1.25
    x, w = (560, 1000) if LAND else (330, 560); y0 = 300 if LAND else 470; step = 140 if LAND else 150
    for k, (i, ix) in enumerate(zip(it, idx)):
        b.add(E("hbar", (ix, 0.2), None, x=x, y=y0 + k * step, w=w, h=84, val=float(i["val"]), vmax=vmax, label=i["label"].upper(), text=i["text"], col=tone(i.get("tone")),
                lsize=34 if LAND else 26, vsize=70 if LAND else 56))
    bottom = y0 + (len(it) - 1) * step + 84
    _notes(b, sc, bottom + 60, nidx)
    return dict(ph=b.ph, els=b.els, mood=sc.get("mood"))

def columns(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    groups = {"win": ("WINNERS", GREEN), "lose": ("LOSERS", RED), "mixed": ("MIXED", AMBER)}
    cols = {k: [] for k in groups}
    for i, ix in zip(sc["items"][:9], idx):
        cols.setdefault(i.get("col", "mixed"), cols["mixed"]).append((i["text"], ix))
    keys = [k for k in groups if cols[k]]
    if LAND:
        w, bs = 520, 32; hmax = 0
        for k in keys: hmax = max(hmax, measure_card(w, groups[k][0], "", 54, bs, items=[t for t, _ in cols[k]], min_h=400))
        hmax = min(hmax, 640); xs = [CX - (len(keys) * (w + 40) - 40) / 2 + w / 2 + j * (w + 40) for j in range(len(keys))]
        for j, k in enumerate(keys):
            b.add(E("list", (cols[k][0][1], 0), None, x=xs[j], y=TOP + 10 + hmax / 2, w=w, h=hmax, col=groups[k][1], head=groups[k][0], items=[(t, (ix, 0.2)) for t, ix in cols[k]], bs=bs))
        bottom = TOP + 10 + hmax
    else:
        y = TOP
        for k in keys:
            h = measure_card(900, groups[k][0], "", 48, 30, items=[t for t, _ in cols[k]], min_h=160)
            b.add(E("list", (cols[k][0][1], 0), None, x=CX, y=y + h / 2, w=900, h=h, col=groups[k][1], head=groups[k][0], items=[(t, (ix, 0.2)) for t, ix in cols[k]], bs=30, hs=48)); y += h + 30
        bottom = y
    _notes(b, sc, bottom + 30, nidx)
    return dict(ph=b.ph, els=b.els, mood=sc.get("mood"))

def alert(sc):
    b = B(); first, idx, nidx = _say_all(b, sc); _titles(b, sc, first)
    it = sc["items"][:3]
    badge = sc.get("badge", "ALERT").upper()
    if LAND:
        b.add(E("shield", (first, 0), None, x=480, y=500, txt=badge, scale=1.0, tsize=66, sfx="alert"))
        y = 270
        for k, (i, ix) in enumerate(zip(it, idx)):
            h = measure_card(760, i["head"].upper(), i["body"], 38, 32, min_h=190)
            _card(b, ix, 1300, y + h / 2, 760, h, tone(i.get("tone"), RED), i["head"].upper(), i["body"], 38, 32); y += h + 30
    else:
        b.add(E("shield", (first, 0), None, x=CX, y=500, txt=badge, scale=0.72, tsize=50, sfx="alert"))
        y = 800
        for k, (i, ix) in enumerate(zip(it, idx)):
            h = measure_card(940, i["head"].upper(), i["body"], 40, 32, min_h=150)
            if y + h > BOT + 30: WARN.append("alert card dropped"); continue
            _card(b, ix, CX, y + h / 2, 940, h, tone(i.get("tone"), RED), i["head"].upper(), i["body"], 40, 32); y += h + 22
    return dict(ph=b.ph, els=b.els, mood="danger")

def verdict(sc):
    b = B(); first = 0
    if sc.get("intro"): b.say(sc["intro"]); first = 1
    rows = sc["rows"][:3]; ridx = [b.say(r["say"], r.get("spoken")) for r in rows]
    f = sc["final"]; fidx = b.say(f["say"], f.get("spoken")); oidx = b.say(sc["outro"]) if sc.get("outro") else None
    b.add(E("title", (0, 0), None, txt=nl(sc["title"].upper(), 30), size=90 if LAND else 80, x=CX, y=150 if LAND else 190, fill=(255, 255, 255), glow=TEAL))
    for k, (r, ix) in enumerate(zip(rows, ridx)):
        if LAND: b.add(E("row", (ix, 0), None, x=140, y=340 + k * 110, label=r["label"].upper(), text=r["text"], col=tone(r.get("tone")), vertical=False))
        else: b.add(E("row", (ix, 0), None, x=130, y=470 + k * 170, label=r["label"].upper(), text=r["text"], col=tone(r.get("tone")), vertical=True))
    col = tone(f.get("tone"), AMBER); big = f["big"].upper(); small = f.get("small", "")
    if LAND:
        b.add(E("title", (fidx, 0), None, txt=big, size=fit_size(big, 700, 170, 0.62), x=1520, y=380, fill=(255, 235, 190), glow=col, sfx="chime"))
        if small: b.add(E("title", (fidx, 0.4), None, txt=small, size=fit_size(small, 760, 100, 0.55), x=1520, y=570, fill=(220, 255, 235), glow=GREEN, kind="med"))
        if f.get("tag"): _card(b, fidx + 0 if oidx is None else fidx, CX, 700, 1100, measure_card(1100, f["tag"].upper(), "", 40, 28, min_h=110), TEAL, f["tag"].upper(), "", 40, 28, frac=0.3)
        if oidx is not None: b.add(E("chip", (oidx, 0.35), None, txt=sc.get("cta", "SUBSCRIBE · A NEW VERDICT EVERY DAY").upper(), x=CX, y=800, w=900, h=70, col=TEAL, size=30))
    else:
        b.add(E("title", (fidx, 0), None, txt=big, size=fit_size(big, 900, 150, 0.62), x=CX, y=930, fill=(255, 235, 190), glow=col, sfx="chime"))
        if small: b.add(E("title", (fidx, 0.4), None, txt=small, size=fit_size(small, 900, 96, 0.55), x=CX, y=1075, fill=(220, 255, 235), glow=GREEN, kind="med"))
        if oidx is not None: b.add(E("chip", (oidx, 0.35), None, txt=sc.get("cta", "SUBSCRIBE · A NEW VERDICT EVERY DAY").upper()[:32], x=CX, y=1255, w=900, h=76, col=TEAL, size=26))
    return dict(ph=b.ph, els=b.els, mood=None)

BUILD = {"cards": cards, "stats": stats, "bars": bars, "timeline": timeline, "price": price, "hbars": hbars, "columns": columns, "alert": alert, "verdict": verdict}

def build(spec_scenes, sources):
    """-> list of scene dicts: {ph:[{text,spoken}], els:[...], streak?, mood?, title}"""
    out = []; WARN.clear()
    for sc in spec_scenes:
        if sc["type"] == "hook": r = hook(sc, [s for s in spec_scenes if s["type"] != "hook"])
        else: r = BUILD[sc["type"]](sc)
        if sc["type"] != "hook" and sources:
            lab = "Sources: " + " · ".join(s["name"] for s in sources[:5])
            r["els"].append(E("src", (0, 0), None, txt=lab))
        r["title"] = sc["title"]; out.append(r)
    return out
