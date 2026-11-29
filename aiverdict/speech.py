"""Turn display text into text a TTS voice reads correctly."""
import re, json
from num2words import num2words
from .common import ROOT

LEX = {"GPT": "G P T", "AI": "AI", "API": "API", "CEO": "C E O", "LLM": "L L M", "LLMs": "L L Ms", "CAD": "C Eigh D",
       "GDPval": "G D P val", "ChatGPT": "Chat G P T", "OpenAI": "OpenAI", "xAI": "x AI", "AMD": "AMD", "GPU": "G P U",
       "GPUs": "G P Yous", "TPU": "T P U", "AGI": "Eigh G I", "UI": "U I", "US": "U S", "U.S.": "U S", "EU": "E U", "UK": "U K",
       "AWS": "Eigh W S", "SaaS": "sass", "IPO": "I P O", "CFO": "C F O", "CTO": "C T O", "NVIDIA": "Nvidia", "SEC": "S E C",
       "FTC": "F T C", "DOJ": "D O J", "ExploitBench": "Exploit Bench", "Gemini": "Gemini", "vs": "versus", "vs.": "versus",
       "Q1": "Q one", "Q2": "Q two", "Q3": "Q three", "Q4": "Q four", "R&D": "R and D", "TL;DR": "T L D R"}
try:
    LEX.update(json.load(open(ROOT / "lexicon.json")))
except Exception:
    pass

SCALE = {"k": "thousand", "K": "thousand", "m": "million", "M": "million", "b": "billion", "B": "billion", "t": "trillion", "T": "trillion",
         "thousand": "thousand", "million": "million", "billion": "billion", "trillion": "trillion"}

def _card(n):
    return num2words(n).replace(",", "").replace(" and ", " ")

def _num(s):
    s = s.replace(",", "")
    if "." in s:
        a, b = s.split(".", 1)
        return _card(int(a or 0)) + " point " + " ".join(num2words(int(c)) for c in b)
    return _card(int(s))

def _money(m):
    amt, sc = m.group(1), m.group(2) or m.group(3)
    if sc: return f"{_num(amt)} {SCALE[sc]} dollars"
    if "." in amt.replace(",", "") and float(amt.replace(",", "")) < 1:
        cents = round(float(amt.replace(",", "")) * 100); return f"{num2words(cents)} cents"
    return f"{_num(amt)} dollars"

def speak(t):
    t = t.replace("’", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"\$(\d[\d,]*(?:\.\d+)?)(?:\s?(thousand|million|billion|trillion)\b|([kKmMbBtT])\b)?", _money, t)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s?%", lambda m: _num(m.group(1)) + " percent", t)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s?[×x]\b", lambda m: _num(m.group(1)) + " times", t)
    t = re.sub(r"\b(in|since|by|of|until|during|early|late|mid|January|February|March|April|May|June|July|August|September|October|November|December) (19\d\d|20\d\d)\b",
               lambda m: m.group(1) + " " + num2words(int(m.group(2)), to="year"), t)
    t = re.sub(r"\b(\d+)(st|nd|rd|th)\b", lambda m: num2words(int(m.group(1)), to="ordinal"), t)
    for k in sorted(LEX, key=len, reverse=True):
        t = re.sub(r"(?<![A-Za-z0-9])" + re.escape(k) + r"(?![A-Za-z])", LEX[k], t)
    t = re.sub(r"-(?=\d)", " ", t)
    t = re.sub(r"(\d[\d,]*\.\d+)", lambda m: _num(m.group(1)), t)
    t = re.sub(r"\d[\d,]*", lambda m: _num(m.group(0)), t)
    t = t.replace("≈", "about ").replace("~", "about ").replace("&", " and ").replace("+", " plus ").replace("→", " ")
    t = re.sub(r"\s+", " ", t).strip()
    return t

if __name__ == "__main__":
    for s in ["Astra's price falls from $10 to $8 per million tokens, a 20% cut.", "On November 17th, GPT-6.2 launched.",
              "Cached input is $0.40 for Astra and Astra scores 1,318 vs 1,271.", "Fable 5.2 leads with 65, about 5x cheaper.", "$2.5B raise in 2026"]:
        print(speak(s))
