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
