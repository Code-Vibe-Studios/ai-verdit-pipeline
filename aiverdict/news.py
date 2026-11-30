"""Collect today's AI headlines from RSS feeds and fetch article text for the chosen story."""
import time, re, calendar, urllib.parse
import requests, feedparser

FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    "https://feeds.arstechnica.com/arstechnica/technology-lab",
    "https://venturebeat.com/category/ai/feed/",
    "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    "https://www.wired.com/feed/tag/ai/latest/rss",
    "https://openai.com/news/rss.xml",
    "https://blog.google/technology/ai/rss/",
    "https://decrypt.co/feed",
    "https://techcrunch.com/feed/",
    "https://www.artificialintelligence-news.com/feed/",
    "https://www.engadget.com/rss.xml",
    "https://www.zdnet.com/topic/artificial-intelligence/rss.xml",
    "https://www.theguardian.com/technology/artificialintelligenceai/rss",
    "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "https://www.cnbc.com/id/19854910/device/rss/rss.html",
    "https://www.theregister.com/software/ai_ml/headlines.atom",
]
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "application/rss+xml, application/xml, text/xml, */*"}

def domain(u): return urllib.parse.urlparse(u).netloc.replace("www.", "")

def fetch_items(hours=48, per_feed=20):
    now = time.time(); out = []; seen = set()
    for url in FEEDS:
        try:
            r = requests.get(url, headers=UA, timeout=20); r.raise_for_status(); fd = feedparser.parse(r.content)
        except Exception as e:
            print("feed failed", url, e); continue
        for en in fd.entries[:per_feed]:
            ts = en.get("published_parsed") or en.get("updated_parsed")
            t = calendar.timegm(ts) if ts else now
            if now - t > hours * 3600 or en.get("link") in seen: continue
            seen.add(en.get("link"))
            out.append({"title": re.sub(r"\s+", " ", en.get("title", "")).strip(), "link": en.get("link"), "domain": domain(en.get("link", url)),
                        "summary": re.sub(r"<[^>]+>", " ", en.get("summary", ""))[:300].strip(), "ts": t,
                        "body": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (en.get("content") or [{}])[0].get("value", "") or en.get("summary", ""))).strip()})
    out.sort(key=lambda x: -x["ts"])
    from collections import Counter
    print("items per domain:", dict(Counter(i["domain"] for i in out)))
    return out[:120]

STOP = set("the a an of to in on for and or with by at from as is are was were be its it this that new says say after over into about amid vs".split())
def toks(t): return {w for w in re.findall(r"[a-z0-9][a-z0-9\-\.]+", t.lower()) if w not in STOP and len(w) > 2}

def related(items, ids, headline, limit=6):
    base = toks(headline).union(*[toks(items[i]["title"]) for i in ids if 0 <= i < len(items)])
    pick = [i for i in ids if 0 <= i < len(items)]
    scored = sorted(((len(base & toks(it["title"])), j) for j, it in enumerate(items) if j not in pick), reverse=True)
    for sc, j in scored:
        if sc >= 3 and len(pick) < limit: pick.append(j)
    return pick

def fetch_text(url, maxchars=9000):
    try:
        import trafilatura
        html = requests.get(url, headers=UA, timeout=25).text
        txt = trafilatura.extract(html, include_comments=False, include_tables=True) or ""
        return re.sub(r"\n{3,}", "\n\n", txt).strip()[:maxchars]
    except Exception as e:
        print("fetch_text failed", url, str(e)[:120]); return ""


def search_more(headline, have, limit=8):
    """Find other outlets covering the same story via Bing News RSS (direct article URLs)."""
    out = []
    for base in ("https://www.bing.com/news/search?q={q}&format=rss&cc=us", "https://www.bing.com/news/search?q={q}&format=rss"):
        try:
            q = urllib.parse.quote(" ".join(re.findall(r"[A-Za-z0-9\-\.\']+", headline)[:12]))
            r = requests.get(base.format(q=q), headers=UA, timeout=20); r.raise_for_status(); fd = feedparser.parse(r.content)
        except Exception as e:
            print("search failed", str(e)[:100]); continue
        for en in fd.entries:
            link = en.get("link", ""); real = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get("url")
            if real: link = real[0]
            d = domain(link)
            if not link.startswith("http") or "bing.com" in d or d in have or d in ("msn.com", "news.google.com", "bing.com", "yahoo.com") or any(o["domain"] == d for o in out): continue
            out.append({"title": en.get("title", ""), "link": link, "domain": d, "body": re.sub(r"<[^>]+>", " ", en.get("summary", ""))})
            if len(out) >= limit: return out
        if out: break
    print(f"search_more: {len(out)} extra outlets", [o["domain"] for o in out]); return out
