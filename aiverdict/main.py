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
            if lim and k not in ("say", "title") and isinstance(v, str) and lim < len(v) <= lim + 30:
                cut = v[:lim + 1].rsplit(" ", 1)[0].rstrip(" ,;:-\u2013\u2014")
                o[k] = cut if len(cut) >= lim * 0.6 else v[:lim]
            else: _fit(v)
    elif isinstance(o, list):
        for x in o: _fit(x)

def _autofix(spec):
    names = dict(hook="Hook", cards="The details", stats="By the numbers", bars="Compared", hbars="Compared", timeline="Timeline", price="Price", columns="Who wins, who loses", alert="Heads up", verdict="My verdict")
    for m in ("long", "short"):
        for sc in spec.get(m, {}).get("scenes", []):
            t = sc.get("type")
            if not sc.get("title"): sc["title"] = names.get(t, "Overview")
            if t == "alert" and not sc.get("badge"): sc["badge"] = "WATCH OUT"
            if not sc.get("tab"): sc["tab"] = str(sc["title"])[:14]
            if t == "verdict" and isinstance(sc.get("rows"), list) and len(sc["rows"]) > 3: sc["rows"] = sc["rows"][:3]
            for k in ("items", "rows", "notes"):
                for it in sc.get(k, []) or []:
                    if isinstance(it, dict) and "tone" in it or k == "rows":
                        if isinstance(it, dict) and not it.get("tone"): it["tone"] = "amber"
            if isinstance(sc.get("final"), dict) and not sc["final"].get("tone"): sc["final"]["tone"] = "amber"

def pick_and_write(skip_checks=False):
    from . import news, llm, spec as SP, verify
    hist = json.load(open(ROOT / "history.json")) if (ROOT / "history.json").exists() else []
    items = news.fetch_items(); print(f"{len(items)} headlines")
    if len(items) < 10: raise SystemExit("too few headlines fetched; aborting")
    for story in llm.choose_stories(items, hist):
        its = [items[i] for i in news.related(items, story["item_ids"], story["headline"])]
        srcs = []
        for it in its:
            t = news.fetch_text(it["link"])
            if len(t) < 800 and len(it.get("body", "")) > len(t): t = it["body"]
            print(f"  source {it['domain']}: {len(t)} chars")
            if len(t) > 600 and it["domain"] not in {x["name"] for x in srcs}: srcs.append({"name": it["domain"], "url": it["link"], "text": t})
        if len(srcs) < 2:
            for it in news.search_more(story["headline"], {x["name"] for x in srcs}):
                t = news.fetch_text(it["link"]); print(f"  extra {it['domain']}: {len(t)} chars")
                if len(t) > 800 and it["domain"] not in {x["name"] for x in srcs}: srcs.append({"name": it["domain"], "url": it["link"], "text": t})
                if len(srcs) >= 3: break
        if len(srcs) < 2: print("skip story (need >=2 independent sources with text):", story["headline"]); continue
        print("STORY:", story["headline"], [s["name"] for s in srcs]); texts = [s["text"] for s in srcs]; prev = None; errs = None
        for attempt in range(5):
            try: spec = llm.write_spec(story["headline"], srcs, errs, prev)
            except Exception as e: errs = [f"invalid JSON/response: {e}"]; print(errs); continue
            try:  # a malformed reply must cost one rewrite attempt, never crash the run
                for _m in ("long", "short"):
                    for _sc in spec.get(_m, {}).get("scenes", []):
                        if _sc.get("type") == "hook" and isinstance(_sc.get("say"), str):
                            _sc["say"] = [x.strip() for x in re.split(r"(?<=[.?!])\s+", _sc["say"]) if x.strip()]
                _fit(spec); _autofix(spec)
                prev = spec; errs = SP.validate(spec)
            except Exception as e:
                prev = spec; errs = [f"malformed spec structure ({type(e).__name__}: {e}); every scene needs a 'type' and the documented shape"]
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

BASE_TAGS = ["AI news", "artificial intelligence", "AI explained", "AI news today", "tech news", "AI verdict"]

def hashtags(spec, mode):
    def clean(t): return re.sub(r"[^A-Za-z0-9]", "", str(t).lstrip("#"))
    topic = [clean(t) for t in spec.get("hashtags", [])]
    if not any(topic): topic = [clean(t.title()) for t in spec.get("tags", [])[:4]]
    topic = [t for t in topic if t]; out = (["Shorts"] if mode == "short" else []) + ["AI"] + topic[:1] + ["AINews"] + topic[1:]
    seen, res = set(), []
    for t in out:
        if t and t.lower() not in seen and len(t) <= 30: seen.add(t.lower()); res.append("#" + t)
    return res[:8]

def all_tags(spec, mode):
    seen, res, n = set(), [], 0
    for t in list(spec.get("tags", [])) + BASE_TAGS + (["shorts", "ai shorts"] if mode == "short" else []):
        t = str(t).strip()
        if t and t.lower() not in seen and n + len(t) + 1 < 440: seen.add(t.lower()); res.append(t); n += len(t) + 1
    return res

def make_title(spec, mode):
    if mode == "long": return spec["title_long"][:100]
    tags = hashtags(spec, mode); t = spec["title_short"].strip()
    for extra in (" ".join(tags[:3]), "#Shorts"):  # Shorts, AI, top topic
        if len(t) + 1 + len(extra) <= 100: return f"{t} {extra}"
    return t[:100]

def descr(spec, mode, meta=None, long_id=None):
    srcs = "\n".join(f"- {s['name']}: {s['url']}" for s in spec["sources"])
    foot = ("AI-voiced and AI-animated explainer. Figures come from the cited sources; company claims are labelled as claims. The verdict is my opinion, not financial advice.")
    tags = " ".join(hashtags(spec, mode)); sub = "Subscribe for one AI headline explained with a clear verdict, every day."
    topics = ", ".join(spec.get("tags", [])[:8])
    if mode == "short":
        full = f"Watch the full breakdown: https://youtu.be/{long_id}\n\n" if long_id else "Full breakdown on the channel.\n\n"
        return f"{spec['description']}\n\n{full}{sub}\n\nSources:\n{srcs}\n\n{foot}\n\n{tags}"
    return f"{spec['description']}\n\n{sub}\n\nCHAPTERS\n{chapters(meta)}\n\nTOPICS: {topics}\n\nSOURCES\n{srcs}\n\n{foot}\n\n{tags}"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--spec"); ap.add_argument("--no-upload", action="store_true"); ap.add_argument("--only", choices=["short", "long"], default=os.environ.get("AIV_ONLY") or None)
    ap.add_argument("--skip-checks", action="store_true"); a = ap.parse_args()
    if a.only not in (None, "short", "long"): raise SystemExit(f"AIV_ONLY must be long or short, got {a.only!r}")
    if os.environ.get("AIV_PAUSE", "").lower() == "true": print("paused via AIV_PAUSE"); return
    if not os.environ.get("AIV_FORCE") and not a.spec and not a.no_upload:
        hp0 = ROOT / "history.json"; h0 = json.load(open(hp0)) if hp0.exists() else []
        if h0 and h0[-1].get("ts") and h0[-1].get("videos"):
            age = (datetime.datetime.utcnow() - datetime.datetime.fromisoformat(h0[-1]["ts"])).total_seconds() / 3600
            if age < 20: print(f"already uploaded {age:.1f}h ago - skipping (backup trigger)"); sh_summary(f"Skipped: last upload was {age:.1f}h ago."); return
    out = ROOT / "out"; out.mkdir(exist_ok=True); sp = WORK / "spec.json"
    if a.spec: spec = json.load(open(a.spec))
    else: spec = pick_and_write()
    json.dump(spec, open(sp, "w"), ensure_ascii=False, indent=1)
    sh_summary(f"## {spec['headline']}\n" + "\n".join(f"- {s['name']}: {s['url']}" for s in spec["sources"]))
    modes = [a.only] if a.only else ["long", "short"]; vids = {}
    failed = []
    for m in list(modes):
        try: render(sp, m, out / f"{m}.mp4")
        except subprocess.CalledProcessError as e:
            print(f"!! {m} render failed: {e}"); failed.append(m); modes.remove(m)
            sh_summary(f"- :warning: **{m} render FAILED** (see log); the other video is still uploaded")
    if not modes: raise SystemExit("all renders failed")
    from . import thumb
    tone = next((s["final"].get("tone", "amber") for s in spec["long"]["scenes"] if s["type"] == "verdict"), "amber")
    big = next((s["final"]["big"] for s in spec["long"]["scenes"] if s["type"] == "verdict"), "Verdict").strip(", ")
    thumb.make(spec["thumb_text"], big, tone, str(out / "thumb.png"))
    if not a.no_upload:
        from . import upload
        yt = upload.service(); priv = os.environ.get("AIV_PRIVACY", "private")
        for m in modes:
            meta = json.load(open(WORK / m / "meta.json"))
            vids[m] = upload.upload(yt, str(out / f"{m}.mp4"), make_title(spec, m), descr(spec, m, meta, vids.get("long")), all_tags(spec, m), priv, str(out / "thumb.png") if m == "long" else None)
            sh_summary(f"- **{m}** uploaded ({priv}): https://studio.youtube.com/video/{vids[m]}/edit")
        hp = ROOT / "history.json"; h = json.load(open(hp)) if hp.exists() else []
        h.append({"date": datetime.date.today().isoformat(), "headline": spec["headline"], "urls": spec.get("story_urls", []), "ts": datetime.datetime.utcnow().isoformat(), "videos": vids}); json.dump(h[-200:], open(hp, "w"), indent=1)
    low = spec.get("_review_low", [])
    if low: sh_summary("### Minor fact-check notes\n" + "\n".join(f"- {i['statement']} ({i['why']})" for i in low))
    sh_summary("### Long narration\n" + "\n".join(p for sc in spec["long"]["scenes"] for p in ([sc.get("intro")] + (sc.get("say", []) if sc["type"] == "hook" else []) + [i.get("say") for i in sc.get("items", []) + sc.get("rows", []) + sc.get("notes", [])] + ([sc["final"]["say"]] if sc.get("final") else []) + [sc.get("outro")]) if p))

if __name__ == "__main__": main()
