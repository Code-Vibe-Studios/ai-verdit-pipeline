"""LLM calls (Gemini free tier or Claude): choose the story, write the spec, review it."""
import os, json, re
import anthropic

PROVIDER = os.environ.get("AIV_PROVIDER") or ("gemini" if os.environ.get("GEMINI_API_KEY") else "anthropic")
GEMINI_CHAIN = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3-flash-preview", "gemini-3.1-flash-lite"]
import time as _t
_dead = {}   # model -> time until which it is skipped (inf = rest of run)
def _kill(m, secs=float('inf')): _dead[m] = _t.time() + secs
MODEL = os.environ.get("AIV_MODEL") or ("gemini-3.6-flash" if PROVIDER == "gemini" else "claude-sonnet-5-5")
def _chain():
    first = [os.environ["AIV_MODEL"]] if os.environ.get("AIV_MODEL") else []
    return [m for m in first + GEMINI_CHAIN if _dead.get(m, 0) <= _t.time()]
_client = None
def client():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic()
    return _client

def _gemini(system, user, max_tokens, json_mode=False):
    import requests, time
    gc = {"maxOutputTokens": max_tokens + 8000, "temperature": 0.4, "responseMimeType": "application/json" if json_mode else "text/plain"}
    think = {"thinkingLevel": "low"}
    hdr = {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"}
    fails = 0
    for attempt in range(14):
        models = _chain()
        if not models:
            soon = min((v for v in _dead.values() if v != float('inf')), default=None)
            if soon is None: raise RuntimeError("gemini: every model's free quota is exhausted for today")
            time.sleep(max(1, min(soon - _t.time(), 120))); continue
        model = models[0]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": dict(gc, **({"thinkingConfig": think} if think else {}))}
        try: r = requests.post(url, headers=hdr, json=body, timeout=420)
        except requests.exceptions.RequestException as e:
            print(f"gemini[{model}] network error:", type(e).__name__); fails += 1
            if fails >= 2: _kill(model, 120); fails = 0
            time.sleep(10); continue
        if r.status_code == 429 and re.search(r"per day|PerDay|requests per day", r.text):
            print(f"gemini[{model}] daily free quota used up -> next model"); _kill(model); continue
        if r.status_code in (404,):
            print(f"gemini[{model}] not available -> next model"); _kill(model); continue
        if r.status_code in (429, 500, 502, 503, 504):
            fails += 1
            if fails >= 3: print(f"gemini[{model}] {r.status_code} x3 -> next model (cooldown 120s)"); _kill(model, 120); fails = 0; continue
            m = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', r.text)
            wait = min(int(float(m.group(1))) + 3, 70) if m else 15 * fails
            print(f"gemini[{model}] {r.status_code}, retry in {wait}s"); time.sleep(wait); continue
        if r.status_code == 400 and think and "think" in r.text.lower():
            print("thinkingConfig rejected, retrying without"); think = None; continue
        if not r.ok: raise RuntimeError(f"gemini[{model}] {r.status_code}: {r.text[:400]}")
        fails = 0
        c = r.json().get("candidates", [{}])[0]
        txt = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
        if txt: return txt
        print(f"gemini[{model}] empty response:", str(c)[:200]); time.sleep(5)
    raise RuntimeError("gemini: failed after retries")

def ask(system, user, max_tokens=8000, json_mode=False, **_ignored):
    if PROVIDER == "gemini": return _gemini(system, user, max_tokens, json_mode)
    r = client().messages.create(model=MODEL, max_tokens=max_tokens, system=system, messages=[{"role": "user", "content": user}])
    return "".join(b.text for b in r.content if b.type == "text")

def parse_json(txt):
    txt = re.sub(r"^```(?:json)?|```$", "", txt.strip(), flags=re.M).strip()
    a = txt.find("{")
    obj, _ = json.JSONDecoder().raw_decode(txt[a:])
    return obj

def json_call(system, user, tries=3, **kw):
    last = None
    for _ in range(tries):
        try: return parse_json(ask(system, user, json_mode=True, **kw))
        except (json.JSONDecodeError, ValueError) as e: last = e; print("bad JSON from model, retrying:", e)
    raise last

CHOOSE_SYS = """You pick the single best story for a daily 'AI news, explained with a verdict' YouTube channel (faceless, ~7 min video + 45 s Short).
From the numbered headlines choose up to 4 DIFFERENT stories, best first. HARD RULE: the story must be centrally about artificial intelligence (AI models, AI companies, AI chips/data centres, AI regulation, AI products, AI's effect on jobs or society). Skip general tech, space, crypto, defence or politics stories unless AI is the core of the story; if fewer than 4 qualify, return fewer. Prefer: concrete, verifiable news (launches, pricing, benchmarks, funding, lawsuits, regulation, outages, safety findings, layoffs) that has
at least 2 independent outlets covering it, broad audience interest, and clear good/bad/mixed angles. Avoid: rumours, opinion pieces, listicles, sponsored posts, stories already covered (see ALREADY COVERED).
Return ONLY JSON: {"stories":[{"headline":"short neutral description","item_ids":[numbers of the items about this story, most authoritative first],"why":"one line"}]}"""

def choose_stories(items, history):
    lines = "\n".join(f"{i}. [{it['domain']}] {it['title']}" for i, it in enumerate(items))
    done = "\n".join(f"- {h['headline']}" for h in history[-30:]) or "(none)"
    user = f"HEADLINES:\n{lines}\n\nALREADY COVERED:\n{done}"
    for attempt in range(3):
        d = json_call(CHOOSE_SYS, user, max_tokens=1500)
        stories = _stories(d, len(items))
        if stories is not None: return stories[:4]
        print(f"story choice reply had the wrong shape (try {attempt + 1}/3):", json.dumps(d, ensure_ascii=False)[:300])
    raise RuntimeError("story choice: model never returned a usable {\"stories\": [...]} object")

def _stories(d, n):
    """Usable stories from a model reply; [] = the model found none, None = malformed (ask again)."""
    if not isinstance(d, dict): return None
    raw = d.get("stories")
    if raw is None and d.get("headline"): raw = [d]   # bare story, or the first element of a top-level array
    if not isinstance(raw, list): return None
    out = []
    for s in raw:
        if not isinstance(s, dict) or not isinstance(s.get("headline"), str) or not isinstance(s.get("item_ids"), list): continue
        ids = [int(i) for i in s["item_ids"] if str(i).strip().isdigit() and int(i) < n]
        if ids: out.append(dict(s, item_ids=ids))
    return out if out or not raw else None

SCHEMA = """
Return ONE JSON object (no prose) with these keys:
{
 "headline": "neutral one-line description of the story",
 "title_long": "<=95 chars, curiosity + clarity, no clickbait lies, no ALL CAPS shouting",
 "title_short": "<=60 chars (we append #Shorts)",
 "thumb_text": "<=3 words, punchy, for the thumbnail",
 "description": "2-3 plain sentences summarising the story (no hype)",
 "tags": ["10-14 search keywords people would type (company, product, topic, 'AI news', etc.), 1-3 words each"],
 "hashtags": ["3-5 topic hashtags WITHOUT the # sign, CamelCase, specific to this story e.g. OpenAI, Apple, AILawsuit (the generic ones like AI, AINews are added automatically)"],
 "sources": [{"name":"Outlet","url":"https://..."}],            // ONLY the provided source URLs you actually used (>=2)
 "claims": [{"text":"claim as you state it","source":0,"quote":"VERBATIM excerpt (12-40 words) copied exactly from SOURCE [n]"}],   // >=10 claims covering every key fact and number
 "derived_numbers": [{"text":"4x","how":"8/2 from the two prices"}],  // any number you computed yourself; keep to simple ratios/differences; [] if none
 "long": {"scenes":[ ...8-11 scenes... ]},     // MUST be 1050-1250 spoken words total (count them; you usually undershoot by 20%, so write about 1300)
 "short": {"scenes":[ ...4-5 scenes... ]}      // 75-105 spoken words total (~40-50 s; HARD MAX 105 words or the video is rejected)
}

SCENE TYPES (every scene has "type","title" (<=40 chars, becomes the chapter name),"tab" (<=14 chars, short label); optional "intro" (a spoken line shown over a big title before the items), optional "outro" (spoken line after items), optional "notes" [{"say","head","body","tone"}] (callout cards shown after the items)):
- "hook":     {"title":"2-8 char hero text e.g. model name","sub":"<=34 chars question/tension","say":["phrase","phrase","phrase"]}  FIRST scene only.
- "cards":    items [{"say","head"(<=34),"body"(<=120),"tone"}] 1-4
- "stats":    items [{"say","label"(<=26),"pre":"+","val":6.2,"dec":1,"suf":" pts","tone"} or {"say","label","text":"<1/3","tone"}] 1-4   (animated count-up numbers)
- "bars":     items [{"say","name"(<=22),"val":65,"tone"}] 2-5 (3D bars, proportional from zero; only use comparable numbers on ONE scale); notes shown beside
- "hbars":    items [{"say","label","val":4,"text":"4x","tone"}] 1-4 (horizontal bars)
- "timeline": items [{"say","top"(<=18, e.g. date),"bottom"(<=48),"tone"}] 2-4
- "price":    items [{"say","label"(<=26),"old":"$10","new":"$8"}] 1-2 (price-drop animation; only for a real price change; otherwise use stats)
- "columns":  items [{"say","col":"win|lose|mixed","text"(<=44)}] 3-9 (who wins/loses)
- "alert":    {"badge":"2 short lines e.g. CRITICAL\\nCYBER"} items [{"say","head","body","tone"}] 1-3  (red danger scene for risks/safety/legal/security problems)
- "verdict":  rows [{"say","label"(<=26),"text"(<=44),"tone"}] 2-3 (use Price/Performance/Safety or whatever fits), "final":{"say","big"(<=14 e.g. MIXED,),"small"(<=24),"tone","tag":"<=44 one-line takeaway"}, "outro": spoken subscribe line.  LAST scene only.
tone is one of green|amber|red|blue|teal|grey. Every item's "say" is what the narrator says while that item appears (1-2 sentences, conversational, <=230 chars) and is also the subtitle.
"""

WRITE_SYS = """You write scripts for a faceless YouTube channel that explains ONE AI headline per day with a clear verdict (good / bad / mixed). Audience: curious general viewers, mobile-first.
HARD RULES
1. Use ONLY facts, numbers, names and dates from the provided SOURCE TEXTS. Never add outside knowledge, never guess. If sources disagree, say so.
2. Attribute company claims ("OpenAI says", "according to the company", "reportedly"). Separate what is claimed from what independent testers/outlets found.
3. Never state a year, month or date unless it appears in the sources (say 'this summer', 'on Friday' etc. exactly as sources do; do NOT add '2026'). Every number you display or say must appear in a source (or be listed in derived_numbers). Do not round up or compare numbers measured on different scales.
4. Balanced and neutral: explain upside AND risk. The verdict is an opinion about the facts, labelled as such ("My verdict"); never accuse anyone of wrongdoing without a source.
5. No hype words (revolutionary, insane, shocking), no fake urgency. Plain, confident spoken English. Write numbers naturally in 'say' (e.g. "$8", "20%"). Spell model names as in sources.
6. Structure for the long video: hook with a clear question -> what happened -> the details that matter (price/numbers/capabilities) -> independent evidence or counter-view -> risks/downsides -> who wins/loses -> practical takeaway for the viewer -> verdict. Scenes should vary in type (never the same type 3 times in a row).
7. The Short is NOT a trimmed copy: hook, 2-3 punchy visual beats (stat/bars/price/alert), verdict + follow line.
9. EVERY scene needs a "title" and a "tab"; every verdict row and every item with a colour needs a "tone". The short's verdict has exactly 2-3 rows. EVERY item/row/note in EVERY scene (including each "columns" item) must have its own "say" (1-2 full sentences) - the spoken script lives ONLY in those say fields, so count them: the long video needs 1050+ spoken words, i.e. roughly 9-10 scenes x 3-4 items x ~30 words each.
8. The verdict scene's rows should be traffic-light style: green = clearly good, amber = mixed/uncertain, red = bad.
""" + SCHEMA

def write_spec(headline, sources, errors=None, prev=None):
    src = "\n\n".join(f"SOURCE [{i}] {s['name']} <{s['url']}>\n{s['text']}" for i, s in enumerate(sources))
    user = f"STORY: {headline}\n\n{src}"
    if errors and prev:
        user += "\n\nYOUR PREVIOUS ATTEMPT FAILED CHECKS. Fix ALL of these and return the full corrected JSON:\n- " + "\n- ".join(errors[:40]) + "\n\nPREVIOUS JSON:\n" + json.dumps(prev, ensure_ascii=False)
    return json_call(WRITE_SYS, user, max_tokens=16000)
