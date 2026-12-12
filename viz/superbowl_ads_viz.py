"""Super Bowl ad allocation: an animated raylib (pyray) visualization.

Six scenes, driven by viz_data.json (made by build_viz_data.py from the project's
own allocators, scenario model and exact optimum):

  1. The price of 30 seconds   : how Super Bowl ad prices grew, and what one spot costs per second
  2. On air                    : a TV playing a 30-second ad while the bill runs beside it
  3. Same ad, wrong break      : the same ad in a packed close-game break vs an emptying blowout break
  4. Not every break is equal  : audience in each commercial break across the game
  5. Naive vs optimized        : spots dropping into breaks, greedy (or CP-SAT) vs the exact optimum
  6. Money left on the table   : the revenue gap in every scenario

Controls
  Right / Left (or N / P)  next / previous scene
  1 / 2 / 3                close game / blowout / scenario found by search
  C                        compare the optimum against greedy or CP-SAT
  Space                    pause / resume        R   replay the scene
  F                        toggle fullscreen     Mouse over a spot (scene 5) for details
"""
import json, math, os, sys

import pyray as rl

W, H = 1280, 720
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "viz_data.json")))

# Reported average price of a 30-second Super Bowl spot, $M (Ad Age / Statista, as reported in the press).
PRICE_HISTORY = [(1967, 0.04), (1975, 0.11), (1985, 0.53), (1995, 1.15), (2000, 2.1), (2005, 2.4),
                 (2010, 2.95), (2015, 4.5), (2020, 5.6), (2023, 7.0), (2025, 8.0), (2026, 8.0)]

# ---------- colours ----------
BG = (12, 17, 29, 255)
PANEL = (24, 31, 48, 255)
GRID = (48, 58, 82, 255)
TEXT = (232, 236, 244, 255)
MUTED = (140, 152, 176, 255)
GOLD = (245, 196, 66, 255)
GREEN = (72, 199, 116, 255)
RED = (235, 87, 87, 255)
BLUE = (88, 154, 255, 255)
CAT_COLORS = {
    "auto": (88, 154, 255, 255), "beer": (245, 196, 66, 255), "soda": (235, 87, 87, 255),
    "tech": (171, 120, 255, 255), "insurance": (72, 199, 190, 255), "streaming": (255, 140, 66, 255),
    "snacks": (240, 110, 180, 255), "telecom": (140, 200, 90, 255),
}

FONT = None


def load_font():
    candidates = [
        "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            f = rl.load_font_ex(path, 96, None, 0)
            rl.set_texture_filter(f.texture, rl.TextureFilter.TEXTURE_FILTER_BILINEAR)
            return f, True
    return rl.get_font_default(), False


def text(s, x, y, size=20, color=TEXT, align="left"):
    m = rl.measure_text_ex(FONT, s, size, 0)
    if align == "center":
        x -= m.x / 2
    elif align == "right":
        x -= m.x
    rl.draw_text_ex(FONT, s, rl.Vector2(x, y), size, 0, color)
    return m.x


def fade(c, a):
    return (c[0], c[1], c[2], int(max(0, min(1, a)) * c[3]))


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def money(m, decimals=1):
    return f"${m:,.{decimals}f}M"


def rect(x, y, w, h, color, round_=0.0):
    if round_ > 0:
        rl.draw_rectangle_rounded(rl.Rectangle(x, y, w, h), round_, 6, color)
    else:
        rl.draw_rectangle_rec(rl.Rectangle(x, y, w, h), color)


def header(title, subtitle, t):
    a = ease(t * 2)
    text(title, 48, 28 - 10 * (1 - a), 40, fade(TEXT, a))
    text(subtitle, 48, 76, 20, fade(MUTED, a))


# ---------- scene 1: the price of 30 seconds ----------
def scene_price(t, sc):
    header("The price of 30 seconds", "Average cost of a 30-second Super Bowl ad, $ millions (reported averages)", t)
    x0, y0, cw, ch = 70, 150, 640, 470
    top = 9.0
    for v in range(0, 10, 2):
        y = y0 + ch - v / top * ch
        rl.draw_line(x0, int(y), x0 + cw, int(y), GRID)
        text(f"${v}M", x0 - 8, y - 10, 16, MUTED, "right")
    n = len(PRICE_HISTORY)
    bw = cw / n
    for i, (year, price) in enumerate(PRICE_HISTORY):
        k = ease((t - 0.4 - i * 0.18) / 0.6)
        if k <= 0:
            continue
        h = price / top * ch * k
        col = GOLD if year >= 2025 else BLUE
        rect(x0 + i * bw + 6, y0 + ch - h, bw - 12, h, col, 0.15)
        text(str(year), x0 + i * bw + bw / 2, y0 + ch + 8, 15, MUTED, "center")
        label = f"${price * 1000:,.0f}K" if price < 1 else f"${price:g}M"
        text(label, x0 + i * bw + bw / 2, y0 + ch - h - 22, 15, fade(TEXT, k), "center")

    # right panel: a stopwatch running through one 30-second spot, money draining
    t2 = t - 0.4 - n * 0.18
    if t2 <= 0:
        return
    a = ease(t2)
    px, py = 760, 150
    rect(px, py, 470, 470, fade(PANEL, a), 0.06)
    price = sum(DATA["price30"]) / 2
    text("One 30-second spot", px + 235, py + 22, 24, fade(TEXT, a), "center")
    secs = min(30.0, max(0.0, (t2 - 0.5) * 6))          # 30 s of airtime played at 6x speed
    cx, cy, r = px + 235, py + 210, 120
    rl.draw_circle(int(cx), int(cy), r, fade(GRID, a))
    rl.draw_circle_sector(rl.Vector2(cx, cy), r, -90, -90 + 360 * secs / 30, 64, fade(GOLD, a))
    rl.draw_circle(int(cx), int(cy), r - 18, fade(PANEL, a))
    text(f"{secs:4.1f}s", cx, cy - 34, 48, fade(TEXT, a), "center")
    text("of airtime", cx, cy + 18, 18, fade(MUTED, a), "center")
    spent = price * 1e6 * secs / 30
    text(f"${spent:,.0f}", cx, py + 350, 40, fade(GOLD, a), "center")
    per_sec = price * 1e6 / 30
    viewers = sum(p["audience"] for p in sc["pods"]) / len(sc["pods"])
    cpm = price * 1e6 / (viewers * 1e6) * 1000
    text(f"${per_sec:,.0f} every second", cx, py + 400, 20, fade(TEXT, a), "center")
    text(f"~{viewers:.0f}M viewers per break  ->  ${cpm:.0f} per 1,000 viewers", cx, py + 430, 17,
         fade(MUTED, a), "center")



# ---------- scene 2: on air (a TV playing an ad, the bill running beside it) ----------
AD_LEN = 30.0
MEDIAN_HOUSEHOLD_INCOME = 80_610      # US Census, 2023


def draw_car(x, y, t, body=(235, 87, 87, 255)):
    rect(x, y - 26, 150, 30, body, 0.5)                 # body
    rect(x + 30, y - 50, 80, 30, body, 0.6)             # cabin
    rect(x + 40, y - 45, 28, 20, (160, 210, 255, 255), 0.4)
    rect(x + 74, y - 45, 28, 20, (160, 210, 255, 255), 0.4)
    rect(x + 140, y - 20, 12, 8, (255, 240, 180, 255), 0.5)   # headlight
    for wx in (x + 32, x + 118):
        rl.draw_circle(int(wx), int(y + 4), 16, (20, 20, 24, 255))
        rl.draw_circle(int(wx), int(y + 4), 7, (150, 150, 160, 255))
        ang = -t * 14
        rl.draw_line_ex(rl.Vector2(wx, y + 4), rl.Vector2(wx + 13 * math.cos(ang), y + 4 + 13 * math.sin(ang)),
                        3, (90, 90, 100, 255))


def ad_frame(t, x, y, w, h):
    """An original 30-second car ad for a made-up brand, 'NOVA', drawn in three shots."""
    if t < 12:                                           # shot 1: sunset drive through the hills
        rl.draw_rectangle_gradient_v(int(x), int(y), int(w), int(h), (255, 140, 90, 255), (110, 50, 120, 255))
        rl.draw_circle(int(x + w * 0.72), int(y + h * 0.42), 46, (255, 214, 120, 255))
        for layer, (col, speed, amp) in enumerate((((90, 40, 100, 255), 20, 40), ((60, 28, 80, 255), 60, 55))):
            for i in range(-1, 9):
                cx = x + ((i * 120 - t * speed) % (w + 240)) - 120
                rl.draw_circle(int(cx), int(y + h * 0.78), amp + 20 * ((i * 37) % 3), col)
        rect(x, y + h * 0.78, w, h * 0.22, (40, 40, 48, 255))
        for i in range(12):
            lx = x + ((i * 90 - t * 300) % (w + 90)) - 90
            rect(lx, y + h * 0.88, 50, 6, (245, 196, 66, 255))
        draw_car(x + w * 0.3 + 20 * math.sin(t * 1.3), y + h * 0.85, t)
        if t > 3:
            text("Some roads are worth the drive.", x + 24, y + 22, 24, fade(TEXT, ease((t - 3) / 1.5)))
    elif t < 22:                                         # shot 2: night city
        tt = t - 12
        rl.draw_rectangle_gradient_v(int(x), int(y), int(w), int(h), (10, 14, 40, 255), (40, 30, 80, 255))
        for i in range(30):                              # stars
            sx, sy = x + (i * 137) % w, y + (i * 59) % (h * 0.4)
            rl.draw_circle(int(sx), int(sy), 1.5, fade(TEXT, 0.5 + 0.5 * math.sin(tt * 3 + i)))
        for i in range(14):
            bw = 60 + (i * 23) % 50
            bh = 90 + (i * 71) % 140
            bx = x + ((i * 75 - tt * 90) % (w + 150)) - 150
            by = y + h * 0.8 - bh
            rect(bx, by, bw, bh, (22, 26, 52, 255))
            for wy in range(int(by + 10), int(y + h * 0.8 - 10), 18):
                for wx in range(int(bx + 8), int(bx + bw - 12), 16):
                    if (wx * 7 + wy * 13 + i) % 5 < 2:
                        rect(wx, wy, 8, 9, (255, 214, 120, 255))
        rect(x, y + h * 0.8, w, h * 0.2, (25, 25, 32, 255))
        cx = x + w * 0.35
        rl.draw_triangle(rl.Vector2(cx + 150, y + h * 0.85 - 18), rl.Vector2(cx + 420, y + h * 0.95),
                         rl.Vector2(cx + 420, y + h * 0.72), (255, 240, 180, 60))
        draw_car(cx, y + h * 0.88, t, (88, 154, 255, 255))
        if tt > 1.5:
            text("Electric. Quiet. Unstoppable.", x + 24, y + 22, 24, fade(TEXT, ease((tt - 1.5) / 1.5)))
    else:                                                # shot 3: logo card
        tt = t - 22
        rect(x, y, w, h, (8, 10, 20, 255))
        for i in range(40):                              # sparkles flying outward
            ang = i * 2.4
            r = (tt * 120 + i * 17) % (w * 0.6)
            rl.draw_circle(int(x + w / 2 + r * math.cos(ang)), int(y + h / 2 + r * math.sin(ang) * 0.6), 2,
                           fade(GOLD, 1 - r / (w * 0.6)))
        k = ease(tt / 1.2)
        size = 40 + 60 * k
        text("NOVA", x + w / 2, y + h / 2 - size / 2 - 20, size, fade(TEXT, k), "center")
        if tt > 1.2:
            text("Built for game day.", x + w / 2, y + h / 2 + 50, 26, fade(GOLD, ease(tt - 1.2)), "center")
    # quick fade to black between shots
    for cut in (12, 22):
        d = abs(t - cut)
        if d < 0.35:
            rect(x, y, w, h, fade((0, 0, 0, 255), 1 - d / 0.35))


def scene_onair(t, sc):
    header("On air: watch the money go",
           "A 30-second spot playing in real time, with what the advertiser is paying beside it", t)
    ad_t = min(AD_LEN, max(0.0, t - 1.0))              # the ad starts 1 s into the scene
    price = sum(DATA["price30"]) / 2 * 1e6
    viewers = max(p["audience"] for p in sc["pods"]) * 1e6
    # the TV
    tx, ty, tw, th = 50, 130, 680, 420
    rect(tx + tw / 2 - 90, ty + th + 4, 180, 14, (60, 64, 76, 255), 0.5)    # stand
    rect(tx + tw / 2 - 18, ty + th - 6, 36, 14, (60, 64, 76, 255))
    rect(tx, ty, tw, th, (30, 32, 40, 255), 0.04)                           # bezel
    sx, sy, sw, sh = tx + 16, ty + 16, tw - 32, th - 32
    rl.begin_scissor_mode(int(sx), int(sy), int(sw), int(sh))
    if t < 1.0:
        rect(sx, sy, sw, sh, (0, 0, 0, 255))
        text("Commercial break", sx + sw / 2, sy + sh / 2 - 14, 26, fade(MUTED, t), "center")
    else:
        ad_frame(ad_t, sx, sy, sw, sh)
    # broadcast overlays: score bug, ad timer, progress bar
    m = sc["margins"]
    rect(sx + 12, sy + sh - 44, 190, 30, (5, 8, 15, 200), 0.3)
    text(f"Q4  HOME {14 + round(m[3])} - AWAY 14", sx + 22, sy + sh - 39, 17, TEXT)
    left = AD_LEN - ad_t
    rect(sx + sw - 92, sy + 12, 80, 28, (5, 8, 15, 200), 0.3)
    text(f"AD 0:{int(math.ceil(left)):02d}", sx + sw - 52, sy + 16, 17, GOLD, "center")
    rect(sx, sy + sh - 6, sw * ad_t / AD_LEN, 6, GOLD)
    rl.end_scissor_mode()
    rl.draw_circle(int(tx + tw - 26), int(ty + th - 8), 3, GREEN if t >= 1 else RED)   # power light

    # the bill
    px, py, pw, ph = 760, 130, 470, 470
    rect(px, py, pw, ph, PANEL, 0.05)
    spent = price * ad_t / AD_LEN
    text("Paid so far", px + 24, py + 20, 20, MUTED)
    text(f"${spent:,.0f}", px + 24, py + 46, 52, GOLD)
    rect(px + 24, py + 112, pw - 48, 10, GRID, 0.5)
    rect(px + 24, py + 112, (pw - 48) * ad_t / AD_LEN, 10, GOLD, 0.5)
    text(f"{ad_t:4.1f} of {AD_LEN:.0f} seconds", px + 24, py + 128, 16, MUTED)
    text(f"of {money(price / 1e6)}", px + pw - 24, py + 128, 16, MUTED, "right")
    rows = [
        ("Cost per second", f"${price / AD_LEN:,.0f}"),
        ("Viewers watching", f"{viewers / 1e6:,.0f} million"),
        ("Cost per viewer", f"{price / viewers * 100:.1f} cents"),
        ("Each second costs", f"{price / AD_LEN / MEDIAN_HOUSEHOLD_INCOME:.1f} years of a"),
        ("", "US median household income"),
    ]
    for i, (k, v) in enumerate(rows):
        yy = py + 176 + i * 40
        if k:
            rl.draw_line(px + 24, int(yy - 8), px + pw - 24, int(yy - 8), GRID)
        text(k, px + 24, yy, 19, MUTED)
        text(v, px + pw - 24, yy, 19, TEXT, "right")
    # falling money: one bill per $250K spent
    n_bills = int(spent / 250_000)
    for i in range(n_bills):
        bx = px + 24 + (i * 47) % (pw - 80)
        by = py + ph - 26 - (i // ((pw - 80) // 47 + 1)) * 14
        age = ad_t - (i + 1) * 250_000 / price * AD_LEN
        drop = ease(age / 0.4)
        rect(bx, lerp(py + 250, by, drop), 40, 12, fade((72, 160, 100, 255), drop), 0.3)
    if ad_t >= AD_LEN:
        a = ease(t - 1.0 - AD_LEN)
        rect(tx, ty + th + 30, tw, 64, fade(PANEL, a), 0.15)
        text(f"30 seconds, gone: {money(price / 1e6)}. Now imagine putting it in the wrong break.",
             tx + tw / 2, ty + th + 50, 20, fade(TEXT, a), "center")



# ---------- scene 3: the same ad in the wrong break ----------
def small_tv(x, y, w, h, t, ad_t, score, dim=0.0):
    """A TV of any size playing the NOVA ad; dim > 0 darkens the picture (viewers switching off)."""
    rect(x + w / 2 - 70, y + h + 2, 140, 10, (60, 64, 76, 255), 0.5)
    rect(x, y, w, h, (30, 32, 40, 255), 0.04)
    sx, sy, sw, sh = x + 12, y + 12, w - 24, h - 24
    rl.begin_scissor_mode(int(sx), int(sy), int(sw), int(sh))
    if t < 1.0:
        rect(sx, sy, sw, sh, (0, 0, 0, 255))
    else:
        ad_frame(ad_t, sx, sy, sw, sh)
    if dim > 0:
        rect(sx, sy, sw, sh, fade((0, 0, 0, 255), dim))
    rect(sx + 10, sy + sh - 40, 200, 28, (5, 8, 15, 200), 0.3)
    text(score, sx + 20, sy + sh - 35, 16, TEXT)
    rect(sx + sw - 84, sy + 10, 74, 26, (5, 8, 15, 200), 0.3)
    text(f"AD 0:{int(math.ceil(AD_LEN - ad_t)):02d}", sx + sw - 47, sy + 14, 16, GOLD, "center")
    rect(sx, sy + sh - 5, sw * ad_t / AD_LEN, 5, GOLD)
    rl.end_scissor_mode()


def viewer_grid(x, y, audience, need, progress, done_a, wrong):
    """One cell per million viewers; gold outline = audience the advertiser was promised."""
    cols, cell, gap = 25, 18, 4
    n_cells = 150
    shown = audience * progress
    for i in range(n_cells):
        cx = x + (i % cols) * (cell + gap)
        cy = y + (i // cols) * (cell + gap)
        r = rl.Rectangle(cx, cy, cell, cell)
        if i < shown:
            rl.draw_rectangle_rounded(r, 0.3, 4, GREEN if not wrong else BLUE)
        elif wrong and i < need and done_a > 0:
            rl.draw_rectangle_rounded(r, 0.3, 4, fade(RED, done_a))
        else:
            rl.draw_rectangle_rounded(r, 0.3, 4, GRID)
        if i < need:
            rl.draw_rectangle_rounded_lines_ex(r, 0.3, 4, 1.5, fade(GOLD, 0.8))


def scene_wrong_break(t, sc):
    header("Same ad, wrong break",
           "Same price either way; who is still watching changes. Each square = 1M viewers, gold outline = audience promised.", t)
    close, blow = DATA["scenarios"][0], DATA["scenarios"][1]
    good = max(range(len(close["pods"])), key=lambda i: close["pods"][i]["audience"])
    bad = min(range(len(blow["pods"])), key=lambda i: blow["pods"][i]["audience"])
    good_aud, bad_aud = close["pods"][good]["audience"], blow["pods"][bad]["audience"]
    need = guarantee_rate(close)
    price = sum(DATA["price30"]) / 2
    ad_t = min(AD_LEN, max(0.0, t - 1.0))
    prog = ad_t / AD_LEN
    q = ["Q1", "Q2", "Q3", "Q4", "OT"]
    sides = [
        (40, True, f"Right break: {q[close['pods'][good]['quarter']]} of a close game",
         good_aud, f"Q4  HOME 24 - AWAY {24 - round(close['margins'][3])}", 0.0),
        (660, False, f"Wrong break: {q[blow['pods'][bad]['quarter']]} of a blowout",
         bad_aud, f"Q4  HOME {14 + round(blow['margins'][3])} - AWAY 14", 0.25 * prog),
    ]
    done_a = ease(t - 1.0 - AD_LEN) if ad_t >= AD_LEN else 0.0
    for x, right, label, aud, score, dim in sides:
        text(label, x, 112, 22, GREEN if right else RED)
        small_tv(x, 146, 580, 330, t, ad_t, score, dim)
        viewer_grid(x + 16, 498, aud, need, prog, done_a, not right)
        watched = aud * prog
        text(f"{watched:5.0f}M viewers reached", x + 16, 632, 19, TEXT)
        text(f"promised {need:.0f}M", x + 564, 632, 17, GOLD, "right")
        if not right and t > 6:                         # people switching off as the blowout drags on
            for i in range(5):
                k = ((t * 0.5 + i / 5) % 1.0)
                tx_ = x + 330 + i * 48
                rect(tx_ - 4, 400 - 90 * k, 46, 24, fade((5, 8, 15, 255), 0.7 * (1 - k)), 0.3)
                text("-1M", tx_, 402 - 90 * k, 18, fade(RED, 1 - k))
        if done_a > 0:
            if right:
                msg, col = f"Paid {money(price)}, delivered. {price / good_aud * 100:.1f} cents per viewer.", GREEN
            else:
                short = max(0.0, need - bad_aud) / need
                msg, col = (f"Paid {money(price)}, {short:.0%} short: network owes {money(short * price)} back. "
                            f"{price / bad_aud * 100:.1f}c/viewer.", RED)
            text(msg, x + 16, 660, 17, fade(col, done_a))

# ---------- scene 4: not every break is equal ----------
def pod_layout(n_pods, x0=80, x1=1200):
    gap = 10
    w = (x1 - x0 - gap * (n_pods - 1)) / n_pods
    return [x0 + i * (w + gap) for i in range(n_pods)], w


def guarantee_rate(sc):
    """Audience per spot a guaranteed advertiser needs: guarantee / n_spots."""
    g = [a["guarantee"] / a["n_spots"] for a in sc["advertisers"] if a["guaranteed"]]
    return sum(g) / len(g) if g else 0


def quarter_labels(sc, xs, w, y):
    q_names = ["Q1", "Q2", "Q3", "Q4", "OT"]
    for q in sorted(set(p["quarter"] for p in sc["pods"])):
        idx = [i for i, p in enumerate(sc["pods"]) if p["quarter"] == q]
        xa, xb = xs[idx[0]], xs[idx[-1]] + w
        rl.draw_line(int(xa), int(y), int(xb), int(y), GRID)
        margin = f"  margin {sc['margins'][q]:.0f} pts" if q < 4 else ""
        text(q_names[q] + margin, (xa + xb) / 2, y + 6, 16, MUTED, "center")


class AudienceMorph:
    """Smoothly animates break audiences when the scenario changes."""
    def __init__(self):
        self.cur = None

    def step(self, target, dt):
        if self.cur is None or len(self.cur) != len(target):
            self.cur = list(target)
        self.cur = [lerp(c, g, min(1, dt * 4)) for c, g in zip(self.cur, target)]
        return self.cur


MORPH = AudienceMorph()


def scene_audience(t, sc, dt):
    header("Not every commercial break is equal",
           "Viewers (millions) in each break. Guaranteed advertisers are owed a refund (a 'make-good') "
           "if their spots under-deliver.", t)
    pods = sc["pods"]
    aud = MORPH.step([p["audience"] for p in pods], dt)
    xs, w = pod_layout(len(pods))
    base_y, top_y, top_v = 560, 170, 150.0
    for v in (0, 50, 100, 150):
        y = base_y - v / top_v * (base_y - top_y)
        rl.draw_line(80, int(y), 1200, int(y), GRID)
        text(f"{v}M", 72, y - 9, 15, MUTED, "right")
    need = guarantee_rate(sc)
    for i, a in enumerate(aud):
        k = ease((t - 0.3 - i * 0.06) / 0.5)
        h = a / top_v * (base_y - top_y) * k
        col = GREEN if a >= need else RED
        rect(xs[i], base_y - h, w, h, col, 0.12)
        if k > 0.9:
            text(f"{a:.0f}", xs[i] + w / 2, base_y - h - 22, 16, TEXT, "center")
    yneed = base_y - need / top_v * (base_y - top_y)
    if t > 1.5:
        a = ease(t - 1.5)
        for x in range(80, 1200, 18):
            rl.draw_line(x, int(yneed), x + 10, int(yneed), fade(GOLD, a))
        lab = f"audience a guaranteed spot must reach: {need:.0f}M"
        lw = rl.measure_text_ex(FONT, lab, 16, 0).x
        rect(1200 - lw - 12, yneed - 13, lw + 12, 26, fade(BG, a * 0.9), 0.3)
        text(lab, 1194, yneed - 10, 16, fade(GOLD, a), "right")
    quarter_labels(sc, xs, w, base_y + 8)
    lo = min(range(len(aud)), key=lambda i: aud[i])
    hi = max(range(len(aud)), key=lambda i: aud[i])
    price = sum(DATA["price30"]) / 2
    if t > 2.2:
        a = ease(t - 2.2)
        diff = aud[hi] - aud[lo]
        text(f"{sc['name']}: {sc['blurb']}", 80, 616, 20, fade(TEXT, a))
        text(f"Best break reaches {diff:.0f}M more people than the worst one. At ~{money(price, 1)} a spot, "
             f"putting a guaranteed ad in a red break means paying money back.", 80, 646, 18, fade(MUTED, a))


# ---------- scene 5: naive vs optimized ----------
def ordered_spots(plan):
    return sorted(plan["spots"], key=lambda s: (s["pod"], s["adv"]))


def draw_lane(sc, plan, label, y, t, accent, mouse, hover_out):
    pods = sc["pods"]
    advs = {a["id"]: a for a in sc["advertisers"]}
    xs, w = pod_layout(len(pods), 80, 960)
    lane_h = 200
    px_per_s = lane_h / 120
    text(label, 80, y - 34, 22, accent)
    for i, p in enumerate(pods):
        cap_h = p["capacity"] * px_per_s
        rect(xs[i], y + lane_h - cap_h, w, cap_h, PANEL, 0.08)
    fill = [0.0] * len(pods)
    spots = ordered_spots(plan)
    for j, s in enumerate(spots):
        a = advs[s["adv"]]
        k = ease((t - 0.5 - j * 0.09) / 0.45)
        if k <= 0:
            continue
        h = a["length"] * px_per_s
        p = s["pod"]
        target_y = y + lane_h - fill[p] - h
        yy = lerp(y - 140, target_y, k)
        fill[p] += h
        col = CAT_COLORS.get(a["category"], BLUE)
        r = rl.Rectangle(xs[p] + 3, yy + 2, w - 6, h - 4)
        rl.draw_rectangle_rounded(r, 0.2, 6, fade(col, k))
        if a["guaranteed"]:
            rl.draw_rectangle_rounded_lines_ex(r, 0.2, 6, 2, fade(TEXT, k))
        text(f"${a['price']:.1f}M", xs[p] + w / 2, yy + h / 2 - 8, 14, fade(BG, k), "center")
        if k >= 1 and rl.check_collision_point_rec(mouse, r):
            hover_out.append((a, pods[p], p))
    # audience strip under the lane
    need = guarantee_rate(sc)
    for i, p in enumerate(pods):
        col = GREEN if p["audience"] >= need else RED
        rect(xs[i], y + lane_h + 4, w, 5, col)
    return 0.5 + len(spots) * 0.09 + 0.45


def counters(plan, x, y, t, start, accent, label):
    k = ease((t - start) / 1.2)
    rect(x, y, 260, 150, PANEL, 0.08)
    text(label, x + 16, y + 10, 18, accent)
    text("ad sales", x + 16, y + 42, 16, MUTED)
    text(money(plan["gross"] * k), x + 244, y + 40, 20, TEXT, "right")
    text("make-good refunds", x + 16, y + 72, 16, MUTED)
    text("-" + money(plan["makegood"] * k), x + 244, y + 70, 20, RED, "right")
    rl.draw_line(x + 16, y + 102, x + 244, y + 102, GRID)
    text("net revenue", x + 16, y + 112, 18, TEXT)
    text(money(plan["net"] * k), x + 244, y + 110, 22, accent, "right")


def scene_compare(t, sc, naive_key, mouse):
    naive_name = {"greedy": "Greedy allocator (naive)", "cpsat": "CP-SAT allocator (in-house)"}[naive_key]
    header("Naive vs optimized placement",
           f"{sc['name']}: each block is one spot, height = seconds, white outline = guaranteed audience. "
           f"Press C to switch.", t)
    naive, opt = sc["plans"][naive_key], sc["plans"]["optimum"]
    hover = []
    d1 = draw_lane(sc, naive, naive_name, 170, t, BLUE, mouse, hover)
    d2 = draw_lane(sc, opt, "Exact optimum (MILP)", 440, t, GOLD, mouse, hover)
    xs, w = pod_layout(len(sc["pods"]), 80, 960)
    quarter_labels(sc, xs, w, 660)
    counters(naive, 990, 180, t, d1, BLUE, "naive")
    counters(opt, 990, 450, t, d2, GOLD, "optimized")
    done = max(d1, d2) + 1.2
    if t > done:
        a = ease(t - done)
        gap = opt["net"] - naive["net"]
        n_spots = gap / (sum(DATA["price30"]) / 2)
        rect(990, 342, 260, 96, fade(PANEL, a), 0.08)
        text("left on the table", 1120, 350, 16, fade(MUTED, a), "center")
        text(money(gap), 1120, 372, 34, fade(GREEN if gap > 0 else TEXT, a), "center")
        text(f"~{n_spots:.1f} Super Bowl spots' worth", 1120, 412, 15, fade(MUTED, a), "center")
    if hover:
        a, pod, pi = hover[0]
        lines = [f"Advertiser #{a['id']} ({a['category']})", f"{a['length']}s spot, {money(a['price'], 2)}",
                 f"break {pi + 1}: {pod['audience']:.0f}M viewers"]
        if a["guaranteed"]:
            lines.append(f"guaranteed {a['guarantee']:.0f}M over {a['n_spots']} spot(s)")
        bx, by = mouse.x + 14, mouse.y + 14
        bx = min(bx, W - 290)
        rect(bx, by, 280, 12 + 22 * len(lines), (5, 8, 15, 235), 0.1)
        for i, line in enumerate(lines):
            text(line, bx + 10, by + 8 + 22 * i, 17, TEXT)


# ---------- scene 6: money left on the table ----------
def scene_summary(t, sc_idx):
    header("Money left on the table",
           "Net revenue the naive allocators lose against the exact optimum, per game scenario ($M)", t)
    scen = DATA["scenarios"]
    gaps = [(s["name"], s["plans"]["optimum"]["net"] - s["plans"]["greedy"]["net"],
             s["plans"]["optimum"]["net"] - s["plans"]["cpsat"]["net"]) for s in scen]
    top = max(max(g, c) for _, g, c in gaps) * 1.15
    x0, y0, cw, ch = 120, 160, 1040, 400
    for v in range(0, int(top) + 1, 5):
        y = y0 + ch - v / top * ch
        rl.draw_line(x0, int(y), x0 + cw, int(y), GRID)
        text(f"${v}M", x0 - 8, y - 9, 15, MUTED, "right")
    gw = cw / len(gaps)
    for i, (name, g, c) in enumerate(gaps):
        for j, (val, col) in enumerate(((g, BLUE), (c, (171, 120, 255, 255)))):
            k = ease((t - 0.4 - i * 0.3 - j * 0.12) / 0.7)
            h = max(0, val) / top * ch * k
            bx = x0 + i * gw + gw / 2 - 110 + j * 115
            rect(bx, y0 + ch - h, 105, h, col, 0.1)
            if k > 0.95:
                text(money(val), bx + 52, y0 + ch - h - 24, 18, TEXT, "center")
        hl = i == sc_idx
        text(name, x0 + i * gw + gw / 2, y0 + ch + 10, 20, GOLD if hl else TEXT, "center")
    lx = x0
    for lab, col in (("Greedy", BLUE), ("CP-SAT", (171, 120, 255, 255))):
        rect(lx, 615, 16, 16, col, 0.2)
        lx += 22 + text(lab, lx + 22, 611, 18) + 30
    if t > 2.0:
        a = ease(t - 2.0)
        text("A plan can look valid and still lose millions when the game changes. That is why the project "
             "uses search (NSGA-II, GA, random) to find those games.", x0, 650, 18, fade(MUTED, a))


# ---------- main loop ----------
SCENES = ["price", "onair", "wrongbreak", "audience", "compare", "summary"]


def footer(scene_i, sc_idx, naive_key, paused):
    dots_x = W / 2 - len(SCENES) * 12
    for i in range(len(SCENES)):
        rl.draw_circle(int(dots_x + i * 24), H - 16, 5, GOLD if i == scene_i else GRID)
    hint = ("<- -> scene   1/2/3 game   C greedy/CP-SAT   Space pause   R replay   F fullscreen"
            + ("   [PAUSED]" if paused else ""))
    text(hint, W - 16, H - 26, 14, MUTED, "right")
    text(f"game: {DATA['scenarios'][sc_idx]['name']}   naive: {naive_key}", 16, H - 26, 14, MUTED)


def main():
    global FONT
    test_mode = "--test" in sys.argv          # renders each scene for a few seconds then exits
    rl.set_config_flags(rl.ConfigFlags.FLAG_MSAA_4X_HINT | rl.ConfigFlags.FLAG_VSYNC_HINT)
    rl.init_window(W, H, "Super Bowl ad allocation")
    rl.set_target_fps(60)
    FONT, own_font = load_font()
    scene_i, sc_idx, naive_key = 0, 0, "greedy"
    t, paused, frames = 0.0, False, 0
    while not rl.window_should_close():
        dt = rl.get_frame_time() if not test_mode else 1 / 60
        if rl.is_key_pressed(rl.KeyboardKey.KEY_RIGHT) or rl.is_key_pressed(rl.KeyboardKey.KEY_N):
            scene_i, t = (scene_i + 1) % len(SCENES), 0.0
        if rl.is_key_pressed(rl.KeyboardKey.KEY_LEFT) or rl.is_key_pressed(rl.KeyboardKey.KEY_P):
            scene_i, t = (scene_i - 1) % len(SCENES), 0.0
        for key, idx in ((rl.KeyboardKey.KEY_ONE, 0), (rl.KeyboardKey.KEY_TWO, 1), (rl.KeyboardKey.KEY_THREE, 2)):
            if rl.is_key_pressed(key) and idx < len(DATA["scenarios"]):
                sc_idx = idx
                if SCENES[scene_i] == "compare":
                    t = 0.0                    # replay the drop with the new game
        if rl.is_key_pressed(rl.KeyboardKey.KEY_C):
            naive_key = "cpsat" if naive_key == "greedy" else "greedy"
            if SCENES[scene_i] == "compare":
                t = 0.0
        if rl.is_key_pressed(rl.KeyboardKey.KEY_SPACE):
            paused = not paused
        if rl.is_key_pressed(rl.KeyboardKey.KEY_R):
            t = 0.0
        if rl.is_key_pressed(rl.KeyboardKey.KEY_F):
            rl.toggle_fullscreen()
        if not paused:
            t += dt

        sc = DATA["scenarios"][sc_idx]
        rl.begin_drawing()
        rl.clear_background(BG)
        name = SCENES[scene_i]
        if name == "price":
            scene_price(t, sc)
        elif name == "onair":
            scene_onair(t, sc)
        elif name == "wrongbreak":
            scene_wrong_break(t, sc)
        elif name == "audience":
            scene_audience(t, sc, dt)
        elif name == "compare":
            scene_compare(t, sc, naive_key, rl.get_mouse_position())
        else:
            scene_summary(t, sc_idx)
        footer(scene_i, sc_idx, naive_key, paused)
        rl.end_drawing()

        if test_mode:
            frames += 1
            if frames % (1980 if SCENES[scene_i] in ("onair", "wrongbreak") else 480) == 0:   # 8 s per scene, 33 s for the ad
                rl.take_screenshot(f"test_scene{scene_i + 1}_game{sc_idx + 1}.png")
                scene_i, t = scene_i + 1, 0.0
                if scene_i == len(SCENES):
                    scene_i, sc_idx = SCENES.index("compare"), sc_idx + 1   # then the comparison for the other games
                    if sc_idx == len(DATA["scenarios"]):
                        break
    if own_font:
        rl.unload_font(FONT)
    rl.close_window()


if __name__ == "__main__":
    main()
