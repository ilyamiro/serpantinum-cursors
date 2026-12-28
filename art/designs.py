from math import cos, pi, sin

FILL, LINE, ACCENT = "#ff0000", "#00ff00", "#0000ff"


def mix(a, b, part):
    one, two = ([int(color[at:at + 2], 16) for at in (1, 3, 5)] for color in (a, b))
    return "#" + "".join("%02x" % round(x * (1 - part) + y * part) for x, y in zip(one, two))


class Kit:
    outline = 1.5
    join = "round"
    shaft = 2.6
    body = FILL
    mark = ACCENT
    rim = LINE
    frames = 36
    delay = 30
    tip = (6, 4)

    def path(self, d, color=None, soft=0.0, turn="", bare=False):
        return ("path", d, color or self.body, soft, turn, bare)

    def line(self, d, width=None, color=None, turn="", cap="round", bare=False):
        return ("line", d, color or self.body, width or self.shaft, turn, bare, cap)

    def draw(self, parts, outline=None):
        outline = self.outline if outline is None else outline
        under, over = [], []
        for part in parts:
            kind, d, color, width, turn, bare = part[:6]
            turn = f' transform="{turn}"' if turn else ""
            join = f'stroke-linejoin="{self.join}" stroke-miterlimit="8"'
            if kind == "path":
                if not bare:
                    under.append(f'<path d="{d}" fill="{self.rim}" stroke="{self.rim}" stroke-width="{width + 2 * outline}" {join}{turn}/>')
                over.append(f'<path d="{d}" fill="{color}" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{turn}/>')
            else:
                cap = part[6]
                if not bare:
                    more = "square" if cap == "butt" else cap
                    under.append(f'<path d="{d}" fill="none" stroke="{self.rim}" stroke-width="{width + 2 * outline}" stroke-linecap="{more}" {join}{turn}/>')
                over.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="{cap}" stroke-linejoin="round"{turn}/>')
        return "".join(under + over)

    def ring(self, x, y, r):
        return f"M{x - r} {y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"

    def arc(self, x, y, r, start, end):
        a, b = (start * pi / 180, end * pi / 180)
        return f"M{x + r * cos(a):.3f} {y + r * sin(a):.3f}A{r} {r} 0 {int(end - start > 180)} 1 {x + r * cos(b):.3f} {y + r * sin(b):.3f}"

    def head(self, x, y, angle, size=1.0):
        return self.path("M0 0L-4.6 -4.4L-4.6 4.4Z", soft=1, turn=f"translate({x} {y}) rotate({angle}) scale({size})")

    def both(self, angle):
        turn = f"rotate({angle} 16 16)"
        return self.draw([
            self.line("M10 16H22", turn=turn),
            self.path("M5 16L10.4 11V21Z", soft=1.2, turn=turn),
            self.path("M27 16L21.6 11V21Z", soft=1.2, turn=turn),
        ]), (16, 16)

    def split(self, angle):
        turn = f"rotate({angle} 16 16)"
        return self.draw([
            self.line("M16 6V26", 2.4, self.mark, turn=turn),
            self.path("M4 16L9.2 11.6V20.4Z", soft=1.2, turn=turn),
            self.path("M28 16L22.8 11.6V20.4Z", soft=1.2, turn=turn),
        ]), (16, 16)

    def badge(self, *parts):
        return self.draw([self.path(self.ring(22.6, 22.6, 5.6), self.mark)]) + self.draw(parts, 0)

    def ink(self, d, width=1.7):
        return self.line(d, width, self.rim, bare=True)

    def with_badge(self, *parts):
        return self.draw(self.pointer(0.86)) + self.badge(*parts), self.tip

    def fingers(self, tops, thumb):
        parts = []
        columns = (12.4, 16.6, 20.7, 24.6)
        for x, top in zip(columns, tops):
            parts.append(self.line(f"M{x} {top}V20", 4.1))
        parts.append(self.line(thumb, 4.1))
        parts.append(self.path("M10.6 18H26.4V20.5C26.4 25.6 23.4 28 18.8 28C14.6 28 12.6 26.4 10.8 23.6Z", soft=0.6))
        for x, a, b in ((14.5, tops[0], tops[1]), (18.65, tops[1], tops[2]), (22.65, tops[2], tops[3])):
            parts.append(self.line(f"M{x} {max(a, b) + .6}V18.2", 0.9, self.rim, bare=True))
        return parts

    def hand(self):
        return self.draw(self.fingers((6, 13.2, 14, 15.2), "M7 17.2L11.4 23")), (12, 4)

    def open_hand(self):
        return self.draw(self.fingers((7.4, 5.8, 7, 9.6), "M6.6 16.4L11.4 23")), (16, 16)

    def fist(self):
        return self.draw(self.fingers((13.4, 12.6, 13, 14.2), "M9.4 18.6L11.6 22.6")), (16, 16)

    def beam(self, angle=0):
        turn = f"rotate({angle} 16 16)"
        return self.draw([self.line("M12 6.4C14.6 6.4 16 7.4 16 9.4V22.6C16 24.6 14.6 25.6 12 25.6M20 6.4C17.4 6.4 16 7.4 16 9.4M20 25.6C17.4 25.6 16 24.6 16 22.6", 2.1, turn=turn)]), (16, 16)

    def cross(self):
        return self.draw([self.line("M16 5.4V12M16 20V26.6M5.4 16H12M20 16H26.6", 2.2), self.path(self.ring(16, 16, 1.3), self.mark)]), (16, 16)

    def plus(self):
        return self.draw([self.line("M16 7V25M7 16H25", 4.4)]), (16, 16)

    def ban(self):
        return self.draw([self.line(self.ring(16, 16, 8.4), 3.2, self.mark), self.line("M10.2 10.2L21.8 21.8", 3.2, self.mark)]), (16, 16)

    def four(self):
        parts = [self.line("M16 9V23M9 16H23")]
        for angle in (0, 90, 180, 270):
            parts.append(self.path("M27.4 16L22.8 11.9V20.1Z", soft=1.2, turn=f"rotate({angle} 16 16)"))
        return self.draw(parts + [self.path(self.ring(16, 16, 1.2), self.mark)]), (16, 16)

    def lens(self, d):
        return self.draw([
            self.line("M19.4 19.4L26 26", 3.8, self.mark),
            self.path(self.ring(14, 14, 7)),
        ]) + self.draw([self.ink(d, 2)], 0), (14, 14)

    def picker(self):
        return self.draw([
            self.line("M6.4 25.6L8.2 21.8L17 13", 3.2),
            self.line("M15 10.6L21.4 17", 3, self.mark),
            self.line("M19.6 12.4L23.6 8.4", 5, self.mark),
        ]), (5, 27)

    def up(self):
        return self.draw([self.line("M16 12V26", 3), self.path("M16 5L9.6 12.6H22.4Z", soft=1.6)]), (16, 4)

    def pen(self):
        return self.draw([
            self.path("M5.6 26.4L7.6 19.6L12.4 24.4Z", self.mark, 0.8),
            self.path("M8.6 18.6L20 7.2A2.6 2.6 0 0 1 23.6 7.2L24.8 8.4A2.6 2.6 0 0 1 24.8 12L13.4 23.4Z", soft=0.8),
        ]), (5, 27)

    def kill(self):
        return self.draw([self.line("M9 9L23 23M23 9L9 23", 4, self.mark)]), (16, 16)

    def spinner(self, x, y, r, width, at):
        turn = 360 * at
        grow = 150 + 90 * sin(2 * pi * at)
        return self.draw([
            self.line(self.ring(x, y, r), width, self.body),
        ]) + self.draw([self.line(self.arc(x, y, r, turn, turn + grow), width, self.mark, bare=True)], 0)

    def shapes(self):
        out = {
            "default": (self.draw(self.pointer()), self.tip),
            "right_ptr": (f'<g transform="translate(32 0) scale(-1 1)">{self.draw(self.pointer())}</g>', (32 - self.tip[0], self.tip[1])),
            "pointer": self.hand(), "grab": self.open_hand(), "grabbing": self.fist(),
            "text": self.beam(), "vertical-text": self.beam(90), "crosshair": self.cross(), "cell": self.plus(),
            "not-allowed": self.ban(), "all-scroll": self.four(),
            "ew-resize": self.both(0), "ns-resize": self.both(90), "nwse-resize": self.both(45), "nesw-resize": self.both(-45),
            "col-resize": self.split(0), "row-resize": self.split(90),
            "zoom-in": self.lens("M14 10.8V17.2M10.8 14H17.2"), "zoom-out": self.lens("M10.8 14H17.2"),
            "color-picker": self.picker(), "up-arrow": self.up(), "pencil": self.pen(), "X_cursor": self.kill(),
            "copy": self.with_badge(self.ink("M22.6 19.8V25.4M19.8 22.6H25.4")),
            "alias": self.with_badge(self.ink("M20.4 24.8L24.6 20.6M21.4 20.4H24.8V23.8")),
            "context-menu": self.with_badge(self.ink("M20 20.8H25.2M20 24.4H25.2")),
            "no-drop": self.with_badge(self.ink("M20.4 20.4L24.8 24.8M24.8 20.4L20.4 24.8")),
            "help": self.with_badge(self.ink("M20.9 21.2A1.75 1.75 0 1 1 22.6 22.9V23.6", 1.5), self.path(self.ring(22.6, 25.7, .9), self.rim, bare=True)),
        }
        out["wait"] = [(self.wait(at / self.frames), (16, 16)) for at in range(self.frames)]
        out["progress"] = [(self.draw(self.pointer(0.86)) + self.busy(at / self.frames), self.tip) for at in range(self.frames)]
        return out

    def wait(self, at):
        return self.spinner(16, 16, 8.4, 4, at)

    def busy(self, at):
        return self.spinner(22.8, 22.8, 4.3, 2.8, at)


class Serpent(Kit):
    outline = 1.4
    shaft = 2.8
    tip = (6, 4)

    def pointer(self, size=1.0):
        turn = f"translate(6.6 4.8) scale({size}) rotate(-32)"
        body = "M0 10C0 15 6.6 13.6 6 18C5.5 21.4 -1.4 19.6 -2.6 23.4"
        return [
            self.line(body, 3.9, turn=turn),
            self.line(body, 1.1, self.mark, turn, bare=True),
            self.path("M0 0L6 8.6C7.4 10.8 6 13 3.4 13H-3.4C-6 13 -7.4 10.8 -6 8.6Z", soft=0.8, turn=turn),
        ] + [self.path(self.ring(side * 2.7, 7.6, 1.05), self.rim, turn=turn, bare=True) for side in (-1, 1)]

    def snake(self, x, y, r, width, at):
        turn = 360 * at
        steps, body = 26, []
        for index in range(steps):
            a = turn - 302 * (1 - index / steps)
            body.append(self.line(self.arc(x, y, r, a, a + 13), width * (0.3 + 0.7 * min(1, index / steps * 1.7))))
        a = turn * pi / 180
        px, py = x + r * cos(a), y + r * sin(a)
        place = f"translate({px:.3f} {py:.3f}) rotate({turn + 98:.2f}) scale({width / 4})"
        body.append(self.path("M5.2 0C4 -1.6 1.4 -3 -1 -2.9C-2.8 -2.8 -3.4 -1.6 -3.4 0C-3.4 1.6 -2.8 2.8 -1 2.9C1.4 3 4 1.6 5.2 0Z", soft=.4, turn=place))
        eyes = [self.path(self.ring(1, side, .55), self.rim, turn=place, bare=True) for side in (-1.3, 1.3)]
        scales = []
        for index in range(1, 6):
            b = (turn - index * 44) * pi / 180
            scales.append(self.path(self.ring(round(x + r * cos(b), 3), round(y + r * sin(b), 3), width * .2 * (1 - index * .1)), self.mark, bare=True))
        return self.draw(body + scales + eyes)

    def wait(self, at):
        return self.snake(16, 16, 8.4, 4.2, at)

    def busy(self, at):
        return self.snake(22.8, 22.8, 4.6, 2.7, at)


class Facet(Kit):
    outline = 1.1
    join = "miter"
    shaft = 2.2
    tip = (5, 4)
    shade = mix(FILL, LINE, 0.34)

    def pointer(self, size=1.0):
        turn = f"translate(6.2 5.2) scale({size})"
        return [
            self.path("M0 0L4.6 20.4L9.4 10.8Z", turn=turn),
            self.path("M0 0L9.4 10.8L19.4 8.2Z", self.shade, turn=turn),
            self.path("M4.6 20.4L9.4 10.8L6.6 9.4Z", self.mark, turn=turn, bare=True),
        ]

    def both(self, angle):
        turn = f"rotate({angle} 16 16)"
        return self.draw([
            self.line("M10 16H22", turn=turn, cap="butt"),
            self.path("M4 16L11 10V16Z", turn=turn), self.path("M4 16L11 22V16Z", self.shade, turn=turn),
            self.path("M28 16L21 10V16Z", turn=turn), self.path("M28 16L21 22V16Z", self.shade, turn=turn),
        ]), (16, 16)

    def four(self):
        parts = [self.line("M16 9V23M9 16H23", cap="butt")]
        for angle in (0, 90, 180, 270):
            turn = f"rotate({angle} 16 16)"
            parts += [self.path("M28 16L22.4 11.2V16Z", turn=turn), self.path("M28 16L22.4 20.8V16Z", self.shade, turn=turn)]
        return self.draw(parts), (16, 16)

    def gem(self, x, y, r, at):
        corners = [(x + r * cos(pi / 3 * k + pi / 6), y + r * sin(pi / 3 * k + pi / 6)) for k in range(6)]
        lit = at * 6
        parts = []
        for k in range(6):
            a, b = corners[k], corners[(k + 1) % 6]
            away = min((k - lit) % 6, (lit - k) % 6)
            color = mix(ACCENT, FILL if k % 2 else self.shade, min(1, away / 1.6))
            parts.append(self.path(f"M{x} {y}L{a[0]:.3f} {a[1]:.3f}L{b[0]:.3f} {b[1]:.3f}Z", color))
        return self.draw(parts)

    def wait(self, at):
        return self.gem(16, 16, 10, at)

    def busy(self, at):
        return self.gem(23, 23, 5.8, at)


class Sticker(Kit):
    outline = 2.1
    shaft = 3.4
    body = ACCENT
    mark = FILL
    rim = LINE
    tip = (6, 5)

    def pointer(self, size=1.0):
        turn = f"translate(8 7) scale({size})"
        return [
            self.path("M0 0L14.6 7.2L8 9.6L5 16Z", soft=4.2, turn=turn),
            self.path("M.6 .6L6.2 3.4", FILL, 1.6, turn=turn, bare=True),
        ]

    def wait(self, at):
        return self.bounce(16, 16, 7, 2.9, at)

    def busy(self, at):
        return self.bounce(23.4, 23.6, 3.7, 1.55, at)

    def bounce(self, x, y, gap, r, at):
        parts = []
        for k in range(3):
            lift = max(0, sin(2 * pi * (at - k * 0.14))) * gap * .8
            parts.append(self.path(self.ring(x + (k - 1) * gap, y - lift + gap * .25, r), ACCENT if k != 1 else FILL))
        return self.draw(parts, self.outline * (1 if r > 2 else .62))


OWN = {"serpent": Serpent(), "facet": Facet(), "sticker": Sticker()}
