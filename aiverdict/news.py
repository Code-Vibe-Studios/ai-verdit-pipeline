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
    "https://www.theregister.com/software/ai_ml/headlines.atom",
]
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "application/rss+xml, application/xml, text/xml, */*"}

def domain(u): return urllib.parse.urlparse(u).netloc.replace("www.", "")

def fetch_items(hours=40, per_feed=15):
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
                        "summary": re.sub(r"<[^>]+>", " ", en.get("summary", ""))[:300].strip(), "ts": t})
    out.sort(key=lambda x: -x["ts"])
    return out[:90]

def fetch_text(url, maxchars=9000):
    try:
        import trafilatura
        html = requests.get(url, headers=UA, timeout=25).text
        txt = trafilatura.extract(html, include_comments=False, include_tables=True) or ""
        return re.sub(r"\n{3,}", "\n\n", txt).strip()[:maxchars]
    except Exception as e:
        print("fetch_text failed", url, e); return ""
