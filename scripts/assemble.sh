#!/bin/bash
# Put rendered shots, narration, sound bed and subtitles together into the final MP4.
# usage: assemble.sh FRAMES_DIR "s1 s2 s3 ..." narasi.wav sfx.wav subs.ass OUT.mp4 DURATION [FPS]
#    or: assemble.sh render.mp4 - narasi.wav sfx.wav subs.ass OUT.mp4 DURATION [FPS]
# SFX_GAIN=0.45 (default): efek suara jauh di bawah narasi; naikkan/turunkan lewat env.
# Shots are folders FRAMES_DIR/<shot>/0000.png ... cut together in the order given, or one
# MP4 already holding every shot in order (e.g. rendered on a laptop with --video).
set -e
FR=$1; SHOTS=$2; VOICE=$3; SFX=$4; SUBS=$5; OUT=$6; DUR=$7; FPS=${8:-24}
WORK=$(mktemp -d)
if [ -f "$FR" ]; then
  VIN=(-i "$FR")
  echo "video: $FR"
else
  i=0
  for s in $SHOTS; do
    for f in $(ls "$FR/$s"/*.png | sort); do
      ln -s "$(readlink -f "$f")" "$WORK/$(printf %05d $i).png"; i=$((i+1))
    done
  done
  echo "frames: $i"
  VIN=(-framerate "$FPS" -i "$WORK/%05d.png")
fi
# narration: clean + compress, mixed over the sound bed, loudness for TikTok (-14 LUFS)
ffmpeg -v error -y -i "$VOICE" -i "$SFX" -filter_complex \
 "[0]aresample=44100,highpass=f=80,equalizer=f=3000:t=q:w=1:g=2,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,apad=whole_dur=$DUR,pan=stereo|c0=c0|c1=c0[v];[1]volume=${SFX_GAIN:-0.45}[s];[v][s]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11" \
 -t "$DUR" -ar 44100 "$WORK/audio.wav"
# 540x960 render -> 1080x1920, soft glow, vignette, subtitles
FONTS=${FONTS_DIR:-$HOME/.fonts}
ffmpeg -v error -y "${VIN[@]}" -i "$WORK/audio.wav" \
 -filter_complex "[0:v]scale=1080:1920:flags=lanczos,format=gbrp,split[a][b];[b]scale=270:480,gblur=sigma=6,scale=1080:1920[g];[a][g]blend=all_mode=screen:all_opacity=0.22,vignette=angle=0.45,unsharp=5:5:0.6,format=yuv420p,ass=$SUBS:fontsdir=$FONTS[v]" \
 -map "[v]" -map 1:a -t "$DUR" -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT"
rm -rf "$WORK"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"
