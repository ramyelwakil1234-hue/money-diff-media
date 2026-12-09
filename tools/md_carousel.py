#!/usr/bin/env python3
"""Money Diff carousel renderer (Instagram 1080x1350), presentation upgrade of Dec 7, 2026.

Usage: python3 md_carousel.py SPEC.json OUTDIR PREFIX
SPEC: {"topic": "IRS NOTICE 2026-20", "slides": [{"html": "...", "align": "center"}, ...]}
Uses the same components as md_render2.py (hero, h, t, card, yn, quote, form, ba, tag,
{{chart from=... to=...}}), shown in their finished state. Rules: slide 1 is a bold cover with
one big visual (a giant number, date, chart or stamp) and at most about 10 words; every slide holds
one idea and about 25 words at most; 6 to 8 slides; the last slide asks one question.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import md_render2 as r2

EXTRA = """<style>
body{width:1080px;height:1350px}
.prog{display:none}
.top{top:64px;right:64px}
.num{position:absolute;right:64px;top:70px;font-size:30px;font-weight:800;color:#9aa3ad;letter-spacing:2px}
.stage{top:150px;height:1020px;right:64px}
.zoom{animation:none}
.f{top:auto;bottom:56px;right:64px}
.swipe{position:absolute;right:64px;bottom:110px;font-size:36px;font-weight:900;color:#ffd24d}
.dots{position:absolute;left:64px;bottom:118px;display:flex;gap:12px}
.dots i{width:16px;height:16px;border-radius:50%;background:rgba(255,255,255,.2)}
.dots i.on{background:#f6f3ec}
.hero{font-size:260px}
.mono{font-family:'DejaVu Sans Mono',monospace;font-size:38px;line-height:1.55;white-space:pre;font-weight:600}
</style>"""


def main():
    spec = json.load(open(sys.argv[1])); outdir, pre = sys.argv[2], sys.argv[3]
    os.makedirs(outdir, exist_ok=True)
    from playwright.sync_api import sync_playwright
    n = len(spec["slides"])
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": 1080, "height": 1350})
        for i, s in enumerate(spec["slides"], 1):
            dots = "".join(f"<i class={'on' if j == i else ''}></i>" for j in range(1, n + 1))
            swipe = "<div class=swipe>Swipe →</div>" if i < n else ""
            body = (f"{r2.bg_css(spec)}<div id=bg></div><div id=pat></div><div class=top><span class=brand>MONEY DIFF</span><span class=topic>{spec.get('topic','')}</span></div>"
                    f"<div class=num>{i}/{n}</div><div class=stage><div class='zoom {s.get('align','')}'>{r2.expand(s['html'])}</div></div>"
                    f"<div class=dots>{dots}</div>{swipe}<div class=f>{r2.FOOTER}</div>")
            g.set_content(r2.CSS + EXTRA + r2.JS + body); g.wait_for_timeout(120)
            g.evaluate("window.__t(60,1,1)")
            g.screenshot(path=f"{outdir}/{pre}_{i}.png")
        b.close()
    print(f"{n} slides -> {outdir} | Background style: {r2.bg_tag(spec)}")


if __name__ == "__main__":
    main()
