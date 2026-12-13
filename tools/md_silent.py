#!/usr/bin/env python3
"""Text-only video with no narration (for M pieces Ramy hand-posts with an in-app sound).
Uses md_render2's page style, background, progress bar and footer. Audio track is silent.
Spec: {"topic":..., "bg":{...}, "shots":[{"dur":3.0, "html":"...", "cap":"optional caption"}]}
Usage: python3 md_silent.py spec.json out.mp4
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import md_render2 as r2
spec = json.load(open(sys.argv[1])); out = sys.argv[2]
shots = spec["shots"]; total = sum(s["dur"] for s in shots); FPS = r2.FPS
starts = [sum(s["dur"] for s in shots[:i]) for i in range(len(shots))]
from playwright.sync_api import sync_playwright
tmp = out + ".v.mp4"
ff = subprocess.Popen(f"ffmpeg -v error -y -f image2pipe -framerate {FPS} -c:v mjpeg -i - -c:v libx264 -crf 19 -preset veryfast -pix_fmt yuv420p -r {FPS} {tmp}", shell=True, stdin=subprocess.PIPE)
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 1080, "height": 1920}); cur = -1
    for fi in range(int(round(total * FPS))):
        tg = fi / FPS
        i = max(j for j in range(len(shots)) if starts[j] <= tg + 1e-6)
        if i != cur:
            s = shots[i]
            cap = r2.caption_html(s["cap"], 0.2, s["dur"] - 0.4) if s.get("cap") else ""
            body = (f"{r2.bg_css(spec)}<div id=bg></div><div id=pat></div><div class=prog><i></i></div><div class=top><span class=brand>MONEY DIFF</span>"
                    f"<span class=topic>{spec.get('topic','')}</span></div><div class=stage><div class='zoom {s.get('align','')}'>"
                    f"{r2.expand(s['html'])}</div></div><div class=cap>{cap}</div><div class=f>{r2.FOOTER}</div>")
            g.set_content(r2.CSS + r2.JS + body); g.wait_for_timeout(80); cur = i
        g.evaluate(f"window.__t({tg - starts[i]:.4f},{tg:.4f},{total:.4f})")
        ff.stdin.write(g.screenshot(type="jpeg", quality=90))
    b.close()
ff.stdin.close(); ff.wait()
subprocess.run(f"ffmpeg -v error -y -i {tmp} -f lavfi -i anullsrc=r=48000:cl=stereo -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k -shortest -movflags +faststart {out}", shell=True, check=True)
os.remove(tmp)
print(json.dumps({"file": out, "duration": round(total, 2), "audio": "silent track (sound added by hand in the app)"}))
