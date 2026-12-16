"""Word timestamps for a narration file, for subtitles and shot timing.

usage: python3 word_timings.py narasi.wav words.json [bahasa]
Writes [{"w": kata, "s": mulai, "e": selesai, "hl": 0}] and prints it.
Set "hl": 1 by hand on keywords to highlight them yellow.
"""
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

src, out = sys.argv[1], sys.argv[2]
lang = sys.argv[3] if len(sys.argv) > 3 else "id"
# decode with ffmpeg ourselves: some PyAV versions break faster-whisper's loader
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = model.transcribe(audio, language=lang, word_timestamps=True, beam_size=5)
words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "hl": 0} for s in segs for w in s.words]
json.dump(words, open(out, "w"), ensure_ascii=False, indent=1)
print(" ".join(f"{x['w']}[{x['s']}]" for x in words))
