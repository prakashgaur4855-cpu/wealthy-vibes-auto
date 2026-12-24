"""Manga-style Short renderer. Usage: python3 growth/render.py A|B|sheet-A|sheet-B"""
import math, random, subprocess, sys, wave, os, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 30
PAPER, INK, GOLD, RED = (244, 238, 224), (16, 14, 18), (232, 170, 38), (205, 40, 40)
FONT = subprocess.check_output(["fc-match", "-f", "%{file}", "Inter Display:weight=black"]).decode()
rng = random.Random(7)


def font(size):
    return ImageFont.truetype(FONT, size)


# ---------- ink tools ----------
def spline(pts, n=24):
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def brush(d, pts, w, col=INK, taper=True):
    s = spline(pts)
    n = len(s)
    for i in range(n):
        t = i / max(1, n - 1)
        r = w / 2 * ((0.25 + 0.75 * math.sin(math.pi * t) ** 0.6) if taper else 1) * rng.uniform(0.93, 1.07)
        x, y = s[i]
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        if i:
            d.line((s[i - 1], s[i]), fill=col, width=max(1, int(r * 1.7)))


def fill(d, pts, col):
    d.polygon(spline(pts, 12), fill=col)


def tone(img, mask_fn, gap=16, col=INK):
    """screentone dots; mask_fn(x,y) -> 0..1 dot size"""
    d = ImageDraw.Draw(img)
    for row, y in enumerate(range(0, H, gap)):
        for x in range((gap // 2) * (row % 2), W, gap):
            v = mask_fn(x, y)
            if v > 0.05:
                r = gap * 0.42 * min(1, v)
                d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def hatch(d, box, n, length, angle, w=3, col=INK):
    x0, y0, x1, y1 = box
    dx, dy = math.cos(angle) * length / 2, math.sin(angle) * length / 2
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        brush(d, [(x - dx, y - dy), (x + dx, y + dy)], w * rng.uniform(.6, 1.3), col)


def speed_lines(d, cx, cy, inner, col=INK, n=170):
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r0 = inner * rng.uniform(1, 1.5)
        w = rng.uniform(.002, .009)
        far = 2400
        d.polygon([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                   (cx + math.cos(a - w) * far, cy + math.sin(a - w) * far),
                   (cx + math.cos(a + w) * far, cy + math.sin(a + w) * far)], fill=col)


def paper(col=PAPER):
    img = Image.new("RGB", (W, H), col)
    return img, ImageDraw.Draw(img)


# ---------- drawings ----------
def eye(d, cx, cy, s, mirror, iris_col, worried=True):
    m = -1 if mirror else 1
    P = lambda x, y: (cx + m * x * s, cy + y * s)
    top = [P(-170, 10), P(-90, -62), P(20, -78), P(110, -48), P(165, 8)]
    bot = [P(-150, 36), P(-60, 76), P(50, 78), P(140, 36)]
    fill(d, top + bot[::-1], (255, 255, 255))
    r = 66 * s
    d.ellipse((cx - r, cy - r + 4 * s, cx + r, cy + r + 4 * s), fill=iris_col, outline=INK, width=int(9 * s))
    for k in range(60):
        a = k / 60 * 2 * math.pi
        d.line((cx + math.cos(a) * r * .45, cy + math.sin(a) * r * .45 + 4 * s,
                cx + math.cos(a) * r * .9, cy + math.sin(a) * r * .9 + 4 * s), fill=INK, width=max(1, int(3 * s)))
    d.ellipse((cx - 30 * s, cy - 26 * s, cx + 30 * s, cy + 34 * s), fill=INK)
    d.ellipse((cx - 36 * s, cy - 40 * s, cx - 4 * s, cy - 8 * s), fill=(255, 255, 255))
    d.ellipse((cx + 14 * s, cy + 22 * s, cx + 30 * s, cy + 38 * s), fill=(255, 255, 255))
    fill(d, [P(-175, 8), P(-90, -70), P(20, -90), P(112, -56), P(188, -6), P(112, -40), P(20, -66), P(-88, -48)], INK)
    for x, y in [(120, -52), (148, -30), (170, -8)]:
        brush(d, [P(x, y), P(x + 36, y - 22)], 10 * s)
    brush(d, bot, 9 * s)
    brush(d, [P(-130, -105), P(0, -132), P(125, -92)], 7 * s)  # lid crease
    lift = -60 if worried else 0
    brush(d, [P(-175, -175 + lift), P(-20, -215), P(175, -165)], 30 * s)


def face(mood="worried", iris=GOLD, dark=False):
    img, d = paper((28, 26, 36) if dark else PAPER)
    if dark:
        for r in range(620, 100, -30):
            v = 1 - r / 640
            d.ellipse((540 - r, 1150 - r * 1.1, 540 + r, 1150 + r * 1.1),
                      fill=tuple(int(a + (b - a) * min(1, v * 1.5)) for a, b in zip((28, 26, 36), (214, 226, 238))))
    skin = (248, 232, 214) if not dark else (212, 210, 216)
    fill(d, [(150, 420), (540, 300), (930, 420), (950, 900), (820, 1230), (540, 1420), (260, 1230), (130, 900)], skin)
    brush(d, [(150, 760), (170, 1020), (290, 1260), (540, 1420), (790, 1260), (910, 1020), (930, 760)], 14)
    eye(d, 335, 800, 1.0, True, iris, mood == "worried")
    eye(d, 745, 800, 1.0, False, iris, mood == "worried")
    brush(d, [(548, 880), (566, 1010), (522, 1028)], 9)
    if mood == "worried":
        brush(d, [(450, 1170), (540, 1145), (630, 1172)], 12)
    else:
        brush(d, [(430, 1140), (540, 1190), (650, 1138)], 13)
    hatch(d, (210, 960, 360, 1030), 16, 70, -1.1, 4)
    hatch(d, (720, 960, 870, 1030), 16, 70, -1.1, 4)
    # hair
    fill(d, [(90, 1500), (60, 700), (170, 300), (540, 130), (910, 300), (1020, 700), (990, 1500), (900, 1100), (930, 620),
             (850, 520), (760, 650), (720, 470), (610, 590), (540, 430), (470, 620), (380, 470), (300, 660), (220, 540), (150, 640), (180, 1100)], INK)
    for _ in range(70):
        x = rng.uniform(170, 910)
        brush(d, [(x, rng.uniform(230, 330)), (x + rng.uniform(-60, 60), rng.uniform(420, 540))], rng.uniform(2, 6), (250, 246, 236))
    for side in (60, 900):
        for _ in range(16):
            x = side + rng.uniform(0, 110)
            brush(d, [(x, 620), (x + rng.uniform(-30, 30), 1100), (x + rng.uniform(-60, 60), rng.uniform(1400, 1650))], rng.uniform(5, 16))
    tone(img, lambda x, y: max(0, (y - 1500) / 420) * .8, 18)
    return img


def card():
    img, d = paper()
    speed_lines(d, 540, 800, 500)
    c = Image.new("RGBA", (760, 470), (0, 0, 0, 0))
    e = ImageDraw.Draw(c)
    e.rounded_rectangle((8, 8, 752, 462), 44, fill=(60, 58, 70), outline=INK, width=16)
    e.rectangle((8, 80, 752, 180), fill=INK)
    e.rounded_rectangle((70, 230, 190, 320), 16, fill=GOLD, outline=INK, width=8)
    for i in range(4):
        e.rounded_rectangle((70 + i * 160, 370, 190 + i * 160, 400), 10, fill=PAPER)
    img.paste(c.rotate(9, expand=True, resample=Image.BICUBIC), (140, 470), c.rotate(9, expand=True, resample=Image.BICUBIC))
    # hand
    fill(d, [(180, 1500), (260, 1120), (330, 950), (430, 930), (470, 1010), (600, 990), (640, 1100), (560, 1220), (520, 1500)], (248, 232, 214))
    brush(d, [(180, 1500), (260, 1120), (330, 950), (430, 930), (470, 1010), (600, 990), (640, 1100), (560, 1220), (520, 1500)], 14)
    for y in (1030, 1105):
        brush(d, [(430, y), (540, y + 14), (615, y + 4)], 8)
    st = Image.new("RGBA", (800, 200), (0, 0, 0, 0))
    e = ImageDraw.Draw(st)
    e.rectangle((10, 10, 790, 190), outline=RED, width=16)
    e.text((400, 100), "DECLINED", font=font(116), fill=RED, anchor="mm")
    st = st.rotate(-12, expand=True, resample=Image.BICUBIC)
    img.paste(st, (150, 330), st)
    return img


def door(opened):
    img, d = paper((30, 27, 34) if not opened else PAPER)
    if opened:
        speed_lines(d, 540, 800, 420, GOLD, 110)
        d.rectangle((270, 330, 810, 1380), fill=(255, 224, 140), outline=INK, width=22)
        fill(d, [(270, 330), (110, 250), (110, 1500), (270, 1380)], (92, 66, 50))
        brush(d, [(270, 330), (110, 250), (110, 1500), (270, 1380)], 18, taper=False)
    else:
        d.rectangle((270, 330, 810, 1380), fill=(104, 96, 100), outline=INK, width=26)
        for box in ((340, 420, 740, 780), (340, 870, 740, 1280)):
            d.rectangle(box, outline=INK, width=14)
            hatch(d, box, 80, 90, 1.1, 4)
        d.ellipse((690, 810, 760, 880), fill=GOLD, outline=INK, width=10)
    # person, seen from behind
    d.ellipse((470, 940, 610, 1090), fill=INK)
    fill(d, [(540, 1070), (650, 1130), (670, 1340), (630, 1350), (610, 1220), (615, 1560), (560, 1560), (540, 1380),
             (520, 1560), (465, 1560), (470, 1220), (450, 1350), (410, 1340), (430, 1130)], INK)
    hatch(d, (80, 1520, 1000, 1700), 130, 130, 0.03, 5, INK if opened else (120, 112, 120))
    return img


def question():
    img, d = paper()
    speed_lines(d, 540, 820, 520)
    brush(d, [(330, 620), (400, 420), (580, 370), (740, 470), (750, 650), (620, 790), (540, 900), (535, 1020)], 112, INK, False)
    d.ellipse((470, 1140, 610, 1280), fill=INK)
    brush(d, [(345, 610), (415, 440), (580, 395), (720, 480), (728, 645), (610, 772), (522, 890), (515, 1010)], 34, GOLD, False)
    d.ellipse((494, 1164, 576, 1246), fill=GOLD)
    return img


def neighbour():
    img, d = paper()
    tone(img, lambda x, y: .35 if y < 700 else 0, 18)
    # house
    fill_pts = [(140, 700), (400, 470), (660, 700)]
    d.polygon(fill_pts, fill=INK)
    d.rectangle((190, 690, 610, 1120), fill=(255, 255, 255), outline=INK, width=16)
    for box in ((250, 760, 360, 870), (440, 760, 550, 870)):
        d.rectangle(box, fill=GOLD, outline=INK, width=10)
    d.rectangle((345, 940, 455, 1120), fill=INK)
    # car
    fill(d, [(380, 1180), (470, 1180), (560, 1040), (800, 1030), (890, 1170), (990, 1200), (990, 1320), (600, 1330), (380, 1310)], (70, 68, 82))
    brush(d, [(380, 1190), (470, 1180), (560, 1040), (800, 1030), (890, 1170), (990, 1200), (990, 1320), (380, 1310), (380, 1190)], 16, INK, False)
    d.polygon([(585, 1070), (690, 1068), (690, 1170), (520, 1175)], fill=PAPER, outline=INK)
    d.polygon([(720, 1068), (790, 1066), (855, 1165), (720, 1170)], fill=PAPER, outline=INK)
    for x in (500, 860):
        d.ellipse((x - 85, 1250, x + 85, 1420), fill=INK)
        d.ellipse((x - 34, 1301, x + 34, 1369), fill=PAPER)
    for _ in range(14):
        x, y = rng.uniform(80, 1000), rng.uniform(250, 1000)
        brush(d, [(x - 26, y), (x + 26, y)], 9, GOLD)
        brush(d, [(x, y - 26), (x, y + 26)], 9, GOLD)
    hatch(d, (80, 1430, 1000, 1560), 110, 150, 0.02, 5)
    return img


def magnifier():
    img = neighbour().filter(ImageFilter.GaussianBlur(5))
    d = ImageDraw.Draw(img)
    cx, cy, r = 540, 760, 330
    big = neighbour().crop((250, 620, 650, 1020)).resize((2 * r, 2 * r))
    m = Image.new("L", big.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
    img.paste(big, (cx - r, cy - r), m)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=36)
    d.ellipse((cx - r - 30, cy - r - 30, cx + r + 30, cy + r + 30), outline=GOLD, width=16)
    brush(d, [(cx + 240, cy + 250), (cx + 430, cy + 560)], 90, INK, False)
    return img


def stairs():
    img, d = paper()
    speed_lines(d, 860, 420, 260, GOLD, 90)
    d.ellipse((730, 290, 990, 550), fill=GOLD, outline=INK, width=14)
    for i in range(6):
        x, y = 90 + i * 150, 1460 - i * 140
        d.rectangle((x, y, x + 150, 1560), fill=(58, 54, 68), outline=INK, width=12)
        d.rectangle((x, y, x + 150, y + 26), fill=GOLD, outline=INK, width=8)
        hatch(d, (x + 15, y + 60, x + 135, 1540), 8 + i * 3, 60, -1.0, 3)
    # climber on step 3
    ox, oy = 470, 1180
    d.ellipse((ox - 45, oy - 350, ox + 55, oy - 250), fill=INK)
    brush(d, [(ox, oy - 255), (ox - 25, oy - 130)], 72, INK, False)
    brush(d, [(ox - 25, oy - 130), (ox - 85, oy - 60), (ox - 110, oy)], 42, INK, False)
    brush(d, [(ox - 25, oy - 130), (ox + 70, oy - 150), (ox + 70, oy - 40)], 42, INK, False)
    brush(d, [(ox, oy - 230), (ox + 80, oy - 195), (ox + 120, oy - 240)], 26, INK, False)
    brush(d, [(ox - 5, oy - 230), (ox - 85, oy - 180), (ox - 90, oy - 110)], 26, INK, False)
    return img


def up(img, dy):
    """shift art above the caption box"""
    out = Image.new("RGB", (W, H), img.getpixel((5, H - 5)))
    out.paste(img, (0, -dy))
    return out


# (start second, caption, keyword set, scene builder, zoom start, zoom end)
VIDEOS = {
    "A": [
        (0.0, "Do you say this every day?", {"every", "day?"}, lambda: face("worried"), 1.14, 1.04),
        (2.6, "\"I can't afford it.\"", {"can't", "afford"}, card, 1.02, 1.13),
        (7.4, "Your mind hears that and stops looking.", {"stops", "looking."}, lambda: up(door(False), 300), 1.03, 1.12),
        (12.4, "Try this instead:", {"instead:"}, question, 1.15, 1.02),
        (14.8, "\"How could I make room for this?\"", {"How", "could"}, lambda: up(door(True), 300), 1.02, 1.14),
        (20.4, "A closed sentence ends the search.", {"closed", "ends"}, lambda: up(door(False), 300), 1.12, 1.03),
        (23.2, "A question starts it.", {"question", "starts"}, lambda: up(stairs(), 250), 1.02, 1.12),
        (26.2, "Follow and share this with someone who needs it.", {"Follow", "share"}, lambda: face("calm"), 1.04, 1.12),
        (29.6, "So next time, what will you say?", {"what", "you"}, lambda: face("worried"), 1.04, 1.14),
    ],
    "B": [
        (0.0, "Their win just ruined your night?", {"ruined", "night?"}, lambda: face("worried", (120, 160, 210), True), 1.14, 1.04),
        (3.0, "New car. New house. And you feel behind.", {"behind."}, lambda: up(neighbour(), 300), 1.02, 1.13),
        (8.4, "But look again.", {"look", "again."}, lambda: up(magnifier(), 100), 1.0, 1.14),
        (11.6, "It is not proof you lost.", {"not", "lost."}, lambda: up(door(False), 300), 1.04, 1.11),
        (15.0, "It is proof it can be done.", {"can", "done."}, lambda: up(door(True), 300), 1.02, 1.14),
        (19.4, "So say: If it's possible for them, I can learn how.", {"possible", "learn"}, lambda: up(stairs(), 250), 1.02, 1.13),
        (25.4, "Follow for more, and share it with a friend.", {"Follow", "share"}, lambda: face("calm"), 1.04, 1.11),
        (29.4, "Because their win...", {"win..."}, lambda: face("worried", (120, 160, 210), True), 1.04, 1.14),
    ],
}
DUR = {"A": 32.4, "B": 32.0}


def layout(words, f, maxw=900):
    lines, cur = [], []
    for w in words:
        if cur and f.getlength(" ".join(cur + [w])) > maxw:
            lines.append(cur)
            cur = []
        cur.append(w)
    return lines + [cur]


def caption(img, text, keys, t, span, hook=False):
    d = ImageDraw.Draw(img)
    words = text.split()
    f = font(88)
    lines = layout(words, f)
    y = 1390 - len(lines) * 55
    shown = len(words) if hook else 1 + int(t / max(.18, min(.36, span * .6 / len(words))))
    d.rounded_rectangle((50, y - 75, 1030, y + len(lines) * 112 - 30), 36, fill=INK, outline=GOLD, width=7)
    i = 0
    for ln in lines:
        x = 540 - f.getlength(" ".join(ln)) / 2
        for w in ln:
            if i < shown:
                col = (255, 196, 40) if w.strip('"') in keys else (255, 255, 255)
                lift = -12 if i == shown - 1 else 0
                d.text((x, y + lift), w, font=f, fill=col, anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0))
            x += f.getlength(w + " ")
            i += 1
        y += 112
    d.text((540, 150), "WEALTHY VIBES", font=font(36), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=INK)


def frame_at(scenes, imgs, dur, t):
    i = max(k for k, s in enumerate(scenes) if s[0] <= t + 1e-6)
    s, text, keys, _, z0, z1 = scenes[i]
    end = scenes[i + 1][0] if i + 1 < len(scenes) else dur
    u = (t - s) / (end - s)
    z = z0 + (z1 - z0) * u
    if t - s < .2:
        z += .07 * (1 - (t - s) / .2)  # punch in on each cut
    cw, ch = W / z, H / z
    shake = 7 * math.sin(t * 60) if (t - s) < .25 else 0
    x = min(max(0, (W - cw) / 2 + shake), W - cw)
    y = min(max(0, (H - ch) * .45), H - ch)
    out = imgs[i].resize((W, H), Image.BILINEAR, box=(x, y, x + cw, y + ch))
    caption(out, text, keys, t - s, end - s, hook=i == 0)
    return out


def music(path, dur, key, cuts):
    sr = 44100
    n = int(dur * sr)
    out = np.zeros(n)
    prog = {"A": [[57, 60, 64, 71], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 69]],
            "B": [[50, 57, 60, 65], [46, 53, 57, 62], [53, 57, 60, 67], [48, 55, 58, 64]]}[key]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def add(start, sig):
        a = int(start * sr)
        b = min(n, a + len(sig))
        if b > a:
            out[a:b] += sig[:b - a]

    bar = 3.2
    for k in range(int(dur / bar) + 1):
        ch = prog[k % 4]
        t = np.arange(int(bar * sr * 1.15)) / sr
        env = np.minimum(1, t / .6) * np.minimum(1, (t[-1] - t) / .6)
        add(k * bar, sum(np.sin(2 * np.pi * hz(m) * t) for m in ch) * env * .045)
        add(k * bar, np.sin(2 * np.pi * hz(ch[0] - 12) * t) * env * .09)
        for j, idx in enumerate([0, 2, 1, 3, 2, 1, 3, 2]):
            p = np.arange(int(1.1 * sr)) / sr
            f = hz(ch[idx] + 12)
            add(k * bar + j * .4, (np.sin(2 * np.pi * f * p) + .3 * np.sin(4 * np.pi * f * p)) * np.exp(-p * 4.5) * np.minimum(1, p / .008) * .13)
    noise = np.random.default_rng(3).standard_normal(int(.35 * sr))
    noise = np.convolve(noise, np.ones(14) / 14, "same")
    whoosh = noise * np.sin(np.linspace(0, np.pi, len(noise))) ** 3 * .22
    for c in cuts[1:]:
        add(c - .17, whoosh)
    out *= np.minimum(1, np.arange(n) / (.05 * sr)) * np.minimum(1, (n - np.arange(n)) / (.15 * sr))
    out = out / np.abs(out).max() * .7
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


def main(arg):
    key = arg[-1]
    scenes, dur = VIDEOS[key], DUR[key]
    imgs = [s[3]() for s in scenes]
    here = os.path.dirname(os.path.abspath(__file__))
    if arg.startswith("sheet"):
        sheet = Image.new("RGB", (270 * len(scenes), 480))
        for i, s in enumerate(scenes):
            end = scenes[i + 1][0] if i + 1 < len(scenes) else dur
            sheet.paste(frame_at(scenes, imgs, dur, end - .1).resize((270, 480)), (270 * i, 0))
        p = os.path.join(tempfile.gettempdir(), f"sheet-{key}.png")
        sheet.save(p)
        print(p)
        return
    os.makedirs(os.path.join(here, "videos"), exist_ok=True)
    wav = os.path.join(tempfile.gettempdir(), f"{key}.wav")
    music(wav, dur, key, [s[0] for s in scenes])
    out = os.path.join(here, "videos", f"2026-12-24-{key}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "24",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                         stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(frame_at(scenes, imgs, dur, i / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
