"""Fail-closed fact guard: every claim must quote its source; every number on screen/spoken must exist in a source."""
import re, json
from . import llm

def norm(s): return re.sub(r"[^a-z0-9%$.]+", " ", s.lower().replace("’", "'").replace("“", '"').replace("”", '"')).strip()

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
def nums(s): return {n.replace(",", "").rstrip(".") for n in NUM.findall(s)}

def texts(spec):
    out = []
    for mode in ("long", "short"):
        for sc in spec[mode]["scenes"]:
            out += [sc.get("title", ""), sc.get("intro") or "", sc.get("outro") or "", sc.get("sub") or "", sc.get("badge") or ""]
            if sc["type"] == "hook": out += sc["say"]
            for it in sc.get("items", []) + sc.get("notes", []) + sc.get("rows", []) + ([sc["final"]] if sc.get("final") else []):
                for k, v in it.items():
                    if isinstance(v, str): out.append(v)
                    elif isinstance(v, (int, float)) and k in ("val",) and sc["type"] in ("stats", "bars", "hbars"): out.append(str(v))
    return out

def snap(q, source):
    """Return the closest verbatim-ish window of the source for quote q (normalised), or None if nothing is >=0.82 similar."""
    import difflib
    qw, sw = norm(q).split(), norm(source).split()
    n = len(qw)
    if n < 4 or len(sw) < n: return None
    best, bi = 0, 0
    for i in range(0, len(sw) - n + 1, 2):
        r = difflib.SequenceMatcher(None, qw, sw[i:i + n], autojunk=False).ratio()
        if r > best: best, bi = r, i
    return " ".join(sw[bi:bi + n]) if best >= 0.82 else None

def programmatic(spec, source_texts):
    issues = []; src = " ".join(source_texts); srcn = norm(src); snums = nums(src)
    derived = {n for d in spec.get("derived_numbers", []) for n in nums(d.get("text", ""))}
    for i, c in enumerate(spec["claims"]):
        k = c.get("source")
        if not isinstance(k, int) or not 0 <= k < len(source_texts): issues.append(f"claim {i}: bad source index"); continue
        q = norm(c.get("quote", ""))
        if len(q) >= 12 and q not in norm(source_texts[k]):
            sn = snap(c.get("quote", ""), source_texts[k])
            if sn: c["quote"] = sn; q = norm(sn)
        if len(q) < 12 or q not in norm(source_texts[k]): issues.append(f"claim {i}: quote not found verbatim in source {k}: {c.get('quote', '')[:80]!r}")
    need = 8 if len(spec["long"]["scenes"]) else 0
    if len(spec["claims"]) < need: issues.append(f"only {len(spec['claims'])} claims, need >= {need}")
    bad = {}
    for t in texts(spec):
        for n in nums(t):
            if n in snums or n in derived: continue
            try:
                f = float(n)
                if f <= 10 or 2023 <= f <= 2030: continue          # list numbering, years
            except ValueError: pass
            bad.setdefault(n, t[:70])
    if bad: issues.append("numbers not present in any source (declare in derived_numbers with 'how' if computed): " + "; ".join(f"{n} (in: '{ctx}')" for n, ctx in sorted(bad.items())) + ". Either remove the number, rewrite it in words with no digits, or use only numbers that appear in the sources.")
    return issues

REVIEW_SYS = """You are a hostile fact-checker for a news-explainer video. You get SOURCE TEXTS and the SCRIPT. List every statement in the script that is not directly supported by the sources,
exaggerates them, drops an important qualifier (e.g. 'according to the company', 'reportedly'), mixes up which model/company/product a number belongs to, or states an opinion as fact.
Return ONLY JSON: {"issues":[{"severity":"high|low","statement":"...","why":"..."}]}. 'high' = factually unsupported or misattributed. Be strict but do not invent problems. A sentence that correctly attributes a claim ('reports say', 'according to the source', 'is alleged to') is SUPPORTED if the source contains that attribution, even if the source adds extra detail or context; only flag it if the attributed fact itself differs from the source. Use 'low' for missing nuance, 'high' only for wrong facts, wrong numbers, wrong names, or invented claims."""

def llm_review(spec, source_texts):
    script = json.dumps({"long": spec["long"], "short": spec["short"]}, ensure_ascii=False)
    import datetime
    body = f"TODAY'S DATE: {datetime.date.today().isoformat()} (dates up to today are NOT in the future; do not flag them. Only judge support by the sources, not by your own knowledge of recent events.)\n\nSOURCES:\n" + "\n\n".join(f"[{i}] {t[:7000]}" for i, t in enumerate(source_texts)) + "\n\nSCRIPT:\n" + script
    return llm.json_call(REVIEW_SYS, body, max_tokens=3000).get("issues", [])
