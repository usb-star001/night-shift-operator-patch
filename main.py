#!/usr/bin/env python3
"""Night Shift Operator: retro-futuristic mission patch.

Draws one 1024x1024 PNG mission patch with the Python standard library
only: a navy owl whose eyes are two glowing console lamps, perched on an
amber console bar in front of a cream moon disc, ringed by a teal orbit.
Deterministic: two runs write byte-identical output.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS

NAVY = (10, 14, 34)
CREAM = (246, 233, 201)
AMBER = (255, 158, 44)
TEAL = (46, 196, 182)
DARK = (6, 8, 20)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        row = bytes(bg) * w
        for y in range(h):
            self.px[y * w * 3:(y + 1) * w * 3] = row

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        row = y * self.w * 3
        self.px[row + x0 * 3:row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def circle(self, cx, cy, r, color):
        y0 = int(math.floor(cy - r))
        y1 = int(math.ceil(cy + r))
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            if abs(dy) > r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            self.span(y, cx - dx, cx + dx, color)

    def ring(self, cx, cy, r_out, r_in, color):
        y0 = int(math.floor(cy - r_out))
        y1 = int(math.ceil(cy + r_out))
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            if abs(dy) > r_out:
                continue
            dxo = math.sqrt(r_out * r_out - dy * dy)
            if abs(dy) < r_in:
                dxi = math.sqrt(r_in * r_in - dy * dy)
                self.span(y, cx - dxo, cx - dxi, color)
                self.span(y, cx + dxi, cx + dxo, color)
            else:
                self.span(y, cx - dxo, cx + dxo, color)

    def ellipse(self, cx, cy, rx, ry, color):
        y0 = int(math.floor(cy - ry))
        y1 = int(math.ceil(cy + ry))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(y, cx - dx, cx + dx, color)

    def ellipse_arc(self, cx, cy, rx, ry, thick, color, a0, a1):
        steps = 180
        prev = None
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
            if prev is not None:
                self.capsule(prev[0], prev[1], p[0], p[1], thick, color)
            prev = p

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        y0 = int(math.floor(min(ys)))
        y1 = int(math.ceil(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color)

    def capsule(self, x1, y1, x2, y2, width, color):
        r = width / 2.0
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-9:
            self.circle(x1, y1, r, color)
            return
        nx, ny = -dy / length * r, dx / length * r
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, r, color)
        self.circle(x2, y2, r, color)

    def rrect(self, x0, y0, x1, y1, rad, color):
        self.circle(x0 + rad, y0 + rad, rad, color)
        self.circle(x1 - rad, y0 + rad, rad, color)
        self.circle(x0 + rad, y1 - rad, rad, color)
        self.circle(x1 - rad, y1 - rad, rad, color)
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0 + rad, x1 - rad, color)
        for y in range(int(y0 + rad), int(y1 - rad) + 1):
            self.span(y, x0, x1, color)

    def star4(self, cx, cy, r, color):
        self.polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
                      (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
                      (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
                      (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], color)

    def downsample(self):
        ow, oh = self.w // SS, self.h // SS
        out = bytearray(ow * oh * 3)
        w = self.w
        for y in range(oh):
            for x in range(ow):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                n = SS * SS
                o = (y * ow + x) * 3
                out[o] = r // n
                out[o + 1] = g // n
                out[o + 2] = b // n
        return ow, oh, bytes(out)


def write_png(path, w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# Stroke font on a 4x6 grid (y up). Only the glyphs the patch needs.
GLYPHS = {
    'A': [[(0, 0), (2, 6), (4, 0)], [(1.0, 2.2), (3.0, 2.2)]],
    'E': [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    'F': [[(4, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]],
    'G': [[(4, 5.2), (2.4, 6), (0.8, 5.2), (0, 3), (0.8, 0.8), (2.4, 0),
           (4, 0.8), (4, 3), (2.2, 3)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'I': [[(0, 6), (4, 6)], [(2, 6), (2, 0)], [(0, 0), (4, 0)]],
    'N': [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    'O': [[(1, 6), (3, 6), (4, 4.8), (4, 1.2), (3, 0), (1, 0), (0, 1.2),
           (0, 4.8), (1, 6)]],
    'P': [[(0, 0), (0, 6), (3.2, 6), (4, 4.6), (3.2, 3.2), (0, 3.2)]],
    'R': [[(0, 0), (0, 6), (3.2, 6), (4, 4.6), (3.2, 3.2), (0, 3.2)],
          [(2.0, 3.2), (4, 0)]],
    'S': [[(4, 5.4), (2.4, 6), (0.8, 5.2), (0.2, 4.2), (1.2, 3.2),
           (2.8, 2.8), (3.8, 1.8), (3.2, 0.6), (1.6, 0), (0, 0.6)]],
    'T': [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    '0': [[(1.2, 6), (2.8, 6), (3.7, 4.8), (3.7, 1.2), (2.8, 0), (1.2, 0),
           (0.3, 1.2), (0.3, 4.8), (1.2, 6)]],
    '3': [[(0.4, 5.8), (2.8, 6), (3.8, 4.8), (3.0, 3.4), (1.6, 3.2)],
          [(3.0, 3.4), (3.9, 1.8), (3.0, 0.2), (0.4, 0.2)]],
    ':': [],
    ' ': [],
}


def draw_glyph(cv, ch, cx, cy, size, angle, color, width_frac=0.20):
    s = size / 6.0
    ca, sa = math.cos(angle), math.sin(angle)

    def xf(px, py):
        sx = (px - 2.0) * s
        sy = -(py - 3.0) * s
        return (cx + sx * ca - sy * sa, cy + sx * sa + sy * ca)

    wdt = size * width_frac
    if ch == ':':
        for py in (1.6, 4.4):
            p = xf(2.0, py)
            cv.circle(p[0], p[1], wdt * 0.62, color)
        return
    for stroke in GLYPHS.get(ch, []):
        for i in range(len(stroke) - 1):
            p1 = xf(*stroke[i])
            p2 = xf(*stroke[i + 1])
            cv.capsule(p1[0], p1[1], p2[0], p2[1], wdt, color)


def arc_text(cv, text, cx, cy, radius, center_angle, total_span, size,
             color, flip=False):
    n = len(text)
    for i, ch in enumerate(text):
        t = 0.5 if n == 1 else i / (n - 1)
        if flip:
            ang = center_angle + total_span / 2 - t * total_span
            rot = ang + math.pi / 2 + math.pi
        else:
            ang = center_angle - total_span / 2 + t * total_span
            rot = ang + math.pi / 2
        x = cx + radius * math.cos(ang)
        y = cy + radius * math.sin(ang)
        draw_glyph(cv, ch, x, y, size, rot, color)


def straight_text(cv, text, cx, cy, size, color, tracking=0.80):
    adv = size * tracking
    total = adv * (len(text) - 1)
    for i, ch in enumerate(text):
        draw_glyph(cv, ch, cx - total / 2 + i * adv, cy, size, 0.0, color)


def U(v):
    return v * SS


def draw_patch():
    cv = Canvas(W, H, DARK)
    cx, cy = U(512), U(512)

    # Patch body: cream rim, amber pinstripe, navy field.
    cv.circle(cx, cy, U(492), CREAM)
    cv.circle(cx, cy, U(462), NAVY)
    cv.ring(cx, cy, U(462), U(452), AMBER)

    # Orbit ring behind the moon, then the moon disc over its middle.
    cv.ellipse_arc(U(512), U(545), U(300), U(95), U(10), TEAL,
                   0.0, 2 * math.pi)
    cv.circle(U(512), U(485), U(228), CREAM)

    # Owl silhouette (navy on the cream moon).
    cv.ellipse(U(512), U(535), U(145), U(165), NAVY)
    cv.polygon([(U(402), U(452)), (U(434), U(366)), (U(476), U(434))], NAVY)
    cv.polygon([(U(622), U(452)), (U(590), U(366)), (U(548), U(434))], NAVY)

    # Operator headset: bold teal band, big amber ear cups, mic ball at beak.
    cv.ellipse_arc(U(512), U(482), U(158), U(145), U(18), TEAL,
                   math.pi, 2 * math.pi)
    for ex in (U(360), U(664)):
        cv.circle(ex, U(498), U(32), AMBER)
        cv.circle(ex, U(498), U(14), NAVY)
        cv.circle(ex, U(498), U(5), CREAM)
    cv.capsule(U(664), U(514), U(568), U(548), U(12), TEAL)
    cv.circle(U(560), U(550), U(12), NAVY)
    cv.circle(U(556), U(546), U(4), CREAM)

    # Eyes are the console lamps: amber discs in teal bezels with tick marks.
    for ex in (U(463), U(561)):
        cv.circle(ex, U(482), U(43), AMBER)
        cv.ring(ex, U(482), U(56), U(47), TEAL)
        cv.circle(ex, U(482), U(16), NAVY)
        cv.circle(ex - U(13), U(468), U(6), CREAM)
        for tx, ty in ((0, -66), (0, 66), (-66, 0), (66, 0)):
            cv.capsule(ex + U(tx) * 0.92, U(482) + U(ty) * 0.92,
                       ex + U(tx) * 1.08, U(482) + U(ty) * 1.08, U(8), CREAM)
    # Beak.
    cv.polygon([(U(495), U(514)), (U(529), U(514)), (U(512), U(542))], AMBER)
    # Wings resting on the console: the operator at work.
    cv.ellipse(U(388), U(618), U(40), U(64), AMBER)
    cv.ellipse(U(636), U(618), U(40), U(64), AMBER)

    # Chest panel: cream plate with a teal circuit trace (the machine cue).
    cv.rrect(U(452), U(572), U(572), U(648), U(18), CREAM)
    cv.capsule(U(472), U(606), U(500), U(606), U(8), TEAL)
    cv.capsule(U(500), U(606), U(512), U(592), U(8), TEAL)
    cv.capsule(U(512), U(592), U(524), U(618), U(8), TEAL)
    cv.capsule(U(524), U(618), U(552), U(606), U(8), TEAL)
    cv.circle(U(512), U(634), U(7), NAVY)

    # Front sweep of the orbit, passing low in front of the owl.
    cv.ellipse_arc(U(512), U(545), U(300), U(95), U(10), TEAL,
                   math.radians(5), math.radians(175))

    # Console desk: amber trapezoid with keyboard and buttons.
    cv.polygon([(U(320), U(650)), (U(704), U(650)), (U(728), U(716)),
                (U(296), U(716))], AMBER)
    cv.rrect(U(452), U(668), U(572), U(698), U(8), CREAM)
    for kx in (U(472), U(496), U(520), U(544)):
        cv.circle(kx, U(679), U(5), NAVY)
        cv.circle(kx, U(691), U(5), NAVY)
    cv.circle(U(376), U(684), U(13), NAVY)
    cv.circle(U(414), U(684), U(8), NAVY)
    # Monitor on the desk: navy frame, teal screen with a cream crescent.
    cv.rrect(U(640), U(652), U(656), U(666), U(4), NAVY)
    cv.rrect(U(600), U(590), U(696), U(654), U(10), NAVY)
    cv.rrect(U(610), U(600), U(686), U(644), U(6), TEAL)
    cv.circle(U(644), U(622), U(14), CREAM)
    cv.circle(U(652), U(618), U(12), TEAL)

    # Three stars on the orbit / field.
    cv.star4(U(238), U(292), U(21), AMBER)
    cv.star4(U(790), U(306), U(17), CREAM)
    cv.star4(U(802), U(618), U(19), AMBER)
    cv.star4(U(222), U(620), U(15), CREAM)

    # Lettering.
    arc_text(cv, "NIGHT SHIFT", cx, cy, U(398), -math.pi / 2,
             math.radians(118), U(62), CREAM)
    arc_text(cv, "OPERATOR", cx, cy, U(398), math.pi / 2,
             math.radians(92), U(62), CREAM, flip=True)
    cv.star4(U(128), U(512), U(20), AMBER)
    cv.star4(U(896), U(512), U(20), AMBER)

    # The one numeral detail: 03:00 on an amber plate.
    cv.rrect(U(372), U(726), U(652), U(800), U(18), AMBER)
    straight_text(cv, "03:00", U(512), U(763), U(50), NAVY)

    return cv


def main():
    cv = draw_patch()
    w, h, rgb = cv.downsample()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        out = os.path.join("output", "entry.png")
        os.makedirs("output", exist_ok=True)
    n = write_png(out, w, h, rgb)
    print(f"wrote {out}: {w}x{h}, {n} bytes")


if __name__ == "__main__":
    main()
