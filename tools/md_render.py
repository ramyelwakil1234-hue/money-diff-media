#!/usr/bin/env python3
"""Money Diff video renderer with the Dec 6, 2026 voice rules built in.

Usage:  python3 md_render.py SPEC.json OUT.mp4 [--workdir DIR]

SPEC.json:
{
  "css": "<style>...</style>",            # optional, page CSS (1080x1920)
  "wrap": "<div class=w>{body}</div>...",  # optional, page template; {body} and {caption} are filled
  "caption": true,                         # burn the spoken sentence into a caption bar
  "scenes": [
    {"pause_after": 0.5,                   # 0.4 to 0.6 between scenes; ~0.7 before a puzzle reveal
     "frames": [                           # one frame per spoken sentence, in order
        {"say": "Spoken sentence, written for the ear.", "html": "<h1>On-screen text</h1>",
         "cap": "Caption in written form"}  # optional; defaults to "say" (e.g. say "ten ninety-nine D A", cap "1099-DA")
     ]}
  ]
}

Rules applied (STANDING RULE FROM RAMY: VOICE AND DISCLAIMERS):
- each scene is synthesized as ONE passage with kokoro-onnx af_heart at speed 1.0
- leading/trailing silence trimmed; 25 ms fade in/out on every clip and splice
- sentence gaps clamped to 0.30-0.70 s (never under 0.15 or over 0.8)
- scene gaps from the spec; whole track normalized once to -14 LUFS, true peak -1.5 dB
- audio check: whisper small.en (sherpa-onnx, model from GitHub releases) transcribes the
  final file scene by scene and compares with the script; gaps are measured and reported.

Models: kokoro.onnx + voices-v1.0.bin from
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/
and sherpa-onnx-whisper-small.en from
  https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.en.tar.bz2
(Hugging Face is blocked in the workspace; both GitHub links work.) Paths via env
KOKORO_DIR and WHISPER_DIR. pip: kokoro-onnx soundfile sherpa-onnx num2words playwright
"""
import json, os, re, subprocess, sys, difflib
import numpy as np, soundfile as sf

SR = 24000
VOICE, SPEED = "af_heart", 1.0
FADE = 0.025
SENT_GAP = (0.30, 0.70)
FPS = 30

def sh(c):
    subprocess.run(c, shell=True, check=True)

def fade(a, sec=FADE):
    n = min(int(sec * SR), len(a) // 2)
    if n > 0:
        r = np.linspace(0, 1, n, dtype=np.float32)
        a = a.copy(); a[:n] *= r; a[-n:] *= r[::-1]
    return a

def silent_runs(a, thr_db=-42, min_len=0.06, hop=0.01):
    h = int(hop * SR); w = h * 2
    rms = np.array([np.sqrt(np.mean(a[i:i+w] ** 2) + 1e-12) for i in range(0, max(1, len(a) - w), h)])
    peak = max(rms.max(), 1e-6)
    quiet = 20 * np.log10(rms / peak) < thr_db
    runs, s = [], None
    for i, q in enumerate(quiet):
        if q and s is None: s = i
        if (not q or i == len(quiet) - 1) and s is not None:
            e = i if not q else i + 1
            if (e - s) * hop >= min_len: runs.append((s * h + h // 2, e * h + h // 2))
            s = None
    return runs

def trim(a):
    runs = silent_runs(a, min_len=0.01)
    st, en = 0, len(a)
    if runs and runs[0][0] <= int(0.02 * SR): st = runs[0][1]
    if runs and runs[-1][1] >= len(a) - int(0.03 * SR): en = runs[-1][0]
    st = max(0, st - int(0.02 * SR)); en = min(len(a), en + int(0.04 * SR))
    return a[st:en]

def synth_scene(k, sentences):
    """One passage per scene; returns audio and per-sentence start offsets."""
    text = " ".join(s.strip() for s in sentences)
    a, sr = k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
    assert sr == SR
    a = trim(np.asarray(a, dtype=np.float32))
    n = len(sentences)
    # Kokoro sometimes runs sentences together (gap < 0.15 s), so silence alone can't find the
    # boundaries. Estimate each boundary from the length of the passage prefix, then snap to the
    # quietest stretch within +-0.3 s of that estimate.
    h = int(0.01 * SR)
    env = np.array([np.sqrt(np.mean(a[i:i + 2 * h] ** 2) + 1e-12) for i in range(0, len(a) - 2 * h, h)])
    db = 20 * np.log10(env / env.max())
    cut = []
    for i in range(1, n):
        p, _ = k.create(" ".join(s.strip() for s in sentences[:i]), voice=VOICE, speed=SPEED, lang="en-us")
        est = len(trim(np.asarray(p, dtype=np.float32))) / SR
        lo, hi = max(1, int((est - 0.3) * 100)), min(len(db) - 1, int((est + 0.3) * 100))
        if cut: lo = max(lo, cut[-1][1] // h + 5)
        quiet = db[lo:hi] < -35
        best, s = None, None
        for j, q in enumerate(list(quiet) + [False]):
            if q and s is None: s = j
            if not q and s is not None:
                run = (lo + s, lo + j)
                score = (run[1] - run[0]) - abs((run[0] + run[1]) / 2 - est * 100) / 10
                if best is None or score > best[0]: best = (score, run)
                s = None
        if best is None:
            m = lo + int(np.argmin(db[lo:hi])); run = (m, m + 1)
        else:
            run = best[1]
        cut.append((run[0] * h + h // 2, run[1] * h + h // 2))
    pieces, prev = [], 0
    for (s0, s1) in cut:
        pieces.append(a[prev:s0]); prev = s1
    pieces.append(a[prev:])
    gaps_raw = [(s1 - s0) / SR for s0, s1 in cut]
    out, starts, gaps = [], [], []
    for i, p in enumerate(pieces):
        starts.append(sum(len(x) for x in out) / SR)
        out.append(fade(p))
        if i < len(pieces) - 1:
            g = float(np.clip(gaps_raw[i], *SENT_GAP)); gaps.append(round(g, 3))
            out.append(np.zeros(int(g * SR), np.float32))
    return np.concatenate(out), starts, gaps, [round(g, 3) for g in gaps_raw]

def render_pngs(spec, frames, wd):
    from playwright.sync_api import sync_playwright
    css = spec.get("css", ""); wrap = spec.get("wrap", "<div class=w>{body}</div><div class=cap>{caption}</div>")
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": 1080, "height": 1920})
        for i, f in enumerate(frames):
            cap = f.get("cap", f["say"]) if spec.get("caption", True) else ""
            g.set_content(css + wrap.replace("{body}", f["html"]).replace("{caption}", cap))
            g.wait_for_timeout(60)
            g.screenshot(path=f"{wd}/f{i:02d}.png")
        b.close()

def loud(wav_in, wav_out, extra=0.0):
    """Gain to -14 LUFS, then an oversampled (192 kHz) limiter at -2.2 dB so the AAC file stays
    at or under -1.5 dB true peak. main() measures the finished MP4 and corrects once."""
    r = subprocess.run(f"ffmpeg -hide_banner -nostats -i {wav_in} -af ebur128 -f null -", shell=True,
                       capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    g = -14.0 - I + extra
    sh(f"ffmpeg -v error -y -i {wav_in} -af volume={g:.2f}dB,aresample=192000,"
       f"alimiter=limit=0.776:attack=1:release=60:level=false,aresample=48000 {wav_out}")

def measure(path):
    r = subprocess.run(f"ffmpeg -hide_banner -nostats -i {path} -af ebur128=peak=true -f null -",
                       shell=True, capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]); TP = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1])
    return I, TP

ORD = {"first": "one", "second": "two", "third": "three", "fourth": "four", "fifth": "five",
       "twentieth": "twenty", "thirtieth": "thirty", "thirty first": "thirty one"}

def words(t):
    """Normalize script and transcript the same way: numbers to words, ordinals to cardinals,
    spelled letters joined (I R S -> irs), hyphens and $ dropped, 'dollars' dropped."""
    from num2words import num2words
    def num(m):
        whole = m.group(1).replace(",", "")
        n = int(whole)
        w = num2words(n, to="year") if (len(whole) == 4 and 1000 <= n <= 2099 and "," not in m.group(1)) else num2words(n)
        if m.group(2):
            w += " point " + " ".join(num2words(int(d)) for d in m.group(2)[1:])
        return " " + w + " "
    t = t.lower().replace("’", "'")
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", t)
    t = re.sub(r"(\d)([a-z])\b", r"\1 \2", t)
    t = re.sub(r"\$?(\d[\d,]*)(\.\d+)?", num, t)
    t = t.replace("-", " ").replace(" and ", " ")
    for k, v in ORD.items():
        t = re.sub(rf"\b{k}\b", v, t)
    ws = re.findall(r"[a-z']+", t)
    out, run = [], []
    for w in ws + [""]:
        if len(w) == 1:
            run.append(w); continue
        out.extend(["".join(run)] if len(run) >= 2 else run); run = []
        if w: out.append(w)
    return [w for w in out if w not in ("dollars", "dollar", "and")]

def stt_check(mp4, scene_bounds, scripts, wd):
    import sherpa_onnx
    wdir = os.environ.get("WHISPER_DIR")
    rec = sherpa_onnx.OfflineRecognizer.from_whisper(
        encoder=f"{wdir}/small.en-encoder.int8.onnx", decoder=f"{wdir}/small.en-decoder.int8.onnx",
        tokens=f"{wdir}/small.en-tokens.txt", language="en", task="transcribe", num_threads=4)
    sh(f"ffmpeg -v error -y -i {mp4} -ac 1 -ar 16000 {wd}/check.wav")
    a, sr = sf.read(f"{wd}/check.wav", dtype="float32")
    report, ok = [], True
    for (t0, t1), script in zip(scene_bounds, scripts):
        seg = a[int(t0 * sr): int(t1 * sr)]
        s = rec.create_stream(); s.accept_waveform(sr, seg); rec.decode_stream(s)
        heard = s.result.text.strip()
        A, B = words(script), words(heard)
        sm = difflib.SequenceMatcher(a=A, b=B)
        squash = difflib.SequenceMatcher(a="".join(A), b="".join(B)).ratio()
        diffs = [(op, " ".join(A[i1:i2]), " ".join(B[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
        report.append({"script": script, "heard": heard, "ratio": round(max(sm.ratio(), squash), 3), "diffs": diffs})
        if max(sm.ratio(), squash) < 0.95: ok = False
    return ok, report

def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    wd = sys.argv[sys.argv.index("--workdir") + 1] if "--workdir" in sys.argv else out + ".work"
    os.makedirs(wd, exist_ok=True)
    spec = json.load(open(spec_path))
    if spec.get("version") == 2:  # presentation upgrade (Dec 7, 2026)
        raise SystemExit(subprocess.call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "md_render2.py")] + sys.argv[1:]))
    from kokoro_onnx import Kokoro
    kd = os.environ.get("KOKORO_DIR", ".")
    voices = f"{kd}/voices-v1.0.bin" if os.path.exists(f"{kd}/voices-v1.0.bin") else f"{kd}/voices.bin"
    k = Kokoro(f"{kd}/kokoro.onnx", voices)
    lead, tail = 0.15, 0.8
    track = [np.zeros(int(lead * SR), np.float32)]; t = lead
    frames, starts, bounds, scripts, gaplog = [], [], [], [], []
    for si, sc in enumerate(spec["scenes"]):
        says = [f["say"] for f in sc["frames"]]
        audio, st, gaps, raw = synth_scene(k, says)
        gaplog.append({"scene": si + 1, "sentence_gaps": gaps, "model_gaps": raw})
        for f, s0 in zip(sc["frames"], st):
            frames.append(f); starts.append(t + s0)
        bounds.append((max(0, t - 0.1), t + len(audio) / SR + 0.1)); scripts.append(" ".join(says))
        track.append(audio); t += len(audio) / SR
        pa = sc.get("pause_after", 0.5) if si < len(spec["scenes"]) - 1 else tail
        track.append(np.zeros(int(pa * SR), np.float32)); t += pa
    starts[0] = 0.0
    total = t
    sf.write(f"{wd}/voice_raw.wav", np.concatenate(track), SR)
    loud(f"{wd}/voice_raw.wav", f"{wd}/voice.wav")
    render_pngs(spec, frames, wd)
    edges = [round(s * FPS) for s in starts] + [round(total * FPS)]
    lst = []
    for i in range(len(frames)):
        n = edges[i + 1] - edges[i]
        mn = frames[i].get("min", 0)
        sh(f"ffmpeg -v error -y -framerate {FPS} -i {wd}/f{i:02d}.png -vf format=yuv420p,loop=-1:1,trim=end_frame={n} "
           f"-r {FPS} -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p {wd}/c{i:02d}.tmp.mp4")
        os.replace(f"{wd}/c{i:02d}.tmp.mp4", f"{wd}/c{i:02d}.mp4"); lst.append(f"file 'c{i:02d}.mp4'")
    open(f"{wd}/list.txt", "w").write("\n".join(lst))
    sh(f"ffmpeg -v error -y -f concat -safe 0 -i {wd}/list.txt -c copy {wd}/video.mp4")
    def mux():
        sh(f"ffmpeg -v error -y -i {wd}/video.mp4 -i {wd}/voice.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k "
           f"-shortest -movflags +faststart {out}.tmp.mp4")
        os.replace(f"{out}.tmp.mp4", out)
        return measure(out)
    I, TP = mux()
    if abs(I + 14) > 0.15:
        loud(f"{wd}/voice_raw.wav", f"{wd}/voice.wav", extra=-14 - I)
        I, TP = mux()
    ok, rep = stt_check(out, bounds, scripts, wd)
    allg = [g for x in gaplog for g in x["sentence_gaps"]]
    res = {"file": out, "duration": round(total, 2), "lufs": I, "true_peak": TP,
           "sentence_gap_min": min(allg) if allg else None, "sentence_gap_max": max(allg) if allg else None,
           "scene_pauses": [sc.get("pause_after", 0.5) for sc in spec["scenes"][:-1]],
           "stt_ok": ok, "stt": rep, "gaps": gaplog}
    json.dump(res, open(out + ".check.json", "w"), indent=1)
    print(json.dumps({k2: v for k2, v in res.items() if k2 not in ("stt", "gaps")}))
    for r in rep:
        print(f"  [{r['ratio']}] {r['diffs'] if r['diffs'] else 'match'}")

if __name__ == "__main__":
    main()
