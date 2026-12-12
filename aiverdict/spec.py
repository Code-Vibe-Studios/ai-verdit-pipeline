"""Validate the LLM-written script spec. Returns a list of human-readable errors (empty = OK)."""
LIM = dict(title=40, tab=14, say=450, head=34, body=120, label=26, name=22, text=44, top=18, bottom=48, old=7, new=7, big=14, small=24, tag=44, badge=22, sub=34)
TYPES = {
    "hook": dict(scene=["title", "say"], item=[]),
    "cards": dict(scene=["title", "items"], item=["say", "head", "body"]),
    "stats": dict(scene=["title", "items"], item=["say", "label"]),
    "bars": dict(scene=["title", "items"], item=["say", "name", "val"]),
    "timeline": dict(scene=["title", "items"], item=["say", "top", "bottom"]),
    "price": dict(scene=["title", "items"], item=["say", "label", "old", "new"]),
    "hbars": dict(scene=["title", "items"], item=["say", "label", "val", "text"]),
    "columns": dict(scene=["title", "items"], item=["say", "col", "text"]),
    "alert": dict(scene=["title", "items", "badge"], item=["say", "head", "body"]),
    "verdict": dict(scene=["title", "rows", "final"], item=[]),
}
MAXITEMS = dict(cards=4, stats=4, bars=5, timeline=4, price=2, hbars=4, columns=9, alert=3)
TONES = {"green", "amber", "red", "blue", "teal", "grey"}
NOTE = ["say", "head", "body"]

def _chk(path, d, need, errs):
    for k in need:
        if k not in d or d[k] in (None, ""): errs.append(f"{path}: missing '{k}'")
    for k, v in d.items():
        lim = LIM.get(k)
        if lim and isinstance(v, str) and len(v) > lim: errs.append(f"{path}.{k}: {len(v)} chars > {lim}")
    if d.get("tone") and d["tone"] not in TONES: errs.append(f"{path}.tone '{d['tone']}' invalid")

def words(scenes):
    n = 0
    for sc in scenes:
        parts = list(sc.get("say", [])) if sc.get("type") == "hook" else []
        parts += [sc.get("intro"), sc.get("outro")] + [i.get("say") for i in sc.get("items", []) + sc.get("notes", []) + sc.get("rows", [])]
        if sc.get("final"): parts.append(sc["final"].get("say"))
        n += sum(len(p.split()) for p in parts if p)
    return n

def validate(spec):
    errs = []
    for k in ["headline", "title_long", "title_short", "description", "thumb_text", "sources", "long", "short", "claims"]:
        if not spec.get(k): errs.append(f"missing top-level '{k}'")
    if errs: return errs
    if len(spec["title_long"]) > 95: errs.append("title_long > 95 chars")
    if len(spec["title_short"]) > 70: errs.append("title_short > 70 chars (needs room for #Shorts)")
    if len(spec["thumb_text"].split()) > 3: errs.append("thumb_text > 3 words")
    if len(spec["sources"]) < 2: errs.append("need at least 2 sources")
    for mode, (lo, hi, smin, smax) in {"long": (450, 1400, 8, 12), "short": (70, 118, 3, 6)}.items():
        sc = spec[mode].get("scenes", [])
        if not (smin <= len(sc) <= smax): errs.append(f"{mode}: {len(sc)} scenes, need {smin}-{smax}")
        if not sc or sc[0].get("type") != "hook": errs.append(f"{mode}: first scene must be 'hook'")
        if not sc or sc[-1].get("type") != "verdict": errs.append(f"{mode}: last scene must be 'verdict'")
        for si, s in enumerate(sc):
            p = f"{mode}[{si}:{s.get('type')}]"; t = TYPES.get(s.get("type"))
            if not t: errs.append(f"{p}: unknown type"); continue
            _chk(p, s, t["scene"], errs)
            if s["type"] == "hook":
                if not isinstance(s.get("say"), list) or len(s["say"]) < 2: errs.append(f"{p}: say must be a list of >=2 phrases")
                continue
            if s["type"] == "verdict":
                rows = s.get("rows", [])
                if not 2 <= len(rows) <= 3: errs.append(f"{p}: 2-3 rows")
                for ri, r in enumerate(rows): _chk(f"{p}.rows[{ri}]", r, ["say", "label", "text", "tone"], errs)
                _chk(f"{p}.final", s.get("final", {}), ["say", "big", "tone"], errs)
                continue
            its = s.get("items", [])
            if not 1 <= len(its) <= MAXITEMS[s["type"]]: errs.append(f"{p}: {len(its)} items, allowed 1-{MAXITEMS[s['type']]}")
            for ii, it in enumerate(its):
                _chk(f"{p}.items[{ii}]", it, t["item"], errs)
                if s["type"] == "stats" and not (it.get("text") or isinstance(it.get("val"), (int, float))): errs.append(f"{p}.items[{ii}]: stats need numeric val or text")
                if s["type"] in ("bars", "hbars") and not isinstance(it.get("val"), (int, float)): errs.append(f"{p}.items[{ii}]: val must be a number")
                if s["type"] == "columns" and it.get("col") not in ("win", "lose", "mixed"): errs.append(f"{p}.items[{ii}]: col must be win|lose|mixed")
            if s["type"] == "bars" and len(its) < 2: errs.append(f"{p}: bars need >=2 items")
            for ni, n in enumerate(s.get("notes", [])): _chk(f"{p}.notes[{ni}]", n, NOTE, errs)
        w = words(sc)
        if not lo <= w <= hi: errs.append(f"{mode}: {w} spoken words, need {lo}-{hi}")
    return errs
