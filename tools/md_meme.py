#!/usr/bin/env python3
"""TikTok-native meme video (RAMY: MEMES LOOK LIKE THE TREND, Dec 13, 2026).
Full-frame photo with a slow zoom, TikTok-style text (white, black outline), small footer, SILENT
audio track (Ramy adds the trending sound in the app). No Money Diff branding, captions or music.
Spec: {"image": "path.png", "dur": 11, "zoom": 1.18,
       "texts": [{"text": "...", "start": 0, "end": 11, "pos": "top|middle|bottom", "size": 68}]}
Usage: python3 md_meme.py spec.json out.mp4
"""
import json, os, subprocess, sys, tempfile
spec = json.load(open(sys.argv[1])); out = sys.argv[2]
FOOTER = "Sample data. Educational only, not financial or tax advice."
D, Z, FPS = spec["dur"], spec.get("zoom", 1.18), 30
wd = tempfile.mkdtemp()
from playwright.sync_api import sync_playwright
TOP = {"top": "330px", "middle": "860px", "bottom": "1330px"}
def page(texts):
    t = "".join(f"<div class=t style='top:{TOP[x.get('pos','top')]};font-size:{x.get('size',68)}px'>{x['text']}</div>" for x in texts)
    return ("<html><head><style>body{margin:0;width:1080px;height:1920px;background:transparent;font-family:'Inter','Helvetica Neue',Arial,sans-serif}"
            ".t{position:absolute;left:90px;right:90px;text-align:center;color:#fff;font-weight:800;line-height:1.18;"
            "-webkit-text-stroke:3px #000;paint-order:stroke fill;text-shadow:0 0 6px rgba(0,0,0,.6)}"
            ".f{position:absolute;left:0;right:0;bottom:120px;text-align:center;color:rgba(255,255,255,.85);font:500 26px Inter,Arial,sans-serif;text-shadow:0 1px 3px #000}"
            f"</style></head><body>{t}<div class=f>{FOOTER}</div></body></html>")
# one overlay per distinct set of visible texts
cuts = sorted({0, D} | {x["start"] for x in spec["texts"]} | {x["end"] for x in spec["texts"]})
segs = []
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 1080, "height": 1920})
    for i in range(len(cuts) - 1):
        a, e = cuts[i], cuts[i + 1]
        vis = [x for x in spec["texts"] if x["start"] <= a and x["end"] >= e]
        g.set_content(page(vis)); f = f"{wd}/ov{i}.png"; g.screenshot(path=f, omit_background=True); segs.append((a, e, f))
    b.close()
inputs = " ".join(f"-i {f}" for _, _, f in segs)
n = int(D * FPS)
flt = (f"[0:v]scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='1+({Z}-1)*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS}[bg];")
last = "bg"
for i, (a, e, _) in enumerate(segs):
    flt += f"[{last}][{i+1}:v]overlay=0:0:enable='between(t,{a},{e - 0.001})'[v{i}];"; last = f"v{i}"
flt = flt.rstrip(";")
subprocess.run(f"ffmpeg -v error -y -loop 1 -t {D} -i {spec['image']} {inputs} -f lavfi -t {D} -i anullsrc=r=48000:cl=stereo "
               f"-filter_complex \"{flt}\" -map [{last}] -map {len(segs)+1}:a -c:v libx264 -crf 19 -preset veryfast -pix_fmt yuv420p "
               f"-r {FPS} -c:a aac -b:a 128k -t {D} -movflags +faststart {out}", shell=True, check=True)
print(json.dumps({"file": out, "duration": D, "audio": "silent (sound added in the TikTok app)"}))
