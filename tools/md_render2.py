#!/usr/bin/env python3
"""Money Diff renderer v2: motion, word-by-word captions, charts, music bed and sound effects.

Adopted Dec 7, 2026 (STANDING RULE FROM RAMY: PRESENTATION UPGRADE). Voice rules are unchanged
and come from md_render.py (kokoro af_heart at speed 1.0, one passage per scene, trimmed
silence, 25 ms fades, sentence gaps 0.30 to 0.70 s, -14 LUFS, true peak at or under -1.5 dB,
speech-to-text check). Setup and model paths: see README.md.

Usage:  python3 md_render2.py SPEC.json OUT.mp4 [--workdir DIR]

SPEC (version 2):
{
  "version": 2,
  "topic": "BITCOIN DROP · CRYPTO TAXES",   # small kicker next to MONEY DIFF at the top
  "music": "calm",                          # calm | tense | none  (original, generated here)
  "scenes": [
    {"pause_after": 0.5,
     "frames": [                            # one frame = one spoken sentence = one shot
       {"say": "Spoken sentence.", "cap": "Written caption (optional)",
        "html": "<div class='hero in'>...</div>",   # components below
        "sfx": "pop"}                       # optional: pop | tick | whoosh | none
     ]}
  ]
}

Every shot gets: a slow zoom, a moving background, a progress bar, word-by-word captions
and the footer. Elements animate in with classes (stagger with style="--d:.3s"):
  in (slide up), pop (scale bounce), stamp (rubber stamp), left/right (slide from side),
  blink (looping attention pulse), strike (animated strike-through on a .bad item).
Components:
  <div class=hero>...</div>              giant number or word (use with count)
  <b class=count data-to="-27" data-fmt="{}%" data-dur="1.2">-27%</b>   count-up number
      (data-from default 0, data-dec decimals, data-sign="1" adds +; text is the fallback)
  {{chart from=2026-11-28 to=2026-12-05 d=0.2}}   BTC daily-close line from our repo data
      (CoinGecko, daily close, UTC; draws itself, labels first and last close)
  <div class=card>Title<small>detail</small></div>      dark card; add .red or .grn
  <div class=yn yes>YES</div> / <div class=yn no>NO</div>   big stamped answer
  <div class=quote>"Exact words"</div><div class=src>Source</div>
  <div class=form><div class=fq>Question text</div><div class=opt><i class=box></i>Yes</div>
      <div class=opt><i class="box on"></i>No</div></div>     form close-up; .on ticks in
  <div class=ba><div class="card bad strike">before</div><div class=arrow>↓</div>
      <div class="card grn">after</div></div>                before-and-after record fix
  <span class=tag>SAMPLE DATA</span>     red label; <div class=h>Headline</div>; <div class=t>text</div>
Keep one idea per shot, few words on screen, and the first shot a visual hook
(a giant number, a chart or a form), not a sentence.
"""
import json, os, re, subprocess, sys, csv
import numpy as np, soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import md_render as base

FPS = 30
MSR = 48000
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOTER = "Sample data. Educational only, not financial or tax advice."

CSS = r"""<style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;background:#0d1014;color:#f6f3ec;font-family:Inter,sans-serif;position:relative;overflow:hidden}
#bg{position:absolute;inset:-200px;background:
 radial-gradient(600px 600px at 20% 25%,rgba(255,92,92,.16),transparent 70%),
 radial-gradient(700px 700px at 85% 70%,rgba(61,220,151,.12),transparent 70%);
 animation:drift 14s ease-in-out infinite alternate}
@keyframes drift{to{transform:translate(120px,-90px) rotate(8deg)}}
.top{position:absolute;left:64px;right:170px;top:178px;display:flex;gap:18px;align-items:center;font-size:30px;font-weight:800;letter-spacing:4px}
.top .brand{background:#f6f3ec;color:#0d1014;padding:6px 14px;border-radius:8px}
.top .topic{color:#9aa3ad}
.prog{position:absolute;left:64px;right:64px;top:150px;height:6px;background:rgba(255,255,255,.1);border-radius:3px}
.prog i{display:block;height:100%;width:0;background:var(--acc,#ff5c5c);border-radius:3px}
.stage{position:absolute;left:64px;right:120px;top:270px;height:1000px;display:flex;align-items:center;justify-content:center}
.zoom{width:100%;display:flex;flex-direction:column;align-items:flex-start;gap:28px;animation:zoom 9s linear both;transform-origin:50% 50%}
@keyframes zoom{from{transform:scale(1)}to{transform:scale(1.06)}}
.center{align-items:center;text-align:center}
.h{font-size:88px;line-height:1.06;font-weight:900;letter-spacing:-1px}
.t{font-size:50px;line-height:1.3;color:#c9ccd1;font-weight:600}
.hero{font-size:300px;line-height:.95;font-weight:900;letter-spacing:-8px}
.r{color:#ff5c5c}.g{color:#3ddc97}.y{color:#ffd24d}
.card{background:#1a2027;border-radius:26px;padding:34px 40px;font-size:56px;font-weight:800;line-height:1.25;width:100%}
.card small{display:block;font-size:38px;font-weight:600;color:#9aa3ad;margin-top:8px}
.card.red{border:5px solid #ff5c5c;background:#341b20}.card.grn{border:5px solid #3ddc97;background:#13301f}
.tag{display:inline-block;font-size:34px;font-weight:900;letter-spacing:3px;background:#ff5c5c;color:#0d1014;padding:8px 18px;border-radius:10px}
.yn{font-size:250px;font-weight:900;line-height:1;letter-spacing:-6px;padding:10px 40px;border:14px solid currentColor;border-radius:30px;transform:rotate(-6deg)}
.yn[yes]{color:#ff5c5c}.yn[no]{color:#3ddc97}
.quote{font-size:52px;line-height:1.3;font-weight:700;border-left:12px solid #3ddc97;padding:8px 0 8px 34px}
.quote.red{border-color:#ff5c5c}
.src{font-size:32px;color:#9aa3ad;font-weight:600}
.form{background:#f4f1ea;color:#15191e;border-radius:20px;padding:40px 44px;width:100%;font-family:'DejaVu Serif',serif;box-shadow:0 30px 80px rgba(0,0,0,.5)}
.fq{font-size:44px;line-height:1.35;margin-bottom:26px}
.opt{display:flex;align-items:center;gap:24px;font-size:52px;font-weight:700;margin:14px 0;font-family:Inter,sans-serif}
.box{display:inline-block;width:62px;height:62px;border:5px solid #15191e;border-radius:8px;position:relative}
.box.on:after{content:"✓";position:absolute;left:4px;top:-30px;font-size:96px;color:#d43c3c;font-style:normal;animation:pop .45s cubic-bezier(.2,1.6,.4,1) both;animation-delay:var(--td,.8s)}
.ba{display:flex;flex-direction:column;gap:22px;width:100%}
.arrow{font-size:90px;font-weight:900;color:#ffd24d;align-self:center;line-height:1}
.bad{position:relative;color:#ffb3b3}
.strike:after{content:"";position:absolute;left:30px;right:30px;top:50%;height:8px;background:#ff5c5c;border-radius:4px;transform-origin:left;animation:strike .5s ease-out both;animation-delay:var(--sd,1s)}
@keyframes strike{from{transform:scaleX(0)}}
.chart{width:100%}
.chart svg{width:100%;height:auto;overflow:visible}
.cap{position:absolute;left:64px;right:170px;top:1300px;height:150px;display:flex;align-items:center;justify-content:center}
.chunk{display:none;font-size:66px;font-weight:900;line-height:1.15;text-align:center;text-shadow:0 4px 18px rgba(0,0,0,.9)}
.chunk.on{display:block}
.chunk span{opacity:.45;display:inline-block;margin:0 .14em;transition:none}
.chunk span.on{opacity:1}
.chunk span.now{color:var(--acc,#ffd24d);transform:scale(1.08)}
.f{position:absolute;left:64px;right:170px;top:1478px;font-size:30px;color:#aab2bb;font-weight:600}
.in{animation:in .5s cubic-bezier(.2,.8,.2,1) both;animation-delay:var(--d,0s)}
@keyframes in{from{opacity:0;transform:translateY(70px)}}
.left{animation:left .5s cubic-bezier(.2,.8,.2,1) both;animation-delay:var(--d,0s)}
@keyframes left{from{opacity:0;transform:translateX(-160px)}}
.right{animation:right .5s cubic-bezier(.2,.8,.2,1) both;animation-delay:var(--d,0s)}
@keyframes right{from{opacity:0;transform:translateX(160px)}}
.pop{animation:pop .55s cubic-bezier(.2,1.6,.4,1) both;animation-delay:var(--d,0s)}
@keyframes pop{from{opacity:0;transform:scale(.3)}}
.stamp{animation:stamp .4s cubic-bezier(.3,1.5,.5,1) both;animation-delay:var(--d,0s)}
@keyframes stamp{from{opacity:0;transform:scale(2.6) rotate(-14deg)}to{opacity:1;transform:rotate(-6deg)}}
.blink{animation:blink 1.1s ease-in-out infinite;animation-delay:var(--d,0s)}
@keyframes blink{50%{opacity:.35;transform:scale(.94)}}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.6s cubic-bezier(.5,0,.3,1) both;animation-delay:var(--d,0s)}
@keyframes draw{to{stroke-dashoffset:0}}
.fade{animation:fadein .5s ease both;animation-delay:var(--d,0s)}
@keyframes fadein{from{opacity:0}}
</style>"""

JS = r"""<script>
function fmt(v,el){const dec=+(el.dataset.dec||0);let s=Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec});
 const sign=v<0?'−':(el.dataset.sign?'+':'');return (el.dataset.fmt||'{}').replace('{}',sign+s);}
window.__t=function(ts,tg,total){
 document.getAnimations().forEach(a=>{a.pause();a.currentTime=ts*1000;});
 document.querySelectorAll('.count').forEach(el=>{const f=+(el.dataset.from||0),to=+el.dataset.to,d=+(el.dataset.dur||1.2),dl=+(el.dataset.d||0);
  let p=Math.min(1,Math.max(0,(ts-dl)/d));p=1-Math.pow(1-p,3);el.textContent=fmt(f+(to-f)*p,el);});
 const pr=document.querySelector('.prog i');if(pr)pr.style.width=(100*tg/total)+'%';
 let shown=null;document.querySelectorAll('.chunk').forEach(c=>{c.classList.remove('on');if(ts>=+c.dataset.s)shown=c;});
 if(shown){shown.classList.add('on');let last=null;shown.querySelectorAll('span').forEach(w=>{w.classList.remove('now');
  if(ts>=+w.dataset.s){w.classList.add('on');last=w;}else w.classList.remove('on');});if(last)last.classList.add('now');}
};
</script>"""


def load_prices():
    p = os.path.join(REPO, "data/prices/coingecko_btc_usd_daily.csv")
    out = {}
    for row in csv.reader(open(p)):
        if not row or not row[0][:4].isdigit() or "live" in row[0]:
            continue
        out[row[0]] = float(row[1])
    return out


def chart_svg(frm, to, d=0.2):
    px = load_prices()
    pts = [(k, v) for k, v in sorted(px.items()) if frm <= k <= to]
    if len(pts) < 2:
        raise SystemExit(f"chart: not enough final daily closes between {frm} and {to}")
    W, H, pad = 900, 560, 30
    top = 130
    vs = [v for _, v in pts]; lo, hi = min(vs), max(vs); span = (hi - lo) or 1
    xy = [(pad + i * (W - 2 * pad) / (len(pts) - 1), top + (hi - v) * (H - top - pad) / span) for i, (_, v) in enumerate(pts)]
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in xy)
    area = path + f" L{xy[-1][0]:.1f},{H} L{xy[0][0]:.1f},{H} Z"
    col = "#ff5c5c" if vs[-1] < vs[0] else "#3ddc97"
    def lab(i, anchor):
        k, v = pts[i]; x, y = xy[i]
        dt = f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(k[5:7])-1]} {int(k[8:])}"
        ty = y - 74
        return (f"<g class=fade style='--d:{d + (0 if i == 0 else 1.5):.2f}s'><circle cx='{x:.1f}' cy='{y:.1f}' r='14' fill='{col if i else '#f6f3ec'}'/>"
                f"<text x='{x:.1f}' y='{ty:.1f}' text-anchor='{anchor}' font-size='46' font-weight='900' fill='#f6f3ec'>${v:,.0f}</text>"
                f"<text x='{x:.1f}' y='{ty + 44:.1f}' text-anchor='{anchor}' font-size='32' font-weight='700' fill='#9aa3ad'>{dt}</text></g>")
    return (f"<div class=chart><svg viewBox='0 0 {W} {H + 40}'><defs><linearGradient id=ga x1=0 y1=0 x2=0 y2=1>"
            f"<stop offset=0 stop-color='{col}' stop-opacity='.35'/><stop offset=1 stop-color='{col}' stop-opacity='0'/></linearGradient></defs>"
            f"<path d='{area}' fill='url(#ga)' class=fade style='--d:{d + 1.2:.2f}s'/>"
            f"<path d='{path}' fill=none stroke='{col}' stroke-width='12' stroke-linecap=round stroke-linejoin=round pathLength=1 class=draw style='--d:{d:.2f}s'/>"
            f"{lab(0, 'start')}{lab(len(pts) - 1, 'end')}</svg>"
            f"<div class=src style='margin-top:10px'>CoinGecko, daily close, UTC</div></div>")


def expand(html):
    def rep(m):
        kv = dict(x.split("=", 1) for x in m.group(1).split())
        return chart_svg(kv["from"], kv["to"], float(kv.get("d", 0.2)))
    return re.sub(r"\{\{chart ([^}]*)\}\}", rep, html)


def caption_html(cap, t0, dur):
    """Chunks of up to 3 words, timed in proportion to word length across the spoken sentence."""
    ws = cap.split()
    wt = [len(re.sub(r"\W", "", w)) + 2 for w in ws]
    tot = sum(wt); t = t0; times = []
    for w in wt:
        times.append(t); t += dur * w / tot
    chunks, cur = [], []
    for i, w in enumerate(ws):
        cur.append(i)
        if len(cur) == 3 or re.search(r"[.,?!:;]$", w):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for c in chunks:
        spans = "".join(f"<span data-s='{times[i]:.3f}'>{ws[i]}</span> " for i in c)
        out.append(f"<div class=chunk data-s='{times[c[0]]:.3f}'>{spans}</div>")
    return "".join(out)


# ---------- original audio: music bed and sound effects (generated, no third-party audio) ----------
def _env(n, a, r):
    e = np.ones(n, np.float32); a, r = int(a), int(r)
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e

def _lowpass(x, cut):
    k = np.exp(-2 * np.pi * cut / MSR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - k) * x[i] + k * s; y[i] = s
    return y

def music(total, mood="calm"):
    if mood == "none":
        return np.zeros(int(total * MSR), np.float32)
    rng = np.random.default_rng(7)
    prog = ([57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]) if mood == "calm" else \
           ([57, 60, 64], [57, 60, 63], [53, 56, 60], [52, 56, 59])
    bar = 3.2 if mood == "calm" else 2.4
    n = int(total * MSR); out = np.zeros(n + MSR * 4, np.float32); t = 0.0; ci = 0
    while t < total + bar:
        notes = prog[ci % len(prog)]; L = int(bar * MSR); s0 = int(t * MSR)
        tt = np.arange(L) / MSR
        pad = np.zeros(L, np.float32)
        for m in notes + [notes[0] - 12]:
            f = 440 * 2 ** ((m - 69) / 12)
            for det in (-0.12, 0.12):
                pad += np.sin(2 * np.pi * (f * (1 + det / 100)) * tt + rng.uniform(0, 6)).astype(np.float32)
        pad *= _env(L, 0.6 * MSR, 0.8 * MSR) * 0.06
        # soft plucked arpeggio on eighth notes
        step = bar / 8
        for j in range(8):
            m = notes[j % 3] + 12; f = 440 * 2 ** ((m - 69) / 12); ln = int(0.5 * MSR)
            st = int(j * step * MSR)
            tp = np.arange(ln) / MSR
            pl = (np.sin(2 * np.pi * f * tp) * np.exp(-tp * 9)).astype(np.float32) * 0.05
            e = min(L, st + ln); pad[st:e] += pl[:e - st]
        e = min(len(out), s0 + L); out[s0:e] += pad[:e - s0]
        t += bar; ci += 1
    out = _lowpass(out[:n], 2600)
    return (out * _env(n, 1.0 * MSR, 1.5 * MSR)).astype(np.float32)

def sfx(kind):
    if kind == "whoosh":
        ln = int(0.32 * MSR); x = np.random.default_rng(3).standard_normal(ln).astype(np.float32)
        k = np.linspace(0.995, 0.6, ln); y = np.empty_like(x); s = 0.0
        for i in range(ln):
            s = (1 - k[i]) * x[i] + k[i] * s; y[i] = s
        return y * np.sin(np.linspace(0, np.pi, ln)).astype(np.float32) * 1.2
    if kind == "pop":
        ln = int(0.12 * MSR); tt = np.arange(ln) / MSR
        f = np.linspace(900, 300, ln)
        return (np.sin(2 * np.pi * np.cumsum(f) / MSR) * np.exp(-tt * 30)).astype(np.float32) * 0.8
    if kind == "tick":
        ln = int(0.04 * MSR); tt = np.arange(ln) / MSR
        return (np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 120)).astype(np.float32) * 0.5
    return np.zeros(1, np.float32)

def lufs(x):
    import tempfile
    fn = tempfile.mktemp(suffix=".wav"); sf.write(fn, x, MSR)
    r = subprocess.run(f"ffmpeg -hide_banner -nostats -i {fn} -af ebur128 -f null -", shell=True,
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


# ---- BACKGROUND VARIATION (STANDING RULE FROM RAMY: BACKGROUND VARIATION AND VISUAL CONSISTENCY, Dec 8, 2026)
# Fixed: palette, caption style, footer, hook style. Varied: background pattern by template, a slight glow tint
# by type (N, H, E) and a small accent version decided on the Board. Spec key:
#   "bg": {"template": "chart|yesno|form|ba", "type": "N|H|E", "accent": "v1"}
# The tag to record is: "Background style: <template> / <type> tint / <accent>".
BG_TINT = {"N": "77,163,255", "H": "255,184,77", "E": "61,220,151"}
BG_PATTERN = {
    "chart": "repeating-linear-gradient(0deg,rgba(255,255,255,.035) 0 2px,transparent 2px 120px),"
             "repeating-linear-gradient(90deg,rgba(255,255,255,.035) 0 2px,transparent 2px 120px)",
    "yesno": "repeating-linear-gradient(135deg,rgba(255,255,255,.03) 0 26px,transparent 26px 70px)",
    "form": "repeating-linear-gradient(0deg,rgba(244,241,234,.045) 0 3px,transparent 3px 86px)",
    "ba": "linear-gradient(90deg,rgba(255,92,92,.07) 0 50%,rgba(61,220,151,.07) 50% 100%)",
}


def bg_css(spec):
    bg = spec.get("bg")
    if not bg:
        return ""
    tint = BG_TINT.get(bg.get("type", "N"), BG_TINT["N"])
    pat = BG_PATTERN.get(bg.get("template", "chart"), "none")
    acc = bg.get("accent", "v1")
    a2 = ".10" if acc == "v1" else ".14"
    return ("<style>#bg{background:radial-gradient(650px 650px at 22% 24%,rgba(" + tint + ",.20),transparent 70%),"
            "radial-gradient(700px 700px at 84% 72%,rgba(" + tint + "," + a2 + "),transparent 70%)}"
            "#pat{position:absolute;inset:0;background:" + pat + ";pointer-events:none}</style>")


def bg_tag(spec):
    bg = spec.get("bg") or {}
    names = {"chart": "chart story", "yesno": "yes-or-no game", "form": "form close-up", "ba": "before-and-after record fix"}
    return f"{names.get(bg.get('template'), 'default')} / {bg.get('type', '-')} tint / accent {bg.get('accent', 'v1')}"


def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    wd = sys.argv[sys.argv.index("--workdir") + 1] if "--workdir" in sys.argv else out + ".work"
    os.makedirs(wd, exist_ok=True)
    spec = json.load(open(spec_path))
    from kokoro_onnx import Kokoro
    kd = os.environ.get("KOKORO_DIR", os.path.expanduser("~/models"))
    mf = f"{kd}/kokoro.onnx" if os.path.exists(f"{kd}/kokoro.onnx") else f"{kd}/kokoro-v1.0.onnx"
    k = Kokoro(mf, f"{kd}/voices-v1.0.bin")
    SR = base.SR
    lead, tail = 0.15, 0.9
    track = [np.zeros(int(lead * SR), np.float32)]; t = lead
    frames, sp_start, sp_dur, bounds, scripts, gaplog, scene_first = [], [], [], [], [], [], []
    for si, sc in enumerate(spec["scenes"]):
        says = [f["say"] for f in sc["frames"]]
        audio, st, gaps, raw = base.synth_scene(k, says)
        gaplog.append({"scene": si + 1, "sentence_gaps": gaps, "model_gaps": raw})
        L = len(audio) / SR
        for j, (f, s0) in enumerate(zip(sc["frames"], st)):
            end = (st[j + 1] - gaps[j]) if j + 1 < len(st) else L
            frames.append(f); sp_start.append(t + s0); sp_dur.append(end - s0); scene_first.append(j == 0)
        bounds.append((max(0, t - 0.1), t + L + 0.1)); scripts.append(" ".join(says))
        track.append(audio); t += L
        pa = sc.get("pause_after", 0.5) if si < len(spec["scenes"]) - 1 else tail
        track.append(np.zeros(int(pa * SR), np.float32)); t += pa
    total = t
    shot_start = [0.0] + sp_start[1:]
    sf.write(f"{wd}/voice_raw.wav", np.concatenate(track), SR)
    base.sh(f"ffmpeg -v error -y -i {wd}/voice_raw.wav -ar {MSR} {wd}/voice48.wav")
    voice, _ = sf.read(f"{wd}/voice48.wav", dtype="float32")

    # ---- mix: voice + ducked music + effects, then the whole mix to -14 LUFS once
    n = len(voice)
    mus = music(total, spec.get("music", "calm"))[:n]
    mus = np.pad(mus, (0, n - len(mus)))
    if np.abs(mus).max() > 0:
        lv, lm = lufs(voice), lufs(mus)
        mus *= 10 ** (((lv - 21) - lm) / 20)
        envv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode="same")
        duck = np.where(envv > 0.01, 10 ** (-4 / 20), 1.0).astype(np.float32)
        duck = np.convolve(duck, np.ones(9600) / 9600, mode="same").astype(np.float32)
        mus *= duck
    fx = np.zeros(n, np.float32)
    for i, f in enumerate(frames):
        kind = f.get("sfx") or ("whoosh" if scene_first[i] and i > 0 else None)
        if not kind or kind == "none":
            continue
        s = sfx(kind); p0 = int(max(0, shot_start[i] - (0.12 if kind == "whoosh" else 0)) * MSR) if kind == "whoosh" \
            else int((shot_start[i] + float(f.get("sfx_at", 0.35))) * MSR)
        e = min(n, p0 + len(s)); fx[p0:e] += s[:e - p0]
    if np.abs(fx).max() > 0:
        fx *= 10 ** (((lufs(voice) - 20) - lufs(np.concatenate([fx[fx != 0], np.zeros(MSR, np.float32)]))) / 20)
    mix = voice + mus + fx
    sf.write(f"{wd}/mix_raw.wav", mix, MSR)
    base.loud(f"{wd}/mix_raw.wav", f"{wd}/mix.wav")

    # ---- pictures: one page per shot, every frame rendered at its own time
    from playwright.sync_api import sync_playwright
    nf = int(round(total * FPS))
    ff = subprocess.Popen(f"ffmpeg -v error -y -f image2pipe -framerate {FPS} -c:v mjpeg -i - -c:v libx264 -crf 19 "
                          f"-preset veryfast -pix_fmt yuv420p -r {FPS} {wd}/video.tmp.mp4", shell=True, stdin=subprocess.PIPE)
    topic = spec.get("topic", "")
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": 1080, "height": 1920})
        cur = -1
        for fi in range(nf):
            tg = fi / FPS
            i = max(j for j in range(len(frames)) if shot_start[j] <= tg + 1e-6)
            if i != cur:
                f = frames[i]
                cap = caption_html(f.get("cap", f["say"]), sp_start[i] - shot_start[i], sp_dur[i])
                body = (f"{bg_css(spec)}<div id=bg></div><div id=pat></div><div class=prog><i></i></div><div class=top><span class=brand>MONEY DIFF</span>"
                        f"<span class=topic>{topic}</span></div><div class=stage><div class='zoom {f.get('align', '')}'>"
                        f"{expand(f['html'])}</div></div><div class=cap>{cap}</div><div class=f>{FOOTER}</div>")
                g.set_content(CSS + JS + body); g.wait_for_timeout(80); cur = i
            g.evaluate(f"window.__t({tg - shot_start[i]:.4f},{tg:.4f},{total:.4f})")
            ff.stdin.write(g.screenshot(type="jpeg", quality=90))
        b.close()
    ff.stdin.close(); ff.wait()
    os.replace(f"{wd}/video.tmp.mp4", f"{wd}/video.mp4")

    def mux():
        base.sh(f"ffmpeg -v error -y -i {wd}/video.mp4 -i {wd}/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k "
                f"-shortest -movflags +faststart {out}.tmp.mp4")
        os.replace(f"{out}.tmp.mp4", out)
        return base.measure(out)
    I, TP = mux()
    if abs(I + 14) > 0.15:
        base.loud(f"{wd}/mix_raw.wav", f"{wd}/mix.wav", extra=-14 - I); I, TP = mux()
    ok, rep = base.stt_check(out, bounds, scripts, wd)
    allg = [x for gl in gaplog for x in gl["sentence_gaps"]]
    res = {"file": out, "renderer": "md_render2", "duration": round(total, 2), "lufs": I, "true_peak": TP,
           "sentence_gap_min": min(allg) if allg else None, "sentence_gap_max": max(allg) if allg else None,
           "music": spec.get("music", "calm"), "background_style": bg_tag(spec), "stt_ok": ok, "stt": rep, "gaps": gaplog}
    json.dump(res, open(out + ".check.json", "w"), indent=1)
    print(json.dumps({k2: v for k2, v in res.items() if k2 not in ("stt", "gaps")}))
    for r in rep:
        print(f"  [{r['ratio']}] {r['diffs'] if r['diffs'] else 'match'}")


if __name__ == "__main__":
    main()
