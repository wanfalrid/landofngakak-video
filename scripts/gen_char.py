import cairosvg, cv2, numpy as np, os

import sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/char"
os.makedirs(OUT, exist_ok=True)

E = {
    "netral": dict(rx=10, ry=12, ir=7, pr=3.5, dx=0, dy=1, brows="M86 102 Q98 97 110 100 M130 100 Q142 97 154 102", mouth="M110 150 Q120 155 130 150", fill="none"),
    "senang": dict(rx=10, ry=9, ir=6.5, pr=3.2, dx=0, dy=0, brows="M86 98 Q98 92 110 96 M130 96 Q142 92 154 98", mouth="M106 145 Q120 166 134 145 Z", fill="#7A2E2E"),
    "kaget": dict(rx=12, ry=15, ir=6, pr=2.6, dx=0, dy=0, brows="M86 94 Q98 86 110 92 M130 92 Q142 86 154 94", mouth="M113 150 a7 9 0 1 0 14 0 a7 9 0 1 0 -14 0", fill="#7A2E2E"),
    "sedih": dict(rx=10, ry=11, ir=6.5, pr=3.2, dx=0, dy=2, brows="M86 100 Q98 104 110 96 M130 96 Q142 104 154 100", mouth="M108 154 Q120 144 132 154", fill="none"),
    "bicara": dict(rx=10, ry=12, ir=7, pr=3.5, dx=0, dy=1, brows="M86 100 Q98 95 110 98 M130 98 Q142 95 154 100", mouth="M109 145 Q120 160 131 145 Z", fill="#7A2E2E"),
}
idle_legs = dict(legL="M106 268 L104 330", legR="M134 268 L136 330", sl=(100, 338), sr=(140, 338))
P = {
    "idle": dict(armL="M84 186 Q70 218 76 250", hl=(76, 256), armR="M156 186 Q170 218 164 250", hr=(164, 256), **idle_legs),
    "kaget": dict(armL="M84 186 Q58 168 56 134", hl=(56, 128), armR="M156 186 Q182 168 184 134", hr=(184, 128), **idle_legs),
    "terbang": dict(armL="M84 186 Q56 176 40 160", hl=(36, 156), armR="M156 186 Q186 150 196 120", hr=(198, 114),
                    legL="M106 268 L84 318", legR="M134 268 L150 322", sl=(80, 326), sr=(154, 330)),
}


def svg(ex, pose):
    e, p = E[ex], P[pose]
    lix, rix, iy = 100 + e["dx"], 140 + e["dx"], 124 + e["dy"]
    stroke = e["fill"] == "none"
    mouth_attr = f'fill="none" stroke="#7A2E2E" stroke-width="3.5" stroke-linecap="round"' if stroke else f'fill="{e["fill"]}" stroke="#7A2E2E" stroke-width="2" stroke-linejoin="round"'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="240" height="360" viewBox="0 0 240 360">
<path d="{p['legL']}" stroke="#22252B" stroke-width="24" stroke-linecap="round" fill="none"/>
<path d="{p['legR']}" stroke="#22252B" stroke-width="24" stroke-linecap="round" fill="none"/>
<ellipse cx="{p['sl'][0]}" cy="{p['sl'][1]}" rx="17" ry="8" fill="#F5F5F5" stroke="#1B1715" stroke-width="2"/>
<ellipse cx="{p['sr'][0]}" cy="{p['sr'][1]}" rx="17" ry="8" fill="#F5F5F5" stroke="#1B1715" stroke-width="2"/>
<rect x="110" y="158" width="20" height="22" fill="#C98A62"/>
<path d="M80 262 Q78 182 120 176 Q162 182 160 262 Z" fill="#1E7480" stroke="#1B1715" stroke-width="2.5"/>
<path d="M140 180 Q160 190 160 262 L144 262 Q150 220 140 180 Z" fill="#000" opacity="0.16"/>
<path d="M88 214 Q90 194 102 185 Q94 206 94 238 Z" fill="#fff" opacity="0.13"/>
<rect x="80" y="252" width="80" height="12" rx="4" fill="#185F69" stroke="#1B1715" stroke-width="2"/>
<path d="M96 236 L144 236 L138 252 L102 252 Z" fill="#000" opacity="0.1"/>
<path d="M96 182 Q120 202 144 182 Q140 170 120 170 Q100 170 96 182 Z" fill="#165A63"/>
<path d="M112 192 L111 216 M128 192 L129 216" stroke="#E8F4F5" stroke-width="2.5" stroke-linecap="round" fill="none"/>
<text x="138" y="224" text-anchor="middle" font-family="DejaVu Sans" font-size="20" font-weight="bold" fill="#fff">?</text>
<circle cx="68" cy="124" r="10" fill="#D09068" stroke="#1B1715" stroke-width="2"/>
<circle cx="172" cy="124" r="10" fill="#D09068" stroke="#1B1715" stroke-width="2"/>
<ellipse cx="120" cy="118" rx="52" ry="56" fill="#E2A87F" stroke="#1B1715" stroke-width="2.5"/>
<path d="M150 70 Q178 104 166 150 Q154 172 124 174 Q164 140 150 70 Z" fill="#C98A62" opacity="0.55"/>
<circle cx="86" cy="64" r="11" fill="#1B1715"/><circle cx="102" cy="51" r="12" fill="#1B1715"/><circle cx="120" cy="47" r="12" fill="#1B1715"/><circle cx="138" cy="51" r="12" fill="#1B1715"/><circle cx="154" cy="64" r="11" fill="#1B1715"/>
<path d="M66 118 Q58 48 120 44 Q182 48 174 118 Q170 98 162 86 Q150 76 120 76 Q90 76 78 86 Q70 98 66 118 Z" fill="#1B1715"/>
<path d="M120 54 Q92 56 84 78 Q80 90 90 91 Q100 92 98 84 Q97 78 104 74 Q114 68 120 66 Z" fill="#1B1715"/>
<path d="M120 54 Q148 56 156 78 Q160 90 150 91 Q140 92 142 84 Q143 78 136 74 Q126 68 120 66 Z" fill="#1B1715"/>
<path d="M92 56 Q120 40 150 52 Q120 47 92 56 Z" fill="#4A3E37"/>
<path d="{e['brows']}" stroke="#1B1715" stroke-width="5" stroke-linecap="round" fill="none"/>
<ellipse cx="100" cy="124" rx="{e['rx']}" ry="{e['ry']}" fill="#fff" stroke="#2A1E18" stroke-width="1.5"/>
<ellipse cx="140" cy="124" rx="{e['rx']}" ry="{e['ry']}" fill="#fff" stroke="#2A1E18" stroke-width="1.5"/>
<circle cx="{lix}" cy="{iy}" r="{e['ir']}" fill="#4A2C1A"/><circle cx="{rix}" cy="{iy}" r="{e['ir']}" fill="#4A2C1A"/>
<circle cx="{lix}" cy="{iy}" r="{e['pr']}" fill="#120C08"/><circle cx="{rix}" cy="{iy}" r="{e['pr']}" fill="#120C08"/>
<circle cx="{lix+3}" cy="{iy-3}" r="2.4" fill="#fff"/><circle cx="{rix+3}" cy="{iy-3}" r="2.4" fill="#fff"/>
<path d="M118 134 Q121 140 124 137" stroke="#B9774F" stroke-width="2.5" stroke-linecap="round" fill="none"/>
<ellipse cx="88" cy="146" rx="8" ry="4.5" fill="#E8806A" opacity="0.35"/><ellipse cx="152" cy="146" rx="8" ry="4.5" fill="#E8806A" opacity="0.35"/>
<path d="{e['mouth']}" {mouth_attr}/>
<path d="{p['armL']}" stroke="#1B1715" stroke-width="25" stroke-linecap="round" fill="none"/>
<path d="{p['armR']}" stroke="#1B1715" stroke-width="25" stroke-linecap="round" fill="none"/>
<path d="{p['armL']}" stroke="#1E7480" stroke-width="20" stroke-linecap="round" fill="none"/>
<path d="{p['armR']}" stroke="#1E7480" stroke-width="20" stroke-linecap="round" fill="none"/>
<circle cx="{p['hl'][0]}" cy="{p['hl'][1]}" r="9.5" fill="#E2A87F" stroke="#1B1715" stroke-width="2"/>
<circle cx="{p['hr'][0]}" cy="{p['hr'][1]}" r="9.5" fill="#E2A87F" stroke="#1B1715" stroke-width="2"/>
</svg>'''


def outline(png_path, px=7, color=(0x15, 0x17, 0x1B)):
    img = cv2.imread(png_path, cv2.IMREAD_UNCHANGED)
    a = img[:, :, 3]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    d = cv2.dilate(a, k)
    base = np.zeros_like(img)
    base[:, :, 0], base[:, :, 1], base[:, :, 2] = color
    base[:, :, 3] = d
    af = a.astype(np.float32)[..., None] / 255.0
    out = base.astype(np.float32)
    out[:, :, :3] = img[:, :, :3] * af + out[:, :, :3] * (1 - af)
    out[:, :, 3] = np.maximum(d, a)
    cv2.imwrite(png_path, out.astype(np.uint8))


SCALE = 4
for name, ex, pose in [("netral", "netral", "idle"), ("bicara", "bicara", "idle"), ("senang", "senang", "idle"),
                       ("kaget", "kaget", "kaget"), ("terbang", "kaget", "terbang"), ("sedih", "sedih", "idle")]:
    path = f"{OUT}/najwan_{name}.png"
    # pad canvas so outline isn't clipped
    s = svg(ex, pose).replace('width="240" height="360" viewBox="0 0 240 360"', 'width="260" height="380" viewBox="-10 -10 260 380"')
    cairosvg.svg2png(bytestring=s.encode(), write_to=path, output_width=260 * SCALE, output_height=380 * SCALE)
    outline(path)

for name, ch, col in [("tanya", "?", "#1B1715"), ("seru", "!", "#F97316")]:
    s = f'''<svg xmlns="http://www.w3.org/2000/svg" width="80" height="100" viewBox="0 0 80 100">
<text x="40" y="78" text-anchor="middle" font-family="DejaVu Sans" font-size="80" font-weight="bold" fill="{col}" stroke="#FFFFFF" stroke-width="5" paint-order="stroke">{ch}</text></svg>'''
    cairosvg.svg2png(bytestring=s.encode(), write_to=f"{OUT}/mark_{name}.png", output_width=320, output_height=400)
print(sorted(os.listdir(OUT)))
