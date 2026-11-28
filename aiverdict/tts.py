"""Phrase-by-phrase local TTS (kokoro-onnx) so subtitles and visuals sync to speech."""
import hashlib, json, math
import numpy as np, soundfile as sf
from .common import *
from .speech import speak

SR = 24000
def _trim(x, thr=0.012, keep=int(0.04 * SR)):
    idx = np.where(np.abs(x) > thr)[0]
    return x if len(idx) == 0 else x[max(0, idx[0] - keep): idx[-1] + keep]

def synth(layout, wav_out, json_out, speed=1.05, voice="am_michael", lead=0.35, pad=0.55, gap=0.14):
    from kokoro_onnx import Kokoro
    cache = WORK / "tts_cache"; cache.mkdir(exist_ok=True)
    k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    parts = [np.zeros(int(lead * SR), dtype=np.float32)]; cur = lead; tl = {"scenes": []}
    for si, sc in enumerate(layout):
        s_start, phs = cur, []
        for j, p in enumerate(sc["ph"]):
            sp = speak(p.get("spoken") or p["text"])
            fp = cache / (hashlib.md5(f"{sp}|{speed}|{voice}".encode()).hexdigest() + ".npy")
            if fp.exists(): x = np.load(fp)
            else:
                x, _ = k.create(sp, voice=voice, speed=speed, lang="en-us"); x = _trim(np.asarray(x, dtype=np.float32)); np.save(fp, x)
            if j > 0: parts.append(np.zeros(int(gap * SR), dtype=np.float32)); cur += gap
            phs.append({"s": cur, "e": cur + len(x) / SR, "text": p["text"]}); parts.append(x); cur += len(x) / SR
        parts.append(np.zeros(int(pad * SR), dtype=np.float32)); cur += pad
        tl["scenes"].append({"start": s_start, "end": cur, "phrases": phs})
    audio = np.concatenate(parts); nfr = math.ceil(len(audio) / SR * FPS)
    audio = np.concatenate([audio, np.zeros(int(nfr / FPS * SR) - len(audio) + 1, dtype=np.float32)])
    tl["total"] = len(audio) / SR
    sf.write(str(wav_out), audio, SR); json.dump(tl, open(json_out, "w"))
    return tl
