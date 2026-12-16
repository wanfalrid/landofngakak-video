"""Procedural sound bed: soft ambient pad + booms + whooshes. No downloads needed.

usage: python3 make_sfx.py sfx.json sfx.wav
sfx.json: {"dur": 45.0, "duck_after": 13.25,
           "boom": [[1.3, 0.6], [13.25, 1.0]],            # [time, strength]
           "whoosh": [[5.55, 5.95, 0.5], [15.75, 16.7, 1.2]],  # [start, end, strength]
           "crowd": [[0, 7.2, 1.0]],                     # market murmur [start, end, level]; hard stop = sudden silence
           "chime": [[7.2, 0.8]]}                        # sparkly bell arpeggio (magic / disappearing)
"""
import json, sys, wave
import numpy as np

cfg = json.load(open(sys.argv[1]))
SR = 44100
DUR = cfg["dur"]
n = int(SR * DUR)
t = np.arange(n) / SR
rng = np.random.default_rng(1)
out = np.zeros(n)

freqs = [110.0, 164.81, 220.0, 261.63, 329.63, 493.88]  # A minor add9
pad = sum(np.sin(2 * np.pi * f * t + i) * (0.6 if f < 200 else 0.35) for i, f in enumerate(freqs))
pad *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * t)
fade = np.clip(t / 1.5, 0, 1) * np.clip((DUR - t) / 1.0, 0, 1)
duck = cfg.get("duck_after")
if duck is not None:
    pad *= np.where(t < duck, 1.0, 0.55)
out += pad * fade * cfg.get("pad_level", 0.035)


def lowpass(x, a):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


for at, strength in cfg.get("boom", []):
    i0, L = int(at * SR), int(1.2 * SR)
    tt = np.arange(L) / SR
    f = 70 * np.exp(-tt * 2.5) + 38
    seg = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 3.2)
    seg += lowpass(rng.normal(0, 1, L), 0.05) * np.exp(-tt * 9) * 2.5
    end = min(n, i0 + L)
    out[i0:end] += seg[: end - i0] * 0.5 * strength

for a, b, strength in cfg.get("whoosh", []):
    i0, i1 = int(a * SR), min(n, int(b * SR))
    L = i1 - i0
    env = np.sin(np.pi * np.linspace(0, 1, L)) ** 2
    nz = rng.normal(0, 1, L)
    seg = (0.7 * lowpass(nz, 0.2) + 0.3 * (nz - lowpass(nz, 0.02))) * env
    out[i0:i1] += seg * 0.25 * strength

for a, b, level in cfg.get("crowd", []):
    i0, i1 = int(a * SR), min(n, int(b * SR))
    L = i1 - i0
    tt = np.arange(L) / SR
    seg = np.zeros(L)
    for v in range(7):                       # overlapping "voices": band-passed noise with syllable gates
        nz = rng.normal(0, 1, L)
        band = lowpass(nz, 0.18) - lowpass(nz, 0.025)
        rate = rng.uniform(3.0, 5.5)
        gate = np.clip(np.sin(2 * np.pi * rate * tt + rng.uniform(0, 6)) * 0.5 + 0.35, 0, 1)
        phrase = np.clip(np.sin(2 * np.pi * rng.uniform(0.15, 0.4) * tt + rng.uniform(0, 6)) + 0.3, 0, 1)
        seg += band * gate * phrase
    env = np.clip(tt / 0.6, 0, 1) * np.clip((tt[-1] - tt) / 0.05, 0, 1)
    out[i0:i1] += seg / 7 * env * 0.35 * level

for at, strength in cfg.get("chime", []):
    for k, f in enumerate([1568.0, 2093.0, 2637.0, 3136.0, 4186.0, 3520.0, 2637.0]):
        i0, L = int((at + 0.07 * k) * SR), int(1.6 * SR)
        tt = np.arange(L) / SR
        seg = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.01 * f * tt)) * np.exp(-tt * 3.5)
        end = min(n, i0 + L)
        out[i0:end] += seg[: end - i0] * 0.06 * strength

data = (np.clip(out, -1, 1) * 32767).astype(np.int16)
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(np.stack([data, data], 1).tobytes())
print("ok", sys.argv[2])
