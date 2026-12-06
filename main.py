#!/usr/bin/env python3
"""The World On Sunday 6 December 2026 - one image of one day's news.

Pure standard-library Python. Draws a 1024x1024 front page of the news of
6 December 2026 (events that happened, or were first reported, that day in
some time zone) and writes it as a PNG to the output directory. No network,
no randomness, no clock: two runs write the same bytes.
"""

import os
import struct
import zlib

# --------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is seven rows of five pixels, '#' is ink.
# Only upper case is drawn: the page is set in caps, newspaper style.
# --------------------------------------------------------------------------

GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": (".##..", "..#..", "...#.", "...#.", "...#.", "..#..", ".##.."),
    "/": ("....#", "....#", "...#.", "..#..", "..#..", ".#...", "#...."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#.##."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
}

# --------------------------------------------------------------------------
# Canvas: an RGB pixel buffer with flat drawing primitives.
# --------------------------------------------------------------------------

PAPER = (247, 243, 233)
INK = (26, 26, 40)
FAINT = (110, 104, 92)
RULE = (60, 56, 48)
RED = (178, 52, 40)
BLUE = (36, 84, 158)
TEAL = (24, 110, 110)
GOLD = (196, 138, 30)
GREEN = (52, 116, 60)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.rect(x, y, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if r * r - 2 * r <= d <= r * r + 2 * r:
                    self.set(xx, yy, c)

    def tri(self, ax, ay, bx, by, cx, cy, c):
        minx = max(0, min(ax, bx, cx))
        maxx = min(self.w - 1, max(ax, bx, cx))
        miny = max(0, min(ay, by, cy))
        maxy = min(self.h - 1, max(ay, by, cy))
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if d == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                w0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / d
                w1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / d
                w2 = 1.0 - w0 - w1
                if w0 >= 0 and w1 >= 0 and w2 >= 0:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for yy in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(int(nodes[i]), yy, int(nodes[i + 1]) - int(nodes[i]) + 1, 1, c)


# --------------------------------------------------------------------------
# Text: draw, measure, wrap.
# --------------------------------------------------------------------------

def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, c, bold=False):
    cx = x
    for ch in s.upper():
        g = GLYPHS.get(ch, GLYPHS["?"])
        for r in range(7):
            row = g[r]
            for i in range(5):
                if row[i] == "#":
                    cv.rect(cx + i * scale, y + r * scale, scale, scale, c)
                    if bold:
                        cv.rect(cx + i * scale + scale, y + r * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def draw_center(cv, cx, y, s, scale, c, bold=False):
    return draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, c, bold)


def wrap(s, max_chars):
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_block(cv, x, y, s, scale, c, max_chars, pitch, bold=False, max_lines=None):
    lines = wrap(s, max_chars)
    if max_lines is not None:
        assert len(lines) <= max_lines, "overflow: %r -> %d lines" % (s, len(lines))
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * pitch, ln, scale, c, bold)
    return y + len(lines) * pitch


# --------------------------------------------------------------------------
# The day's news, as reported on 6 December 2026. Status key:
# CONFIRMED = two or more independent outlets; OFFICIAL = an authority or
# organisation said it; REPORTED = one outlet so far; CLAIM = asserted by a
# party to the story and not independently verified.
# --------------------------------------------------------------------------

STORIES = [
    {
        "region": "STRAIT OF HORMUZ",
        "head": "US F-16 DOWN IN THE STRAIT; PILOT PULLED OUT BY DRONE BOAT",
        "body": "TEHRAN SAYS A US SEA DRONE WAS SEIZED AND FIVE TANKERS CAUGHT FIRE DURING A SHIP-TO-SHIP OIL TRANSFER. WASHINGTON HAS CONFIRMED NEITHER CLAIM.",
        "src": "CNN / INSORTS", "status": "REPORTED", "scene": "hormuz",
    },
    {
        "region": "PAKISTAN - BALOCHISTAN",
        "head": "GUNMEN HIT REKO DIQ MINE CAMP; RESCUE FREES THE SITE",
        "body": "PAKISTAN SAYS ALL SEVEN ATTACKERS WERE KILLED AFTER FOREIGN WORKERS WERE TAKEN HOSTAGE AT THE COUNTRY'S LARGEST COPPER-GOLD MINE; OVER 950 PEOPLE WERE SECURED.",
        "src": "BBC / ARAB NEWS", "status": "CONFIRMED", "scene": "mine",
    },
    {
        "region": "UNITED STATES - TEXAS",
        "head": "FORT HOOD GUNMAN EXECUTED BY FIRING SQUAD",
        "body": "NIDAL HASAN WAS PUT TO DEATH AT FORT HOOD, THE FIRST US MILITARY EXECUTION IN 65 YEARS, AFTER THE SUPREME COURT DECLINED TO HALT IT.",
        "src": "NBC NEWS / AP", "status": "CONFIRMED", "scene": "fort",
    },
    {
        "region": "CHINA - FUJIAN",
        "head": "TUNNEL FIRE KILLS 26 IN FUJIAN",
        "body": "A TRUCK TYRE FIRE TRAPPED TRAFFIC IN THE JIKENG TUNNEL; 26 DIED IN THE WORLD'S DEADLIEST ROAD TUNNEL FIRE.",
        "src": "MANILA TIMES", "status": "REPORTED", "scene": "tunnel",
    },
    {
        "region": "UKRAINE",
        "head": "ZAPORIZHZHIA PLANT BACK ON THE GRID",
        "body": "THE IAEA CONFIRMED THE NUCLEAR PLANT WAS RECONNECTED AFTER REPAIRS TO THE FEROSPLAVNA-1 POWER LINE WERE COMPLETED.",
        "src": "IAEA VIA VNA", "status": "OFFICIAL", "scene": "plant",
    },
    {
        "region": "AUSTRALIA",
        "head": "HEAT PAST 40C: BUSHFIRE WARNINGS ACROSS STATES",
        "body": "A SEVERE HEATWAVE BROUGHT EXTREME FIRE DANGER TO INLAND REGIONS, WITH TEMPERATURES FORECAST ABOVE 40 DEGREES.",
        "src": "VNA / BOM", "status": "OFFICIAL", "scene": "heat",
    },
    {
        "region": "TECHNOLOGY",
        "head": "OPENAI AND ANTHROPIC MOVE TO SHIELD ENCRYPTION FROM AI",
        "body": "BOTH LABS SAID THEY ARE SPEEDING UP WORK TO STOP AI MODELS BEING TURNED AGAINST THE ENCRYPTION GUARDING INTERNET DATA.",
        "src": "BBC / VNA", "status": "OFFICIAL", "scene": "lock",
    },
    {
        "region": "LEBANON - BEIRUT",
        "head": "HEZBOLLAH OPENS POLITICAL WING AS PROTESTS FLARE",
        "body": "SUPPORTERS THREW FIREWORKS AT SOLDIERS GUARDING THE GRAND SERAIL AS THE GROUP LAUNCHED A POLITICAL MOVEMENT.",
        "src": "ARAB NEWS / BBC", "status": "CONFIRMED", "scene": "beirut",
    },
    {
        "region": "RED SEA",
        "head": "COALITION LAUNCHES 'DECISIVE' RESPONSE AGAINST HOUTHIS",
        "body": "THE SAUDI-LED COALITION OPENED A MILITARY RESPONSE AFTER ATTACKS ON SAUDI INFRASTRUCTURE, ARAB NEWS REPORTED.",
        "src": "ARAB NEWS", "status": "REPORTED", "scene": "redsea",
    },
    {
        "region": "RUSSIA - TVER",
        "head": "UKRAINE SAYS IT STRUCK A MISSILE-FUEL PLANT OVERNIGHT",
        "body": "MONITORING CHANNELS SAID MISSILES AND DRONES HIT THE REDKINO PLANT, WHICH MAKES CRUISE-MISSILE FUEL.",
        "src": "KYIV INDEPENDENT", "status": "REPORTED", "scene": "factory",
    },
    {
        "region": "GAZA",
        "head": "GAZA BRACES FOR ANOTHER STORM OVER ITS TENT CAMPS",
        "body": "EARLIER STORMS AFFECTED 220,000 PEOPLE AND DAMAGED 103,000 TENTS; FLOODS RAISE HEALTH RISKS FOR DISPLACED FAMILIES.",
        "src": "TRT WORLD", "status": "REPORTED", "scene": "tents",
    },
    {
        "region": "GAMBIA",
        "head": "GAMBIA AWAITS RESULTS AS BARROW SEEKS A THIRD TERM",
        "body": "VOTERS CAST MARBLES INTO DRUMS ON SATURDAY; THE COUNT WILL SAY WHETHER PRESIDENT ADAMA BARROW WINS A THIRD TERM.",
        "src": "MANILA TIMES", "status": "REPORTED", "scene": "marbles",
    },
    {
        "region": "SPORT - CRICKET",
        "head": "SIXERS STEAL WBBL FINAL BY ONE WICKET, ONE BALL LEFT",
        "body": "THE SYDNEY SIXERS BEAT THE PERTH SCORCHERS IN A LAST-BALL FINISH TO WIN THE WOMEN'S BIG BASH LEAGUE FINAL.",
        "src": "MATCH REPORT", "status": "CONFIRMED", "scene": "cricket",
    },
]

BRIEFS = [
    ("ISRAEL SEEKS URGENT UN COUNCIL MEETING ON SYRIA", "ENVOY LETTER", "OFFICIAL"),
    ("MI6: AI RISKS 'CATASTROPHIC'; RUSSIA SABOTAGE", "BBC", "OFFICIAL"),
    ("ICE AGENT CRITICALLY WOUNDS MAN IN SAN ANTONIO SHOOTING", "AP", "CONFIRMED"),
    ("BRAZIL'S LULA HAS CANCEROUS SKIN LESION REMOVED", "AFP", "OFFICIAL"),
    ("JAPAN WEIGHS HOUSEHOLD SUPPORT UP TO $18.8BN A YEAR", "REUTERS", "REPORTED"),
    ("SCIENTISTS UNVEIL 'TROMEROSAURUS', HORNED DINOSAUR", "STUDY", "REPORTED"),
    ("HEGSETH URGES $1.5 TRILLION DEFENSE BUDGET", "PENTAGON", "OFFICIAL"),
    ("CIA CHIEF: US DOES NOT NEED A PEACE DEAL WITH IRAN", "TASS", "REPORTED"),
    ("FIRST EBOLA VACCINE TRIAL DOSES GIVEN, UN AGENCIES SAY", "UN NEWS", "OFFICIAL"),
    ("GUTERRES CONDEMNS ATTACKS ON WEST BANK CHURCHES", "UN NEWS", "OFFICIAL"),
    ("CELTIC'S FIVE-STAR SECOND HALF RETAKES TOP SPOT", "MATCH REPORT", "CONFIRMED"),
    ("CORGIS IN CHRISTMAS JUMPERS STROLL IN LONDON", "MANILA TIMES", "REPORTED"),
    ("JENNIFER HUDSON SINGS AT VATICAN CHRISTMAS CONCERT", "AP", "CONFIRMED"),
    ("ARCHIVES DISPLAY NINE-WORD PEARL HARBOR TELEGRAM", "INSORTS", "OFFICIAL"),
    ("CYBERATTACK KNOCKS GREECE'S TAX WEBSITE OFFLINE", "ROUNDUP", "REPORTED"),
    ("FRANCE PLANS FEWER TOURIST VISAS FOR RUSSIAN VISITORS", "ROUNDUP", "REPORTED"),
    ("QATAR GAS EXPANSION SLIPS ON SHIPPING PROBLEMS", "ROUNDUP", "REPORTED"),
    ("SOUTHERN CALIFORNIA STORM BRINGS FLASH-FLOOD WARNINGS", "BBC", "REPORTED"),
    ("NEW YORKERS MARCH FOR CHEF KILLED IN SUBWAY ATTACK", "AL JAZEERA", "REPORTED"),
    ("NVIDIA DELAYS A FILING AMID A CEO INVESTIGATION", "CNN", "CLAIM"),
]

NUMBERS = [
    ("26", "KILLED IN THE FUJIAN TUNNEL FIRE", 4),
    ("65", "YEARS SINCE THE LAST US MILITARY EXECUTION", 3),
    ("5", "TANKERS ABLAZE IN HORMUZ - IRANIAN CLAIM", 1),
    ("40", "DEGREES C IN THE AUSTRALIAN HEAT ALERT", 6),
    ("220,000", "GAZANS HIT BY THE EARLIER STORMS", 11),
]

DATE_CHECKS = [
    "US NOVEMBER JOBS REPORT (PAYROLLS -6,000) CAME OUT ON FRI 5 DEC, NOT TODAY.",
    "HOUTHI MISSILE DOWNED OVER RIYADH: 5 DEC. THE COALITION RESPONSE IS STORY 9.",
    "CHINA COAST GUARD WATER-CANNONED A PHILIPPINE VESSEL ON SAT 5 DEC, NOT TODAY.",
    "GAMBIA'S MARBLE VOTE WAS CAST ON 5 DEC; STORY 12 IS THE WAIT FOR RESULTS.",
]

STATUS_COLORS = {
    "CONFIRMED": GREEN,
    "OFFICIAL": BLUE,
    "REPORTED": GOLD,
    "CLAIM": RED,
}

# --------------------------------------------------------------------------
# Scenes: small flat drawings, one per main story. Each takes the canvas and
# a box (x, y, w, h) and paints inside it.
# --------------------------------------------------------------------------

SKY = (214, 228, 240)
SEA = (84, 132, 178)
SAND = (232, 205, 150)
DARK = (40, 42, 54)


def scene_hormuz(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.disc(x + int(w * 0.88), y + int(h * 0.2), max(4, h // 9), (245, 197, 66))
    sea_y = y + int(h * 0.58)
    cv.rect(x, sea_y, w, h - (sea_y - y), SEA)
    # tanker: hull, deck, bridge tower
    tx = x + int(w * 0.3)
    ty = sea_y - int(h * 0.16)
    tw = int(w * 0.34)
    cv.poly([(tx, ty), (tx + tw, ty), (tx + tw - 12, ty + int(h * 0.14)), (tx + 10, ty + int(h * 0.14))], DARK)
    cv.rect(tx + int(tw * 0.12), ty - int(h * 0.12), int(tw * 0.6), int(h * 0.12), (96, 100, 110))
    cv.rect(tx + int(tw * 0.78), ty - int(h * 0.24), int(tw * 0.1), int(h * 0.24), DARK)
    # second ship, burning, to the right
    bx = x + int(w * 0.72)
    bw = int(w * 0.2)
    cv.poly([(bx, sea_y - 2), (bx + bw, sea_y - 2), (bx + bw - 8, sea_y + int(h * 0.1)), (bx + 6, sea_y + int(h * 0.1))], (70, 60, 58))
    for i, fx in enumerate((0.25, 0.5, 0.75)):
        fx0 = bx + int(bw * fx)
        fh = int(h * (0.3 - 0.06 * i))
        cv.tri(fx0 - 5, sea_y - 4, fx0 + 5, sea_y - 4, fx0, sea_y - 4 - fh, (232, 110, 40))
        cv.tri(fx0 - 3, sea_y - 4, fx0 + 3, sea_y - 4, fx0, sea_y - 4 - int(fh * 0.6), (245, 197, 66))
    # jet silhouette, top left, banking away
    jx, jy = x + int(w * 0.08), y + int(h * 0.18)
    cv.poly([(jx, jy), (jx + 51, jy + 8), (jx + 66, jy + 18), (jx + 30, jy + 18), (jx + 18, jy + 30), (jx + 12, jy + 18), (jx, jy + 15)], DARK)
    # drone boat near the tanker
    dx0 = x + int(w * 0.55)
    cv.poly([(dx0, sea_y + 4), (dx0 + 26, sea_y + 4), (dx0 + 20, sea_y + 10), (dx0 + 4, sea_y + 10)], WHITE)
    cv.rect(dx0 + 10, sea_y - 2, 6, 6, WHITE)


def scene_mine(cv, x, y, w, h):
    cv.rect(x, y, w, h, (240, 224, 178))
    cv.rect(x, y + int(h * 0.62), w, int(h * 0.38), SAND)
    cv.poly([(x, y + int(h * 0.62)), (x + int(w * 0.3), y + int(h * 0.3)), (x + int(w * 0.55), y + int(h * 0.62))], (206, 172, 116))
    cv.poly([(x + int(w * 0.5), y + int(h * 0.62)), (x + int(w * 0.8), y + int(h * 0.34)), (x + w, y + int(h * 0.62))], (196, 160, 104))
    # headframe tower
    hx = x + int(w * 0.42)
    hy = y + int(h * 0.2)
    cv.line(hx, y + int(h * 0.78), hx + 6, hy, DARK, 2)
    cv.line(hx + 26, y + int(h * 0.78), hx + 20, hy, DARK, 2)
    cv.line(hx, y + int(h * 0.78), hx + 26, y + int(h * 0.78), DARK, 2)
    cv.line(hx + 4, hy + 10, hx + 22, hy + 10, DARK, 1)
    cv.disc(hx + 13, hy + 4, 4, DARK)
    # camp blocks
    for i in range(3):
        cv.rect(x + int(w * (0.08 + 0.13 * i)), y + int(h * 0.72), int(w * 0.1), int(h * 0.14), (120, 110, 96))
    # helicopter
    ex, ey = x + int(w * 0.78), y + int(h * 0.16)
    cv.rect(ex, ey, 20, 6, DARK)
    cv.line(ex - 8, ey + 2, ex, ey + 2, DARK, 2)
    cv.line(ex - 2, ey - 3, ex + 24, ey - 3, DARK, 1)


def scene_fort(cv, x, y, w, h):
    cv.rect(x, y, w, h, (198, 210, 224))
    cv.rect(x, y + int(h * 0.7), w, int(h * 0.3), (150, 146, 128))
    # stockade wall and tower
    cv.rect(x + int(w * 0.06), y + int(h * 0.42), int(w * 0.6), int(h * 0.3), (110, 96, 78))
    for i in range(9):
        cv.rect(x + int(w * 0.06) + i * int(w * 0.068), y + int(h * 0.36), 3, int(h * 0.36), (96, 82, 64))
    tx = x + int(w * 0.74)
    cv.rect(tx, y + int(h * 0.2), int(w * 0.12), int(h * 0.52), (96, 82, 64))
    cv.poly([(tx - 3, y + int(h * 0.2)), (tx + int(w * 0.12) + 3, y + int(h * 0.2)), (tx + int(w * 0.06), y + int(h * 0.08))], (70, 60, 48))
    # flag pole and flag
    fx = x + int(w * 0.36)
    cv.line(fx, y + int(h * 0.06), fx, y + int(h * 0.42), DARK, 2)
    cv.rect(fx + 2, y + int(h * 0.06), int(w * 0.11), int(h * 0.13), RED)
    cv.rect(fx + 2, y + int(h * 0.06), int(w * 0.05), int(h * 0.07), BLUE)


def scene_tunnel(cv, x, y, w, h):
    cv.rect(x, y, w, h, (206, 216, 226))
    cv.poly([(x, y + h), (x + int(w * 0.5), y + int(h * 0.06)), (x + w, y + h)], (128, 132, 128))
    ax = x + int(w * 0.34)
    ay = y + int(h * 0.52)
    aw = int(w * 0.32)
    ah = int(h * 0.48)
    cv.rect(ax, ay, aw, ah, (30, 30, 36))
    cv.poly([(ax, ay + ah), (ax, ay + 6), (ax + aw // 2, ay), (ax + aw, ay + 6), (ax + aw, ay + ah)], (30, 30, 36))
    # smoke
    for i, (sx, sy, sr) in enumerate(((0.42, 0.3, 6), (0.52, 0.2, 8), (0.62, 0.3, 6))):
        cv.disc(x + int(w * sx), y + int(h * sy), sr, (90, 90, 96))
    # truck at the mouth
    cv.rect(x + int(w * 0.4), y + int(h * 0.78), int(w * 0.2), int(h * 0.12), (200, 90, 50))
    cv.disc(x + int(w * 0.44), y + int(h * 0.92), 3, DARK)
    cv.disc(x + int(w * 0.56), y + int(h * 0.92), 3, DARK)
    cv.tri(x + int(w * 0.44), y + int(h * 0.78), x + int(w * 0.5), y + int(h * 0.78), x + int(w * 0.47), y + int(h * 0.6), (232, 110, 40))


def scene_plant(cv, x, y, w, h):
    cv.rect(x, y, w, h, (206, 220, 232))
    cv.rect(x, y + int(h * 0.8), w, int(h * 0.2), (140, 156, 140))
    # two cooling towers
    for fx in (0.16, 0.44):
        tx = x + int(w * fx)
        tw = int(w * 0.2)
        cv.poly([(tx, y + int(h * 0.8)), (tx + 4, y + int(h * 0.34)), (tx + tw - 4, y + int(h * 0.34)), (tx + tw, y + int(h * 0.8))], (168, 172, 178))
        cv.rect(tx + 4, y + int(h * 0.3), tw - 8, int(h * 0.07), (140, 144, 150))
    # pylon and lines
    px = x + int(w * 0.78)
    cv.line(px, y + int(h * 0.82), px + 6, y + int(h * 0.2), DARK, 2)
    cv.line(px - 8, y + int(h * 0.3), px + 20, y + int(h * 0.3), DARK, 1)
    cv.line(px - 6, y + int(h * 0.42), px + 18, y + int(h * 0.42), DARK, 1)
    cv.line(px - 8, y + int(h * 0.3), x + int(w * 0.3), y + int(h * 0.12), DARK, 1)
    # bolt
    bx, by = x + int(w * 0.66), y + int(h * 0.1)
    cv.poly([(bx + 6, by), (bx, by + 10), (bx + 5, by + 10), (bx + 2, by + 20), (bx + 11, by + 8), (bx + 6, by + 8)], (245, 197, 66))


def scene_heat(cv, x, y, w, h):
    cv.rect(x, y, w, h, (250, 226, 170))
    cv.disc(x + int(w * 0.3), y + int(h * 0.32), int(h * 0.24), (244, 160, 40))
    cv.disc(x + int(w * 0.3), y + int(h * 0.32), int(h * 0.17), (250, 190, 70))
    cv.rect(x, y + int(h * 0.78), w, int(h * 0.22), (216, 170, 110))
    # cracked ground
    for fx, ln in ((0.12, 14), (0.4, 20), (0.62, 12), (0.85, 18)):
        gx = x + int(w * fx)
        gy = y + int(h * 0.84)
        cv.line(gx, gy, gx + ln, gy + 4, (150, 110, 66), 1)
        cv.line(gx + ln // 2, gy + 2, gx + ln // 2 + 4, gy + 8, (150, 110, 66), 1)
    # thermometer
    tx = x + int(w * 0.8)
    cv.rect(tx, y + int(h * 0.14), 6, int(h * 0.5), WHITE)
    cv.frame(tx, y + int(h * 0.14), 6, int(h * 0.5), DARK, 1)
    cv.rect(tx + 1, y + int(h * 0.2), 4, int(h * 0.44), RED)
    cv.disc(tx + 3, y + int(h * 0.7), 6, RED)
    # bare tree
    bx = x + int(w * 0.58)
    cv.line(bx, y + int(h * 0.8), bx, y + int(h * 0.42), (110, 84, 56), 3)
    cv.line(bx, y + int(h * 0.52), bx - 10, y + int(h * 0.36), (110, 84, 56), 2)
    cv.line(bx, y + int(h * 0.48), bx + 11, y + int(h * 0.3), (110, 84, 56), 2)


def scene_lock(cv, x, y, w, h):
    cv.rect(x, y, w, h, (36, 44, 66))
    # circuit traces
    for fx, fy in ((0.08, 0.2), (0.1, 0.7), (0.88, 0.24), (0.9, 0.72), (0.2, 0.88), (0.78, 0.88)):
        cv.disc(x + int(w * fx), y + int(h * fy), 3, TEAL)
    cv.line(x + int(w * 0.08), y + int(h * 0.2), x + int(w * 0.3), y + int(h * 0.2), TEAL, 1)
    cv.line(x + int(w * 0.88), y + int(h * 0.24), x + int(w * 0.68), y + int(h * 0.24), TEAL, 1)
    cv.line(x + int(w * 0.1), y + int(h * 0.7), x + int(w * 0.3), y + int(h * 0.7), TEAL, 1)
    cv.line(x + int(w * 0.9), y + int(h * 0.72), x + int(w * 0.68), y + int(h * 0.72), TEAL, 1)
    # padlock
    bw = int(w * 0.34)
    bh = int(h * 0.4)
    bx = x + (w - bw) // 2
    by = y + int(h * 0.44)
    cv.ring(bx + bw // 2, by - int(h * 0.02), int(bw * 0.3), GOLD)
    cv.rect(bx, by, bw, bh, GOLD)
    cv.disc(bx + bw // 2, by + int(bh * 0.38), 5, DARK)
    cv.rect(bx + bw // 2 - 2, by + int(bh * 0.38), 4, int(bh * 0.34), DARK)


def scene_beirut(cv, x, y, w, h):
    cv.rect(x, y, w, h, (70, 64, 96))
    # buildings
    for i, (fx, fh) in enumerate(((0.02, 0.55), (0.24, 0.7), (0.48, 0.5), (0.68, 0.66), (0.88, 0.45))):
        bx = x + int(w * fx)
        bw = int(w * 0.16)
        by = y + int(h * (0.92 - fh))
        cv.rect(bx, by, bw, int(h * fh), (44, 42, 58))
        for r in range(3):
            for cix in range(2):
                if (i + r + cix) % 2 == 0:
                    cv.rect(bx + 4 + cix * 8, by + 5 + r * 9, 4, 5, (250, 214, 120))
    # fireworks
    for fx, fy, col in ((0.3, 0.24, (250, 120, 130)), (0.62, 0.16, (140, 220, 250)), (0.82, 0.3, (250, 214, 120))):
        cx0 = x + int(w * fx)
        cy0 = y + int(h * fy)
        for dx, dy in ((0, -9), (7, -6), (9, 0), (7, 6), (0, 9), (-7, 6), (-9, 0), (-7, -6)):
            cv.line(cx0, cy0, cx0 + dx, cy0 + dy, col, 1)
    # crowd
    for i in range(14):
        cv.disc(x + int(w * (0.06 + 0.065 * i)), y + int(h * 0.95), 2, (230, 225, 215))


def scene_redsea(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + int(h * 0.55), w, int(h * 0.45), SEA)
    # coast
    cv.poly([(x, y + int(h * 0.55)), (x + int(w * 0.4), y + int(h * 0.55)), (x + int(w * 0.24), y + h), (x, y + h)], SAND)
    # jet
    jx, jy = x + int(w * 0.55), y + int(h * 0.16)
    cv.poly([(jx, jy), (jx + 30, jy + 4), (jx + 38, jy + 10), (jx + 16, jy + 10), (jx + 10, jy + 17), (jx + 6, jy + 10), (jx, jy + 8)], DARK)
    # missile arc, dashed
    pts = [(x + int(w * 0.2), y + int(h * 0.85)), (x + int(w * 0.42), y + int(h * 0.5)), (x + int(w * 0.62), y + int(h * 0.3)), (x + int(w * 0.8), y + int(h * 0.34))]
    for i in range(len(pts) - 1):
        if i % 2 == 0:
            cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], RED, 2)
    cv.disc(x + int(w * 0.84), y + int(h * 0.36), 5, (245, 160, 60))
    cv.disc(x + int(w * 0.84), y + int(h * 0.36), 3, (250, 220, 130))


def scene_factory(cv, x, y, w, h):
    cv.rect(x, y, w, h, (40, 46, 70))
    for fx, fy in ((0.1, 0.16), (0.3, 0.08), (0.55, 0.14), (0.8, 0.1), (0.92, 0.22)):
        cv.set(x + int(w * fx), y + int(h * fy), WHITE)
        cv.set(x + int(w * fx) + 1, y + int(h * fy), WHITE)
    cv.rect(x, y + int(h * 0.82), w, int(h * 0.18), (30, 32, 44))
    # factory block and chimneys
    cv.rect(x + int(w * 0.14), y + int(h * 0.55), int(w * 0.5), int(h * 0.28), (86, 90, 104))
    for fx in (0.2, 0.34):
        cv.rect(x + int(w * fx), y + int(h * 0.26), int(w * 0.07), int(h * 0.3), (86, 90, 104))
        cv.disc(x + int(w * fx) + int(w * 0.05), y + int(h * 0.2), 5, (120, 124, 138))
    for i in range(4):
        cv.rect(x + int(w * (0.18 + 0.11 * i)), y + int(h * 0.64), 5, 5, (250, 214, 120))
    # drone
    dx0, dy0 = x + int(w * 0.78), y + int(h * 0.3)
    cv.line(dx0 - 8, dy0 - 8, dx0 + 8, dy0 + 8, (220, 224, 232), 2)
    cv.line(dx0 + 8, dy0 - 8, dx0 - 8, dy0 + 8, (220, 224, 232), 2)
    cv.disc(dx0, dy0, 3, RED)


def scene_tents(cv, x, y, w, h):
    cv.rect(x, y, w, h, (168, 182, 196))
    cv.rect(x, y + int(h * 0.76), w, int(h * 0.24), (120, 124, 120))
    # rain
    for i in range(12):
        rx = x + int(w * (0.04 + 0.08 * i))
        cv.line(rx, y + int(h * 0.06), rx - 4, y + int(h * 0.2), (90, 110, 140), 1)
    # tents
    for fx, fw in ((0.08, 0.36), (0.52, 0.4)):
        tx = x + int(w * fx)
        tw = int(w * fw)
        ty = y + int(h * 0.78)
        cv.tri(tx, ty, tx + tw, ty, tx + tw // 2, ty - int(h * 0.34), (238, 234, 224))
        cv.tri(tx + tw // 2 - 6, ty, tx + tw // 2 + 6, ty, tx + tw // 2, ty - int(h * 0.2), (90, 96, 104))
    # puddle
    cv.rect(x + int(w * 0.2), y + int(h * 0.88), int(w * 0.5), 3, (110, 140, 170))


def scene_marbles(cv, x, y, w, h):
    cv.rect(x, y, w, h, (240, 232, 210))
    cv.rect(x, y + int(h * 0.8), w, int(h * 0.2), (206, 188, 150))
    # three voting drums
    for i, col in enumerate(((178, 52, 40), (52, 116, 60), (36, 84, 158))):
        dx = x + int(w * (0.14 + 0.28 * i))
        dw = int(w * 0.2)
        dy = y + int(h * 0.36)
        cv.rect(dx, dy, dw, int(h * 0.44), col)
        cv.rect(dx - 2, dy - 4, dw + 4, 5, DARK)
        cv.disc(dx + dw // 2, dy + int(h * 0.2), 3, (20, 20, 26))
    # a marble dropping in
    cv.disc(x + int(w * 0.52), y + int(h * 0.14), 5, (250, 250, 250))
    cv.disc(x + int(w * 0.52) - 1, y + int(h * 0.14) - 1, 2, (190, 200, 210))
    cv.line(x + int(w * 0.6), y + int(h * 0.04), x + int(w * 0.55), y + int(h * 0.12), (150, 130, 100), 2)


def scene_cricket(cv, x, y, w, h):
    cv.rect(x, y, w, h, (52, 110, 62))
    # stadium arc
    cv.ring(x + w // 2, y + int(h * 1.05), int(w * 0.46), (226, 228, 220))
    cv.ring(x + w // 2, y + int(h * 1.05), int(w * 0.4), (200, 202, 194))
    # pitch
    cv.rect(x + int(w * 0.42), y + int(h * 0.3), int(w * 0.16), int(h * 0.55), (226, 206, 160))
    # bat and ball
    cv.line(x + int(w * 0.47), y + int(h * 0.62), x + int(w * 0.4), y + int(h * 0.84), (150, 110, 60), 3)
    cv.disc(x + int(w * 0.62), y + int(h * 0.4), 4, (200, 40, 40))
    # stumps
    for i in range(3):
        cv.rect(x + int(w * (0.55 + 0.03 * i)), y + int(h * 0.6), 2, int(h * 0.16), (250, 220, 130))


SCENES = {
    "hormuz": scene_hormuz,
    "mine": scene_mine,
    "fort": scene_fort,
    "tunnel": scene_tunnel,
    "plant": scene_plant,
    "heat": scene_heat,
    "lock": scene_lock,
    "beirut": scene_beirut,
    "redsea": scene_redsea,
    "factory": scene_factory,
    "tents": scene_tents,
    "marbles": scene_marbles,
    "cricket": scene_cricket,
}

# --------------------------------------------------------------------------
# Schematic world map: continent blocks and numbered pins for the 13 stories.
# --------------------------------------------------------------------------

CONTINENTS = [
    [(30, 12), (150, 8), (172, 26), (120, 42), (58, 40), (34, 27)],
    [(138, 46), (176, 43), (188, 60), (160, 72), (144, 59)],
    [(283, 31), (332, 27), (347, 45), (326, 68), (294, 65), (279, 47)],
    [(278, 9), (332, 6), (347, 21), (300, 25), (277, 19)],
    [(336, 7), (562, 9), (588, 31), (520, 45), (428, 41), (350, 27)],
    [(503, 53), (577, 51), (588, 67), (518, 70)],
]

# pin positions inside the 600x76 map box, story number -> (px, py)
PINS = {
    1: (402, 32), 2: (428, 26), 3: (92, 30), 4: (508, 33), 5: (322, 14),
    6: (548, 61), 7: (58, 27), 8: (352, 24), 9: (368, 44), 10: (352, 8),
    11: (340, 40), 12: (264, 39), 13: (580, 65),
}


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, (196, 216, 232))
    sx = w / 620.0
    sy = h / 80.0
    for poly in CONTINENTS:
        pts = [(x + int(px * sx), y + int(py * sy)) for px, py in poly]
        cv.poly(pts, (168, 186, 148))
    for num, (px, py) in PINS.items():
        cx = x + int(px * sx)
        cy = y + int(py * sy)
        cv.disc(cx, cy, 7, RED)
        label = str(num)
        draw_text(cv, cx - text_w(label, 1) // 2, cy - 3, label, 1, WHITE, bold=True)


# --------------------------------------------------------------------------
# Page assembly.
# --------------------------------------------------------------------------

M = 26
CW = 1024 - 2 * M


def meta_line(cv, x, y, story):
    draw_text(cv, x, y, "SOURCE: " + story["src"], 1, FAINT)
    tag = story["status"]
    tx = x + text_w("SOURCE: " + story["src"], 1) + 18
    cv.rect(tx, y - 1, text_w(tag, 1) + 8, 9, STATUS_COLORS[tag])
    draw_text(cv, tx + 4, y, tag, 1, WHITE, bold=True)


def tag_line(cv, x, y, num, story):
    draw_text(cv, x, y, "%d - %s" % (num, story["region"]), 1, RED, bold=True)


def build():
    assert len(STORIES) == 13, len(STORIES)
    assert len(BRIEFS) == 20, len(BRIEFS)
    assert len(NUMBERS) == 5
    assert set(PINS) == set(range(1, 14)), "one map pin per story"
    for s in STORIES:
        assert s["status"] in STATUS_COLORS, s["status"]
        assert s["scene"] in SCENES, s["scene"]
        assert s["src"] and s["head"] and s["body"]
    for txt, src, status in BRIEFS:
        assert status in STATUS_COLORS, status
        assert txt and src
    cv = Canvas(1024, 1024, PAPER)
    cv.frame(8, 8, 1008, 1008, RULE, 2)

    # masthead
    draw_center(cv, 512, 18, "33 SOURCED STORIES - 13 DRAWN SCENES - 20 IN BRIEF - ONE DAY ONLY", 1, FAINT)
    cv.rect(M, 30, CW, 2, INK)
    draw_center(cv, 512, 38, "SUNDAY 6 DECEMBER 2026", 4, INK, bold=True)
    draw_center(cv, 512, 72, "THE WORLD ON ONE DAY, IN ONE IMAGE - DRAWN SCENES, NOT PHOTOS - SOURCES NAMED UNDER EVERY STORY", 1, FAINT)
    cv.rect(M, 84, CW, 2, INK)

    # number strip
    y = 92
    cell = CW // 5
    for i, (num, cap, ref) in enumerate(NUMBERS):
        cx = M + i * cell
        draw_text(cv, cx + 4, y, num, 3, RED, bold=True)
        draw_text(cv, cx + 4 + text_w(num, 3) + 8, y, "STORY %d" % ref, 1, FAINT)
        draw_block(cv, cx + 4, y + 24, cap, 1, INK, (cell - 10) // 6, 8, max_lines=2)
        if i:
            cv.rect(cx - 4, y + 2, 1, 36, RULE)
    cv.rect(M, 140, CW, 1, RULE)

    # lead story (1), full width with a big scene
    s = STORIES[0]
    y = 148
    SCENES[s["scene"]](cv, M, y, CW, 84)
    cv.frame(M, y, CW, 84, RULE, 1)
    y += 90
    tag_line(cv, M, y, 1, s)
    y += 11
    draw_block(cv, M, y, s["head"], 2, INK, CW // 12, 16, bold=True, max_lines=1)
    y += 17
    y = draw_block(cv, M, y, s["body"], 1, INK, CW // 6, 8, max_lines=2)
    y += 2
    meta_line(cv, M, y, s)
    y += 14

    # stories 2 and 3, two columns with medium scenes
    colw = (CW - 16) // 2
    for j, idx in enumerate((1, 2)):
        s = STORIES[idx]
        cx = M + j * (colw + 16)
        sy = y
        SCENES[s["scene"]](cv, cx, sy, colw, 68)
        cv.frame(cx, sy, colw, 68, RULE, 1)
        sy += 74
        tag_line(cv, cx, sy, idx + 1, s)
        sy += 11
        sy = draw_block(cv, cx, sy, s["head"], 2, INK, colw // 12, 16, bold=True, max_lines=2)
        sy += 2
        sy = draw_block(cv, cx, sy, s["body"], 1, INK, colw // 6, 8, max_lines=3)
        sy += 2
        meta_line(cv, cx, sy, s)
    y += 74 + 11 + 32 + 2 + 24 + 2 + 9 + 6

    # stories 4-13, compact two-column rows with thumbnail scenes
    for r in range(5):
        for j in range(2):
            idx = 3 + r * 2 + j
            s = STORIES[idx]
            cx = M + j * (colw + 16)
            SCENES[s["scene"]](cv, cx, y + 2, 96, 54)
            cv.frame(cx, y + 2, 96, 54, RULE, 1)
            tx = cx + 106
            tw = colw - 106
            tag_line(cv, tx, y, idx + 1, s)
            yy = draw_block(cv, tx, y + 10, s["head"], 1, INK, tw // 6, 8, bold=True, max_lines=2)
            yy = draw_block(cv, tx, yy + 1, s["body"], 1, INK, tw // 6, 8, max_lines=2)
            meta_line(cv, tx, yy + 1, s)
        y += 58
        if r < 4:
            cv.rect(M, y - 3, CW, 1, (214, 208, 192))

    # map band
    draw_map(cv, M, y, 600, 72)
    cv.frame(M, y, 600, 72, RULE, 1)
    mx = M + 616
    draw_text(cv, mx, y + 2, "WHERE THE 13 STORIES SIT", 1, INK, bold=True)
    draw_block(cv, mx, y + 13, "SCHEMATIC MAP, NOT TO SCALE. EACH RED PIN CARRIES ITS STORY NUMBER; THE STORIES RUN LEFT TO RIGHT AROUND THE WORLD.", 1, INK, (CW - 616) // 6, 8, max_lines=5)
    draw_block(cv, mx, y + 56, "PINS: 13 STORIES, 6 CONTINENTS.", 1, FAINT, (CW - 616) // 6, 8, max_lines=1)
    y += 76

    # briefs
    draw_text(cv, M, y, "ALSO ON 6 DECEMBER - 20 MORE STORIES IN BRIEF", 1, INK, bold=True)
    cv.rect(M, y + 9, CW, 1, RULE)
    y += 12
    for i, (txt, src, status) in enumerate(BRIEFS):
        col = i // 10
        row = i % 10
        cx = M + col * (colw + 16)
        line = "%d. %s (%s - %s)" % (i + 1, txt, src, status)
        assert text_w(line, 1) <= colw, "brief too wide: %r" % line
        draw_text(cv, cx, y + row * 10, line, 1, INK)
    y += 10 * 10 + 4

    # footer: status legend, date check, credit
    cv.rect(M, y, CW, 1, RULE)
    y += 5
    draw_text(cv, M, y, "STATUS: CONFIRMED = 2+ INDEPENDENT OUTLETS - OFFICIAL = AUTHORITY STATEMENT - REPORTED = ONE OUTLET - CLAIM = ASSERTED, UNVERIFIED", 1, FAINT)
    y += 11
    draw_text(cv, M, y, "DATE CHECK - EASY TO MISDATE, SO NOT COUNTED AS 6 DECEMBER NEWS:", 1, RED, bold=True)
    y += 10
    for line in DATE_CHECKS:
        draw_text(cv, M + 8, y, "- " + line, 1, INK)
        y += 9
    draw_center(cv, 512, y + 2, "DRAWN BY A PYTHON PROGRAM, STANDARD LIBRARY ONLY - NO PHOTOGRAPHS WERE USED", 1, FAINT)
    y += 11
    assert y <= 1012, "page overflow: y=%d" % y
    return cv


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * stride:(yy + 1) * stride]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    cv = build()
    data = png_bytes(cv)
    assert len(data) < 1048576, "image too big: %d bytes" % len(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
