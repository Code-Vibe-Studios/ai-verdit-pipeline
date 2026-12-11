"""python -m aiverdict.render --spec spec.json --mode long|short --out video.mp4   (set AIV_ORIENT before launch; main.py does)"""
import argparse, json, multiprocessing as mp, os, subprocess, sys
from .common import *
from . import layout as LY, tts, engine as EN

LIMITS = {"short": 58.0, "long": 840.0}  # YouTube caps unverified channels at 15 min
ENG = None

def _render_scene(args):
    si, fa, fb, tmp, out = args
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(fa, fb): pr.stdin.write(ENG.frame(fi).tobytes())
    pr.stdin.close()
    if pr.wait() != 0: raise RuntimeError(f"ffmpeg failed on scene {si}")
    os.rename(tmp, out); return si

def main():
    global ENG
    ap = argparse.ArgumentParser(); ap.add_argument("--spec", required=True); ap.add_argument("--mode", required=True, choices=["short", "long"])
    ap.add_argument("--out", required=True); ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2); a = ap.parse_args()
    spec = json.load(open(a.spec)); wd = WORK / a.mode; wd.mkdir(exist_ok=True)
    layout = LY.build(spec[a.mode]["scenes"], spec.get("sources", []))
    for w in LY.WARN: print("LAYOUT WARNING:", w, flush=True)
    tl = tts.synth(layout, wd / "voice.wav", wd / "timeline.json")
    print(f"[{a.mode}] narration {tl['total']:.1f}s", flush=True)
    if tl["total"] > LIMITS[a.mode]: raise SystemExit(f"{a.mode} narration {tl['total']:.1f}s exceeds limit {LIMITS[a.mode]}s")
    ENG = EN.Engine(layout, tl); starts = [s["start"] for s in tl["scenes"]]
    jobs = []
    for si in range(len(starts)):
        fa = int(round(starts[si] * FPS)) if si else 0; fb = int(round(starts[si + 1] * FPS)) if si + 1 < len(starts) else ENG.nfr
        jobs.append((si, fa, fb, str(wd / f"s{si}.tmp.mp4"), str(wd / f"s{si}.mp4")))
    jobs.sort(key=lambda j: -(j[2] - j[1]))
    with mp.get_context("fork").Pool(max(1, min(a.jobs, len(jobs)))) as pool:
        for si in pool.imap_unordered(_render_scene, jobs): print(f"[{a.mode}] scene {si + 1}/{len(jobs)} done", flush=True)
    EN.make_mix(ENG, str(wd / "voice.wav"), str(wd / "mix.wav"))
    open(wd / "all.txt", "w").write("".join(f"file '{wd}/s{i}.mp4'\n" for i in range(len(jobs))))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(wd / "all.txt"), "-c", "copy", str(wd / "v.tmp.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wd / "v.tmp.mp4"), "-i", str(wd / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", a.out + ".tmp.mp4"], check=True)
    os.rename(a.out + ".tmp.mp4", a.out)
    json.dump({"chapters": [{"t": s["start"], "title": sc["title"]} for s, sc in zip(tl["scenes"], layout)], "total": tl["total"]}, open(wd / "meta.json", "w"))
    print(f"[{a.mode}] done {a.out} {tl['total']:.1f}s", flush=True)

if __name__ == "__main__": main()
