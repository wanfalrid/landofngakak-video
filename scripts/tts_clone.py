"""Free fallback TTS: Indonesian Chatterbox that copies a voice from a 10-20 s reference.
Each line is generated up to N times; Whisper checks it and the most accurate take wins.

usage: EXG=0.7 CFG=0.4 N=3 python3 tts_clone.py lines.json reference.wav narasi.wav
lines.json: ["Kalimat satu.", "Kalimat dua!", ...]   (write numbers as words: "seribu enam ratus")
Needs: torch (PyPI), chatterbox-tts installed with --no-deps + its deps, faster-whisper,
huggingface-hub<1.0. Runs on CPU (~30 s per line on 2 cores).
"""
import json, os, re, sys
import numpy as np, soundfile as sf, torch
from chatterbox.tts import ChatterboxTTS
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from faster_whisper import WhisperModel

lines = json.load(open(sys.argv[1]))
ref, out = sys.argv[2], sys.argv[3]
EXG, CFG, N = float(os.environ.get("EXG", 0.7)), float(os.environ.get("CFG", 0.4)), int(os.environ.get("N", 3))
torch.set_num_threads(os.cpu_count() or 2)
m = ChatterboxTTS.from_pretrained(device="cpu")
m.t3.load_state_dict(load_file(hf_hub_download("grandhigh/Chatterbox-TTS-Indonesian", "t3_cfg.safetensors"), device="cpu"))
asr = WhisperModel("small", device="cpu", compute_type="int8")


def words(s):
    return re.sub(r"[^a-z ]", " ", s.lower().replace("-", " ")).split()


def wer(ref_w, hyp_w):
    d = list(range(len(hyp_w) + 1))
    for i in range(1, len(ref_w) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(hyp_w) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ref_w[i - 1] != hyp_w[j - 1]))
    return d[-1] / max(1, len(ref_w))


chunks = []
for text in lines:
    best = None
    for k in range(N):
        w = m.generate(text, audio_prompt_path=ref, exaggeration=EXG, cfg_weight=CFG, temperature=0.75)[0].numpy()
        a16 = np.interp(np.arange(0, len(w), m.sr / 16000), np.arange(len(w)), w).astype(np.float32)
        hyp = " ".join(x.text for x in asr.transcribe(a16, language="id")[0])
        score = wer(words(text), words(hyp))
        print(f"try{k} wer={score:.2f} :: {hyp}", flush=True)
        if best is None or score < best[0]:
            best = (score, w)
        if score == 0:
            break
    chunks += [best[1], np.zeros(int(m.sr * 0.2), dtype=np.float32)]
sf.write(out, np.concatenate(chunks), m.sr)
print("DONE", round(len(np.concatenate(chunks)) / m.sr, 2), "s")
