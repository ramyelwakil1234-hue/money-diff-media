# Money Diff render tools

`md_render.py` renders a voiced vertical video (1080x1920, 30 fps, H.264 + AAC) from a JSON scene spec
and applies the "STANDING RULE FROM RAMY: VOICE AND DISCLAIMERS" (Dec 6, 2026) automatically:
one kokoro-onnx passage per scene (af_heart, speed 1.0), trimmed silence, 25 ms fades,
sentence gaps 0.30 to 0.70 s, scene pauses from the spec, -14 LUFS / true peak at or under -1.5 dB,
then a speech-to-text check (Whisper small.en via sherpa-onnx) of the finished file against the script.

Setup in a fresh workspace (Hugging Face is blocked; GitHub release downloads work):

    pip install --break-system-packages kokoro-onnx soundfile sherpa-onnx num2words
    mkdir -p ~/models && cd ~/models
    curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
    curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
    mv kokoro-v1.0.onnx kokoro.onnx
    curl -L https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.en.tar.bz2 | tar xj
    export KOKORO_DIR=~/models WHISPER_DIR=~/models/sherpa-onnx-whisper-small.en

Run:

    python3 md_render.py spec.json out.mp4

It prints duration, LUFS, true peak, sentence-gap range and the transcript comparison, and writes
`out.mp4.check.json`. `stt_ok: true` plus gaps inside 0.15 to 0.8 s and LUFS -14 +-0.3 means
"audio check: pass". Each frame in the spec is one spoken sentence plus its on-screen HTML; the
footer belongs in the page template and must read "Sample data. Educational only, not financial or tax advice."

## Presentation upgrade (Dec 7, 2026: STANDING RULE FROM RAMY: PRESENTATION UPGRADE)

From the Dec 9 set on, videos use `md_render2.py` and carousels use `md_carousel.py`.
The voice rules and the audio check are unchanged (md_render2 imports them from md_render).

    python3 md_render2.py spec.json out.mp4          # version-2 spec, see the docstring
    python3 md_carousel.py spec.json outdir P2612xx-nn

What it adds: every frame rendered at its own time (motion every 1 to 2 s), a slow zoom and
moving background, a top progress bar, word-by-word captions in the safe zone (no repeated text
box), a self-drawing BTC chart from our own CoinGecko file ({{chart from=YYYY-MM-DD to=YYYY-MM-DD}}),
count-up numbers, stamps, form close-ups, before-and-after cards, and an original music bed
(generated in code, no third-party audio) ducked under the voice, plus whoosh, pop and tick
effects. The whole mix is normalized once to -14 LUFS, true peak at or under -1.5 dB.

Writing rules for v2 specs: one spoken sentence per frame (one idea per shot); the first shot
is a visual hook (giant number, chart, form or stamp), never a plain sentence; few words on
screen (the captions carry the narration); rotate the four templates across days: chart
story, yes-or-no game, form close-up, before-and-after record fix. Samples:
specs/p261208-01_v2style_sample.json and specs/p261208-02_v2style_sample.json.
Carousels: bold cover with one big visual and about 10 words, about 25 words per slide at most,
6 to 8 slides, last slide one question. Render time: about 4 minutes for a 45 s video.
