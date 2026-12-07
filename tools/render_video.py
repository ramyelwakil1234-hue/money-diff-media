"""Render a Money Diff short video from a JSON spec.

Spec: {"css": "<style>..</style>", "wrap": "...{body}...{caption}...", "caption": true,
       "lead_in": 0.15, "scenes": [{"pause_after": 0.5, "frames": [{"say": "...", "html": "...", "cap": optional}]}]}
Each scene is synthesized as ONE continuous passage (kokoro-onnx af_heart, speed 1.0), trimmed,
faded 25 ms, joined with the scene pauses, then the full track is normalized once to -14 LUFS, true-peak target -2.0 dBTP so the AAC file stays at or under -1.5.
Frame durations inside a scene are split in proportion to the length of each frame's spoken text.

Usage: python render_video.py spec.json out.mp4 --kokoro DIR
"""
import argparse, json, os, subprocess, tempfile
import numpy as np, soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--kokoro", required=True)
a = ap.parse_args()
spec = json.load(open(a.spec))
if spec.get("version") == 2:  # presentation upgrade (Dec 7, 2026): version-2 specs go to md_render2.py
    import sys
    os.environ.setdefault("KOKORO_DIR", a.kokoro)
    here = os.path.dirname(os.path.abspath(__file__))
    raise SystemExit(subprocess.call([sys.executable, os.path.join(here, "md_render2.py"), a.spec, a.out]))
from kokoro_onnx import Kokoro
from playwright.sync_api import sync_playwright

k = Kokoro(os.path.join(a.kokoro, "kokoro-v1.0.onnx"), os.path.join(a.kokoro, "voices-v1.0.bin"))
SR = 24000
tmp = tempfile.mkdtemp()

def trim(x, thr=0.002):
    idx = np.where(np.abs(x) > thr)[0]
    return x[idx[0]:idx[-1] + 1] if len(idx) else x

def fade(x, ms=25):
    n = int(SR * ms / 1000); x = x.copy()
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x

audio = [np.zeros(int(SR * spec.get("lead_in", 0.15)), dtype=np.float32)]
timeline = []  # (png, duration)
t = len(audio[0]) / SR
with sync_playwright() as pw:
    b = pw.chromium.launch(); page = b.new_page(viewport={"width": 1080, "height": 1920})
    fi = 0
    for si, sc in enumerate(spec["scenes"]):
        text = " ".join(f["say"] for f in sc["frames"])
        s, sr = k.create(text, voice="af_heart", speed=1.0, lang="en-us")
        assert sr == SR
        s = fade(trim(np.asarray(s, dtype=np.float32)))
        dur = len(s) / SR; pause = sc.get("pause_after", 0.5)
        audio += [s, np.zeros(int(SR * pause), dtype=np.float32)]
        lens = [max(len(f["say"]), 1) for f in sc["frames"]]
        for j, f in enumerate(sc["frames"]):
            d = dur * lens[j] / sum(lens)
            if j == len(sc["frames"]) - 1: d += pause
            if fi == 0: d += spec.get("lead_in", 0.15)
            cap = f.get("cap", f["say"]) if spec.get("caption", True) else ""
            page.set_content(spec["css"] + spec["wrap"].replace("{body}", f["html"]).replace("{caption}", cap))
            page.wait_for_timeout(60)
            png = os.path.join(tmp, f"f{fi:03d}.png"); page.screenshot(path=png)
            timeline.append((png, d)); fi += 1
    b.close()

raw = os.path.join(tmp, "raw.wav"); sf.write(raw, np.concatenate(audio), SR)
# two-pass loudnorm
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-14:TP=-2.0:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
norm = os.path.join(tmp, "norm.wav")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af",
    f"loudnorm=I=-14:TP=-2.0:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000",
    "-ar", "48000", norm], check=True)
lst = os.path.join(tmp, "list.txt")
with open(lst, "w") as fh:
    for png, d in timeline: fh.write(f"file '{png}'\nduration {d:.3f}\n")
    fh.write(f"file '{timeline[-1][0]}'\n")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", norm,
    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
    "-shortest", "-movflags", "+faststart", a.out], check=True)
print("done", a.out, round(sum(d for _, d in timeline), 2), "s")
