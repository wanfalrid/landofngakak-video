"""Automatic QC for a finished episode MP4. Prints PASS/WARN/FAIL per check and writes a
safe-zone contact sheet to look at.

usage: python3 qc.py final.mp4 [--episode episode.json] [--words words.json] [--sheet qc_sheet.jpg]

Checks
  durasi      video and audio length match (within 0.15 s)
  diam        longest stretch where the picture barely moves (< 3 s, else WARN)
  hitam       black frames (FAIL if any stretch > 0.2 s)
  loudness    integrated -15..-13 LUFS and true peak <= -1 dBTP
  angka       every number in the subtitles (words.json) appears in a fact claim (episode.json "facts")
  sheet       frames at each shot's middle with TikTok UI zones drawn on top: check by eye that
              subtitles, hook and faces stay out of the red areas
"""
import argparse, json, os, re, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--episode")
ap.add_argument("--words")
ap.add_argument("--sheet", default="qc_sheet.jpg")
a = ap.parse_args()
res = []


def report(name, status, msg):
    res.append(status)
    print(f"[{status}] {name}: {msg}")


def probe(stream):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", "stream=duration",
                          "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout.strip()
    return float(out.split("\n")[0]) if out and out != "N/A" else None


# durasi
v, au = probe("v:0"), probe("a:0")
if v is None or au is None:
    report("durasi", "FAIL", f"stream hilang (video={v}, audio={au})")
else:
    report("durasi", "PASS" if abs(v - au) <= 0.15 else "WARN", f"video {v:.2f}s, audio {au:.2f}s")

# diam: mean abs diff between consecutive frames at 160x284 gray, 12 fps
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vf", "fps=12,scale=160:284,format=gray", "-f", "rawvideo", "-"],
                     capture_output=True).stdout
fr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 284, 160).astype(np.int16)
diff = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
still = diff < 0.6
longest, cur, at, best_at = 0, 0, 0, 0
for i, s in enumerate(still):
    cur = cur + 1 if s else 0
    if cur > longest:
        longest, best_at = cur, i - cur + 1
sec = longest / 12
report("diam", "PASS" if sec < 3 else "WARN", f"bagian paling diam {sec:.1f}s (mulai ~{best_at / 12:.1f}s)")

# hitam
bd = subprocess.run(["ffmpeg", "-v", "info", "-i", a.video, "-vf", "blackdetect=d=0.1:pix_th=0.08", "-an", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", bd)
bad = [b for b in blacks if float(b[2]) > 0.2]
report("hitam", "FAIL" if bad else "PASS", f"{len(bad)} bagian hitam > 0.2s" + (f" di {bad[0][0]}s" if bad else ""))

# loudness
eb = subprocess.run(["ffmpeg", "-v", "info", "-i", a.video, "-af", "ebur128=peak=true", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)
TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", eb)
if I:
    i_val = float(I[-1])
    tp = float(TP[-1]) if TP else None
    ok = -15.0 <= i_val <= -13.0 and (tp is None or tp <= -1.0)
    report("loudness", "PASS" if ok else "WARN", f"{i_val:.1f} LUFS, true peak {tp} dBTP (target -14, <= -1)")

# angka vs fakta
if a.words and a.episode:
    words = json.load(open(a.words))
    facts = " ".join(f.get("claim", "") for f in json.load(open(a.episode)).get("facts", []))
    norm = lambda s: s.replace(".", "").replace(",", "")
    nums = {w["w"].strip(".,!?") for w in words if re.search(r"\d", w["w"])}
    missing = [n for n in nums if norm(n) not in norm(facts)]
    report("angka", "WARN" if missing else "PASS",
           ("tidak ada di daftar fakta: " + ", ".join(missing)) if missing else f"{len(nums)} angka cocok dengan daftar fakta")
elif a.words:
    report("angka", "WARN", "episode.json dengan 'facts' tidak diberikan, angka tidak dicek")

# safe-zone sheet: TikTok UI covers top ~150px, right ~140px (buttons), bottom ~420px (caption) at 1080x1920
times = []
if a.episode:
    for s in json.load(open(a.episode))["shots"]:
        times.append((s["start"] + s["end"]) / 2)
else:
    times = [v * k / 7 for k in range(1, 7)] if v else []
zones = ("drawbox=x=0:y=0:w=iw:h=150:color=red@0.18:t=fill,"
         "drawbox=x=iw-140:y=600:w=140:h=900:color=red@0.18:t=fill,"
         "drawbox=x=0:y=ih-420:w=iw:h=420:color=red@0.18:t=fill,scale=270:480")
tiles = []
tmpdir = os.path.join(os.path.dirname(os.path.abspath(a.sheet)), "_qc")
os.makedirs(tmpdir, exist_ok=True)
for k, t in enumerate(times):
    p = os.path.join(tmpdir, f"z{k:02d}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", a.video, "-frames:v", "1", "-vf", zones, p], check=True)
    tiles.append(p)
if tiles:
    inputs = sum((["-i", p] for p in tiles), [])
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", f"hstack=inputs={len(tiles)}" if len(tiles) > 1 else "null",
                    "-frames:v", "1", a.sheet], check=True)
    print(f"[INFO] sheet zona aman: {a.sheet} (merah = tertutup UI TikTok)")

print("RESULT:", "FAIL" if "FAIL" in res else ("WARN" if "WARN" in res else "PASS"))
sys.exit(1 if "FAIL" in res else 0)
