import math, random, os, subprocess, shutil, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
WHICH = sys.argv[2] if len(sys.argv) > 2 else "both"
FONT = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
RED = (232, 30, 46)
GOLD = (255, 206, 90)

# ---- TEXTOS (edite aqui) ----
BANNER_TITLE = "AMSTERDÃ CITY"
BANNER_TAG = "BEM-VINDO À CIDADE"
ICON_LETTER = "A"
ICON_NAME = "AMSTERDÃ"

CHROME = [(0.0, (255, 255, 255)), (0.40, (214, 218, 230)), (0.50, (96, 100, 116)), (0.58, (176, 180, 194)), (1.0, (255, 160, 168))]


def star_pts(cx, cy, r, n=5, inner=0.45, rot=-math.pi / 2):
    return [(cx + (r if i % 2 == 0 else r * inner) * math.cos(rot + i * math.pi / n),
             cy + (r if i % 2 == 0 else r * inner) * math.sin(rot + i * math.pi / n)) for i in range(n * 2)]


def grad_img(w, h, stops, y0, y1):
    ys = np.arange(h, dtype=np.float32)
    pos = np.clip((ys - y0) / max(1, (y1 - y0)), 0, 1)
    sp = [s[0] for s in stops]
    ch = [np.interp(pos, sp, [s[1][c] for s in stops]) for c in range(3)]
    arr = np.stack(ch, -1)[:, None, :] * np.ones((1, w, 1), np.float32)
    return Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")


def text_layers(w, h, text, font, cx, cy, s_out, s_mid, stops=CHROME, tracking=0):
    outer = Image.new("L", (w, h), 0); mid = Image.new("L", (w, h), 0); fill = Image.new("L", (w, h), 0)
    if tracking:
        total = sum(font.getlength(c) for c in text) + tracking * (len(text) - 1)
        x = cx - total / 2
        for c in text:
            for lay, s in ((outer, s_out), (mid, s_mid), (fill, 0)):
                ImageDraw.Draw(lay).text((x, cy), c, font=font, fill=255, anchor="lm", stroke_width=s)
            x += font.getlength(c) + tracking
    else:
        for lay, s in ((outer, s_out), (mid, s_mid), (fill, 0)):
            ImageDraw.Draw(lay).text((cx, cy), text, font=font, fill=255, anchor="mm", stroke_width=s)
    bb = fill.getbbox()
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.paste(Image.new("RGBA", (w, h), RED + (255,)), mask=outer)
    img.paste(Image.new("RGBA", (w, h), (6, 4, 8, 255)), mask=mid)
    img.paste(grad_img(w, h, stops, bb[1], bb[3]), mask=fill)
    return img, outer, fill


def draw_crown(d, cx, cy, wd, ht, k=1.0):
    pts = [(cx - wd / 2, cy), (cx - wd / 2, cy - ht * 0.55), (cx - wd / 4, cy - ht * 0.28), (cx, cy - ht),
           (cx + wd / 4, cy - ht * 0.28), (cx + wd / 2, cy - ht * 0.55), (cx + wd / 2, cy)]
    d.polygon(pts, fill=(8, 5, 8, 255), outline=(8, 5, 8, 255))
    d.line(pts + [pts[0]], fill=(8, 5, 8, 255), width=int(4.2 * k), joint="curve")
    d.polygon(pts, fill=GOLD + (255,))
    d.rectangle((cx - wd / 2, cy - ht * 0.22, cx + wd / 2, cy), fill=(214, 140, 40, 255))
    for (jx, jy, col) in ((cx - wd / 2, cy - ht * 0.55, RED), (cx, cy - ht, (255, 255, 255)), (cx + wd / 2, cy - ht * 0.55, RED)):
        r = ht * 0.12
        d.ellipse((jx - r - k, jy - r - k, jx + r + k, jy + r + k), fill=(8, 5, 8, 255))
        d.ellipse((jx - r, jy - r, jx + r, jy + r), fill=col + (255,))


def encode(tmp, gif, fps, colors, scale):
    vf = (f"fps={fps},split[a][b];[a]palettegen=max_colors={colors}:stats_mode=diff[p];"
          f"[b][p]paletteuse=dither=bayer:bayer_scale={scale}:diff_mode=rectangle")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "f%03d.png"),
                    "-vf", vf, "-loop", "0", gif], check=True)


# ========================================================== BANNER
def banner():
    W, H, SS, N, FPS = 1800, 200, 2, 72, 24
    w, h = W * SS, H * SS
    rnd = random.Random(8)

    # --- fundo
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    xn, yn = x / w, y / h
    d0 = np.sqrt(((xn - 0.5) * 2.2) ** 2 + ((yn - 0.5) * 1.6) ** 2)
    g = np.clip(1 - d0, 0, 1) ** 1.6
    base = np.zeros((h, w, 3), np.float32) + np.array([8, 3, 7]) + (np.array([34, 6, 14]) * yn[..., None])
    base += g[..., None] * np.array([130, 14, 26])
    base += (((x + y) // 10) % 2)[..., None] * 2.5
    bg = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # --- skyline
    windows = []

    def skyline(color, hmin, hmax, wmin, wmax, p_win, seed, edge_pow):
        r = random.Random(seed)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        x = 0
        while x < w:
            bw = r.randint(wmin, wmax) * SS
            edge = abs(x / w - 0.5) * 2
            hh = (hmin + (hmax - hmin) * (edge ** edge_pow) * r.uniform(0.55, 1.0) + r.uniform(0, 10)) * SS
            top = h - hh
            d.rectangle((x, top, x + bw, h), fill=color)
            if r.random() < 0.25:
                d.line((x + bw / 2, top, x + bw / 2, top - r.uniform(8, 20) * SS), fill=color, width=SS)
            if p_win:
                for wx in range(int(x + 4 * SS), int(x + bw - 4 * SS), 7 * SS):
                    for wy in range(int(top + 6 * SS), int(h - 4 * SS), 9 * SS):
                        if r.random() < p_win:
                            windows.append((wx, wy, r.random(), r.choice([GOLD, GOLD, (255, 120, 90), RED])))
            x += bw + r.randint(0, 3) * SS
        return img

    far = skyline((58, 12, 26, 255), 26, 118, 22, 46, 0.0, 3, 1.2)
    near = skyline((12, 4, 9, 255), 14, 86, 26, 56, 0.30, 4, 1.3)

    # --- texto
    size = 10
    while True:
        f = ImageFont.truetype(FONT, size + 2)
        l, t, r_, b = f.getbbox(BANNER_TITLE)
        if (r_ - l) > W * 0.50 * SS or (b - t) > H * 0.56 * SS:
            break
        size += 2
    ftitle = ImageFont.truetype(FONT, size)
    cx, cy = w / 2, int(H * 0.44 * SS)
    title, t_outer, t_fill = text_layers(w, h, BANNER_TITLE, ftitle, cx, cy, int(8 * SS), int(4.5 * SS))
    ftag = ImageFont.truetype(FONT, int(19 * SS))
    tag, g_outer, g_fill = text_layers(w, h, BANNER_TAG, ftag, cx, int(H * 0.855 * SS), int(2 * SS), int(1.2 * SS),
                                       stops=[(0, (255, 255, 255)), (1, (255, 190, 196))], tracking=int(7 * SS))
    tag_w = sum(ftag.getlength(c) for c in BANNER_TAG) + 7 * SS * (len(BANNER_TAG) - 1)

    # --- selos hexagonais
    badge = Image.new("RGBA", (w, h), (0, 0, 0, 0)); bd = ImageDraw.Draw(badge)
    badge_pos = [(310, 100), (W - 310, 100)]
    hex_r = 66 * SS
    fA = ImageFont.truetype(FONT, int(58 * SS))
    for (bx, by) in badge_pos:
        pts = star_pts(bx * SS, by * SS, hex_r, n=3, inner=1.0, rot=0)  # hexágono (6 vértices)
        pts = [(bx * SS + hex_r * math.cos(math.radians(60 * i + 30)), by * SS + hex_r * math.sin(math.radians(60 * i + 30))) for i in range(6)]
        bd.polygon(pts, fill=(8, 4, 8, 255))
        inner = [(bx * SS + (hex_r - 7 * SS) * math.cos(math.radians(60 * i + 30)), by * SS + (hex_r - 7 * SS) * math.sin(math.radians(60 * i + 30))) for i in range(6)]
        bd.polygon(inner, fill=(120, 10, 22, 255))
        inner2 = [(bx * SS + (hex_r - 14 * SS) * math.cos(math.radians(60 * i + 30)), by * SS + (hex_r - 14 * SS) * math.sin(math.radians(60 * i + 30))) for i in range(6)]
        bd.polygon(inner2, fill=(48, 4, 12, 255))
        bd.line(pts + [pts[0]], fill=(255, 255, 255, 255), width=int(2.4 * SS))
        bd.line(inner + [inner[0]], fill=RED + (255,), width=int(1.6 * SS))
        a_img, _, _ = text_layers(w, h, "A", fA, bx * SS, by * SS + 6 * SS, int(5 * SS), int(3 * SS))
        badge = Image.alpha_composite(badge, a_img)
        bd = ImageDraw.Draw(badge)
        draw_crown(bd, bx * SS, by * SS - 23 * SS, 30 * SS, 17 * SS, k=SS)

    # --- cantos HUD + linhas do slogan
    hud = Image.new("RGBA", (w, h), (0, 0, 0, 0)); hd = ImageDraw.Draw(hud)
    L = 26 * SS; m = 7 * SS
    for (px, py, sx, sy) in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
        hd.line((px, py + sy * L, px, py, px + sx * L, py), fill=(255, 255, 255, 220), width=int(1.8 * SS))
    ty = int(H * 0.855 * SS)
    for sgn in (-1, 1):
        x0 = cx + sgn * (tag_w / 2 + 18 * SS)
        for i in range(60):
            a = int(230 * (1 - i / 60) ** 1.4)
            hd.line((x0 + sgn * i * 3 * SS, ty, x0 + sgn * (i + 1) * 3 * SS, ty), fill=RED + (a,), width=int(2 * SS))
        hd.polygon([(x0 - sgn * 6 * SS, ty), (x0 - sgn * 1 * SS, ty - 4 * SS), (x0 + sgn * 4 * SS, ty), (x0 - sgn * 1 * SS, ty + 4 * SS)], fill=(255, 255, 255, 255))

    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow.paste(Image.new("RGBA", (w, h), (0, 0, 0, 170)), mask=t_outer.filter(ImageFilter.GaussianBlur(5 * SS)))
    sh2 = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sh2.paste(shadow, (0, 5 * SS))

    comp = bg
    comp = Image.alpha_composite(comp, far)
    comp = Image.alpha_composite(comp, near)
    static_back = comp.resize((W, H), Image.LANCZOS)
    top_static = Image.alpha_composite(Image.alpha_composite(Image.alpha_composite(sh2, badge), Image.alpha_composite(title, tag)), hud)
    top_static1 = top_static.resize((W, H), Image.LANCZOS)
    title1 = title.resize((W, H), Image.LANCZOS)
    glow_mask = t_outer.filter(ImageFilter.GaussianBlur(16 * SS)).resize((W, H), Image.LANCZOS)
    glow_col = Image.new("RGBA", (W, H), (255, 30, 50, 255))
    fill_arr = np.asarray(t_fill.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W]

    # fog (textura periódica)
    P = W // 3
    fx = np.arange(W, dtype=np.float32)
    fog_tex = np.zeros((H, W), np.float32)
    for (cyc, ph, amp) in ((3, 0.3, 1.0), (6, 1.1, 0.6), (9, 2.0, 0.35)):
        fog_tex += amp * np.sin(2 * np.pi * (cyc * fx / W) + ph)[None, :]
    fog_tex = np.clip(0.5 + 0.35 * fog_tex, 0, 1)
    fog_prof = np.exp(-((np.arange(H, dtype=np.float32) - H * 0.84) / (H * 0.17)) ** 2)[:, None]

    rain = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), c=rnd.choice([6, 7, 8]), l=rnd.uniform(10, 20), a=rnd.randint(40, 110)) for _ in range(130)]
    embers = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), c=rnd.choice([1, 2]), r=rnd.uniform(0.9, 2.1), ph=rnd.random(), amp=rnd.uniform(3, 12),
                   col=rnd.choice([RED, GOLD, (255, 130, 80)])) for _ in range(46)]
    sp = []
    ys_, xs_ = np.nonzero(fill_arr > 0.6)
    for i in range(12):
        k = rnd.randrange(len(xs_))
        sp.append((xs_[k] * SS, ys_[k] * SS, (i / 12.0 + rnd.uniform(-0.02, 0.02)) % 1.0, rnd.uniform(6, 11) * SS))

    tmp = os.path.join(OUT, "bn_frames"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    flick = {29: 0.25, 30: 1.0, 31: 0.3, 33: 0.2}
    glitch = {50: 1, 51: 2, 52: 1}
    for fi in range(N):
        t = fi / N
        fr = static_back.copy()
        # fog
        sh = int(P * t)
        fg = np.roll(fog_tex, -sh, axis=1) * fog_prof
        fa = (fg * 70).astype(np.uint8)
        fr.paste(Image.new("RGBA", (W, H), (150, 40, 52, 255)), mask=Image.fromarray(fa, "L"))
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        # janelas
        for (wx, wy, ph, col) in windows:
            v = 0.5 + 0.5 * math.sin(2 * math.pi * (t + ph))
            if v > 0.45:
                a = int(255 * min(1, (v - 0.45) / 0.3))
                d.rectangle((wx, wy, wx + 3 * SS, wy + 4 * SS), fill=col + (a,))
        lay1 = lay.resize((W, H), Image.LANCZOS)
        fr = Image.alpha_composite(fr, lay1)
        # feixes de luz
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bdr = ImageDraw.Draw(bl)
        for (bx, ph, sgn) in ((120, 0.0, 1), (W - 120, 0.5, -1), (W * 0.5 - 520, 0.25, 1), (W * 0.5 + 520, 0.75, -1)):
            ang = math.radians(24) * math.sin(2 * math.pi * (t + ph)) * sgn
            spread = math.radians(7)
            base_y = H - 40
            p1 = (bx, base_y)
            p2 = (bx + math.tan(ang - spread) * 260, base_y - 260)
            p3 = (bx + math.tan(ang + spread) * 260, base_y - 260)
            bdr.polygon([p1, p2, p3], fill=(255, 205, 205, 34))
        bl = bl.filter(ImageFilter.GaussianBlur(5))
        fr = Image.alpha_composite(fr, bl)
        # brilho do título (neon)
        pulse = 0.62 + 0.38 * math.sin(2 * math.pi * t)
        pulse *= flick.get(fi, 1.0)
        fr.paste(glow_col, mask=glow_mask.point(lambda v: int(v * pulse * 0.9)))
        fr = Image.alpha_composite(fr, top_static1)
        # reflexo cromado
        x0 = -0.2 * W + 1.4 * W * t
        band = np.clip(1 - np.abs((xx + 0.5 * yy) - x0) / (0.04 * W), 0, 1) ** 2
        a = (fill_arr * band * 0.95 * 255).astype(np.uint8)
        fr.paste(Image.new("RGBA", (W, H), (255, 235, 235, 255)), mask=Image.fromarray(a, "L"))
        # anel girando nos selos
        l2 = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d2 = ImageDraw.Draw(l2)
        for (bx, by) in badge_pos:
            rr = (hex_r + 9 * SS)
            for k in range(12):
                a0 = 360 * t + k * 30
                d2.arc((bx * SS - rr, by * SS - rr, bx * SS + rr, by * SS + rr), a0, a0 + 12, fill=RED + (230,), width=int(2.6 * SS))
        # brasas e chuva
        for e in embers:
            yv = (e["y"] - e["c"] * H * t) % H
            xv = e["x"] + e["amp"] * math.sin(2 * math.pi * (t + e["ph"]))
            tw = 0.4 + 0.6 * abs(math.sin(2 * math.pi * (t * 2 + e["ph"])))
            r = e["r"] * SS
            d2.ellipse((xv * SS - r * 2.2, yv * SS - r * 2.2, xv * SS + r * 2.2, yv * SS + r * 2.2), fill=e["col"] + (int(50 * tw),))
            d2.ellipse((xv * SS - r, yv * SS - r, xv * SS + r, yv * SS + r), fill=e["col"] + (int(255 * tw),))
        for rn in rain:
            yv = (rn["y"] + rn["c"] * H * t) % H
            d2.line((rn["x"] * SS, yv * SS, (rn["x"] - rn["l"] * 0.3) * SS, (yv - rn["l"]) * SS), fill=(255, 170, 175, rn["a"]), width=int(1.2 * SS))
        for (px, py, ph, r) in sp:
            k = max(0.0, math.sin(2 * math.pi * (t - ph))) ** 10
            if k > 0.02:
                d2.polygon(star_pts(px, py, r * (0.6 + 1.5 * k), n=4, inner=0.12), fill=(255, 255, 240, int(255 * k)))
        fr = Image.alpha_composite(fr, l2.resize((W, H), Image.LANCZOS))
        rgb = fr.convert("RGB")
        if fi in glitch:
            arr = np.array(rgb)
            gz = arr[28:150].copy()
            gr = random.Random(fi)
            y0_ = 0
            while y0_ < gz.shape[0]:
                hb = gr.randint(6, 22)
                dx = gr.choice([-14, -8, 0, 0, 9, 16]) * glitch[fi]
                gz[y0_:y0_ + hb] = np.roll(gz[y0_:y0_ + hb], dx, axis=1)
                y0_ += hb
            gz[..., 0] = np.roll(gz[..., 0], 6 * glitch[fi], axis=1)
            gz[..., 2] = np.roll(gz[..., 2], -6 * glitch[fi], axis=1)
            arr[28:150] = gz
            rgb = Image.fromarray(arr)
        rgb.save(os.path.join(tmp, f"f{fi:03d}.png"))
        if fi == 20:
            rgb.save(os.path.join(OUT, "banner_pro_preview.png"))
    gif = os.path.join(OUT, "banner-amsterda-city.gif")
    encode(tmp, gif, FPS, 200, 4)
    shutil.rmtree(tmp)
    print("banner", round(os.path.getsize(gif) / 1048576, 2), "MB")


# ========================================================== ICON
def icon():
    SZ, S, N, FPS = 96, 4, 48, 25
    W = SZ * S
    rnd = random.Random(5)
    y, x = np.mgrid[0:W, 0:W].astype(np.float32) / W
    d0 = np.sqrt((x - 0.5) ** 2 + (y - 0.42) ** 2)
    g = np.clip(1 - d0 / 0.7, 0, 1) ** 1.5
    base = np.zeros((W, W, 3), np.float32) + np.array([8, 3, 8]) + np.array([50, 6, 16]) * y[..., None]
    base += g[..., None] * np.array([120, 12, 24])
    base += (((x * W + y * W) // 10) % 2)[..., None] * 3
    bg = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    windows = []

    def sky(color, hmin, hmax, wmin, wmax, p, seed, base_y):
        r = random.Random(seed)
        img = Image.new("RGBA", (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        xx_ = 0
        while xx_ < W:
            bw = r.randint(wmin, wmax) * S
            hh = r.randint(hmin, hmax) * S
            top = base_y * S - hh
            d.rectangle((xx_, top, xx_ + bw, W), fill=color)
            if p:
                for wx in range(int(xx_ + 2 * S), int(xx_ + bw - 2 * S), 4 * S):
                    for wy in range(int(top + 3 * S), int(base_y * S - 2 * S), 5 * S):
                        if r.random() < p:
                            windows.append((wx, wy, r.random(), r.choice([GOLD, (255, 120, 90), RED])))
            xx_ += bw + r.randint(0, 1) * S
        return img

    far = sky((52, 8, 20, 255), 6, 16, 6, 11, 0.0, 2, 71)
    near = sky((10, 4, 10, 255), 4, 12, 7, 13, 0.34, 6, 71)
    band = Image.new("RGBA", (W, W), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    bd.rectangle((0, 71 * S, W, W), fill=(6, 3, 7, 255))
    bd.line((0, 71 * S, W, 71 * S), fill=RED + (255,), width=int(1.2 * S))

    fA = ImageFont.truetype(FONT, 10)
    sz = 10
    while ImageFont.truetype(FONT, sz + 2).getbbox(ICON_LETTER)[3] - ImageFont.truetype(FONT, sz + 2).getbbox(ICON_LETTER)[1] < 33 * S:
        sz += 2
    fA = ImageFont.truetype(FONT, sz)
    letter, l_outer, l_fill = text_layers(W, W, ICON_LETTER, fA, W / 2, 37 * S, int(4.6 * S), int(2.6 * S))
    top_y = 37 * S + fA.getbbox(ICON_LETTER, anchor="mm")[1]
    sz = 10
    while ImageFont.truetype(FONT, sz + 2).getlength(ICON_NAME) < 62 * S:
        sz += 2
    fN = ImageFont.truetype(FONT, sz)
    name, n_outer, n_fill = text_layers(W, W, ICON_NAME, fN, W / 2, 82 * S, int(1.8 * S), int(1.1 * S),
                                   stops=[(0, (255, 255, 255)), (1, (255, 178, 186))])

    glow_mask = l_outer.filter(ImageFilter.GaussianBlur(5 * S))
    glow_col = Image.new("RGBA", (W, W), (255, 36, 56, 255))
    fill_total = np.maximum(np.asarray(l_fill, np.float32), np.asarray(n_fill, np.float32)) / 255.0
    yy, xx = np.mgrid[0:W, 0:W]

    # trilho da borda (retângulo arredondado)
    m, rad = 5 * S, 18 * S
    path = []
    steps = 400
    pw = W - 2 * m
    per = 4 * (pw - 2 * rad) + 2 * math.pi * rad
    for i in range(steps):
        s_ = per * i / steps
        seg = pw - 2 * rad
        if s_ < seg: pt = (m + rad + s_, m)
        elif s_ < seg + math.pi * rad / 2:
            a = (s_ - seg) / rad; pt = (W - m - rad + rad * math.sin(a), m + rad - rad * math.cos(a))
        elif s_ < 2 * seg + math.pi * rad / 2: pt = (W - m, m + rad + (s_ - seg - math.pi * rad / 2))
        elif s_ < 2 * seg + math.pi * rad:
            a = (s_ - 2 * seg - math.pi * rad / 2) / rad; pt = (W - m - rad + rad * math.cos(a), W - m - rad + rad * math.sin(a))
        elif s_ < 3 * seg + math.pi * rad: pt = (W - m - rad - (s_ - 2 * seg - math.pi * rad), W - m)
        elif s_ < 3 * seg + 3 * math.pi * rad / 2:
            a = (s_ - 3 * seg - math.pi * rad) / rad; pt = (m + rad - rad * math.sin(a), W - m - rad + rad * math.cos(a))
        elif s_ < 4 * seg + 3 * math.pi * rad / 2: pt = (m, W - m - rad - (s_ - 3 * seg - 3 * math.pi * rad / 2))
        else:
            a = (s_ - 4 * seg - 3 * math.pi * rad / 2) / rad; pt = (m + rad - rad * math.cos(a), m + rad - rad * math.sin(a))
        path.append(pt)
    path.append(path[0])

    embers = [dict(x=rnd.uniform(10, 86) * S, y=rnd.uniform(0, 74) * S, c=1, r=rnd.uniform(0.6, 1.3) * S, ph=rnd.random(), col=rnd.choice([RED, GOLD, (255, 140, 90)])) for _ in range(12)]

    tmp = os.path.join(OUT, "ic_frames"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for fi in range(N):
        t = fi / N
        fr = bg.copy()
        # sol retrô com listras animadas
        sun = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        sy0, sy1 = 14 * S, 66 * S
        sg = grad_img(W, W, [(0, (255, 214, 96)), (0.45, (255, 84, 70)), (1, (210, 14, 60))], sy0, sy1)
        sm = Image.new("L", (W, W), 0)
        ImageDraw.Draw(sm).ellipse((W / 2 - 27 * S, 12 * S, W / 2 + 27 * S, 66 * S), fill=235)
        sd = ImageDraw.Draw(sm)
        per_ = 7 * S
        for k in range(-1, 9):
            yk = 36 * S + (k + t) * per_
            if yk < 36 * S: continue
            th = (1 + (yk - 36 * S) / (30 * S) * 3.2) * S
            sd.rectangle((0, yk, W, yk + th), fill=0)
        sun.paste(sg, mask=sm)
        sun_glow = sm.filter(ImageFilter.GaussianBlur(7 * S))
        fr.paste(Image.new("RGBA", (W, W), (255, 40, 60, 255)), mask=sun_glow.point(lambda v: int(v * 0.45)))
        fr = Image.alpha_composite(fr, sun)
        fr = Image.alpha_composite(fr, far)
        fr = Image.alpha_composite(fr, near)
        lay = Image.new("RGBA", (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for (wx, wy, ph, col) in windows:
            v = 0.5 + 0.5 * math.sin(2 * math.pi * (t + ph))
            if v > 0.45:
                d.rectangle((wx, wy, wx + 1.6 * S, wy + 2.4 * S), fill=col + (int(255 * min(1, (v - 0.45) / 0.3)),))
        fr = Image.alpha_composite(fr, lay)
        fr = Image.alpha_composite(fr, band)
        pulse = 0.6 + 0.4 * math.sin(2 * math.pi * t)
        fr.paste(glow_col, mask=glow_mask.point(lambda v: int(v * pulse * 0.85)))
        fr = Image.alpha_composite(fr, letter)
        fr = Image.alpha_composite(fr, name)
        xs0 = -0.4 * W + 1.8 * W * t
        bnd = np.clip(1 - np.abs((xx + 0.55 * yy) - xs0) / (0.09 * W), 0, 1) ** 2
        a = (fill_total * bnd * 0.95 * 255).astype(np.uint8)
        fr.paste(Image.new("RGBA", (W, W), (255, 232, 232, 255)), mask=Image.fromarray(a, "L"))
        top = Image.new("RGBA", (W, W), (0, 0, 0, 0)); td = ImageDraw.Draw(top)
        # coroa
        draw_crown(td, W / 2, top_y - 1 * S, 17 * S, 10 * S, k=S)
        gl = max(0.0, math.sin(2 * math.pi * (t - 0.1))) ** 10
        if gl > 0.02:
            td.polygon(star_pts(W / 2, top_y - 11 * S, 7 * S * (0.5 + gl), n=4, inner=0.14), fill=(255, 255, 255, int(255 * gl)))
        # borda neon com luz correndo
        td.rounded_rectangle((m, m, W - m, W - m), radius=rad, outline=(8, 3, 8, 255), width=int(4.4 * S))
        td.rounded_rectangle((m + 0.8 * S, m + 0.8 * S, W - m - 0.8 * S, W - m - 0.8 * S), radius=rad - 0.8 * S, outline=(150, 14, 28, 255), width=int(2 * S))
        pos = (t * steps) % steps
        for i in range(steps):
            dd = min(abs(i - pos), steps - abs(i - pos))
            inten = max(0.0, 1 - dd / 46) ** 2
            if inten > 0.02:
                p1, p2 = path[i], path[i + 1]
                col = tuple(int(c0 + (255 - c0) * inten) for c0 in (232, 40, 56))
                td.line((p1, p2), fill=col + (255,), width=int((2 + 1.8 * inten) * S))
        # brasas
        for e in embers:
            yv = (e["y"] - 74 * S * t * e["c"]) % (74 * S)
            xv = e["x"] + 4 * S * math.sin(2 * math.pi * (t + e["ph"]))
            tw = 0.4 + 0.6 * abs(math.sin(2 * math.pi * (t * 2 + e["ph"])))
            r = e["r"]
            td.ellipse((xv - r, yv - r, xv + r, yv + r), fill=e["col"] + (int(255 * tw),))
        fr = Image.alpha_composite(fr, top)
        out = fr.convert("RGB").resize((SZ, SZ), Image.LANCZOS)
        out.save(os.path.join(tmp, f"f{fi:03d}.png"))
        if fi == 14:
            out.save(os.path.join(OUT, "icon-amsterda-city-96.png"))
            out.resize((384, 384), Image.NEAREST).save(os.path.join(OUT, "icon_pro_preview4x.png"))
    gif = os.path.join(OUT, "icon-amsterda-city-96.gif")
    encode(tmp, gif, FPS, 200, 3)
    shutil.rmtree(tmp)
    print("icon", os.path.getsize(gif) // 1024, "KB")


if WHICH in ("both", "banner"):
    banner()
if WHICH in ("both", "icon"):
    icon()
