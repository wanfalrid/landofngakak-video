#!/usr/bin/env python3
"""Land of Ngakak: one command per production stage, for any agent or a human.

  python lon.py doctor                     cek Blender, GPU, ffmpeg, font, API key, aset
  python lon.py new <slug> "<judul>"       buat folder episode dari template
  python lon.py validate <slug>            cek episode.json (salah ketik, waktu, anchor, aset)
  python lon.py tts <slug> [--estimate]    narasi ElevenLabs API -> narasi.mp3 + words.json
  python lon.py audio <slug> <file.mp3>    pakai audio dari web ElevenLabs -> narasi.mp3 + words.json (whisper)
  python lon.py preview <slug>             lembar preview (GPU)          -> work/preview.jpg
  python lon.py render <slug>              render penuh 1080x1920 (GPU)  -> work/render.mp4
  python lon.py post <slug>                SFX + subtitle + gabung + QC  -> "Land of Ngakak - <judul>.mp4"
  python lon.py cover <slug>               thumbnail                    -> cover.png

<slug> = nama folder di episodes/ (atau path ke folder episode). Pengaturan di .env
(lihat .env.example): BLENDER_BIN, ELEVENLABS_API_KEY, ELEVENLABS_VOICE, ELEVENLABS_MODEL.
"""
import argparse, base64, glob, json, os, re, shutil, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(ROOT, "scripts")
FONTS = os.path.join(ROOT, "assets", "fonts")
HANDLE = "@landofngakak"
BRAND = "Land of Ngakak"
COLD_OPEN = 0.8


# ---------------------------------------------------------------- config / helpers
def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def ep_dir(slug):
    d = slug if os.path.isdir(slug) else os.path.join(ROOT, "episodes", slug)
    if not os.path.isdir(d):
        sys.exit(f"episode tidak ditemukan: {d}")
    os.makedirs(os.path.join(d, "work"), exist_ok=True)
    return os.path.abspath(d)


def run(cmd, **kw):
    print("$", " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], **kw)
    if r.returncode != 0:
        sys.exit(f"GAGAL (exit {r.returncode}): {cmd[0]}")
    return r


def py(script, *args, **kw):
    return run([sys.executable, os.path.join(SCRIPTS, script), *args], **kw)


def find_blender():
    b = os.environ.get("BLENDER_BIN")
    if b and os.path.exists(b):
        return [b, "-b", "--python-exit-code", "1", "-P"], b
    for cand in [shutil.which("blender"),
                 *sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe"), reverse=True),
                 "/Applications/Blender.app/Contents/MacOS/Blender"]:
        if cand and os.path.exists(cand):
            return [cand, "-b", "--python-exit-code", "1", "-P"], cand
    try:                                   # bpy as a Python module (cloud / CI), no GPU
        import importlib.util
        if importlib.util.find_spec("bpy"):
            return [sys.executable], "bpy-module"
    except Exception:
        pass
    return None, None


def blender(script, *args):
    pre, name = find_blender()
    if not pre:
        sys.exit("Blender tidak ditemukan. Isi BLENDER_BIN di .env (jalankan: python lon.py doctor)")
    cmd = pre + [os.path.join(SCRIPTS, script)]
    if name != "bpy-module":
        cmd.append("--")
    return run(cmd + list(args), cwd=ROOT)


def ffprobe_dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def episode(d):
    return json.load(open(os.path.join(d, "episode.json"), encoding="utf-8"))


def safe_name(s):
    s = re.sub(r"[^\w .\-]", "", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def naskah_field(d, key):
    p = os.path.join(d, "naskah.txt")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if line.upper().startswith(key + ":"):
                return line.split(":", 1)[1].strip()
    return ""


def eleven(path, body=None):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY belum diisi di .env")
    req = urllib.request.Request("https://api.elevenlabs.io" + path, method="POST" if body else "GET",
                                 headers={"xi-api-key": key, "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body else None)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs error {e.code}: {e.read().decode()[:400]}")


def prepend_silence(src, dst, sec):
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-t", str(sec), "-i", "anullsrc=r=44100:cl=mono",
         "-i", src, "-filter_complex", "[1]aresample=44100,aformat=channel_layouts=mono[a];[0][a]concat=n=2:v=0:a=1",
         "-c:a", "libmp3lame", "-b:a", "192k", dst])


# ---------------------------------------------------------------- commands
def cmd_doctor(a):
    ok = True

    def line(good, label, hint=""):
        nonlocal ok
        ok &= good or hint.startswith("(opsional)")
        print(f"[{'OK' if good else '--'}] {label}" + ("" if good else f"  -> {hint}"))

    line(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]}", "pakai Python 3.9+")
    for mod, hint in [("numpy", "pip install -r requirements.txt"), ("PIL", "pip install -r requirements.txt"),
                      ("faster_whisper", "(opsional) hanya untuk 'lon.py audio': pip install faster-whisper")]:
        try:
            __import__(mod)
            line(True, f"modul {mod}")
        except ImportError:
            line(False, f"modul {mod}", hint)
    ff = shutil.which("ffmpeg")
    line(bool(ff and shutil.which("ffprobe")), "ffmpeg + ffprobe", "Windows: winget install Gyan.FFmpeg; Mac: brew install ffmpeg")
    if ff:
        filt = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        line(" ass " in filt, "ffmpeg dengan libass (subtitle)", "pakai build ffmpeg 'full' (Gyan.FFmpeg sudah termasuk)")
    work = os.environ.get("LON_FRAMES") or ROOT
    free = shutil.disk_usage(work).free / 1e9
    line(free >= 4, f"ruang disk {free:.1f} GB di {work}", "render penuh butuh >= 4 GB; set LON_FRAMES ke disk lain")
    pre, name = find_blender()
    line(bool(pre), f"Blender: {name}", "isi BLENDER_BIN di .env dengan path blender.exe")
    if pre and name != "bpy-module":
        v = subprocess.run([name, "--version"], capture_output=True, text=True).stdout.split("\n")[0]
        m = re.search(r"(\d+)\.(\d+)", v)
        line(bool(m and int(m.group(1)) >= 5), v or "versi tidak terbaca", "butuh Blender 5.x (dites di 5.3)")
        expr = ("import bpy\np=bpy.context.preferences.addons['cycles'].preferences\nfound=[]\n"
                "for t in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):\n"
                " try:\n  p.compute_device_type=t; p.get_devices()\n"
                "  found+= [t+':'+d.name for d in p.devices if d.type==t]\n except Exception: pass\n"
                "print('GPUS', found)")
        out = subprocess.run([name, "-b", "--python-expr", expr], capture_output=True, text=True).stdout
        gl = next((l for l in out.splitlines() if l.startswith("GPUS")), "GPUS []")
        line("[]" not in gl, gl.replace("GPUS", "GPU"), "tidak ada GPU: cek driver NVIDIA (render tetap jalan di CPU, lambat)")
    elif name == "bpy-module":
        print("     (modul bpy tanpa GPU: cukup untuk preview, bukan render penuh)")
    line(os.path.exists(os.path.join(FONTS, "Poppins-ExtraBold.ttf")), "font Poppins", "cek assets/fonts/")
    if os.environ.get("ELEVENLABS_API_KEY"):
        s = eleven("/v1/user/subscription")
        sisa = s["character_limit"] - s["character_count"]
        line(True, f"ElevenLabs: sisa {sisa} karakter ({s.get('tier')})")
    else:
        line(False, "ELEVENLABS_API_KEY", "(opsional) tanpa key, buat narasi di elevenlabs.io lalu 'lon.py audio'")
    aset_dir = os.environ.get("LON_ASET", os.path.join(ROOT, "aset_ml"))
    ap = os.path.join(aset_dir, "aset.json")
    if os.path.exists(ap):
        cfg = json.load(open(ap, encoding="utf-8"))
        files = [("map", cfg.get("map", {}).get("file"))] + [(k, v.get("file")) for k, v in cfg.get("actors", {}).items()]
        for k, f in files:
            if f:
                p = f if os.path.isabs(f) else os.path.join(aset_dir, f)
                line(os.path.exists(p), f"aset {k}: {f}", "file tidak ada, akan diganti placeholder")
    else:
        line(False, "aset_ml/aset.json", "salin aset_ml/aset.contoh.json, lihat references/aset-lokal.md")
    print("SIAP" if ok else "BELUM SIAP: perbaiki baris '--' di atas")
    return 0 if ok else 1


def cmd_new(a):
    d = os.path.join(ROOT, "episodes", a.slug)
    if os.path.exists(d):
        sys.exit(f"sudah ada: {d}")
    os.makedirs(os.path.join(d, "work"))
    open(os.path.join(d, "naskah.txt"), "w", encoding="utf-8").write(
        f"JUDUL: {a.title}\nHOOK DI LAYAR: baris 1 | baris 2\n[Cold open 0-{COLD_OPEN} s: ...]\n\nLOOP:\nRETENSI:\n")
    open(os.path.join(d, "narasi_prompt.txt"), "w", encoding="utf-8").write(
        "[excited] Bagaimana jika ... ? [surprised] Najwan nyasar, nih! ...\n"
        "# Teks yang dikirim ke ElevenLabs: tag emosi [..] boleh, *kata* = disorot kuning di subtitle.\n"
        "# Baris yang diawali # diabaikan.\n")
    json.dump({"title": a.title, "fps": 24, "res": [540, 960], "samples": 10, "frames_dir": "work/frames",
               "shots": [], "cover": {}}, open(os.path.join(d, "episode.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump({"dur": 40.0, "pad_level": 0.03, "boom": [], "whoosh": [], "chime": []},
              open(os.path.join(d, "sfx.json"), "w"))
    print("dibuat:", d)


def cmd_validate(a):
    d = ep_dir(a.slug)
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, "validate_episode.py"),
                           os.path.join(d, "episode.json")]).returncode


def prompt_text(d):
    p = os.path.join(d, "narasi_prompt.txt")
    if not os.path.exists(p):
        sys.exit("narasi_prompt.txt belum ada (teks narasi + tag emosi)")
    text = " ".join(l.strip() for l in open(p, encoding="utf-8") if l.strip() and not l.startswith("#"))
    hl = [re.sub(r"\W", "", w).lower() for w in re.findall(r"\*([^*]+)\*", text)]
    return text.replace("*", ""), set(hl)


def words_from_alignment(al, hl, offset):
    words, cur = [], None
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                words.append(cur)
            cur = None
            continue
        if cur is None:
            cur = {"w": "", "s": s, "e": e}
        cur["w"] += ch
        cur["e"] = e
    if cur:
        words.append(cur)
    out = []
    for w in words:
        t = re.sub(r"\[[^\]]*\]", "", w["w"]).strip()     # drop [emotion] tags
        if not t:
            continue
        out.append({"w": t, "s": round(w["s"] + offset, 2), "e": round(w["e"] + offset, 2),
                    "hl": int(re.sub(r"\W", "", t).lower() in hl)})
    return out


def cmd_tts(a):
    d = ep_dir(a.slug)
    text, hl = prompt_text(d)
    voice = a.voice or os.environ.get("ELEVENLABS_VOICE", "i7MffmMHvKSkDidp3iXj")
    model = a.model or os.environ.get("ELEVENLABS_MODEL", "eleven_v4")
    s = eleven("/v1/user/subscription")
    sisa = s["character_limit"] - s["character_count"]
    print(f"teks {len(text)} karakter, sisa kredit {sisa}, suara {voice}, model {model}")
    if a.estimate:
        return 0
    if len(text) > sisa and not a.force:
        sys.exit("kredit tidak cukup (pakai --force bila paket berbayar/overage)")
    r = eleven(f"/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128",
               {"text": text, "model_id": model})
    raw = os.path.join(d, "work", "narasi_raw.mp3")
    open(raw, "wb").write(base64.b64decode(r["audio_base64"]))
    prepend_silence(raw, os.path.join(d, "narasi.mp3"), a.cold)
    words = words_from_alignment(r.get("alignment") or r["normalized_alignment"], hl, a.cold)
    json.dump(words, open(os.path.join(d, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"narasi.mp3 {ffprobe_dur(os.path.join(d, 'narasi.mp3')):.2f} s, {len(words)} kata (cold open {a.cold} s)")
    print("Dengarkan dulu pengucapan 'Najwan' sebelum lanjut (checkpoint 3).")


def cmd_audio(a):
    d = ep_dir(a.slug)
    out = os.path.join(d, "narasi.mp3")
    prepend_silence(os.path.abspath(a.file), out, a.cold)
    py("word_timings.py", out, os.path.join(d, "words.json"))
    print("words.json dibuat; tandai kata kunci dengan \"hl\": 1 bila perlu.")


def cmd_preview(a):
    d = ep_dir(a.slug)
    if cmd_validate(a):
        sys.exit("perbaiki episode.json dulu")
    blender("render_shots.py", os.path.join(d, "episode.json"), "--sheet", os.path.join(d, "work", "preview.jpg"),
            *(["--gpu"] if not a.cpu else []))
    print("preview:", os.path.join(d, "work", "preview.jpg"))


def frames_dir(d, ep):
    if os.environ.get("LON_FRAMES"):
        return os.path.join(os.environ["LON_FRAMES"], os.path.basename(d))
    fd = ep.get("frames_dir", "work/frames")
    return fd if os.path.isabs(fd) else os.path.join(d, fd)


def nframes(ep, s):
    return int(round((s["end"] - s["start"]) * ep.get("fps", 24)))


def check_frames(ep, fd):
    """Missing, empty or broken PNGs (a full disk writes 0-byte / cut files without an error).
    Broken files are deleted so the next 'render' (resume) redoes exactly those."""
    from PIL import Image
    bad, missing = [], []
    for s in ep["shots"]:
        for k in range(nframes(ep, s)):
            p = os.path.join(fd, s["name"], f"{k:04d}.png")
            if not os.path.exists(p):
                missing.append(p)
                continue
            try:
                if os.path.getsize(p) < 4096:
                    raise ValueError("terlalu kecil")
                with Image.open(p) as im:
                    im.load()
            except Exception:
                bad.append(p)
                os.remove(p)
    return missing, bad


def cmd_render(a):
    d = ep_dir(a.slug)
    if cmd_validate(a):
        sys.exit("perbaiki episode.json dulu")
    ep = episode(d)
    fd = frames_dir(d, ep)
    os.makedirs(fd, exist_ok=True)
    total = sum(nframes(ep, s) for s in ep["shots"])
    need = total * 2.2e6 + 0.5e9                       # ~2.2 MB per 1080x1920 PNG
    free = shutil.disk_usage(fd).free
    print(f"{total} frame, perlu ~{need / 1e9:.1f} GB, kosong {free / 1e9:.1f} GB di {fd}")
    if free < need and not a.shot:
        sys.exit("ruang disk kurang: kosongkan disk atau set LON_FRAMES=<folder di disk lain> di .env")
    args = [os.path.join(d, "episode.json"), "--gpu", "--res", "1080", "1920"]
    if not a.fresh:
        args.append("--resume")
    if a.shot:
        args += ["--shot", a.shot] + (["--frames", str(a.frames[0]), str(a.frames[1])] if a.frames else [])
        blender("render_shots.py", *args)
        return
    blender("render_shots.py", *args, "--all")
    missing, bad = check_frames(ep, fd)
    if missing or bad:
        print(f"{len(missing)} frame hilang, {len(bad)} frame rusak (sudah dihapus):")
        for p in (missing + bad)[:10]:
            print("  ", p)
        sys.exit("jalankan 'python lon.py render <slug>' lagi: hanya frame yang kurang yang dirender")
    lst = os.path.join(fd, "_list.txt")
    with open(lst, "w") as f:
        for s in ep["shots"]:
            for k in range(nframes(ep, s)):
                p = os.path.abspath(os.path.join(fd, s["name"], f"{k:04d}.png")).replace("\\", "/")
                f.write(f"file '{p}'\nduration {1 / ep.get('fps', 24):.6f}\n")
    out = os.path.join(d, "work", "render.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-r", str(ep.get("fps", 24)),
         "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", out])
    print(f"render: {out} ({ffprobe_dur(out):.2f} s). Frame boleh dihapus setelah 'post' selesai.")


def assemble(video, voice, sfx, subs, out, dur, work):
    """render.mp4 + narration + sound bed + subtitles -> final MP4 (TikTok loudness -14 LUFS)."""
    audio = os.path.join(work, "audio.wav")
    gain = os.environ.get("SFX_GAIN", "0.45")
    run(["ffmpeg", "-v", "error", "-y", "-i", voice, "-i", sfx, "-filter_complex",
         "[0]aresample=44100,highpass=f=80,equalizer=f=3000:t=q:w=1:g=2,"
         "acompressor=threshold=-18dB:ratio=3:attack=5:release=80,"
         f"apad=whole_dur={dur},pan=stereo|c0=c0|c1=c0[v];[1]volume={gain}[s];"
         "[v][s]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11",
         "-t", str(dur), "-ar", "44100", audio])
    # the ass filter gets relative paths (run in work/) so Windows drive letters need no escaping
    subs_rel = os.path.relpath(subs, work).replace("\\", "/")
    fonts_rel = os.path.relpath(FONTS, work).replace("\\", "/")
    run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", audio, "-filter_complex",
         "[0:v]scale=1080:1920:flags=lanczos,format=gbrp,split[a][b];[b]scale=270:480,gblur=sigma=6,"
         "scale=1080:1920[g];[a][g]blend=all_mode=screen:all_opacity=0.22,vignette=angle=0.45,"
         f"unsharp=5:5:0.6,format=yuv420p,ass={subs_rel}:fontsdir={fonts_rel}[v]",
         "-map", "[v]", "-map", "1:a", "-t", str(dur), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], cwd=work)


def cmd_post(a):
    d = ep_dir(a.slug)
    w = os.path.join(d, "work")
    ep = episode(d)
    video = os.path.join(w, "render.mp4")
    if not os.path.exists(video):
        sys.exit("work/render.mp4 belum ada: jalankan 'lon.py render' dulu")
    narasi = os.path.join(d, "narasi.mp3")
    dur = round(max(ep["shots"][-1]["end"], ffprobe_dur(narasi)), 2)
    wav = os.path.join(w, "narasi.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", narasi, "-ar", "48000", "-ac", "1", wav])
    sfx_cfg = os.path.join(d, "sfx.json")
    cfg = json.load(open(sfx_cfg)) if os.path.exists(sfx_cfg) else {}
    cfg["dur"] = dur
    json.dump(cfg, open(os.path.join(w, "sfx_run.json"), "w"))
    py("make_sfx.py", os.path.join(w, "sfx_run.json"), os.path.join(w, "sfx.wav"))
    hook = naskah_field(d, "HOOK DI LAYAR").replace(" | ", "|")
    py("make_subs.py", os.path.join(d, "words.json"), os.path.join(w, "subs.ass"), "--dur", str(dur),
       "--hook", hook, "--handle", HANDLE)
    out = os.path.join(d, safe_name(f"{BRAND} - {ep.get('title', a.slug)}") + ".mp4")
    assemble(video, wav, os.path.join(w, "sfx.wav"), os.path.join(w, "subs.ass"), out, dur, w)
    py("qc.py", out, "--episode", os.path.join(d, "episode.json"), "--words", os.path.join(d, "words.json"),
       "--sheet", os.path.join(w, "qc_sheet.jpg"))
    print("video:", out)


def cmd_cover(a):
    d = ep_dir(a.slug)
    ep = episode(d)
    c = ep.get("cover") or sys.exit("episode.json tidak punya 'cover'")
    bg = os.path.join(d, "work", "cover_bg.png")
    blender("render_shots.py", os.path.join(d, "episode.json"), "--cover", bg, *(["--gpu"] if not a.cpu else []))
    py("make_cover.py", bg, os.path.join(d, "cover.png"), "--title", c.get("title", ep.get("title", "")),
       "--kicker", c.get("kicker", "BAGAIMANA JIKA..."))
    print("cover:", os.path.join(d, "cover.png"))


def main():
    load_env()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    p = sub.add_parser("new"); p.add_argument("slug"); p.add_argument("title")
    for n in ("validate", "post"):
        sub.add_parser(n).add_argument("slug")
    p = sub.add_parser("tts"); p.add_argument("slug"); p.add_argument("--voice"); p.add_argument("--model")
    p.add_argument("--cold", type=float, default=COLD_OPEN); p.add_argument("--estimate", action="store_true")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("audio"); p.add_argument("slug"); p.add_argument("file")
    p.add_argument("--cold", type=float, default=COLD_OPEN)
    for n in ("preview", "cover"):
        p = sub.add_parser(n); p.add_argument("slug"); p.add_argument("--cpu", action="store_true")
    p = sub.add_parser("render"); p.add_argument("slug"); p.add_argument("--shot")
    p.add_argument("--fresh", action="store_true", help="render ulang semua frame (default: lanjutkan)")
    p.add_argument("--frames", nargs=2, type=int)
    a = ap.parse_args()
    return globals()["cmd_" + a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
