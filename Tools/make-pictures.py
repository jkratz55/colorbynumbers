#!/usr/bin/env python3
"""Draws the pictures that ship with the app.

Every picture is original pixel art defined in this file, either as rows of
characters or as a small scene assembled from shapes and sprites. Running the
script rewrites ColorByNumbers/Resources/Puzzles/puzzle-*.json:

    python3 Tools/make-pictures.py
    Tools/picture-tool.sh sheet ColorByNumbers/Resources/Puzzles sheet.png   # look at them

To add a picture, draw it below and add it to PICTURES. A picture can also be
written straight into a puzzle-*.json by hand; this script only touches the files
it generates itself.
"""

import json
import math
import pathlib

OUTPUT = pathlib.Path(__file__).resolve().parent.parent / "ColorByNumbers" / "Resources" / "Puzzles"

# One shared set of colors, so sprites can be dropped into scenes as they are.
COLORS = {
    "r": "#E53935",  # red
    "R": "#B71C1C",  # dark red
    "p": "#F06292",  # pink
    "P": "#F8BBD0",  # pale pink
    "o": "#FB8C00",  # orange
    "O": "#D84315",  # burnt orange
    "a": "#FFB74D",  # apricot
    "y": "#FDD835",  # yellow
    "Y": "#FFF59D",  # pale yellow
    "c": "#FFE0B2",  # cream
    "g": "#43A047",  # green
    "G": "#1B5E20",  # dark green
    "l": "#9CCC65",  # light green
    "L": "#DCEDC8",  # pale green
    "t": "#4DB6AC",  # mint
    "b": "#1E88E5",  # blue
    "B": "#0D47A1",  # dark blue
    "s": "#4FC3F7",  # sky blue
    "S": "#B3E5FC",  # pale blue
    "n": "#1A237E",  # navy
    "v": "#AB47BC",  # violet
    "V": "#6A1B9A",  # dark violet
    "u": "#CE93D8",  # lilac
    "h": "#8D6E63",  # brown
    "H": "#4E342E",  # dark brown
    "e": "#D7CCC8",  # beige
    "k": "#212121",  # black
    "d": "#546E7A",  # slate
    "x": "#90A4AE",  # gray
    "X": "#CFD8DC",  # light gray
    "w": "#FFFFFF",  # white
    "W": "#FFF8E1",  # ivory
}

EMPTY = "."


def sprite(rows, legend="", mirror=False):
    """Checks a drawing and returns it as rows of palette keys.

    `legend` renames the letters used in the drawing ("k=H o=a" turns every k into
    H and every o into a), which lets each drawing use whatever letters read best.
    `mirror` reflects the drawing to make a symmetric picture from its left half.
    """
    width = len(rows[0])
    for index, row in enumerate(rows):
        if len(row) != width:
            raise ValueError(f"row {index} is {len(row)} wide, expected {width}: {row!r}")

    names = dict(pair.split("=") for pair in legend.split())
    result = []
    for row in rows:
        converted = ""
        for symbol in row:
            if symbol == EMPTY:
                converted += EMPTY
            else:
                key = names.get(symbol, symbol)
                if key not in COLORS:
                    raise ValueError(f"no color for {symbol!r} in row {row!r}")
                converted += key
        result.append(converted + converted[::-1] if mirror else converted)
    return result


class Canvas:
    """A grid to paint scenes on."""

    def __init__(self, width, height, fill=EMPTY):
        self.width = width
        self.height = height
        self.cells = [[fill] * width for _ in range(height)]

    def put(self, x, y, key, over=None):
        """Paints one cell. With `over`, only if the cell currently has one of those colors."""
        if 0 <= x < self.width and 0 <= y < self.height:
            if over is None or self.cells[y][x] in over:
                self.cells[y][x] = key

    def rect(self, x, y, width, height, key, over=None):
        for row in range(y, y + height):
            for column in range(x, x + width):
                self.put(column, row, key, over)

    def fill(self, inside, key, over=None):
        """Paints every cell whose centre (x, y) satisfies `inside`."""
        for row in range(self.height):
            for column in range(self.width):
                if inside(column + 0.5, row + 0.5):
                    self.put(column, row, key, over)

    def circle(self, cx, cy, radius, key, over=None):
        """Fills every cell whose centre lies inside the circle."""
        self.fill(lambda x, y: math.hypot(x - cx, y - cy) <= radius, key, over)

    def ellipse(self, cx, cy, rx, ry, key, over=None):
        """Fills every cell whose centre lies inside the ellipse."""
        self.fill(lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1, key, over)

    def polygon(self, points, key, over=None):
        """Fills every cell whose centre lies inside the polygon."""
        edges = list(zip(points, points[1:] + points[:1]))

        def inside(x, y):
            crossings = 0
            for (x0, y0), (x1, y1) in edges:
                if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                    crossings += 1
            return crossings % 2 == 1

        self.fill(inside, key, over)

    def line(self, x0, y0, x1, y1, key, over=None):
        """A one-cell-wide line from one cell to another."""
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for step in range(steps + 1):
            x = x0 + (x1 - x0) * step / steps
            y = y0 + (y1 - y0) * step / steps
            self.put(math.floor(x + 0.5), math.floor(y + 0.5), key, over)

    def dots(self, points, key, over=None):
        for column, row in points:
            self.put(column, row, key, over)

    def wavy_band(self, top, key, swing=1.0, waves=1.0, shift=0.0):
        """Fills from a gently waving edge near row `top` down to the bottom."""
        for column in range(self.width):
            edge = round(top + swing * math.sin((column / self.width * waves + shift) * 2 * math.pi))
            self.rect(column, edge, 1, self.height - edge, key)

    def stamp(self, rows, x, y):
        """Draws a sprite, leaving the background showing through its empty cells."""
        for dy, row in enumerate(rows):
            for dx, key in enumerate(row):
                if key != EMPTY:
                    self.put(x + dx, y + dy, key)

    def rows(self, mirror=False):
        rows = ["".join(row) for row in self.cells]
        return [row + row[::-1] for row in rows] if mirror else rows


# --- Animals -----------------------------------------------------------------

CAT = sprite([
    ".kk.....",
    "kopk....",
    "koopk...",
    "kooookkk",
    "kooooooo",
    "kooeeboo",
    "kooeeboo",
    "kooooocc",
    "kooocccp",
    "kooocckc",
    ".kooccck",
    "..kkoooo",
    "....kkkk",
], "k=H o=o c=c p=p e=l b=k", mirror=True)

FROG = sprite([
    "..dddd..",
    ".dwwwwd.",
    ".dwwbbd.",
    ".dwwbbd.",
    "ddwwwwdd",
    "dgddddgg",
    "dggggggg",
    "dgpggggg",
    "dggdgggg",
    "dgggdddd",
    ".dggllll",
    "..dddddd",
], "d=G g=g w=w b=k l=L p=p", mirror=True)

LADYBUG = sprite([
    "..k....",
    "...k.kk",
    "...kwkk",
    "...kkkk",
    "...rrrk",
    ".rrrrrk",
    "rrkkrrk",
    "rrkkrrk",
    "rrrrrrk",
    "rrrkkrk",
    "rrrkkrk",
    ".rrrrrk",
    "..rrrrk",
    "....rrk",
], mirror=True)

OWL = sprite([
    ".dd.......",
    ".dbd......",
    ".dbbdddddd",
    ".dbbbbbbbb",
    "dbbbwwwwbb",
    "dbbwwwwwwb",
    "dbbwwkkwwb",
    "dbbwwkkwwy",
    "dbbwwwwwwy",
    "dbbbwwwwyy",
    "dbbbbbbbby",
    "dtbbcccccc",
    "dttbccbccc",
    "dtttbccccc",
    "dtttbccbcc",
    "dtttbccccc",
    "dttbcccbcc",
    ".dtbcccccc",
    ".ddbbccccc",
    "..ddbbbbbb",
    "...ddddddd",
    "....yyy...",
], "d=H b=h c=c w=w k=k y=o t=e", mirror=True)

FOX = sprite([
    "d.........",
    "dd........",
    "dod.......",
    "dowd......",
    "dowod.....",
    "doowoddddd",
    "dooooooooo",
    "dooooooooo",
    "dookkooooo",
    "dwokkooooo",
    "dwwooooooo",
    "dwwwoooooo",
    ".dwwwwoooo",
    "..dwwwwwoo",
    "...dwwwwkk",
    "....dwwwwk",
    ".....ddddd",
], "d=H o=o w=w k=k", mirror=True)

BUTTERFLY = sprite([
    "......k...",
    ".......k..",
    ".kkkk...kk",
    "kppppkk.kk",
    "kpbbbppkkk",
    "kpbyybbpkk",
    "kpbyybbpkk",
    "kppbbbppkk",
    ".kpppppkkk",
    "..kkkkkkkk",
    "..kooookkk",
    ".kooyyookk",
    ".kooyyookk",
    ".kooooookk",
    "..kkoookk.",
    "....kkk...",
], "k=k p=v b=s y=y o=o", mirror=True)


def lion():
    """A lion's face in a shaggy mane. Drawn as a half and mirrored."""
    canvas = Canvas(13, 26)

    def mane(x, y):
        dx, dy = x - 13, y - 12.5
        return math.hypot(dx, dy) <= 11.4 + 1.3 * math.cos(math.atan2(dy, dx) * 14)

    canvas.fill(mane, "o")
    canvas.circle(13, 12.5, 9.6, "O", over="o")  # darker fur close to the face

    canvas.circle(4.6, 4.4, 2.8, "a")  # ear
    canvas.circle(5.0, 4.8, 1.4, "p")

    canvas.ellipse(13, 13.6, 7.6, 7.4, "a")  # face
    canvas.dots([(12, 6), (12, 7), (11, 6)], "O")
    canvas.rect(8, 11, 2, 3, "k")  # eye
    canvas.put(8, 11, "w")
    canvas.ellipse(13, 18.2, 4.7, 3.4, "c")  # muzzle
    canvas.rect(11, 15, 2, 1, "H")  # nose
    canvas.dots([(12, 16), (12, 17), (10, 17), (11, 18)], "H")
    canvas.dots([(9, 19), (7, 17)], "o", over="ac")  # whisker spots
    return canvas.rows(mirror=True)


NEST = sprite([
    ".cc....cc.",
    "cocc..ccoc",
    "cccc..cccc",
    "hhhhhhhhhh",
    ".hhhhhhhh.",
])


def dinosaur_land():
    """A long-necked dinosaur in front of a smoking volcano."""
    canvas = Canvas(40, 32, "s")
    canvas.circle(22.5, 4.5, 3.3, "y")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 31, 1)
    canvas.stamp(sprite([".www..", "wwwwww"]), 0, 10)

    # Volcano: a lit side, a shaded side, lava running down from the crater.
    canvas.polygon([(-3, 24), (6, 7), (13, 7), (22, 24)], "h")
    canvas.polygon([(10, 7), (13, 7), (22, 24), (14, 24)], "H")
    canvas.rect(6, 7, 7, 1, "r")
    canvas.line(7, 8, 5, 13, "r")
    canvas.line(9, 8, 9, 15, "o")
    canvas.line(10, 8, 10, 11, "r")
    canvas.line(12, 8, 14, 13, "r")
    canvas.circle(9.5, 4.5, 2.3, "x")
    canvas.circle(12.5, 2.2, 1.9, "x")
    canvas.circle(6.5, 2.0, 1.3, "x")

    canvas.wavy_band(21, "l", swing=1.6, waves=1.5, shift=0.4)  # far hills
    canvas.wavy_band(25, "g", swing=0.8, waves=2.0)             # meadow

    # Palm tree.
    canvas.line(37, 27, 36, 14, "h")
    canvas.line(38, 27, 37, 14, "h")
    for end_x, end_y in [(31, 13), (32, 17), (39, 17), (40, 12), (33, 10), (39, 10)]:
        canvas.line(36, 13, end_x, end_y, "G")
        canvas.line(37, 13, end_x, end_y + 1, "G")

    # The dinosaur: far legs first, then tail, body, neck and head.
    canvas.rect(17, 23, 3, 5, "V")
    canvas.rect(25, 22, 3, 6, "V")
    canvas.polygon([(13, 18), (3, 24.5), (3, 26.5), (14, 23.5)], "v")
    canvas.ellipse(19.5, 20.5, 7.6, 4.9, "v")
    canvas.polygon([(22, 17), (28, 7), (31.5, 8), (27, 21)], "v")
    canvas.ellipse(31, 7.2, 3.6, 2.4, "v")
    canvas.rect(13, 23, 3, 6, "v")
    canvas.rect(21, 23, 3, 6, "v")
    canvas.ellipse(19.5, 24.2, 6.5, 2.2, "u", over="v")  # belly
    canvas.polygon([(24.5, 17), (28.5, 9), (30, 10), (27, 20)], "u", over="v")
    canvas.dots([(15, 18), (18, 17), (21, 17), (17, 20), (20, 19), (12, 20), (9, 22), (26, 9), (24, 13)], "V", over="v")
    canvas.put(32, 6, "H")
    canvas.dots([(32, 8), (33, 8)], "V")

    # A nest of eggs, grass tufts and a flying reptile.
    canvas.stamp(NEST, 1, 26)
    canvas.dots([(12, 27), (13, 26), (30, 28), (31, 27), (32, 28), (16, 30), (27, 30), (28, 29), (34, 30), (19, 29)],
                "G", over="g")
    canvas.stamp(sprite(["H...H", ".HHH.", "..H.."]), 16, 8)
    return canvas.rows()

def rainbow_butterfly():
    """A big butterfly with banded wings over a row of flowers. Drawn as a half and mirrored."""
    canvas = Canvas(24, 44, "S")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 1, 1)

    # Meadow and flowers.
    canvas.wavy_band(40, "l", swing=0.6, waves=1.0, shift=0.25)
    for column, top, key in [(2, 36, "r"), (8, 37, "y"), (14, 36, "p"), (20, 37, "o")]:
        canvas.rect(column + 1, top + 2, 1, 44 - top, "g")
        canvas.rect(column, top, 3, 2, key)
        canvas.put(column + 1, top - 1, key)
    canvas.dots([(5, 42), (11, 43), (17, 42), (23, 43), (0, 43)], "g", over="l")

    # Upper wing: bands that shrink toward the body.
    for cx, cy, rx, ry, key in [(13, 13.5, 10.6, 10.2, "n"), (14, 14, 9.1, 8.7, "b"), (15.6, 14.6, 7.0, 6.6, "s"),
                                (17.4, 15.2, 4.9, 4.5, "y"), (19.4, 15.8, 2.8, 2.5, "o")]:
        canvas.ellipse(cx, cy, rx, ry, key)
    # Lower wing.
    for cx, cy, rx, ry, key in [(15.2, 28.6, 8.2, 8.6, "n"), (16, 28.2, 6.9, 7.2, "v"), (17.3, 27.6, 5.2, 5.4, "p"),
                                (18.9, 27, 3.3, 3.4, "P")]:
        canvas.ellipse(cx, cy, rx, ry, key)
    canvas.rect(19, 26, 2, 2, "r")

    # White spots along the dark edge of each wing.
    for step in range(8):
        angle = math.radians(105 + step * 21)
        canvas.put(math.floor(13 + 9.9 * math.cos(angle)), math.floor(13.5 + 9.5 * math.sin(angle)), "w", over="n")
    for step in range(6):
        angle = math.radians(20 + step * 28)
        canvas.put(math.floor(15.2 + 7.6 * math.cos(angle)), math.floor(28.6 + 8.0 * math.sin(angle)), "w", over="n")

    # Body, head and one antenna; mirroring makes the other.
    canvas.rect(23, 10, 1, 27, "H")
    canvas.rect(23, 13, 1, 2, "h")
    canvas.rect(23, 18, 1, 2, "h")
    canvas.rect(23, 23, 1, 2, "h")
    canvas.rect(23, 28, 1, 2, "h")
    canvas.circle(24, 8.5, 2.1, "H")
    canvas.line(22, 6, 19, 2, "H")
    canvas.rect(18, 1, 2, 1, "H")
    return canvas.rows(mirror=True)


# --- Under the sea -----------------------------------------------------------

FISH = sprite([
    "......ddddd...b.",
    "d...ddoooooddd..",
    "dd.dooyooooooodd",
    "dyddoyyoooowkood",
    "dyyooyyoooowwood",
    "dyyooyyooooooood",
    "dyddoyyoooooodd.",
    "dd.dooyooooodd..",
    "d...ddooooodd..b",
    "......ddddd.....",
], "o=o y=y w=w k=k d=O b=S")

WHALE = sprite([
    "....s.s.............",
    ".....s.........dd.dd",
    "...dddddddd....dbbbd",
    "..dbbbbbbbbdd...dbd.",
    ".dbbbbbbbbbbbdddbd..",
    "dbbbbbbbbbbbbbbbbd..",
    "dbwkbbbbbbbbbbbbd...",
    "dbbbbbbbbbbbbbbdd...",
    "dllbbbbbbbbbbbd.....",
    "dlllllbbbbbbdd......",
    ".dllllllllldd.......",
    "..ddddddddd.........",
], "b=b l=S d=B w=w k=k s=s")

CRAB = sprite([
    ".dd...ww.",
    "drrd..wk.",
    "dr.d..d..",
    "drrd..d..",
    ".drd.dddd",
    "..dddrrrr",
    "...drrrrr",
    ".dddrrrrr",
    "d..drrrkk",
    ".dd.ddddd",
    "d..d.....",
], "r=r d=R w=w k=k", mirror=True)

OCTOPUS = sprite([
    "....ddddd",
    "..ddppppp",
    ".dppppppp",
    ".dpplpppp",
    "dppppwwpp",
    "dppppwkpp",
    "dppppwwpp",
    "dppppppdp",
    "dpppppppd",
    ".dppppppp",
    ".pp.ppp.p",
    ".pp.ppp.p",
    "ppd.ppd.p",
    "pd..dd..d",
    "d........",
], "p=v d=V w=w k=k l=u", mirror=True)

SMALL_FISH = sprite([
    "..vvv...v",
    ".vvvvv.vv",
    "vkvvvvvvv",
    ".vvvvv.vv",
    "..vvv...v",
])

PINK_FISH = sprite([
    "p...ppp..",
    "pp.ppppp.",
    "pppppppkp",
    "pp.ppppp.",
    "p...ppp..",
])

STARFISH = sprite([
    "..o..",
    "ooooo",
    ".ooo.",
    ".o.o.",
    "o...o",
])

STRIPED_FISH = sprite([
    "...yyyy...",
    "..ywyywy.y",
    ".yywyywyyy",
    "ykywyywyy.",
    ".yywyywyyy",
    "..ywyywy.y",
    "...yyyy...",
])

JELLYFISH = sprite([
    "..ppp..",
    ".ppppp.",
    "pwppppp",
    "ppppppp",
    "p.p.p.p",
    ".p.p.p.",
    "p.p.p.p",
    ".p...p.",
])


PINK_CORAL = sprite([
    ".p.....p.",
    ".p..p..p.",
    ".pp.p.pp.",
    "..p.p.p..",
    "p.ppppp.p",
    "pp.ppp.pp",
    ".pppppp..",
    "..pppp...",
    "...pp....",
    "...pp....",
])

RED_CORAL = sprite([
    "r.r.r.r",
    "r.r.r.r",
    "rrr.rrr",
    ".r.r.r.",
    ".rrrrr.",
    "..rrr..",
    "...r...",
    "...r...",
    "...r...",
])


def sea_turtle():
    """A turtle seen from above, swimming. Drawn as a half and mirrored."""
    canvas = Canvas(13, 28, "s")
    for column, row in [(1, 1), (7, 0), (3, 14), (0, 20), (8, 27), (2, 26)]:
        canvas.rect(column, row, 3, 1, "S")

    canvas.polygon([(7, 9), (1.5, 3), (0, 7.5), (3, 12.5), (6, 13)], "l")  # front flipper
    canvas.polygon([(6, 21), (1, 23.5), (1.5, 26.5), (7, 25)], "l")       # back flipper
    canvas.dots([(2, 6), (3, 9), (4, 7), (3, 24), (5, 23)], "t")
    canvas.ellipse(13, 4.2, 3.4, 3.7, "l")  # head
    canvas.put(11, 3, "k")
    canvas.dots([(12, 1), (11, 5)], "t")
    canvas.polygon([(12, 25), (13, 25), (13, 27.6)], "l")  # tail

    # Shell: a brown rim, then plates divided by dark lines.
    canvas.ellipse(13, 15.5, 9.2, 10.2, "h")
    canvas.ellipse(13, 15.5, 8.2, 9.2, "g")
    for row in (10, 15, 20):
        canvas.rect(10, row, 3, 1, "G")
    canvas.line(10, 8, 10, 23, "G", over="g")
    canvas.line(10, 10, 6, 8, "G", over="g")
    canvas.line(9, 15, 5, 15, "G", over="g")
    canvas.line(10, 20, 6, 22, "G", over="g")
    canvas.dots([(12, 8), (12, 12), (12, 13), (12, 17), (12, 18), (12, 22),
                 (8, 11), (7, 12), (7, 18), (8, 19), (8, 8), (8, 23)], "l", over="g")
    return canvas.rows(mirror=True)


def seaweed(canvas, column, top, bottom, key):
    """A strand that sways two cells left, two cells right."""
    for row in range(top, bottom):
        canvas.put(column + (1 if row % 4 < 2 else 0), row, key)


def coral_reef():
    """A busy reef: corals, seaweed, a jellyfish and plenty of fish."""
    canvas = Canvas(40, 34, "b")
    for column in range(40):
        shallow = round(6 + 1.2 * math.sin(column / 40 * 4 * math.pi))
        canvas.rect(column, 0, 1, shallow, "s")
    canvas.wavy_band(22, "B", swing=1.5, waves=1.5, shift=0.15)
    canvas.wavy_band(30, "c", swing=1.0, waves=1.0, shift=0.3)
    canvas.dots([(2, 32), (7, 33), (12, 32), (17, 33), (22, 31), (25, 33), (31, 32), (36, 33), (38, 31), (15, 31)], "a",
                over="c")

    seaweed(canvas, 0, 21, 31, "g")
    seaweed(canvas, 2, 25, 31, "l")
    seaweed(canvas, 12, 23, 30, "l")
    seaweed(canvas, 38, 16, 31, "g")

    canvas.stamp(PINK_CORAL, 3, 22)
    canvas.stamp(STARFISH, 12, 29)
    for column, top in [(17, 26), (19, 23), (21, 27)]:  # tube corals
        canvas.rect(column, top, 2, 32 - top, "v")
        canvas.rect(column, top, 2, 1, "p")
    canvas.ellipse(27.5, 31.6, 4.7, 3.7, "o")  # brain coral
    canvas.fill(lambda x, y: (int(x) + 2 * (int(y) % 2)) % 4 < 2 and int(y) % 2 == 1, "O", over="o")
    canvas.stamp(RED_CORAL, 32, 23)

    canvas.dots([(3, 3), (4, 6), (2, 9), (17, 2), (18, 5), (16, 8), (37, 4), (36, 8), (38, 12), (20, 21), (19, 19),
                 (20, 17), (25, 14), (11, 12)], "S")

    canvas.stamp(FISH, 20, 3)
    canvas.stamp(JELLYFISH, 4, 8)
    canvas.stamp(STRIPED_FISH, 12, 13)
    canvas.stamp(SMALL_FISH, 28, 15)
    canvas.stamp(PINK_FISH, 23, 21)
    canvas.stamp(SMALL_FISH, 1, 17)
    return canvas.rows()

TREASURE_CHEST = sprite([
    "..yyyy..",
    ".HHHHHH.",
    "HhhhhhhH",
    "HhhyyhhH",
    "HhhhhhhH",
    "HHHHHHHH",
])


def submarine():
    """A yellow submarine exploring the sea bed."""
    canvas = Canvas(48, 40, "s")
    canvas.wavy_band(8, "b", swing=1.2, waves=2.0)
    canvas.wavy_band(25, "B", swing=1.5, waves=1.5, shift=0.3)
    canvas.wavy_band(35, "c", swing=0.8, waves=1.2, shift=0.6)
    canvas.dots([(3, 38), (9, 37), (16, 39), (23, 38), (30, 39), (36, 37), (42, 38), (46, 36), (12, 36)], "a", over="c")

    seaweed(canvas, 10, 24, 36, "g")
    seaweed(canvas, 12, 28, 36, "l")
    seaweed(canvas, 33, 26, 37, "g")
    seaweed(canvas, 45, 22, 36, "l")
    canvas.stamp(PINK_CORAL, 0, 26)
    canvas.stamp(RED_CORAL, 37, 28)
    canvas.stamp(TREASURE_CHEST, 21, 32)
    canvas.stamp(STARFISH, 15, 35)
    canvas.stamp(STRIPED_FISH, 36, 3)
    canvas.stamp(PINK_FISH, 1, 3)
    canvas.stamp(SMALL_FISH, 38, 21)

    # Tail fins and propeller.
    canvas.polygon([(11, 19), (5, 13), (5, 25)], "o")
    canvas.rect(3, 15, 2, 9, "d")
    canvas.rect(2, 18, 1, 3, "x")
    # Hull, tower and periscope.
    canvas.rect(24, 3, 1, 7, "d")
    canvas.rect(24, 3, 3, 1, "d")
    canvas.put(27, 3, "Y")
    canvas.ellipse(23, 10.5, 4.6, 2.6, "y")
    canvas.rect(19, 10, 8, 5, "y")
    canvas.rect(21, 11, 4, 2, "S")
    canvas.ellipse(23, 19, 14.5, 6.6, "y")
    canvas.fill(lambda x, y: y > 22, "o", over="y")
    canvas.rect(8, 22, 30, 1, "O", over="o")
    for cx in (14, 22, 30):  # portholes
        canvas.circle(cx, 18, 2.6, "d")
        canvas.circle(cx, 18, 1.6, "S")
        canvas.put(cx - 1, 17, "w")
    canvas.circle(35.5, 19, 1.3, "Y")  # headlamp

    # Bubbles.
    for cx, cy, radius in [(2.5, 11.5, 1.6), (6, 8, 1.1), (1.5, 6.5, 1.1), (31, 6, 1.1), (33.5, 3.5, 1.6)]:
        canvas.circle(cx, cy, radius, "S")
        canvas.put(math.floor(cx - 0.5), math.floor(cy - 0.5), "w")
    return canvas.rows()


# --- Space -------------------------------------------------------------------

ROCKET = sprite([
    ".....d",
    "....dr",
    "...drr",
    "...drr",
    "..drrr",
    "..dwww",
    "..dwww",
    "..dwdd",
    "..dwdb",
    "..dwdb",
    "..dwdd",
    "..dwww",
    ".ddwww",
    "drdwww",
    "drdwww",
    "drdggg",
    "dd.ddd",
    "...yoo",
    "....yo",
    ".....y",
], "w=X r=r b=s d=d y=y o=o g=x", mirror=True)

PLANET = sprite([
    ".s.....oooooo.......",
    ".....oooooooooo...s.",
    "....oooooooooooo....",
    "...dddddddddddddd...",
    "...oooooooooooooo...",
    ".rroooooooooooooorr.",
    "rr.yyyyyyyyyyyyyy.rr",
    ".rrrrrrrrrrrrrrrrrr.",
    "...oooooooooooooo...",
    "...dddddddddddddd...",
    "....oooooooooooo....",
    "..s..oooooooooo.....",
    ".......oooooo....s..",
], "o=a d=O r=u y=c s=y")

ALIEN = sprite([
    ".g.....",
    "..d....",
    "...dddd",
    ".ddgggg",
    "dgggggg",
    "dgkkkgg",
    "dgkkwgg",
    "dggkkgg",
    "dgggggg",
    ".dggggk",
    "..dgggg",
    "...dddd",
], "g=l d=G k=k w=w", mirror=True)

ASTRONAUT = sprite([
    ".......ddddd",
    ".....ddwwwww",
    "....dwwwwwww",
    "...dwwwddddd",
    "...dwwdbbbbb",
    "..dwwdbbsbbb",
    "..dwwdbssbbb",
    "..dwwdbbbbbb",
    "...dwwdbbbbb",
    "...dwwwddddd",
    "....dwwwwwww",
    ".....dxxxxxx",
    "..dddwwwwwww",
    ".dwwdwwwwwww",
    "dwwwdwwddddd",
    "dwwddwwdrryy",
    "dwwd.dwdssss",
    "dood.dwddddd",
    "dood.dwwwwww",
    ".dd..dxxxxxx",
    ".....dwwwwww",
    ".....dwwwwdd",
    ".....dwwwwd.",
    ".....dxxxxd.",
    "....doooood.",
    "....dddddd..",
], "b=B", mirror=True)


def astronaut():
    """An astronaut floating among the stars."""
    canvas = Canvas(28, 28, "n")
    canvas.dots([(1, 1), (5, 3), (2, 8), (24, 2), (26, 6), (22, 9), (1, 15), (26, 14), (3, 21), (0, 26), (6, 25),
                 (22, 20), (20, 26), (25, 11), (9, 0), (19, 1)], "Y")
    canvas.circle(25, 24.5, 2.4, "a")  # a little ringed planet
    canvas.line(22, 25, 27, 23, "u")
    canvas.stamp(ASTRONAUT, 2, 1)
    return canvas.rows()


def solar_system():
    """The sun in one corner and all eight planets on their orbits."""
    canvas = Canvas(40, 40, "n")
    sun_x, sun_y = 0, 40

    def place(radius, degrees):
        angle = math.radians(degrees)
        return sun_x + radius * math.cos(angle), sun_y - radius * math.sin(angle)

    orbits = [10.5, 14.5, 19, 23.5, 30, 37, 43.5, 49]
    for radius in orbits:
        canvas.fill(lambda x, y: abs(math.hypot(x - sun_x, y - sun_y) - radius) < 0.5, "B")
    for degrees in range(4, 90, 7):  # asteroid belt
        x, y = place(26.6 + (degrees % 3) * 0.7, degrees)
        canvas.put(int(x), int(y), "x", over="n")

    canvas.dots([(2, 2), (9, 1), (15, 4), (20, 1), (31, 1), (38, 2), (3, 9), (7, 14), (1, 18), (27, 9), (33, 12),
                 (38, 15), (24, 21), (29, 27), (38, 28), (34, 33), (26, 36), (37, 38), (18, 38), (30, 39), (1, 6),
                 (12, 7), (22, 25), (35, 6)], "Y", over="n")

    canvas.circle(sun_x, sun_y, 8.2, "o")
    canvas.circle(sun_x, sun_y, 6.2, "y")

    x, y = place(orbits[0], 60)   # Mercury
    canvas.circle(x, y, 1.3, "x")
    x, y = place(orbits[1], 22)   # Venus
    canvas.circle(x, y, 1.9, "a")
    x, y = place(orbits[2], 58)   # Earth
    canvas.circle(x, y, 2.4, "b")
    canvas.dots([(int(x) - 1, int(y) - 1), (int(x), int(y) - 1), (int(x), int(y)), (int(x) + 1, int(y) + 1)], "g")
    x, y = place(orbits[3], 28)   # Mars
    canvas.circle(x, y, 1.8, "r")
    x, y = place(orbits[4], 62)   # Jupiter
    canvas.circle(x, y, 4.3, "a")
    for row in (-3, 0, 2):
        canvas.rect(int(x) - 5, int(y) + row, 11, 1, "O", over="a")
    canvas.rect(int(x) + 1, int(y) + 1, 2, 1, "r", over="aO")
    x, y = place(orbits[5], 30)   # Saturn
    canvas.circle(x, y, 3.0, "c")
    canvas.rect(int(x) - 3, int(y) - 1, 7, 1, "a", over="c")
    canvas.line(int(x) - 5, int(y) + 2, int(x) + 5, int(y) - 1, "u")
    x, y = place(orbits[6], 55)   # Uranus
    canvas.circle(x, y, 2.4, "t")
    x, y = place(orbits[7], 40)   # Neptune
    canvas.circle(x, y, 2.3, "s")

    # A comet passing by, tail pointing away from the sun.
    canvas.circle(5.5, 4.5, 1.2, "w")
    canvas.dots([(6, 3), (7, 2), (8, 1), (9, 0), (7, 3), (8, 2)], "s", over="nY")
    return canvas.rows()


# --- Food --------------------------------------------------------------------

ICE_CREAM = sprite([
    "....r",
    "....r",
    "..ppp",
    ".pppp",
    ".pwpp",
    ".pppp",
    "mmmmm",
    "mmwmm",
    "mmmmm",
    "mmmmm",
    "ccccc",
    ".dccd",
    ".cdcc",
    "..cdc",
    "..dcc",
    "...dc",
    "...cd",
    "....c",
], "p=p m=t c=a d=O r=r w=w", mirror=True)

CUPCAKE = sprite([
    "......r",
    ".....rr",
    "....ppp",
    "..ppppp",
    ".pplppp",
    ".ppppyp",
    "ppypppp",
    "ppppppp",
    "acacaca",
    "acacaca",
    ".cacaca",
    ".cacaca",
    ".cacaca",
], "p=p l=P y=y a=s c=b r=r", mirror=True)

WATERMELON = sprite([
    "grrrrrrrr",
    "glrrrkrrr",
    "glrrrrrrr",
    ".glrrrrkr",
    ".glrkrrrr",
    "..glrrrrr",
    "...gllrrr",
    "....gglll",
    "......ggg",
], "g=G l=L r=r k=k", mirror=True)

APPLE = sprite([
    ".......b.gg...",
    "......b.ggg...",
    "..ddd.b.ddd...",
    ".drrrdbdrrrd..",
    "drrrrrdrrrrrd.",
    "drwwrrrrrrrrd.",
    "drwrrrrrrrrrd.",
    "drrrrrrrrrrrd.",
    "drrrrrrrrrrrd.",
    "drrrrrrrrrrrd.",
    ".drrrrrrrrrd..",
    ".drrrrrrrrrd..",
    "..drrrrrrrd...",
    "...ddrrrdd....",
    ".....ddd......",
], "r=r d=R w=P b=H g=g")


def pizza():
    """A whole pizza with pepperoni, olives, peppers and mushrooms."""
    canvas = Canvas(28, 28)
    canvas.circle(14, 14, 13.7, "a")   # crust
    canvas.circle(14, 14, 11.9, "r")   # sauce peeking out
    canvas.circle(14, 14, 11.1, "y")   # cheese
    for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:  # cut into eight slices
        canvas.line(14 - 11 * dx, 14 - 11 * dy, 14 + 11 * dx, 14 + 11 * dy, "o", over="y")
    canvas.dots([(4, 3), (9, 1), (18, 1), (24, 4), (26, 10), (26, 18), (23, 24), (17, 26), (9, 26), (3, 23), (1, 17),
                 (1, 9)], "o", over="a")  # toasted spots on the crust

    for x, y in [(9.5, 6.5), (19.5, 7.5), (6.5, 15.5), (21.5, 15.5), (10.5, 21.5), (17.5, 20.5)]:  # pepperoni
        canvas.circle(x, y, 1.8, "r")
        canvas.put(int(x), int(y), "R")
    for x, y in [(13, 4), (5, 9), (15, 14), (22, 10), (6, 20), (20, 22)]:  # olives
        canvas.rect(x, y, 2, 2, "k")
    for x, y in [(14, 9), (9, 11), (17, 17), (12, 16), (23, 19), (13, 23)]:  # green pepper
        canvas.dots([(x, y), (x + 1, y), (x + 2, y + 1)], "g", over="yo")
    for x, y in [(4, 12), (17, 11), (9, 18), (20, 4), (15, 20)]:  # mushrooms
        canvas.dots([(x, y), (x + 1, y), (x + 2, y), (x + 1, y + 1)], "c", over="yo")
    return canvas.rows()


def burger():
    """A cheeseburger, layer by layer. Drawn as a half and mirrored."""
    canvas = Canvas(13, 21)
    canvas.fill(lambda x, y: ((x - 13) / 12.6) ** 2 + ((y - 9) / 8.7) ** 2 <= 1 and y < 9, "a")  # top bun
    canvas.rect(0, 8, 13, 1, "o", over="a")
    canvas.dots([(4, 5), (7, 3), (10, 5), (12, 2), (7, 6), (11, 7)], "c")  # sesame seeds

    canvas.rect(1, 15, 12, 3, "H")       # patty
    canvas.put(0, 16, "H")
    canvas.dots([(3, 16), (6, 15), (9, 17), (12, 16)], "h")
    canvas.rect(1, 11, 12, 2, "r")       # tomato
    canvas.rect(0, 13, 13, 2, "y")       # cheese, melting over the patty
    canvas.dots([(2, 15), (3, 15), (2, 16), (9, 15), (10, 15)], "y")
    canvas.rect(0, 9, 13, 2, "l")        # lettuce with a frilly edge
    canvas.dots([(1, 11), (2, 11), (5, 11), (6, 11), (9, 11), (10, 11)], "l")
    canvas.dots([(3, 10), (4, 10), (7, 10), (8, 10), (11, 10), (12, 10)], "g")

    canvas.rect(1, 18, 12, 3, "a")       # bottom bun
    canvas.put(0, 18, "a")
    canvas.rect(2, 20, 11, 1, "o")
    canvas.put(1, 20, EMPTY)
    return canvas.rows(mirror=True)


def birthday_cake():
    """Three tiers, four candles, balloons and presents."""
    canvas = Canvas(34, 40, "S")
    canvas.rect(0, 35, 34, 5, "h")   # table
    canvas.rect(0, 35, 34, 1, "H")

    # Bunting across the top.
    flags = "rygbv"
    for index in range(7):
        left = index * 5
        sag = [1, 2, 3, 3, 3, 2, 1][index]
        canvas.rect(left, sag - 1, 5, 1, "d")
        canvas.rect(left, sag, 4, 1, flags[index % 5])
        canvas.rect(left + 1, sag + 1, 2, 2, flags[index % 5])

    canvas.dots([(8, 8), (26, 9), (2, 20), (30, 22), (7, 14), (27, 16), (1, 28), (32, 28), (9, 6), (24, 6)], "y", over="S")
    canvas.dots([(3, 7), (30, 6), (6, 22), (27, 24), (1, 33), (10, 10), (25, 12)], "p", over="S")

    # Balloons on strings.
    canvas.line(3, 16, 3, 34, "d")
    canvas.circle(3.5, 12.5, 3.3, "r")
    canvas.put(3, 16, "r")
    canvas.put(2, 11, "w")
    canvas.line(30, 14, 30, 34, "d")
    canvas.circle(30.5, 10.5, 3.3, "b")
    canvas.put(30, 14, "b")
    canvas.put(29, 9, "w")

    # The cake on its plate.
    canvas.rect(3, 33, 28, 2, "X")
    tiers = [(5, 25, 24, 8, "p"), (8, 18, 18, 7, "Y"), (11, 12, 12, 6, "t")]
    for left, top, width, height, key in tiers:
        canvas.rect(left, top, width, height, key)
        canvas.rect(left, top, width, 2, "w")  # icing, dripping down the side
        for column in range(left, left + width):
            drip = [2, 0, 1, 0][(column - left) % 4]
            canvas.rect(column, top + 2, 1, drip, "w")
    for column in range(6, 28, 4):   # decorations on each tier
        canvas.rect(column, 30, 2, 2, "P")
    for column in range(9, 25, 3):
        canvas.put(column, 23, "v")
        canvas.put(column + 1, 22, "v")
    for column in range(12, 22, 3):
        canvas.put(column, 16, "y")

    for column, key in [(12, "r"), (15, "b"), (18, "g"), (21, "v")]:  # candles
        canvas.rect(column, 8, 1, 4, key)
        canvas.put(column, 7, "y")
        canvas.put(column, 6, "o")

    # Presents on the table.
    canvas.rect(0, 30, 3, 5, "g")
    canvas.rect(1, 30, 1, 5, "y")
    canvas.rect(31, 31, 3, 4, "v")
    canvas.rect(32, 31, 1, 4, "y")
    return canvas.rows()


HEART_CANDY = sprite([
    ".rr..rr.",
    "rPrrrrrr",
    "rrrrrrrr",
    ".rrrrrr.",
    "..rrrr..",
    "...rr...",
])


def donuts():
    """Four frosted donuts with sprinkles on a checked tablecloth."""
    size = 48
    canvas = Canvas(size, size)

    def cloth(column, row):
        return "S" if (column // 4 + row // 4) % 2 == 0 else "w"

    for row in range(size):
        for column in range(size):
            canvas.put(column, row, cloth(column, row))

    def donut(cx, cy, icing, shine, sprinkles, turn):
        canvas.circle(cx, cy, 10.4, "O")
        canvas.circle(cx, cy, 9.5, "a")

        def iced(x, y):  # the icing has a wavy edge
            angle = math.atan2(y - cy, x - cx)
            return math.hypot(x - cx, y - cy) <= 7.7 + 0.9 * math.sin(6 * angle + turn)

        canvas.fill(iced, icing)
        canvas.fill(lambda x, y: 5.6 <= math.hypot(x - cx, y - cy) <= 6.6
                    and -2.7 <= math.atan2(y - cy, x - cx) <= -1.8, shine, over=icing)
        for index in range(18):
            angle = turn + index * 2.4  # the golden angle spreads the sprinkles out
            reach = 4.5 + (index * 7 % 5) * 0.55
            canvas.put(math.floor(cx + reach * math.cos(angle)), math.floor(cy + reach * math.sin(angle)),
                       sprinkles[index % len(sprinkles)], over=icing)
        canvas.circle(cx, cy, 3.6, "O")
        for row in range(size):  # the tablecloth shows through the hole
            for column in range(size):
                if math.hypot(column + 0.5 - cx, row + 0.5 - cy) <= 2.7:
                    canvas.put(column, row, cloth(column, row))

    donut(12, 12, "p", "P", "wyb", 0.0)
    donut(36, 12, "H", "h", "pys", 1.0)
    donut(12, 36, "Y", "w", "rgb", 2.0)
    donut(36, 36, "v", "u", "ywp", 3.0)
    canvas.stamp(HEART_CANDY, 20, 21)
    return canvas.rows()


def lollipops():
    """Three swirly lollipops and a few wrapped sweets."""
    width, height = 44, 52
    canvas = Canvas(width, height, "L")
    canvas.dots([(22, 3), (3, 24), (40, 27), (5, 36), (38, 37), (27, 14), (15, 44), (30, 43), (2, 2), (42, 2),
                 (20, 12), (1, 50), (42, 51)], "w")
    canvas.dots([(24, 8), (4, 30), (41, 32), (14, 38), (29, 49), (37, 24), (1, 22)], "y")

    def lollipop(cx, cy, radius, keys, rim, arms, twist):
        canvas.rect(cx - 1, cy, 2, height - cy, "w")  # the stick
        canvas.rect(cx, cy, 1, height - cy, "X")
        canvas.circle(cx, cy, radius, rim)
        for row in range(height):
            for column in range(width):
                x, y = column + 0.5 - cx, row + 0.5 - cy
                reach = math.hypot(x, y)
                if reach <= radius - 1:
                    band = math.floor(arms * math.atan2(y, x) / (2 * math.pi) + reach * twist)
                    canvas.put(column, row, keys[band % len(keys)])
        canvas.circle(cx, cy, 1.5, "w")

    lollipop(10, 11, 8.6, "rw", "R", 8, 0.4)
    lollipop(33, 13, 8.6, "bsw", "B", 6, -0.35)
    lollipop(22, 29, 10.2, "roygbv", "p", 12, 0.3)

    canvas.stamp(sprite([  # a bow on the middle stick
        "pp....pp",
        "ppp..ppp",
        "pppRRppp",
        "ppp..ppp",
        "pp....pp",
    ]), 18, 41)

    def sweet(cx, cy, key, stripe):
        canvas.polygon([(cx - 3.5, cy), (cx - 7.6, cy - 2.6), (cx - 7.6, cy + 2.6)], stripe)
        canvas.polygon([(cx + 3.5, cy), (cx + 7.6, cy - 2.6), (cx + 7.6, cy + 2.6)], stripe)
        canvas.ellipse(cx, cy, 4.3, 2.7, key)
        canvas.fill(lambda x, y: int(x - cx + 30) % 3 == 0, stripe, over=key)

    sweet(8.5, 47.5, "o", "y")
    sweet(35.5, 46.5, "v", "u")
    return canvas.rows()


# --- Things that go ----------------------------------------------------------

CAR = sprite([
    "....rrrrrrrr......",
    "...rbbbrbbbbr.....",
    "..rbbbbrbbbbbr....",
    ".rrrrrrrrrrrrrrrr.",
    "rrrrrrrrrrrrrrrrry",
    "rrrrrrrrrrrrrrrrrr",
    "rrkkkkrrrrrrkkkkrr",
    "..kggk......kggk..",
    "..kkkk......kkkk..",
], "r=r b=S k=k g=x y=y")

SAILBOAT = sprite([
    ".......my.......",
    ".......myy......",
    "......wmr.......",
    ".....wwmrr......",
    "....wwwmrrr.....",
    "...wwwwmrrrr....",
    "..wwwwwmrrrrr...",
    ".wwwwwwmrrrrrr..",
    ".......m........",
    ".bbbbbbbbbbbbbb.",
    "..bbbbbbbbbbbb..",
    "...bbbbbbbbbb...",
    "slslslslslslslsl",
    "ssssssssssssssss",
], "m=H y=y w=W r=r b=h s=b l=s")

TRAIN = sprite([
    "...............ggg....",
    ".rrrrrrrrr......gg....",
    "..bbbbbbb......kk.....",
    "..byyybbb......kk.....",
    "..byyybbb.....kkkk....",
    "..byyybbbbbbbbbbbbbb..",
    "..bbbbbbbbbbbbbbbbbby.",
    "..bbbbbbbbbbbbbbbbbbb.",
    "..ddddddddddddddddddd.",
    "..bbbbbbbbbbbbbbbbbbbr",
    "..kkkk..kkkk..kkkk....",
    "..krrk..krrk..krrk....",
    "..kkkk..kkkk..kkkk....",
], "g=X r=r b=b y=y k=k d=B")

BALLOON = sprite([
    ".....byy",
    "...rbbyy",
    "..rrbbyy",
    ".yrrbbyy",
    "yyrrbbyy",
    "yyrrbbyy",
    "yyrrbbyy",
    "yyrrbbyy",
    ".yrrbbyy",
    "..rrbbyy",
    "...rbbyy",
    "....bbyy",
    "....k...",
    ".....k..",
    ".....k..",
    ".....ddd",
    ".....ndn",
    ".....dnd",
    ".....ddd",
], "r=r y=y b=b k=H n=e d=h", mirror=True)


def fire_truck():
    """A fire engine with its ladder stowed on top."""
    canvas = Canvas(28, 17)
    canvas.rect(1, 1, 17, 3, "x")  # ladder: two rails and the rungs between them
    for column in range(1, 18):
        if column % 3 != 2:
            canvas.put(column, 2, EMPTY)
    canvas.rect(3, 4, 2, 1, "d")
    canvas.rect(14, 4, 2, 1, "d")

    canvas.rect(0, 5, 19, 8, "r")    # body
    canvas.rect(19, 3, 8, 10, "r")   # cab
    canvas.rect(19, 3, 1, 10, "R")
    canvas.rect(0, 12, 27, 1, "R")
    canvas.rect(0, 9, 27, 1, "y")    # stripe
    canvas.rect(21, 4, 5, 4, "S")    # windscreen
    canvas.rect(22, 1, 2, 2, "b")    # flashing light
    canvas.rect(2, 6, 5, 2, "X")     # lockers
    canvas.rect(9, 6, 5, 2, "X")
    canvas.dots([(6, 7), (13, 7)], "d")
    canvas.rect(15, 6, 3, 3, "y")    # hose reel
    canvas.put(16, 7, "d")
    canvas.rect(27, 11, 1, 2, "x")   # bumper
    canvas.rect(26, 10, 1, 1, "y")   # headlight
    for centre in (6, 22):           # wheels
        canvas.circle(centre, 13.5, 2.7, "k")
        canvas.circle(centre, 13.5, 1.2, "x")
    return canvas.rows()


def pirate_ship():
    """A two-masted pirate ship on a sunny sea."""
    canvas = Canvas(40, 38, "s")
    canvas.circle(34.5, 5.5, 3.3, "y")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 0, 4)
    canvas.stamp(sprite([".www..", "wwwwww"]), 32, 13)
    canvas.dots([(5, 14), (6, 13), (7, 14), (15, 1), (16, 0), (17, 1)], "k")  # gulls

    # A little island on the horizon.
    canvas.line(2, 29, 2, 25, "H")
    canvas.dots([(0, 25), (1, 24), (2, 24), (3, 24), (4, 25), (1, 26), (3, 26), (0, 23), (4, 23)], "g")
    canvas.ellipse(2, 30.5, 3.6, 1.9, "c")

    # Masts and sails.
    canvas.rect(13, 4, 1, 19, "H")
    canvas.rect(25, 1, 1, 22, "H")
    sails = [(9, 7, 9, 5), (8, 13, 11, 7), (20, 5, 11, 6), (18, 12, 15, 8)]
    for left, top, width, height in sails:
        canvas.rect(left, top, width, height, "W")
        canvas.rect(left, top + height - 1, width, 1, "e")
        canvas.put(left, top + height - 1, "s")           # the sail billows: round off
        canvas.put(left + width - 1, top + height - 1, "s")
        for column in range(left + 2, left + width - 1, 3):
            canvas.rect(column, top + 1, 1, height - 2, "e")
    canvas.polygon([(33, 21), (38.5, 21), (33, 10)], "W")  # jib
    canvas.line(33, 21, 39, 19, "H")
    canvas.rect(26, 1, 5, 3, "k")    # the flag
    canvas.dots([(27, 2), (29, 2), (28, 1)], "w")
    canvas.rect(14, 4, 3, 1, "r")
    canvas.rect(14, 5, 2, 1, "r")

    # Hull.
    canvas.rect(4, 19, 8, 4, "h")
    canvas.rect(4, 19, 8, 1, "H")
    canvas.rect(6, 21, 2, 1, "Y")
    canvas.rect(9, 21, 2, 1, "Y")
    canvas.polygon([(4, 23), (37, 23), (32, 32), (8, 32)], "h")
    canvas.rect(4, 23, 33, 1, "H")
    canvas.rect(6, 27, 29, 1, "H", over="h")
    for column in (11, 16, 21, 26, 31):
        canvas.rect(column, 25, 2, 1, "Y")
    canvas.rect(8, 30, 25, 1, "r", over="h")

    # Sea.
    canvas.wavy_band(31, "b", swing=0.7, waves=4.0)
    canvas.rect(0, 35, 40, 3, "B")
    for column, row in [(1, 33), (9, 32), (17, 33), (25, 32), (33, 33), (5, 36), (14, 35), (22, 36), (30, 35), (37, 36)]:
        canvas.rect(column, row, 3, 1, "S")
    return canvas.rows()


def digger():
    """A yellow digger scooping earth onto a mound."""
    canvas = Canvas(48, 40, "s")
    canvas.circle(6.5, 6.5, 3.4, "y")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 14, 2)
    canvas.stamp(sprite([".www..", "wwwwww"]), 40, 7)
    canvas.dots([(25, 3), (26, 2), (27, 3), (44, 2), (45, 1), (46, 2)], "k")  # birds

    canvas.wavy_band(25, "l", swing=1.5, waves=1.2, shift=0.2)  # far hills
    canvas.rect(0, 32, 48, 8, "h")                               # the building site
    canvas.rect(0, 32, 48, 1, "g")
    canvas.dots([(2, 35), (9, 37), (15, 34), (21, 38), (28, 35), (33, 37), (39, 34), (45, 36), (5, 39), (36, 39),
                 (12, 36), (25, 37), (42, 38)], "H", over="h")
    canvas.dots([(7, 34), (18, 36), (30, 38), (38, 36), (46, 39), (1, 38)], "x", over="h")
    canvas.dots([(4, 36), (13, 38), (23, 35), (34, 34), (41, 37), (47, 34)], "c", over="h")  # pebbles

    # The mound, lit from the left.
    canvas.polygon([(29, 33), (37, 23), (41, 23), (48, 30), (48, 33)], "h")
    canvas.polygon([(39, 23), (41, 23), (48, 30), (48, 33), (44, 33)], "H")

    # Tracks.
    canvas.rect(7, 28, 16, 5, "k")
    canvas.circle(7.5, 30.5, 2.5, "k")
    canvas.circle(22.5, 30.5, 2.5, "k")
    canvas.rect(7, 29, 16, 3, "d")
    for column in (6, 9, 12, 15, 18, 21):
        canvas.rect(column, 30, 2, 1, "x")
    canvas.rect(11, 26, 8, 2, "d")  # turntable

    # Body and cab, with the driver at the window.
    canvas.rect(5, 19, 18, 7, "y")
    canvas.rect(5, 25, 18, 1, "o")
    canvas.rect(3, 21, 2, 5, "o")
    for column in (7, 9, 11):
        canvas.rect(column, 21, 1, 3, "o")
    canvas.rect(15, 12, 8, 8, "y")
    canvas.rect(14, 11, 10, 1, "o")
    canvas.rect(17, 9, 2, 2, "r")  # warning light
    canvas.rect(16, 13, 6, 5, "S")
    canvas.rect(18, 14, 2, 1, "r")
    canvas.rect(18, 15, 2, 1, "c")
    canvas.rect(18, 16, 2, 2, "b")

    # Boom, arm and bucket.
    canvas.polygon([(22, 19), (25.5, 21), (36.5, 8), (33, 6)], "y")
    canvas.line(27, 20, 33, 12, "x")
    canvas.polygon([(33, 6), (36, 4.5), (42.5, 13.5), (40, 15.5)], "o")
    canvas.circle(34.6, 6.8, 1.7, "d")
    canvas.polygon([(37.5, 15), (43.5, 13.5), (46, 18.5), (41.5, 21.5), (38, 19.5)], "d")
    canvas.polygon([(39, 16.5), (43, 15.5), (44.5, 18.3), (41.5, 20), (39.5, 19)], "h")
    canvas.dots([(42, 21), (44, 20), (46, 19)], "k")
    canvas.dots([(40, 21), (41, 22), (39, 22)], "h", over="s")

    cone = sprite(["..o..", "..o..", ".www.", ".ooo.", "ooooo"])
    canvas.stamp(cone, 0, 27)
    canvas.stamp(cone, 26, 27)
    return canvas.rows()


def balloon_festival():
    """Hot air balloons in every pattern drifting over green hills."""
    width, height = 48, 56
    canvas = Canvas(width, height, "s")
    canvas.circle(42.5, 5.5, 3.4, "y")
    cloud = sprite(["..www...", ".wwwwww.", "wwwwwwww"])
    canvas.stamp(cloud, 1, 2)
    canvas.stamp(cloud, 27, 36)
    canvas.stamp(sprite([".www..", "wwwwww"]), 30, 4)
    canvas.stamp(sprite([".www..", "wwwwww"]), 0, 40)
    canvas.dots([(22, 2), (23, 1), (24, 2), (44, 30), (45, 29), (46, 30)], "k")  # birds

    canvas.wavy_band(45, "l", swing=1.6, waves=1.3, shift=0.1)
    canvas.wavy_band(50, "g", swing=1.0, waves=2.0, shift=0.4)
    for column, row in [(3, 52), (10, 54), (19, 52), (27, 54), (35, 53), (43, 52)]:  # trees
        canvas.rect(column, row - 1, 3, 2, "G")
        canvas.put(column + 1, row - 2, "G")
        canvas.put(column + 1, row + 1, "H")

    def balloon(cx, top, radius, paint):
        """`paint(u, v)` picks the color at `u` across (-1...1) and `v` down (0...1) the balloon."""
        tall = radius * 2.3
        for row in range(math.floor(top), math.ceil(top + tall)):
            y = row + 0.5 - top
            if y <= radius:
                half = math.sqrt(radius * radius - (radius - y) ** 2)
            else:
                half = radius * (1 - 0.72 * ((y - radius) / (tall - radius)) ** 1.4)
            for column in range(math.floor(cx - half), math.ceil(cx + half)):
                x = column + 0.5 - cx
                if abs(x) <= half:
                    canvas.put(column, row, paint(x / half, y / tall))
        neck = math.ceil(top + tall)
        reach = max(1, round(radius * 0.28))
        ropes = max(1, round(radius * 0.25))
        for row in range(neck, neck + ropes):
            canvas.put(math.floor(cx) - reach, row, "H")
            canvas.put(math.floor(cx) + reach - 1, row, "H")
        canvas.rect(math.floor(cx) - reach, neck + ropes, reach * 2, max(1, round(radius * 0.3)), "h")

    def gores(keys, count):
        return lambda u, v: keys[min(count - 1, math.floor((u + 1) / 2 * count)) % len(keys)]

    def bands(keys, count):
        return lambda u, v: keys[math.floor(v * count) % len(keys)]

    def zigzag(keys, count):
        return lambda u, v: keys[math.floor(v * count + abs((u + 1) * 2 % 2 - 1)) % len(keys)]

    def checks(keys, across, down):
        return lambda u, v: keys[(math.floor((u + 1) / 2 * across) + math.floor(v * down)) % len(keys)]

    balloon(41, 37.5, 2.6, bands("pw", 4))
    balloon(26.5, 30, 3.6, zigzag("bw", 3))
    balloon(7, 26, 4.6, checks("vu", 4, 5))
    balloon(37, 13, 7.0, bands("yor", 7))
    balloon(17, 5, 10.0, gores("roygbv", 12))
    return canvas.rows()


def steam_train():
    """A red steam engine pulling its tender and a carriage through the hills."""
    canvas = Canvas(56, 36, "s")
    canvas.circle(6.5, 6.5, 3.4, "y")
    canvas.wavy_band(20, "l", swing=1.8, waves=1.2, shift=0.1)
    canvas.wavy_band(26, "g", swing=0.8, waves=2.0, shift=0.5)
    pine(canvas, 4, 16, 8, "G")
    pine(canvas, 10, 19, 6, "G")
    pine(canvas, 52, 17, 8, "G")
    canvas.dots([(16, 28), (21, 29), (45, 28), (53, 29), (1, 29)], "y", over="g")
    canvas.dots([(18, 29), (48, 29), (7, 29)], "p", over="g")

    # Track bed, sleepers and rail.
    canvas.rect(0, 32, 56, 4, "e")
    for column in range(0, 56, 3):
        canvas.rect(column, 32, 2, 1, "H")
    canvas.rect(0, 31, 56, 1, "x")
    canvas.dots([(2, 34), (8, 35), (15, 34), (22, 35), (29, 34), (36, 35), (43, 34), (50, 35), (54, 34)], "x", over="e")

    # Smoke drifting back from the chimney.
    for cx, cy, radius in [(46.5, 7, 2.0), (42.5, 4.8, 2.6), (36.5, 3.6, 3.2), (29.5, 4.2, 2.6), (24, 3, 1.8)]:
        canvas.circle(cx, cy, radius, "w")
    canvas.dots([(42, 6), (43, 6), (36, 5), (37, 5), (38, 5), (29, 5), (30, 5)], "X", over="w")

    # Carriage and tender.
    canvas.rect(0, 14, 9, 11, "b")
    canvas.rect(0, 13, 10, 1, "B")
    canvas.rect(1, 16, 3, 4, "Y")
    canvas.rect(5, 16, 3, 4, "Y")
    canvas.rect(0, 22, 9, 1, "y")
    canvas.rect(9, 23, 2, 1, "k")
    canvas.rect(11, 17, 11, 8, "G")
    canvas.rect(11, 22, 11, 1, "y")
    canvas.rect(12, 15, 9, 2, "k")
    canvas.dots([(13, 14), (14, 14), (17, 14), (18, 14), (19, 14)], "k")
    canvas.rect(22, 23, 2, 1, "k")

    # Engine: cab, boiler, smokebox, chimney and dome.
    canvas.ellipse(40, 16.5, 2.2, 2.4, "y")
    canvas.rect(24, 12, 8, 13, "r")
    canvas.rect(23, 11, 10, 1, "k")
    canvas.rect(26, 14, 4, 4, "S")
    canvas.rect(32, 17, 14, 8, "r")
    for column in (35, 43):
        canvas.rect(column, 17, 1, 8, "y")
    canvas.rect(46, 16, 4, 9, "k")
    canvas.rect(46, 11, 3, 5, "k")
    canvas.rect(45, 10, 5, 1, "R")
    canvas.put(50, 19, "Y")  # lamp
    canvas.put(50, 20, "Y")
    canvas.rect(24, 25, 27, 1, "k")
    canvas.polygon([(50, 26), (55, 31), (50, 31)], "d")

    # Wheels.
    def wheel(cx, cy, radius):
        canvas.circle(cx, cy, radius, "k")
        canvas.circle(cx, cy, radius - 1.1, "x")
        canvas.circle(cx, cy, 0.8, "R")

    for cx in (3.5, 7.5):
        wheel(cx, 28.5, 2.4)
    for cx in (13.5, 19.5):
        wheel(cx, 28.5, 2.4)
    for cx in (28, 36):
        wheel(cx, 27.5, 3.5)
    for cx in (43.5, 48.5):
        wheel(cx, 28.5, 2.4)
    canvas.rect(27, 27, 10, 1, "y")  # connecting rod
    return canvas.rows()


# --- Outdoors ----------------------------------------------------------------

FLOWER = sprite([
    "....ppp",
    "...pppp",
    ".pppppp",
    "ppppyyy",
    "pppyyyy",
    "pppyyyy",
    "ppppyyy",
    ".pppppp",
    "...pppp",
    "....ppp",
    "......g",
    "..ll..g",
    ".llll.g",
    "..llllg",
    "......g",
    "......g",
], mirror=True)

TREE = sprite([
    "....ddd",
    "..ddggg",
    ".dgglgg",
    ".dglggg",
    "dgggrgg",
    "dgggggg",
    "dgrgggg",
    "dgggglg",
    ".dggggg",
    ".ddgggg",
    "..ddddb",
    "......b",
    "......b",
    "......b",
    ".....bb",
], "g=g l=l d=G b=h r=r", mirror=True)

MUSHROOM = sprite([
    "...rrrr",
    ".rrwwrr",
    "rrrwwrr",
    "rwrrrrr",
    "rrrrrrw",
    "rrrrrrw",
    "...cccc",
    "...ckcc",
    "...cccc",
    "...cccc",
    "....ccc",
], mirror=True)

SUN = sprite([
    ".......o",
    ".o.....o",
    "..o.....",
    ".....yyy",
    "....yyyy",
    "...yyyyy",
    "...yykyy",
    "oo.yyyyy",
    "oo.ypyyy",
    "...yyyky",
    "...yyyyk",
    "....yyyy",
    ".....yyy",
    "..o.....",
    ".o.....o",
    ".......o",
], mirror=True)

HOUSE = sprite([
    "....rr....",
    "...rrrr...",
    "..rrrrrr..",
    ".rrrrrrrr.",
    "rrrrrrrrrr",
    ".cccccccc.",
    ".csscchhc.",
    ".csscchhc.",
    ".ccccchhc.",
], "r=r c=c s=S h=h")

TINY_FLOWER = sprite([
    ".p.",
    "pyp",
    ".p.",
    ".G.",
])


def pine(canvas, centre, top, height, key, snow=None):
    """A fir tree: rows that widen in steps, standing on a one-cell trunk."""
    for step in range(height):
        half = (step + 1) // 2
        canvas.rect(centre - half, top + step, 2 * half + 1, 1, key)
        if snow and step % 2 == 0:
            canvas.put(centre - half, top + step, snow)
            canvas.put(centre + half, top + step, snow)
    canvas.put(centre, top + height, "H")


def sunflower():
    """A tall sunflower with two bees buzzing around it."""
    canvas = Canvas(24, 28, "s")
    canvas.stamp(sprite([".www..", "wwwwww"]), 0, 2)
    canvas.wavy_band(25, "l", swing=0.7, waves=1.0)
    canvas.rect(11, 17, 2, 9, "g")  # stem and leaves
    canvas.polygon([(11, 23), (5, 19.5), (3.5, 21.5), (8, 24.5)], "g")
    canvas.polygon([(13, 22), (19, 18.5), (20.5, 20.5), (16, 23.5)], "g")
    canvas.line(10, 23, 5, 21, "G")
    canvas.line(13, 22, 19, 20, "G")

    def petals(radius, phase):
        def inside(x, y):
            dx, dy = x - 12, y - 9.5
            return math.hypot(dx, dy) <= radius + 1.7 * math.cos(math.atan2(dy, dx) * 10 + phase)
        return inside

    canvas.fill(petals(7.6, math.pi), "o")
    canvas.fill(petals(7.3, 0), "y")
    canvas.circle(12, 9.5, 4.4, "h")
    canvas.fill(lambda x, y: (int(x) + int(y)) % 2 == 0, "H", over="h")

    bee = sprite([".ww.", "ykyk"])
    canvas.stamp(bee, 19, 1)
    canvas.stamp(bee, 1, 14)
    return canvas.rows()


def mountain_lake():
    """Snowy peaks above a lake, with a cabin and a sailing boat."""
    canvas = Canvas(40, 32, "S")
    canvas.rect(0, 0, 40, 6, "s")
    canvas.circle(33.5, 4.5, 2.8, "y")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 16, 1)
    canvas.stamp(sprite([".www..", "wwwwww"]), 0, 7)

    # A far range, then two peaks with a shaded side and snow on top.
    canvas.polygon([(0, 19), (0, 13), (4, 9), (9, 14), (17, 8), (22, 15), (27, 12), (33, 15), (40, 9), (40, 19)], "u")
    for apex_x, apex_y, left, right in [(11, 3, 0, 23), (29, 6, 18, 41)]:
        canvas.polygon([(left, 19), (apex_x, apex_y), (right, 19)], "x")
        canvas.polygon([(apex_x, apex_y), (right, 19), (apex_x + 3, 19), (apex_x + 1, apex_y + 6),
                        (apex_x + 2, apex_y + 3)], "d")
        canvas.polygon([(apex_x, apex_y), (apex_x - 3.6, apex_y + 5), (apex_x - 2, apex_y + 4), (apex_x - 1, apex_y + 6),
                        (apex_x + 0.5, apex_y + 4), (apex_x + 2, apex_y + 5.5), (apex_x + 3.2, apex_y + 4)], "w")

    # Forest along the far shore.
    for index, centre in enumerate(range(1, 40, 3)):
        pine(canvas, centre, 15 + index % 2, 4 - index % 2, "G" if index % 3 else "g")
    canvas.rect(0, 19, 40, 1, "G")

    # The lake, with ripples and the sun glinting on it.
    canvas.rect(0, 20, 40, 9, "b")
    canvas.rect(0, 20, 40, 1, "B")
    for column, row in [(2, 22), (10, 23), (18, 22), (26, 24), (5, 25), (14, 26), (22, 27), (30, 22), (9, 28), (27, 28)]:
        canvas.rect(column, row, 3, 1, "S")
    canvas.dots([(33, 21), (34, 22), (33, 23), (34, 24), (33, 25), (34, 26)], "y")

    # A boat, the near shore, a cabin and two tall firs.
    canvas.polygon([(20, 20.5), (20, 25), (16.5, 25)], "w")
    canvas.rect(21, 21, 1, 4, "H")
    canvas.polygon([(22, 21.5), (22, 25), (24.5, 25)], "r")
    canvas.rect(16, 25, 9, 1, "h")
    canvas.rect(17, 26, 7, 1, "h")
    canvas.wavy_band(29, "l", swing=0.9, waves=1.5, shift=0.5)
    canvas.rect(29, 24, 8, 5, "h")
    canvas.polygon([(27.5, 24), (33, 19.5), (38.5, 24)], "r")
    canvas.rect(31, 26, 2, 3, "H")
    canvas.rect(34, 25, 2, 2, "y")
    pine(canvas, 4, 16, 12, "g")
    pine(canvas, 10, 20, 9, "G")
    canvas.dots([(15, 30), (20, 31), (25, 30), (38, 30), (1, 30)], "y", over="l")
    return canvas.rows()


def snowy_night():
    """A snowman outside a cabin on a starry winter night."""
    canvas = Canvas(36, 36, "n")
    canvas.circle(29.5, 5.5, 3.5, "Y")       # crescent moon
    canvas.circle(31, 4.5, 2.9, "n")
    canvas.wavy_band(21, "B", swing=1.8, waves=1.2, shift=0.1)   # far hills
    canvas.wavy_band(27, "S", swing=0.9, waves=1.5, shift=0.6)   # snowy ground
    canvas.wavy_band(34, "w", swing=0.8, waves=2.0)

    pine(canvas, 32, 11, 15, "G", snow="w")
    pine(canvas, 17, 16, 10, "g", snow="w")

    # Cabin with a snowy roof and a smoking chimney.
    canvas.rect(10, 12, 2, 5, "r")
    canvas.rect(10, 11, 2, 1, "w")
    canvas.dots([(11, 9), (12, 8), (11, 6), (12, 5), (13, 4), (12, 2), (13, 1)], "x")
    canvas.rect(2, 19, 11, 8, "h")
    for row in (21, 23, 25):
        canvas.rect(2, row, 11, 1, "H")
    canvas.polygon([(0, 20), (7.5, 12.5), (15, 20)], "w")
    canvas.rect(1, 19, 13, 1, "r")
    canvas.rect(6, 22, 3, 5, "H")
    canvas.rect(3, 21, 2, 2, "y")
    canvas.rect(10, 21, 2, 2, "y")

    # Snowman: three snowballs, shaded on one side.
    for centre_y, radius in [(29.5, 4.5), (23.2, 3.5), (17.8, 2.8)]:
        canvas.circle(24.5, centre_y, radius, "x")
        canvas.circle(24.1, centre_y - 0.3, radius - 0.5, "w")
    canvas.line(21, 22, 18, 19, "H")   # twig arms
    canvas.line(28, 22, 31, 19, "H")
    canvas.dots([(18, 18), (31, 18)], "H")
    canvas.rect(22, 12, 5, 3, "k")     # hat
    canvas.rect(21, 15, 7, 1, "k")
    canvas.rect(22, 14, 5, 1, "r")
    canvas.dots([(23, 17), (25, 17), (24, 22), (24, 24), (24, 28), (24, 30)], "k")
    canvas.dots([(24, 18), (25, 18), (26, 18)], "o")
    canvas.rect(22, 20, 5, 1, "r")     # scarf
    canvas.rect(26, 21, 1, 3, "r")

    canvas.dots([(2, 2), (7, 5), (17, 3), (22, 7), (35, 1), (4, 10), (20, 11), (34, 9), (1, 16), (15, 9), (25, 2),
                 (9, 1), (28, 13), (35, 15), (14, 15), (19, 6), (30, 20), (0, 22), (16, 24), (34, 24)], "w", over="nB")
    return canvas.rows()


def island_sunset():
    """The sun going down over the sea, seen from a beach with two palm trees."""
    size = 48
    horizon = 30
    canvas = Canvas(size, size, "V")
    glow = [(4.2, "w"), (7, "Y"), (11, "y"), (16, "a"), (21.5, "o"), (27, "p"), (33, "v")]
    for row in range(horizon):
        for column in range(size):
            reach = math.hypot(column + 0.5 - size / 2, (row + 0.5 - horizon) * 1.15)
            for limit, key in glow:
                if reach <= limit:
                    canvas.put(column, row, key)
                    break
    for column, row, width, key in [(3, 8, 9, "u"), (5, 9, 5, "u"), (33, 5, 10, "u"), (35, 6, 6, "u"),
                                    (30, 14, 8, "P"), (9, 17, 7, "P")]:  # clouds
        canvas.rect(column, row, width, 1, key)
    canvas.dots([(16, 5), (17, 4), (18, 5), (26, 9), (27, 8), (28, 9)], "k")  # birds

    # Sea, with the sun's reflection running toward the beach.
    canvas.rect(0, horizon, size, size - horizon, "B")
    for row in range(horizon, 43):
        if (row - horizon) % 2 == 0:
            half = max(1, round(7 - (row - horizon) * 0.4))
            canvas.rect(size // 2 - half, row, half * 2, 1, "y" if row < 35 else "o")
    for column, row in [(2, 32), (10, 34), (4, 37), (14, 39), (33, 33), (41, 35), (36, 38), (44, 40), (17, 31), (31, 31)]:
        canvas.rect(column, row, 3, 1, "b")
    canvas.stamp(sprite(["..w..", "..ww.", "..www", "kkkkk"]), 33, 26)  # a boat on the horizon

    canvas.wavy_band(43, "c", swing=1.0, waves=1.0, shift=0.2)
    canvas.dots([(3, 46), (12, 45), (19, 47), (27, 46), (36, 47), (44, 45), (7, 47), (32, 45)], "a", over="c")
    canvas.stamp(STARFISH, 20, 43)
    canvas.circle(30.5, 44.5, 2.1, "r")
    canvas.rect(30, 43, 1, 4, "w", over="r")

    def palm(foot, top, ends):
        canvas.line(foot[0], foot[1], top[0], top[1], "H")
        canvas.line(foot[0] + 1, foot[1], top[0] + 1, top[1], "H")
        for end_x, end_y in ends:
            canvas.line(top[0], top[1], end_x, end_y, "G")
            canvas.line(top[0] + 1, top[1], end_x, end_y + 1, "G")
        canvas.dots([(top[0], top[1] + 1), (top[0] + 1, top[1] + 1)], "h")

    palm((8, 46), (12, 23), [(3, 20), (4, 27), (8, 16), (16, 15), (21, 20), (20, 27)])
    palm((42, 46), (40, 30), [(34, 28), (35, 34), (38, 25), (43, 25), (47, 29), (46, 35)])
    return canvas.rows()


def flower_garden():
    """Five big flowers, each with its own shape of petal, and visitors buzzing between them."""
    size = 48
    canvas = Canvas(size, size, "S")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 18, 2)
    canvas.wavy_band(42, "l", swing=1.0, waves=1.5, shift=0.1)
    canvas.rect(0, 46, size, 2, "g")
    canvas.dots([(2, 45), (7, 44), (13, 45), (19, 44), (26, 45), (31, 44), (37, 45), (43, 44), (46, 45)], "g", over="l")

    flowers = [
        # centre x, centre y, radius, petals, petal, inner petal, middle
        (8, 12, 7.5, 8, "r", "p", "y"),
        (38, 11, 8.0, 10, "w", "Y", "o"),
        (23, 21, 8.5, 6, "v", "u", "y"),
        (10, 32, 6.5, 6, "p", "P", "y"),
        (35, 31, 6.8, 5, "o", "a", "H"),
    ]
    for cx, cy, radius, petals, key, inner, middle in flowers:  # stems and leaves go behind
        canvas.rect(cx - 1, cy, 2, 44 - cy, "g")
        lean = 1 if cx < size / 2 else -1
        leaf = cy + radius + 4
        if leaf < 40:
            canvas.ellipse(cx + lean * 3, leaf, 3.2, 1.6, "G")
    for cx, cy, radius, petals, key, inner, middle in flowers:
        def head(x, y):
            reach = math.hypot(x - cx, y - cy)
            petal = abs(math.cos(petals * math.atan2(y - cy, x - cx) / 2))
            edge = radius * (0.42 + 0.58 * petal)
            if reach <= radius * 0.3:
                return middle
            if reach <= edge * 0.62:
                return inner
            if reach <= edge:
                return key
            return None

        for row in range(size):
            for column in range(size):
                found = head(column + 0.5, row + 0.5)
                if found:
                    canvas.put(column, row, found)
        canvas.put(cx - 1, cy - 1, "h")
        canvas.put(cx, cy, "h")

    butterfly = sprite(["b.b", "bkb", "b.b"])
    canvas.stamp(butterfly, 15, 9)
    canvas.stamp(sprite(["o.o", "oko", "o.o"]), 43, 22)
    canvas.stamp(sprite(["w.w.", "ykyk", ".w.w"]), 28, 9)   # bees
    canvas.stamp(sprite(["w.w.", "ykyk", ".w.w"]), 1, 22)
    canvas.stamp(sprite([".rr.", "rkrr", "rrkr", ".rr."]), 21, 43)  # ladybird
    return canvas.rows()


def rainbow():
    """Six one-cell bands, with a cloud at each foot."""
    half = 12
    height = 13
    bands = "rroygbv"  # the outer red band is two cells thick
    canvas = Canvas(half, height)
    for row in range(height):
        for column in range(half):
            distance = math.hypot(half - (column + 0.5), height - (row + 0.5))
            band = int(12.5 - distance)
            if 0 <= band < len(bands):
                canvas.put(column, row, bands[band])
    canvas.stamp(sprite([".SSS.", "SSSSS", "SSSSS"]), 0, height - 3)
    return canvas.rows(mirror=True)


# --- Just for fun ------------------------------------------------------------

def unicorn():
    """A unicorn with a rainbow mane, and a rainbow peeping round the corner."""
    canvas = Canvas(28, 28, "S")
    for band, key in enumerate("vbgyor"):
        canvas.fill(lambda x, y: 0 <= math.hypot(x - 28, y - 28) - 2.5 - 1.3 * band < 1.3, key)
    canvas.dots([(2, 2), (8, 1), (25, 3), (26, 11), (1, 9), (24, 7), (4, 5), (15, 2), (2, 15)], "y")

    canvas.polygon([(6, 28), (8, 14), (15, 11), (20, 19), (18, 28)], "w")   # neck
    canvas.line(19, 20, 18, 27, "x", over="w")
    canvas.ellipse(16.5, 12.5, 5.6, 5.0, "w")                              # head
    canvas.ellipse(21.5, 16, 4.3, 3.3, "w")                                # muzzle
    canvas.polygon([(17, 8.5), (22, 0), (20, 9)], "a")                     # horn, striped
    canvas.fill(lambda x, y: int(y) % 2 == 1, "o", over="a")

    canvas.rect(18, 11, 2, 2, "k")                                         # eye
    canvas.put(20, 10, "k")
    canvas.circle(17, 16, 1.5, "P")                                        # rosy cheek
    canvas.dots([(24, 16), (22, 18), (23, 18)], "x")

    # Mane: one curl of each color down the back of the neck.
    for (x, y), key in zip([(11.5, 8), (9, 11), (7.5, 14.5), (6.5, 18.5), (5.5, 22.5), (5, 26.5)], "pvstyp"):
        canvas.circle(x, y, 2.7, key)
    canvas.polygon([(12, 10), (13, 3.5), (16.5, 8.5)], "w")                # ear, in front of the mane
    canvas.dots([(13, 6), (13, 7), (14, 7), (13, 8), (14, 8)], "P")
    return canvas.rows()


def fireworks():
    """Fireworks bursting over a city by the water."""
    canvas = Canvas(40, 40, "n")
    canvas.dots([(2, 3), (15, 1), (22, 12), (37, 2), (1, 14), (13, 14), (38, 13), (30, 1), (24, 22), (3, 30)], "w")

    def burst(cx, cy, radius, key, inner):
        for ray in range(12):
            angle = ray / 12 * 2 * math.pi
            for step in range(2, radius + 1):
                if step == radius - 2 and radius > 4:
                    continue  # a gap makes the sparks twinkle
                x = cx + step * math.cos(angle)
                y = cy + step * math.sin(angle) + 0.02 * step * step
                canvas.put(math.floor(x + 0.5), math.floor(y + 0.5), key if step > radius // 2 else inner)
        canvas.put(cx, cy, "w")

    for cx, top in [(9, 9), (28, 9), (18, 19), (34, 21), (5, 22)]:  # rocket trails
        for row in range(top + 2, 34, 2):
            canvas.put(cx, row, "x")
    burst(9, 9, 7, "r", "y")
    burst(28, 9, 8, "s", "w")
    burst(18, 19, 6, "g", "y")
    burst(34, 21, 5, "p", "w")
    burst(5, 22, 5, "v", "p")
    burst(19, 5, 4, "o", "y")

    # Skyline: far buildings in slate, near ones in black, windows lit.
    for left, width, top, key in [(0, 5, 29, "d"), (7, 4, 26, "d"), (14, 6, 28, "d"), (22, 4, 25, "d"), (29, 5, 28, "d"),
                                  (36, 4, 27, "d"), (4, 4, 31, "k"), (10, 5, 30, "k"), (19, 4, 32, "k"), (25, 5, 30, "k"),
                                  (33, 4, 31, "k")]:
        canvas.rect(left, top, width, 36 - top, key)
        for row in range(top + 1, 35, 2):
            for column in range(left + 1, left + width - 1):
                if (column * 7 + row * 3) % 5 != 0:
                    canvas.put(column, row, "y")
    canvas.rect(23, 23, 2, 2, "d")  # a spire
    canvas.put(23, 22, "r")

    # Water, with lights reflected in it.
    canvas.rect(0, 36, 40, 4, "B")
    for column, row, key in [(2, 37, "y"), (8, 38, "r"), (13, 37, "y"), (18, 38, "g"), (24, 37, "y"), (28, 38, "s"),
                             (33, 37, "p"), (36, 38, "y"), (5, 39, "v"), (21, 39, "y")]:
        canvas.rect(column, row, 2, 1, key)
    return canvas.rows()


HEART = sprite([
    "..ddd...ddd..",
    ".drrrd.drrrd.",
    "drpprrdrrrrrd",
    "drprrrrrrrrrd",
    "drrrrrrrrrrrd",
    "drrrrrrrrrrrd",
    ".drrrrrrrrrd.",
    "..drrrrrrrd..",
    "...drrrrrd...",
    "....drrrd....",
    ".....drd.....",
    "......d......",
], "d=R r=r p=P")

ROBOT = sprite([
    ".......r",
    ".......d",
    "..dddddd",
    "..dggggg",
    "..dgbbgg",
    "..dgbbgg",
    "..dggggg",
    "..dggkkk",
    "..dggggg",
    "..dddddd",
    "......dd",
    ".ddddddd",
    "dgdggggg",
    "dgdggryg",
    "dgdggggg",
    "dgdggbbb",
    ".d.dgggg",
    "...ddddd",
    "....dgd.",
    "...dddd.",
], "g=X d=d b=s r=r y=y k=k", mirror=True)


def castle():
    """A castle with two towers, a keep and a gate. Drawn as a half and mirrored."""
    canvas = Canvas(16, 28, "s")
    canvas.rect(0, 25, 16, 3, "g")  # grass

    # Side tower with a pointed roof and a flag.
    canvas.rect(1, 9, 5, 16, "X")
    canvas.put(3, 4, "r")
    canvas.rect(2, 5, 3, 1, "r")
    canvas.rect(1, 6, 5, 1, "r")
    canvas.rect(0, 7, 7, 2, "r")
    canvas.rect(3, 1, 1, 3, "d")
    canvas.rect(4, 1, 2, 2, "y")
    canvas.rect(3, 12, 1, 3, "n")  # window

    # Curtain wall with battlements.
    canvas.rect(6, 15, 10, 10, "X")
    for column in (6, 8, 10, 12, 14):
        canvas.rect(column, 13, 1, 2, "X")

    # The keep, behind the wall and taller than it.
    canvas.rect(10, 6, 6, 7, "e")
    for column in (10, 12, 14):
        canvas.rect(column, 4, 1, 2, "e")
    canvas.rect(13, 8, 1, 3, "n")  # window

    # Stone texture.
    for column, row in [(2, 11), (4, 17), (1, 20), (3, 22), (8, 17), (11, 16), (7, 21), (10, 22), (9, 19)]:
        canvas.put(column, row, "x")

    # Gate: an arched wooden door straddling the centre line.
    canvas.rect(13, 19, 3, 6, "h")
    canvas.rect(14, 18, 2, 1, "h")
    canvas.rect(15, 19, 1, 6, "H")
    return canvas.rows(mirror=True)


def blast_off():
    """A rocket among the stars."""
    canvas = Canvas(32, 32, "n")
    canvas.rect(0, 25, 32, 7, "B")  # glow near the horizon

    stars = [(3, 2), (11, 4), (16, 1), (28, 2), (30, 12), (1, 13), (5, 18), (26, 16), (29, 23),
             (3, 26), (7, 29), (25, 29), (22, 11), (14, 6), (20, 4), (2, 21), (27, 19)]
    for column, row in stars:
        canvas.put(column, row, "Y")

    # Moon with craters.
    canvas.circle(6.5, 8.5, 4.2, "X")
    for column, row in [(5, 7), (8, 10), (6, 10), (7, 6)]:
        canvas.put(column, row, "x")

    # A small ringed planet.
    canvas.circle(25, 7, 3.3, "a")
    canvas.rect(22, 6, 6, 1, "O")
    canvas.rect(20, 8, 10, 1, "u")

    canvas.stamp(ROCKET, 10, 9)
    return canvas.rows()


def under_the_sea():
    """Fish, seaweed and a starfish on the sand."""
    canvas = Canvas(32, 26, "b")
    canvas.rect(0, 0, 32, 6, "s")    # sunlit water
    canvas.rect(0, 17, 32, 6, "B")   # deep water
    canvas.rect(0, 23, 32, 3, "c")   # sand
    for column, row in [(2, 24), (9, 25), (13, 24), (21, 25), (26, 24), (30, 25), (6, 23), (18, 23)]:
        canvas.put(column, row, "a")

    seaweed(canvas, 2, 13, 23, "g")
    seaweed(canvas, 4, 16, 23, "l")
    seaweed(canvas, 27, 11, 23, "g")
    seaweed(canvas, 29, 15, 23, "l")
    seaweed(canvas, 25, 18, 23, "l")

    for column, row in [(8, 2), (9, 5), (7, 9), (23, 1), (24, 4), (22, 8), (15, 15), (30, 7)]:
        canvas.put(column, row, "S")

    canvas.stamp(FISH, 10, 3)
    canvas.stamp(SMALL_FISH, 6, 16)
    canvas.stamp(PINK_FISH, 17, 17)
    canvas.stamp(STARFISH, 12, 21)
    return canvas.rows()


def sunny_day():
    """A house and an apple tree on rolling hills."""
    canvas = Canvas(32, 26, "s")

    # Sun.
    canvas.circle(4.5, 4.5, 2.6, "y")
    for column, row in [(4, 0), (4, 8), (0, 4), (8, 4), (1, 1), (7, 1), (1, 7), (7, 7)]:
        canvas.put(column, row, "o")

    # Clouds.
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 13, 2)
    canvas.stamp(sprite([".www..", "wwwwww"]), 24, 6)

    # A far hill, then the meadow in front of it.
    for column in range(32):
        top = round(17 - 3 * math.sin((column + 6) / 32 * math.pi))
        canvas.rect(column, top, 1, 26 - top, "l")
    for column in range(32):
        top = round(21 + 1.2 * math.sin(column / 32 * 2 * math.pi))
        canvas.rect(column, top, 1, 26 - top, "g")

    canvas.stamp(HOUSE, 3, 12)
    canvas.stamp(TREE, 17, 7)
    for column in (1, 14, 28):
        canvas.stamp(TINY_FLOWER, column, 21)
    return canvas.rows()


def mandala():
    """A round pattern of petals and rings. Every color sits in its own ring."""
    size = 56
    centre = size / 2
    canvas = Canvas(size, size, "n")

    def paint(x, y):
        reach = math.hypot(x - centre, y - centre)
        angle = math.atan2(y - centre, x - centre)
        petal = abs(math.cos(4 * angle))          # 1 along the eight spokes, 0 half way between
        gap = abs(math.sin(4 * angle))
        spoke = round(angle / (math.pi / 4)) % 2  # alternates from one petal to the next
        if reach < 2.6:
            return "r"
        if reach < 4.2:
            return "w"
        if reach < 4.6 + 4.6 * gap ** 2:
            return "o"
        if reach < 9.6:
            return "y"
        if reach < 11.2:
            return "g"
        if reach < 11.2 + 5.5 * petal ** 3:
            return "P" if spoke else "u"
        if reach < 11.2 + 10.3 * petal ** 1.5:
            return "p" if spoke else "v"
        if reach < 21.8:
            return "Y"
        if reach < 23.4:
            return "w" if abs(math.sin(8 * angle)) < 0.3 else "t"
        if reach < 24.4 + 2.8 * abs(math.sin(8 * angle)):
            return "b"
        corner = math.hypot(min(x, size - x), min(y, size - y))
        if corner < 5:
            return "y"
        if corner < 8:
            return "o"
        if corner < 10.5:
            return "r"
        near, far = sorted((min(int(x), size - 1 - int(x)), min(int(y), size - 1 - int(y))))
        return "s" if (near * 7 + far * 13) % 17 == 0 else "n"

    for row in range(size):
        for column in range(size):
            canvas.put(column, row, paint(column + 0.5, row + 0.5))
    return canvas.rows()


PICTURES = [
    # id, title, category, rows
    ("cat", "Cat", "animals", CAT),
    ("frog", "Frog", "animals", FROG),
    ("ladybug", "Ladybug", "animals", LADYBUG),
    ("owl", "Owl", "animals", OWL),
    ("fox", "Fox", "animals", FOX),
    ("butterfly", "Butterfly", "animals", BUTTERFLY),
    ("lion", "Lion", "animals", lion()),
    ("dinosaur-land", "Dinosaur Land", "animals", dinosaur_land()),
    ("rainbow-butterfly", "Rainbow Butterfly", "animals", rainbow_butterfly()),
    ("fish", "Fish", "sea", FISH),
    ("whale", "Whale", "sea", WHALE),
    ("crab", "Crab", "sea", CRAB),
    ("octopus", "Octopus", "sea", OCTOPUS),
    ("under-the-sea", "Under the Sea", "sea", under_the_sea()),
    ("sea-turtle", "Sea Turtle", "sea", sea_turtle()),
    ("coral-reef", "Coral Reef", "sea", coral_reef()),
    ("submarine", "Submarine", "sea", submarine()),
    ("rocket", "Rocket", "space", ROCKET),
    ("planet", "Planet", "space", PLANET),
    ("alien", "Alien", "space", ALIEN),
    ("blast-off", "Blast Off", "space", blast_off()),
    ("astronaut", "Astronaut", "space", astronaut()),
    ("solar-system", "Solar System", "space", solar_system()),
    ("ice-cream", "Ice Cream", "food", ICE_CREAM),
    ("cupcake", "Cupcake", "food", CUPCAKE),
    ("watermelon", "Watermelon", "food", WATERMELON),
    ("apple", "Apple", "food", APPLE),
    ("burger", "Burger", "food", burger()),
    ("pizza", "Pizza", "food", pizza()),
    ("birthday-cake", "Birthday Cake", "food", birthday_cake()),
    ("donuts", "Donuts", "food", donuts()),
    ("lollipops", "Lollipops", "food", lollipops()),
    ("car", "Car", "vehicles", CAR),
    ("sailboat", "Sailboat", "vehicles", SAILBOAT),
    ("train", "Train", "vehicles", TRAIN),
    ("balloon", "Hot Air Balloon", "vehicles", BALLOON),
    ("fire-truck", "Fire Truck", "vehicles", fire_truck()),
    ("pirate-ship", "Pirate Ship", "vehicles", pirate_ship()),
    ("digger", "Digger", "vehicles", digger()),
    ("steam-train", "Steam Train", "vehicles", steam_train()),
    ("balloon-festival", "Balloon Festival", "vehicles", balloon_festival()),
    ("flower", "Flower", "nature", FLOWER),
    ("tree", "Apple Tree", "nature", TREE),
    ("mushroom", "Mushroom", "nature", MUSHROOM),
    ("sun", "Sun", "nature", SUN),
    ("rainbow", "Rainbow", "nature", rainbow()),
    ("sunny-day", "Sunny Day", "nature", sunny_day()),
    ("sunflower", "Sunflower", "nature", sunflower()),
    ("mountain-lake", "Mountain Lake", "nature", mountain_lake()),
    ("snowy-night", "Snowy Night", "nature", snowy_night()),
    ("island-sunset", "Island Sunset", "nature", island_sunset()),
    ("flower-garden", "Flower Garden", "nature", flower_garden()),
    ("heart", "Heart", "fun", HEART),
    ("robot", "Robot", "fun", ROBOT),
    ("castle", "Castle", "fun", castle()),
    ("unicorn", "Unicorn", "fun", unicorn()),
    ("fireworks", "Fireworks", "fun", fireworks()),
    ("mandala", "Mandala", "fun", mandala()),
]


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for identifier, title, category, rows in PICTURES:
        used = sorted({key for row in rows for key in row if key != EMPTY})
        picture = {
            "id": identifier,
            "title": title,
            "category": category,
            "palette": {key: COLORS[key] for key in used},
            "rows": rows,
        }
        path = OUTPUT / f"puzzle-{identifier}.json"
        path.write_text(json.dumps(picture, indent=2) + "\n")
    print(f"Wrote {len(PICTURES)} pictures to {OUTPUT}")


if __name__ == "__main__":
    main()
