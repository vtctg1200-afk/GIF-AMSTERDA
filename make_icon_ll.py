import math, random, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_pro.py")).read().split("# ========================================================== BANNER")[0]
exec(_src)

# ---- TEXTOS (edite aqui) ----
LINE1 = "AMS"
LINE2 = "TERDÃ"
SUB = "CITY"
TILT = 6          # graus (positivo = sobe para a direita)


def icon_ll():
    SZ, S, N, FPS = 96, 4, 48, 25
    W = SZ * S
    rnd = random.Random(9)
    y, x = np.mgrid[0:W, 0:W].astype(np.float32) / W
    d0 = np.sqrt((x - 0.5) ** 2 + (y - 0.42) ** 2)
    g = np.clip(1 - d0 / 0.7, 0, 1) ** 1.5
    base = np.zeros((W, W, 3), np.float32) + np.array([8, 3, 8]) + np.array([50, 6, 16]) * y[..., None]
    base += g[..., None] * np.array([125, 12, 26])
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

    far = sky((52, 8, 20, 255), 5, 14, 6, 11, 0.0, 2, 72)
    near = sky((10, 4, 10, 255), 3, 10, 7, 13, 0.34, 6, 72)
    band = Image.new("RGBA", (W, W), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    bd.rectangle((0, 72 * S, W, W), fill=(6, 3, 7, 255))
    bd.line((0, 72 * S, W, 72 * S), fill=RED + (255,), width=int(1.2 * S))

    # ---------- marca empilhada
    def fit(text, width):
        sz = 10
        while ImageFont.truetype(FONT, sz + 2).getlength(text) < width:
            sz += 2
        return ImageFont.truetype(FONT, sz)

    f2 = fit(LINE2, 66 * S)
    f1 = ImageFont.truetype(FONT, int(f2.size * 0.9))
    x2 = (W - f2.getlength(LINE2)) / 2 - 2 * S
    x1 = (W - f1.getlength(LINE1)) / 2 - 12 * S
    base1, base2 = 40 * S, 65 * S
    outer = Image.new("L", (W, W), 0); mid = Image.new("L", (W, W), 0); fill = Image.new("L", (W, W), 0)
    for lay, s_ in ((outer, int(5.2 * S)), (mid, int(3.0 * S)), (fill, 0)):
        dl = ImageDraw.Draw(lay)
        dl.text((x1, base1), LINE1, font=f1, fill=255, anchor="ls", stroke_width=s_)
        dl.text((x2, base2), LINE2, font=f2, fill=255, anchor="ls", stroke_width=s_)
    grp = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sh.paste(Image.new("RGBA", (W, W), (0, 0, 0, 190)), mask=outer)
    grp.alpha_composite(sh, (int(2 * S), int(3 * S)))
    grp.paste(Image.new("RGBA", (W, W), RED + (255,)), mask=outer)
    grp.paste(Image.new("RGBA", (W, W), (6, 4, 8, 255)), mask=mid)
    bb = fill.getbbox()
    grp.paste(grad_img(W, W, [(0, (255, 255, 255)), (0.55, (255, 244, 246)), (1, (255, 168, 178))], bb[1], bb[3]), mask=fill)
    # coroa sobre o "A"
    a_w = f1.getlength("A")
    gd = ImageDraw.Draw(grp)
    crown_cx = x1 + a_w / 2 + 1 * S
    a_top = base1 + f1.getbbox("A", anchor="ls")[1]
    draw_crown(gd, crown_cx, a_top - 1 * S, 17 * S, 10 * S, k=S)
    cen = (W / 2, 46 * S)
    rot_ = lambda im: im.rotate(TILT, resample=Image.BICUBIC, center=cen)
    grp = rot_(grp); outer_r = rot_(outer); fill_r = rot_(fill)

    glow_mask = outer_r.filter(ImageFilter.GaussianBlur(5 * S))
    glow_col = Image.new("RGBA", (W, W), (255, 36, 56, 255))
    sub_font = ImageFont.truetype(FONT, int(10.5 * S))
    sub, _, sub_fill = text_layers(W, W, SUB, sub_font, W / 2, 82 * S, int(1.6 * S), int(1.0 * S),
                                   stops=[(0, (255, 255, 255)), (1, (255, 178, 186))], tracking=int(2.6 * S))
    sub_w = sum(sub_font.getlength(c) for c in SUB) + 2.6 * S * (len(SUB) - 1)
    lines = Image.new("RGBA", (W, W), (0, 0, 0, 0)); ld = ImageDraw.Draw(lines)
    for sgn in (-1, 1):
        x0 = W / 2 + sgn * (sub_w / 2 + 6 * S)
        for i in range(16):
            ld.line((x0 + sgn * i * 1.6 * S, 82 * S, x0 + sgn * (i + 1) * 1.6 * S, 82 * S), fill=RED + (int(255 * (1 - i / 16)),), width=int(1.4 * S))
    fill_total = np.maximum(np.asarray(fill_r, np.float32), np.asarray(sub_fill, np.float32)) / 255.0
    yy, xx = np.mgrid[0:W, 0:W]

    # trilho da borda
    m, rad = 5 * S, 18 * S
    path = []
    steps = 400
    pw = W - 2 * m
    seg = pw - 2 * rad
    per = 4 * seg + 2 * math.pi * rad
    for i in range(steps):
        s_ = per * i / steps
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

    embers = [dict(x=rnd.uniform(10, 86) * S, y=rnd.uniform(0, 72) * S, r=rnd.uniform(0.6, 1.3) * S, ph=rnd.random(),
                   col=rnd.choice([RED, GOLD, (255, 140, 90)])) for _ in range(12)]
    stars = [(15, 18, 5.0, 0.0), (82, 24, 6.0, 0.4), (14, 58, 4.0, 0.7), (84, 56, 4.5, 0.2)]

    tmp = os.path.join(OUT, "ll_frames"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for fi in range(N):
        t = fi / N
        fr = bg.copy()
        sun = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        sg = grad_img(W, W, [(0, (255, 214, 96)), (0.45, (255, 84, 70)), (1, (210, 14, 60))], 12 * S, 66 * S)
        sm = Image.new("L", (W, W), 0)
        ImageDraw.Draw(sm).ellipse((W / 2 - 28 * S, 12 * S, W / 2 + 28 * S, 68 * S), fill=225)
        sd = ImageDraw.Draw(sm)
        per_ = 7 * S
        for k in range(-1, 9):
            yk = 38 * S + (k + t) * per_
            if yk < 38 * S: continue
            sd.rectangle((0, yk, W, yk + (1 + (yk - 38 * S) / (30 * S) * 3.2) * S), fill=0)
        sun.paste(sg, mask=sm)
        fr.paste(Image.new("RGBA", (W, W), (255, 40, 60, 255)), mask=sm.filter(ImageFilter.GaussianBlur(7 * S)).point(lambda v: int(v * 0.4)))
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
        fr.paste(glow_col, mask=glow_mask.point(lambda v: int(v * pulse * 0.9)))
        # balanço leve da marca
        wob = math.sin(2 * math.pi * t) * 0.8
        gi = grp.rotate(wob, resample=Image.BICUBIC, center=cen)
        fr = Image.alpha_composite(fr, gi)
        fr = Image.alpha_composite(fr, lines)
        fr = Image.alpha_composite(fr, sub)
        xs0 = -0.4 * W + 1.8 * W * t
        bnd = np.clip(1 - np.abs((xx + 0.55 * yy) - xs0) / (0.09 * W), 0, 1) ** 2
        a = (fill_total * bnd * 0.95 * 255).astype(np.uint8)
        fr.paste(Image.new("RGBA", (W, W), (255, 232, 232, 255)), mask=Image.fromarray(a, "L"))
        top = Image.new("RGBA", (W, W), (0, 0, 0, 0)); td = ImageDraw.Draw(top)
        for (sx, sy, sr, ph) in stars:
            tw = 0.5 + 0.5 * math.sin(2 * math.pi * (t + ph))
            td.polygon(star_pts(sx * S, sy * S, sr * S * (0.85 + 0.2 * tw)), fill=GOLD + (255,), outline=(255, 246, 205, 255))
            td.polygon(star_pts(sx * S, sy * S, sr * S * (1.0 + 1.0 * tw), n=4, inner=0.15), fill=(255, 250, 220, int(235 * tw)))
        td.rounded_rectangle((m, m, W - m, W - m), radius=rad, outline=(8, 3, 8, 255), width=int(4.4 * S))
        td.rounded_rectangle((m + 0.8 * S, m + 0.8 * S, W - m - 0.8 * S, W - m - 0.8 * S), radius=rad - 0.8 * S, outline=(150, 14, 28, 255), width=int(2 * S))
        pos = (t * steps) % steps
        for i in range(steps):
            dd = min(abs(i - pos), steps - abs(i - pos))
            inten = max(0.0, 1 - dd / 46) ** 2
            if inten > 0.02:
                col = tuple(int(c0 + (255 - c0) * inten) for c0 in (232, 40, 56))
                td.line((path[i], path[i + 1]), fill=col + (255,), width=int((2 + 1.8 * inten) * S))
        for e in embers:
            yv = (e["y"] - 72 * S * t) % (72 * S)
            xv = e["x"] + 4 * S * math.sin(2 * math.pi * (t + e["ph"]))
            tw = 0.4 + 0.6 * abs(math.sin(2 * math.pi * (t * 2 + e["ph"])))
            r = e["r"]
            td.ellipse((xv - r, yv - r, xv + r, yv + r), fill=e["col"] + (int(255 * tw),))
        fr = Image.alpha_composite(fr, top)
        out = fr.convert("RGB").resize((SZ, SZ), Image.LANCZOS)
        out.save(os.path.join(tmp, f"f{fi:03d}.png"))
        if fi == 14:
            out.save(os.path.join(OUT, "icon-amsterda-ll-96.png"))
            out.resize((384, 384), Image.NEAREST).save(os.path.join(OUT, "icon_ll_preview4x.png"))
    gif = os.path.join(OUT, "icon-amsterda-ll-96.gif")
    encode(tmp, gif, FPS, 200, 3)
    shutil.rmtree(tmp)
    print("icon-ll", os.path.getsize(gif) // 1024, "KB")


icon_ll()
