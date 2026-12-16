"""Word-by-word subtitles (ASS) in the house style.

usage: python3 make_subs.py words.json subs.ass --dur 45.0 \
         --hook "Bumi berhenti|berputar 1 detik?" --hook-end 3.5 --handle @landofngakak

words.json: [{"w": "kata", "s": 0.0, "e": 0.5, "hl": 0|1}]  (fix the spelling of
names/numbers by hand first; hl=1 shows the word in yellow)
Hook: two lines separated by "|", the second one yellow.
"""
import argparse, json

ap = argparse.ArgumentParser()
ap.add_argument("words")
ap.add_argument("out")
ap.add_argument("--dur", type=float, required=True)
ap.add_argument("--hook", default="")
ap.add_argument("--hook-end", type=float, default=3.5)
ap.add_argument("--handle", default="@landofngakak")
ap.add_argument("--y", type=int, default=1190, help="subtitle centre y at 1080x1920")
a = ap.parse_args()
# TikTok/Reels/Shorts UI covers the top ~150 px, the right ~140 px from y=600 to 1500 (buttons)
# and the bottom ~420 px (caption, music). Keep subtitles between y=250 and y=1450.
SAFE_TOP, SAFE_BOTTOM = 250, 1450
if not SAFE_TOP <= a.y <= SAFE_BOTTOM:
    print(f"WARN: --y {a.y} di luar zona aman ({SAFE_TOP}-{SAFE_BOTTOM}), digeser.")
    a.y = min(max(a.y, SAFE_TOP), SAFE_BOTTOM)


def ts(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


YEL = r"{\c&H3FD2FF&}"
head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,Poppins ExtraBold,104,&H00FFFFFF,&H00FFFFFF,&H00151515,&H64000000,0,0,0,0,100,100,0,0,1,8,3,5,40,40,0,1
Style: Hook,Poppins ExtraBold,92,&H00FFFFFF,&H00FFFFFF,&H00151515,&H64000000,0,0,0,0,100,100,0,0,1,7,3,8,60,60,250,1
Style: Mark,Poppins,40,&H00FFFFFF,&H00FFFFFF,&H00151515,&H64000000,1,0,0,0,100,100,0,0,1,3,0,9,40,60,175,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
words = json.load(open(a.words))
lines = []
for i, w in enumerate(words):
    end = w["e"]
    if i + 1 < len(words):  # hold each word until the next one starts (max 0.6 s gap)
        end = max(end, min(words[i + 1]["s"], end + 0.6))
    else:
        end = max(end, a.dur)
    txt = (YEL if w.get("hl") else "") + w["w"]
    lines.append(f"Dialogue: 1,{ts(w['s'])},{ts(end)},Word,,0,0,0,,{{\\pos(540,{a.y})\\fscx78\\fscy78\\t(0,90,\\fscx100\\fscy100)}}{txt}")
if a.hook:
    l1, _, l2 = a.hook.partition("|")
    lines.append(f"Dialogue: 2,0:00:00.00,{ts(a.hook_end)},Hook,,0,0,0,,{{\\fad(0,200)}}{l1}" + (r"\N" + YEL + l2 if l2 else ""))
if a.handle:
    lines.append(f"Dialogue: 0,0:00:00.00,{ts(a.dur)},Mark,,0,0,0,,{a.handle}")
open(a.out, "w").write(head + "\n".join(lines) + "\n")
print("ok", len(words), "words")
