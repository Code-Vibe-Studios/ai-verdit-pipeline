"""Daily pipeline:  python -m aiverdict.main [--spec file] [--no-upload] [--only short|long] [--skip-checks]"""
import re, argparse, datetime, json, os, subprocess, sys
from .common import WORK, ROOT

def sh_summary(txt):
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p: open(p, "a").write(txt + "\n")
    print(txt)

def _fit(o):
    from .spec import LIM
    if isinstance(o, dict):
        for k, v in list(o.items()):
            lim = LIM.get(k)
            if lim and k not in ("say", "title") and isinstance(v, str) and lim < len(v) <= lim + 8:
                cut = v[:lim + 1].rsplit(" ", 1)[0].rstrip(" ,;:-\u2013\u2014")
                o[k] = cut if len(cut) >= lim * 0.6 else v[:lim]
            else: _fit(v)
    elif isinstance(o, list):
        for x in o: _fit(x)

def pick_and_write(skip_checks=False):
    from . import news, llm, spec as SP, verify
    hist = json.load(open(ROOT / "history.json")) if (ROOT / "history.json").exists() else []
    items = news.fetch_items(); print(f"{len(items)} headlines")
    if len(items) < 10: raise SystemExit("too few headlines fetched; aborting")
    for story in llm.choose_stories(items, hist):
        its = [items[i] for i in story["item_ids"] if 0 <= i < len(items)][:5]
        srcs = []
        for it in its:
            t = news.fetch_text(it["link"])
            if len(t) > 800: srcs.append({"name": it["domain"], "url": it["link"], "text": t})
        if len({s["name"] for s in srcs}) < 2: print("skip story (need >=2 independent sources with text):", story["headline"]); continue
        print("STORY:", story["headline"], [s["name"] for s in srcs]); texts = [s["text"] for s in srcs]; prev = None; errs = None
        for attempt in range(5):
            try: spec = llm.write_spec(story["headline"], srcs, errs, prev)
            except Exception as e: errs = [f"invalid JSON/response: {e}"]; print(errs); continue
            for _m in ("long", "short"):
                for _sc in spec.get(_m, {}).get("scenes", []):
                    if _sc.get("type") == "hook" and isinstance(_sc.get("say"), str):
                        _sc["say"] = [x.strip() for x in re.split(r"(?<=[.?!])\s+", _sc["say"]) if x.strip()]
            _fit(spec)
            prev = spec; errs = SP.validate(spec)
            if not errs: errs = verify.programmatic(spec, texts)
            if not errs:
                try: rev = verify.llm_review(spec, texts)
                except Exception as e: errs = [f"fact-check call failed: {e}"]; rev = []
            if not errs:
                hi = [i for i in rev if i.get("severity") == "high"]
                spec["_review_low"] = [i for i in rev if i.get("severity") != "high"]
                if hi: errs = [f"fact-check: {i['statement']} -- {i['why']}" for i in hi]
            print(f"attempt {attempt + 1}: {len(errs)} issues", *errs[:8], sep="\n  ")
            if not errs:
                spec["sources"] = [{"name": s["name"], "url": s["url"]} for s in srcs]; spec["story_urls"] = [s["url"] for s in srcs]; return spec
    raise SystemExit("no story passed validation + fact-check today; nothing published")

def render(spec_path, mode, out):
    env = dict(os.environ, AIV_ORIENT="portrait" if mode == "short" else "landscape")
    subprocess.run([sys.executable, "-m", "aiverdict.render", "--spec", str(spec_path), "--mode", mode, "--out", str(out)], check=True, env=env, cwd=ROOT)

def chapters(meta):
    ch = meta["chapters"]; out = []
    for c in ch:
        t = int(c["t"]); out.append(f"{t // 60}:{t % 60:02d} {c['title']}")
    out[0] = "0:00 " + ch[0]["title"]; return "\n".join(out)

def descr(spec, mode, meta=None):
    srcs = "\n".join(f"- {s['name']}: {s['url']}" for s in spec["sources"])
    foot = ("\n\nAI-voiced and AI-animated explainer. Figures come from the cited sources; company claims are labelled as claims. The verdict is my opinion, not financial advice.")
    if mode == "short": return f"{spec['description']}\n\nFull breakdown on the channel.\n\nSources:\n{srcs}{foot}\n\n#Shorts #AI #AINews"
    return f"{spec['description']}\n\nCHAPTERS\n{chapters(meta)}\n\nSOURCES\n{srcs}{foot}\n\n#AI #AINews"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--spec"); ap.add_argument("--no-upload", action="store_true"); ap.add_argument("--only", choices=["short", "long"])
    ap.add_argument("--skip-checks", action="store_true"); a = ap.parse_args()
    if os.environ.get("AIV_PAUSE", "").lower() == "true": print("paused via AIV_PAUSE"); return
    out = ROOT / "out"; out.mkdir(exist_ok=True); sp = WORK / "spec.json"
    if a.spec: spec = json.load(open(a.spec))
    else: spec = pick_and_write()
    json.dump(spec, open(sp, "w"), ensure_ascii=False, indent=1)
    sh_summary(f"## {spec['headline']}\n" + "\n".join(f"- {s['name']}: {s['url']}" for s in spec["sources"]))
    modes = [a.only] if a.only else ["long", "short"]; vids = {}
    for m in modes: render(sp, m, out / f"{m}.mp4")
    from . import thumb
    tone = next((s["final"].get("tone", "amber") for s in spec["long"]["scenes"] if s["type"] == "verdict"), "amber")
    big = next((s["final"]["big"] for s in spec["long"]["scenes"] if s["type"] == "verdict"), "Verdict").strip(", ")
    thumb.make(spec["thumb_text"], big, tone, str(out / "thumb.png"))
    if not a.no_upload:
        from . import upload
        yt = upload.service(); priv = os.environ.get("AIV_PRIVACY", "private")
        for m in modes:
            meta = json.load(open(WORK / m / "meta.json"))
            title = spec["title_long"] if m == "long" else spec["title_short"] + " #Shorts"
            vids[m] = upload.upload(yt, str(out / f"{m}.mp4"), title, descr(spec, m, meta), spec.get("tags", []) + (["shorts"] if m == "short" else []), priv, str(out / "thumb.png") if m == "long" else None)
            sh_summary(f"- **{m}** uploaded ({priv}): https://studio.youtube.com/video/{vids[m]}/edit")
        hp = ROOT / "history.json"; h = json.load(open(hp)) if hp.exists() else []
        h.append({"date": datetime.date.today().isoformat(), "headline": spec["headline"], "urls": spec.get("story_urls", []), "videos": vids}); json.dump(h[-200:], open(hp, "w"), indent=1)
    low = spec.get("_review_low", [])
    if low: sh_summary("### Minor fact-check notes\n" + "\n".join(f"- {i['statement']} ({i['why']})" for i in low))
    sh_summary("### Long narration\n" + "\n".join(p for sc in spec["long"]["scenes"] for p in ([sc.get("intro")] + (sc.get("say", []) if sc["type"] == "hook" else []) + [i.get("say") for i in sc.get("items", []) + sc.get("rows", []) + sc.get("notes", [])] + ([sc["final"]["say"]] if sc.get("final") else []) + [sc.get("outro")]) if p))

if __name__ == "__main__": main()
