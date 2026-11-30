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


def leaf(canvas, cx, cy, length, width, angle, key, vein=None, over=None):
    """A pointed leaf centred on (cx, cy), turned `angle` degrees from lying flat."""
    turn = math.radians(angle)

    def along(x, y):
        return (x - cx) * math.cos(turn) + (y - cy) * math.sin(turn)

    def across(x, y):
        return (y - cy) * math.cos(turn) - (x - cx) * math.sin(turn)

    def inside(x, y):
        reach = along(x, y) / (length / 2)
        return abs(reach) <= 1 and abs(across(x, y)) <= width / 2 * (1 - reach * reach)

    canvas.fill(inside, key, over)
    if vein:
        canvas.fill(lambda x, y: inside(x, y) and abs(across(x, y)) < 0.5, vein, over)


def giraffe():
    """A giraffe reaching up to nibble the leaves of a tall acacia tree."""
    width, height = 44, 60
    canvas = Canvas(width, height, "s")
    canvas.rect(0, 40, width, 12, "S")  # haze above the horizon
    canvas.circle(7.5, 7.5, 3.6, "y")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 10, 22)
    canvas.stamp(sprite([".www..", "wwwwww"]), 1, 31)
    canvas.dots([(17, 6), (18, 5), (19, 6), (3, 17), (4, 16), (5, 17)], "k")  # birds

    canvas.wavy_band(48, "l", swing=1.2, waves=1.0, shift=0.3)
    canvas.rect(0, 53, width, 7, "g")
    for column, row in [(4, 46), (31, 47)]:  # acacias far away
        canvas.rect(column - 2, row - 2, 5, 1, "G")
        canvas.rect(column - 1, row - 3, 3, 1, "G")
        canvas.rect(column, row - 1, 1, 2, "h")
    canvas.dots([(2, 55), (7, 57), (13, 58), (20, 58), (27, 57), (32, 55), (36, 58), (43, 56), (5, 59), (30, 59)],
                "G", over="g")
    canvas.dots([(1, 57), (9, 55), (29, 55), (35, 56)], "r", over="g")
    canvas.dots([(4, 58), (25, 59), (33, 58), (41, 58)], "w", over="g")

    # The acacia: a leaning trunk, two boughs and a flat crown.
    canvas.polygon([(37.5, 57), (42, 57), (41, 30), (40.5, 14), (38.5, 14), (38.5, 30)], "h")
    canvas.rect(40, 16, 1, 40, "H", over="h")
    canvas.line(38, 24, 33, 14, "h")
    canvas.line(41, 22, 43, 15, "h")
    canvas.ellipse(35.5, 9.5, 10, 4.6, "G")
    canvas.ellipse(33.5, 8, 6.5, 2.4, "g")
    canvas.dots([(29, 7), (33, 6), (37, 8), (31, 9), (36, 6)], "l", over="g")

    # The giraffe is drawn on its own sheet so the patches only land on its coat.
    animal = Canvas(width, height)
    for column in (10, 19):  # the two far legs, a shade darker
        animal.rect(column, 42, 2, 13, "a")
    animal.line(8, 37, 6, 45, "y")  # tail
    animal.dots([(6, 46), (6, 47), (5, 47)], "H")
    animal.line(19, 36, 27, 18, "O")  # mane
    animal.line(19, 35, 26, 18, "O")
    animal.ellipse(17, 39, 8.6, 5.2, "y")
    animal.polygon([(20, 36), (26, 41), (32, 19), (28, 17)], "y")
    for column in (13, 22):
        animal.rect(column, 42, 2, 13, "y")
    for row in range(20, 50):  # two-by-two patches, laid like bricks
        for column in range(width):
            shifted = column + (2 if (row // 3) % 2 else 0)
            if animal.cells[row][column] == "y" and row % 3 and shifted % 3:
                animal.cells[row][column] = "h"
    animal.ellipse(31.5, 17, 3.3, 2.5, "y")  # head
    animal.ellipse(34.5, 17, 2.2, 1.7, "c")
    animal.dots([(26, 15), (27, 15)], "y")  # ear
    animal.dots([(29, 13), (29, 14), (31, 13), (31, 14)], "h")  # horns
    animal.dots([(29, 12), (31, 12)], "k")
    animal.put(31, 16, "k")
    animal.put(35, 16, "h")
    for column in (10, 13, 19, 22):
        animal.rect(column, 55, 2, 1, "H")
    canvas.ellipse(17, 56.5, 11, 1.3, "G")  # shadow
    canvas.stamp(animal.rows(), 0, 0)
    return canvas.rows()


def chameleon():
    """A rainbow chameleon on a branch, catching a fly with its tongue."""
    width, height = 56, 44
    canvas = Canvas(width, height, "S")
    leaf(canvas, 6, 5, 18, 8, 25, "g", "G")
    leaf(canvas, 20, 3, 14, 6, -10, "l", "g")
    leaf(canvas, 49, 40, 18, 8, 20, "g", "G")
    leaf(canvas, 36, 41, 14, 6, -15, "l", "g")
    leaf(canvas, 4, 40, 14, 7, -35, "G", "g")
    leaf(canvas, 51, 4, 12, 6, -30, "G", "g")
    for cx, cy in [(30, 5), (15, 40)]:  # flowers
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            canvas.circle(cx + dx + 0.5, cy + dy + 0.5, 1.3, "p")
        canvas.put(cx, cy, "y")

    # The branch, with a twig.
    canvas.polygon([(0, 33), (56, 29), (56, 32), (0, 36)], "h")
    canvas.polygon([(0, 35), (56, 31), (56, 32), (0, 36)], "H")
    canvas.line(44, 30, 50, 25, "h")
    leaf(canvas, 52.5, 23, 6, 3, -40, "l")

    # Tail: a spiral that winds inward from the body.
    for step in range(120):
        along = step / 119
        angle = -0.45 - along * 1.55 * 2 * math.pi
        reach = 6.2 * (1 - 0.82 * along)
        canvas.circle(9 + reach * math.cos(angle), 25.5 + reach * math.sin(angle), 1.5 - 0.6 * along,
                      "r" if along < 0.55 else "R")

    # Legs, then the body in bands of color from tail to head.
    canvas.rect(18, 27, 3, 5, "o")
    canvas.rect(32, 27, 3, 4, "b")
    canvas.rect(17, 32, 5, 1, "O")
    canvas.rect(31, 31, 5, 1, "B")
    bands = "roylgtsbv"
    for row in range(height):
        for column in range(width):
            x, y = column + 0.5, row + 0.5
            if ((x - 26) / 13.5) ** 2 + ((y - 21.5) / 8.2) ** 2 <= 1:
                band = math.floor((x - 12.5 + 0.4 * (y - 21.5)) / 3.05)
                canvas.put(column, row, bands[max(0, min(len(bands) - 1, band))])
                if row % 4 == 1 and column % 4 == 2:
                    canvas.put(column, row, "Y")
    for column in range(15, 38, 2):  # crest along the back
        top = next(row for row in range(height) if canvas.cells[row][column] in bands)
        canvas.put(column, top - 1, "G")

    # Head with its helmet, turret eye, and the tongue.
    canvas.polygon([(35, 17), (40.5, 9), (46, 13.5), (50.5, 20), (49, 25.5), (39, 27.5)], "v")
    canvas.polygon([(38.5, 12), (40.5, 9), (46, 13.5), (44, 14)], "V")
    canvas.line(41, 24, 49, 23, "V")
    canvas.circle(43.5, 18.5, 2.7, "y")
    canvas.circle(43.5, 18.5, 1.6, "o")
    canvas.put(43, 18, "k")
    canvas.line(50, 22, 53, 14, "p")
    canvas.rect(53, 12, 2, 2, "r")
    canvas.rect(54, 10, 2, 2, "k")  # the fly
    canvas.dots([(53, 9), (55, 9), (53, 10)], "Y")
    return canvas.rows()


def toucan():
    """A toucan perched on a branch among big jungle leaves."""
    width, height = 48, 52
    canvas = Canvas(width, height, "S")
    leaf(canvas, 5, 6, 20, 9, 30, "g", "G")
    leaf(canvas, 15, 2, 16, 7, -5, "l", "g")
    leaf(canvas, 42, 2, 16, 7, 12, "G", "g")
    leaf(canvas, 3, 22, 14, 7, 75, "l", "g")
    leaf(canvas, 44, 28, 14, 7, -70, "g", "G")
    leaf(canvas, 6, 49, 18, 8, -20, "G", "g")
    leaf(canvas, 28, 49, 16, 7, 10, "g", "G")
    leaf(canvas, 43, 50, 12, 6, -25, "l", "g")
    for cx, cy in [(33, 4), (4, 36)]:  # flowers
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            canvas.circle(cx + dx + 0.5, cy + dy + 0.5, 1.3, "p")
        canvas.put(cx, cy, "y")

    canvas.polygon([(8, 34), (14, 34), (19, 38), (13, 49), (8, 47)], "k")  # tail, behind the branch
    canvas.polygon([(0, 40), (48, 36), (48, 39), (0, 43)], "h")
    canvas.polygon([(0, 42), (48, 38), (48, 39), (0, 43)], "H")
    canvas.dots([(34, 36), (35, 35), (36, 36), (38, 35)], "o")  # berries
    canvas.dots([(35, 36), (37, 36)], "g")

    canvas.ellipse(20.5, 28, 7.6, 10.6, "k")  # body
    canvas.ellipse(17.5, 29, 4.4, 8, "n")     # folded wing
    canvas.line(16, 24, 16, 34, "k")
    canvas.line(19, 25, 19, 35, "k")
    canvas.ellipse(16.5, 37, 3, 1.6, "r")
    canvas.circle(23.5, 14.5, 6.3, "k")       # head
    for row in range(14, 28):                 # bib: white, then yellow, then a red edge
        for column in range(20, 31):
            x, y = column + 0.5, row + 0.5
            if ((x - 25.5) / 4.6) ** 2 + ((y - 20.5) / 6.6) ** 2 <= 1 and x > 21.5:
                canvas.put(column, row, "w" if y < 22 else "y" if y < 25 else "r")
    canvas.circle(25, 13, 2.4, "o")
    canvas.circle(25, 13, 1.4, "b")
    canvas.put(24, 12, "k")

    # The beak: orange with a yellow ridge, a red blush and a black tip.
    canvas.polygon([(29, 10), (36, 7.5), (42, 8.5), (46, 12), (46.5, 16), (44, 17), (40, 15), (29, 15)], "o")
    canvas.polygon([(29, 10), (36, 7.5), (42, 8.5), (45, 11.5), (38, 10), (29, 11.5)], "y")
    canvas.polygon([(29, 15), (40, 15), (43.5, 17), (36, 18.6), (29, 18)], "O")
    canvas.rect(30, 12, 2, 6, "r", over="oO")
    canvas.circle(45, 15, 1.9, "k", over="oy")
    canvas.rect(29, 10, 1, 8, "k")

    for column in (18, 23):  # feet
        canvas.rect(column, 38, 3, 1, "b")
        canvas.dots([(column, 39), (column + 2, 39)], "b")
    return canvas.rows()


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


def jellyfish():
    """Glowing jellyfish drifting up through deep blue water."""
    width, height = 44, 56
    canvas = Canvas(width, height, "n")
    for row in range(height):  # the water grows darker with depth
        for column in range(width):
            edge = 2.0 * math.sin(column / 7.0)
            if row < 12 + edge:
                canvas.put(column, row, "b")
            elif row < 31 - edge:
                canvas.put(column, row, "B")

    # Rocks, weed and coral on the sea floor.
    canvas.wavy_band(52, "V", swing=1.6, waves=1.5, shift=0.1)
    for column, top, key in [(2, 45, "t"), (5, 48, "g"), (22, 47, "t"), (25, 49, "g"), (41, 44, "t")]:
        seaweed(canvas, column, top, 54, key)
    for column, top, key in [(15, 47, "p"), (13, 50, "p"), (17, 49, "p"), (32, 48, "o"), (30, 50, "o"), (34, 51, "o")]:
        canvas.rect(column, top, 1, 54 - top, key)
    canvas.dots([(14, 52), (16, 51), (31, 52), (33, 53)], "p")
    canvas.dots([(31, 52), (33, 53)], "o")
    canvas.dots([(8, 54), (20, 55), (28, 54), (37, 55), (43, 54)], "d", over="V")

    def jelly(cx, top, radius, bell, light, rim, strands, length):
        tall = radius * 0.95
        bottom = top + tall
        last = math.floor(bottom - 0.5)  # the lowest row of the bell
        count = max(4, round(radius * 0.8))
        for index in range(count):  # thin trailing tentacles
            start = cx - radius + (index + 0.5) * 2 * radius / count
            reach = length - (index * 7) % 5 * 2
            for step in range(reach):
                sway = math.sin(step / 3.5 + index * 1.9) * (0.8 + step / reach)
                canvas.put(math.floor(start + sway), last + 1 + step, strands[index % len(strands)])
        for side in (-1, 1):  # frilly arms in the middle
            for step in range(round(length * 0.5)):
                x = math.floor(cx + side * radius * 0.28 + math.sin(step / 2.5 + side) * 1.3)
                canvas.rect(x, last + 1 + step, 2 if radius > 6 else 1, 1, light)
        skirt = 2 if radius > 6 else 1
        for row in range(math.floor(top), last + 1):
            for column in range(math.floor(cx - radius), math.ceil(cx + radius)):
                x, y = column + 0.5 - cx, row + 0.5 - bottom
                if (x / radius) ** 2 + (y / tall) ** 2 <= 1:
                    canvas.put(column, row, rim if row > last - skirt else bell)
        canvas.ellipse(cx - radius * 0.3, top + tall * 0.36, radius * 0.4, tall * 0.2, light, over=bell)
        for offset in (-0.4, 0, 0.4):
            canvas.circle(cx + offset * radius, bottom - tall * 0.42, max(0.8, radius * 0.14), rim, over=bell)

    jelly(37, 3, 4, "a", "c", "O", "ao", 12)
    jelly(20, 6, 11, "p", "P", "v", "pu", 30)
    jelly(36.5, 26, 5.5, "t", "L", "g", "tl", 16)
    jelly(7.5, 36, 4.5, "s", "S", "b", "sS", 12)

    canvas.stamp(sprite(["..yyy...y", ".yyyyy.yy", "ynyyyyyyy", ".yyyyy.yy", "..yyy...y"]), 28, 44)
    canvas.stamp(sprite([".oo..o", "onoooo", ".oo..o"]), 2, 22)
    canvas.stamp(sprite([".oo..o", "onoooo", ".oo..o"]), 7, 26)
    canvas.dots([(3, 5), (4, 2), (2, 9), (41, 19), (42, 16), (40, 22), (31, 38), (32, 35), (15, 44), (14, 41)], "S")
    canvas.dots([(1, 15), (43, 34), (22, 2), (33, 12), (12, 30), (24, 41), (41, 40), (2, 33), (30, 21)], "Y",
                over="bBn")
    return canvas.rows()


def dolphins():
    """Two dolphins leaping out of the sea in front of the setting sun."""
    width, height = 56, 44
    canvas = Canvas(width, height, "y")
    for row in range(24):  # sunset sky
        for column in range(width):
            level = row + 1.2 * math.sin(column / 6.0 + row / 4.0)
            if level < 6:
                canvas.put(column, row, "v")
            elif level < 12:
                canvas.put(column, row, "p")
            elif level < 18:
                canvas.put(column, row, "a")
    canvas.circle(30, 24, 8.2, "Y")
    canvas.circle(30, 24, 5.4, "w")
    canvas.dots([(44, 5), (45, 4), (46, 5), (50, 9), (51, 8), (52, 9), (4, 8), (5, 7), (6, 8)], "k")  # gulls

    # The sea, darker toward the front, with the sun glittering on it.
    for row in range(24, height):
        for column in range(width):
            level = row + 1.0 * math.sin(column / 4.0 + row)
            canvas.put(column, row, "s" if level < 28 else "b" if level < 36 else "B")
    for row in range(25, height, 2):
        reach = 3 + (row - 25) // 4
        canvas.rect(30 - reach, row, reach * 2, 1, "Y" if row < 33 else "y")
    for row, start, length in [(27, 3, 5), (29, 44, 6), (31, 12, 4), (34, 47, 5), (37, 2, 6), (39, 40, 5),
                               (41, 14, 5), (42, 48, 4), (33, 20, 3)]:
        canvas.rect(start, row, length, 1, "w")

    def dolphin(cx, cy, reach, girth, start=197, end=338):
        def at(angle, radius):
            return (cx + radius * math.cos(math.radians(angle)), cy + radius * math.sin(math.radians(angle)))

        span = end - start
        tail = start + 4
        canvas.polygon([at(tail, reach), at(start - 13, reach + girth), at(start - 9, reach - girth * 1.1)], "d")
        fin = start + span * 0.47
        canvas.polygon([at(fin - 9, reach + girth * 0.7), at(fin + 8, reach + girth * 0.7),
                        at(fin - 9, reach + girth * 2.0)], "d")
        for row in range(height):
            for column in range(width):
                x, y = column + 0.5 - cx, row + 0.5 - cy
                radius, angle = math.hypot(x, y), math.degrees(math.atan2(y, x)) % 360
                if start <= angle <= end:
                    along = (angle - start) / span  # 0 at the tail, 1 at the nose
                    half = girth * (0.25 + 0.75 * math.sin(math.pi * along ** 0.8))
                    if abs(radius - reach) <= half:
                        belly = radius < reach - half * 0.3 and along > 0.35
                        canvas.put(column, row, "X" if belly else "d")
        flipper = start + span * 0.72
        canvas.polygon([at(flipper - 7, reach - girth * 0.6), at(flipper + 6, reach - girth * 0.6),
                        at(flipper - 6, reach - girth * 1.9)], "d")
        canvas.line(*[math.floor(value) for value in at(end, reach)],
                    *[math.floor(value) for value in at(end + 9, reach + 0.4)], "d")
        eye = at(end - 11, reach + girth * 0.15)
        canvas.put(math.floor(eye[0]), math.floor(eye[1]), "k")

    dolphin(42, 31, 9, 2.3)
    dolphin(18, 32, 14, 3.4)
    canvas.dots([(2, 28), (4, 26), (6, 29), (1, 25), (33, 27), (35, 29), (32, 30), (31, 28), (51, 28), (53, 27),
                 (50, 30)], "w")  # splashes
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


def galaxy():
    """A spiral galaxy: a bright heart, two winding arms and a sky full of stars."""
    size = 56
    canvas = Canvas(size, size, "k")
    centre = size / 2
    shades = [(0.86, "w"), (0.70, "Y"), (0.56, "a"), (0.44, "p"), (0.34, "v"), (0.25, "b"), (0.17, "B"), (0.09, "n")]
    for row in range(size):
        for column in range(size):
            x, y = column + 0.5 - centre, (row + 0.5 - centre) / 0.82  # seen a little from the side
            radius = math.hypot(x, y)
            winding = math.atan2(y, x) - 2.5 * math.log(max(radius, 1.0))
            arm = (math.cos(2 * winding) + 1) / 2
            fade = max(0.0, 1 - (radius / 29) ** 2) * min(1.0, radius / 5)
            glow = 1.15 * math.exp(-radius / 4.3) + 0.78 * arm ** 1.4 * fade
            for level, key in shades:
                if glow >= level:
                    canvas.put(column, row, key)
                    break
            speck = (column * 73 + row * 151 + column * row * 7) % 101
            if arm > 0.88 and 7 < radius < 24 and speck < 9:
                canvas.put(column, row, "P")  # clusters of new stars along the arms
            elif arm > 0.5 and 9 < radius < 26 and speck in (40, 41, 42):
                canvas.put(column, row, "s")

    for column, row in [(3, 4), (9, 14), (2, 26), (6, 44), (12, 52), (22, 3), (33, 1), (47, 5), (53, 13), (51, 29),
                        (54, 41), (46, 51), (36, 54), (25, 53), (1, 51), (15, 6), (42, 12), (5, 34), (50, 22)]:
        canvas.put(column, row, "w", over="kn")
    for column, row in [(7, 8), (48, 47), (4, 20), (52, 35), (40, 3), (17, 50)]:
        canvas.put(column, row, "Y", over="kn")
    for cx, cy in [(6.5, 49.5), (49.5, 8.5)]:  # two galaxies much farther away
        canvas.ellipse(cx, cy, 2.6, 1.3, "u", over="kn")
        canvas.put(math.floor(cx), math.floor(cy), "w")
    return canvas.rows()


COW = sprite([
    "..........h.h.",
    ".wwkkkwwwwwww.",
    "kwwkkkwwkwwkww",
    "kwwwkwwkkkwwpp",
    ".wwwwwwwkwwwpp",
    ".wwwwwwwww....",
    ".ww.pp..ww....",
    ".ww.....ww....",
    ".kk.....kk....",
])


def flying_saucer():
    """A flying saucer borrowing a cow from the farm one starry night."""
    width, height = 48, 52
    canvas = Canvas(width, height, "n")
    for column, row in [(2, 3), (9, 9), (5, 20), (14, 3), (38, 2), (45, 7), (41, 15), (46, 24), (3, 31), (36, 22),
                        (10, 27), (44, 31), (31, 4), (1, 13)]:
        canvas.put(column, row, "w")
    canvas.dots([(7, 15), (43, 20), (34, 12), (12, 34)], "Y")
    canvas.circle(41.5, 8.5, 3.6, "Y")  # crescent moon
    canvas.circle(43, 7.5, 3.0, "n")

    canvas.wavy_band(39, "G", swing=1.6, waves=1.1, shift=0.55)
    canvas.wavy_band(45, "g", swing=1.0, waves=1.6, shift=0.2)

    # The barn and its silo.
    canvas.rect(35, 34, 10, 9, "r")
    canvas.polygon([(34, 34), (40, 28.5), (46, 34)], "R")
    canvas.rect(39, 37, 3, 6, "H")
    canvas.rect(39, 37, 3, 1, "w")
    canvas.rect(36, 36, 2, 2, "y")
    canvas.rect(43, 36, 1, 2, "y")
    canvas.put(40, 31, "y")
    canvas.rect(30, 32, 4, 11, "x")
    canvas.circle(32, 32, 2.1, "d")
    canvas.rect(30, 35, 4, 1, "d")
    canvas.rect(30, 39, 4, 1, "d")
    # A tree, a fence and hay bales.
    canvas.rect(3, 38, 1, 5, "H")
    canvas.circle(3.5, 35.5, 3.3, "G")
    canvas.circle(2.5, 34.5, 1.4, "g")
    for column in range(0, width, 4):
        canvas.rect(column, 46, 1, 3, "h")
    canvas.rect(0, 47, width, 1, "h")
    for cx in (9.5, 41.5):
        canvas.circle(cx, 50, 1.9, "y")
        canvas.circle(cx, 50, 0.8, "a")

    # The beam lights up whatever it falls on.
    def in_beam(x, y):
        spread = 4.5 + (y - 17) * 0.36
        return 17 <= y <= 46 and abs(x - 22) <= spread

    brighter = {"n": "Y", "w": "Y", "G": "g", "g": "l"}
    for row in range(height):
        for column in range(width):
            if in_beam(column + 0.5, row + 0.5):
                key = canvas.cells[row][column]
                canvas.put(column, row, brighter.get(key, key))
                if not in_beam(column - 0.5, row + 0.5) or not in_beam(column + 1.5, row + 0.5):
                    canvas.put(column, row, "y", over="Y")
    canvas.ellipse(22, 44.5, 9, 1.6, "L", over="l")
    canvas.stamp(COW, 15, 27)

    # The saucer: a glass dome with the pilot inside, and lights around the rim.
    canvas.circle(22, 10.5, 6.2, "s")
    canvas.circle(19.5, 7.5, 1.4, "S", over="s")
    canvas.circle(22, 9.5, 2.6, "l")
    canvas.dots([(20, 9), (23, 9)], "k")
    canvas.dots([(20, 5), (23, 5)], "l")
    canvas.dots([(19, 4), (24, 4)], "r")
    canvas.ellipse(22, 14, 15.5, 3.7, "x")
    canvas.fill(lambda x, y: ((x - 22) / 15.5) ** 2 + ((y - 14) / 3.7) ** 2 <= 1 and y < 12.5, "X")
    canvas.fill(lambda x, y: ((x - 22) / 15.5) ** 2 + ((y - 14) / 3.7) ** 2 <= 1 and y > 16, "d")
    for index, column in enumerate(range(9, 34, 4)):
        canvas.rect(column, 13, 2, 2, "roygpbv"[index])
    canvas.ellipse(22, 17.5, 5, 1.2, "y")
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


def fruit_bowl():
    """A china bowl piled with fruit: pineapple, bananas, apple, pear, orange and grapes."""
    size = 48
    canvas = Canvas(size, size, "S")
    for row in range(3, 34, 6):  # dotted wallpaper
        for column in range(2 + (row // 6 % 2) * 3, size, 6):
            canvas.put(column, row, "w")
    canvas.rect(0, 36, size, 12, "h")  # the table
    canvas.rect(0, 36, size, 1, "H")
    for row, start in [(39, 3), (42, 20), (45, 8), (40, 33), (46, 30), (43, 40)]:
        canvas.rect(start, row, 7, 1, "H")

    # Pineapple at the back.
    leaf(canvas, 17, 5.5, 10, 3.2, 90, "g")
    leaf(canvas, 13.5, 7, 9, 2.8, 58, "G")
    leaf(canvas, 20.5, 7, 9, 2.8, 122, "G")
    for row in range(size):
        for column in range(size):
            x, y = column + 0.5, row + 0.5
            if ((x - 17) / 5.6) ** 2 + ((y - 18) / 8.2) ** 2 <= 1:
                canvas.put(column, row, "o" if (column + row) % 4 == 0 or (column - row) % 4 == 0 else "y")

    # Two bananas curving over the right side.
    def banana(cx, cy, inner, outer, start, end):
        for row in range(size):
            for column in range(size):
                x, y = column + 0.5 - cx, row + 0.5 - cy
                radius, angle = math.hypot(x, y), math.degrees(math.atan2(y, x))
                if inner <= radius <= outer and start <= angle <= end:
                    tip = angle < start + 5 or angle > end - 5
                    canvas.put(column, row, "H" if tip else "a" if radius > outer - 1 else "y")

    banana(35, 6, 10.5, 14, 22, 122)
    banana(34, 10, 11.5, 15, 28, 118)

    canvas.circle(23.5, 17.5, 2.7, "l")  # pear
    canvas.ellipse(23.5, 23.5, 4.3, 5, "l")
    canvas.fill(lambda x, y: ((x - 23.5) / 4.3) ** 2 + ((y - 23.5) / 5) ** 2 <= 1 and x > 25.5, "g")
    canvas.rect(23, 13, 1, 2, "H")
    canvas.circle(12.5, 25, 5.6, "r")  # apple
    canvas.fill(lambda x, y: math.hypot(x - 12.5, y - 25) <= 5.6 and math.hypot(x - 10.5, y - 23) > 5.6, "R")
    canvas.dots([(9, 22), (10, 21)], "P")
    canvas.rect(12, 18, 1, 2, "H")
    canvas.dots([(13, 18), (14, 17), (15, 17)], "g")
    canvas.circle(32, 25.5, 5.1, "o")  # orange
    canvas.fill(lambda x, y: math.hypot(x - 32, y - 25.5) <= 5.1 and math.hypot(x - 30, y - 23.5) > 5.4, "O")
    canvas.dots([(29, 22), (30, 21)], "a")

    # The bowl, with a blue pattern, then grapes spilling over its rim.
    for row in range(29, 43):
        for column in range(size):
            x, y = column + 0.5, row + 0.5
            if ((x - 24) / 18) ** 2 + ((y - 29) / 13) ** 2 <= 1:
                canvas.put(column, row, "w")
                if row in (33, 34) and (column + row) % 4 < 2:
                    canvas.put(column, row, "b")
                if row == 37 and column % 2:
                    canvas.put(column, row, "b")
    canvas.rect(6, 29, 36, 1, "b")
    canvas.rect(19, 42, 10, 2, "X")
    canvas.line(38, 25, 40, 28, "H")
    for row, cells in enumerate([(36, 39, 42, 45), (37.5, 40.5, 43.5), (39, 42), (40.5,)]):
        for cx in cells:
            cy = 29.5 + row * 2.7
            canvas.circle(cx, cy, 1.7, "v")
            canvas.put(math.floor(cx), math.floor(cy + 1), "V")
            canvas.put(math.floor(cx - 0.6), math.floor(cy - 0.6), "u")

    # A strawberry and two cherries on the table.
    canvas.polygon([(2, 40), (9, 40), (5.5, 47)], "r")
    canvas.rect(3, 39, 5, 1, "g")
    canvas.put(5, 38, "g")
    canvas.dots([(4, 41), (7, 41), (5, 43), (6, 45)], "Y")
    canvas.line(40, 39, 38, 44, "g")
    canvas.line(40, 39, 44, 43, "g")
    canvas.circle(38, 45.5, 1.9, "R")
    canvas.circle(44.5, 44.5, 1.9, "R")
    canvas.dots([(37, 44), (44, 43)], "P")
    return canvas.rows()


GINGERBREAD_MAN = sprite([
    "..hhh..",
    ".hHhHh.",
    ".hhhhh.",
    "..hrh..",
    "hhhhhhh",
    "whhrhhw",
    "..hhh..",
    ".hh.hh.",
    ".ww.ww.",
])


def gingerbread_house():
    """A gingerbread house iced with snow and covered in sweets."""
    width, height = 48, 52
    canvas = Canvas(width, height, "b")
    for column, row in [(3, 3), (9, 8), (15, 2), (21, 5), (36, 3), (42, 9), (45, 2), (2, 14), (6, 20), (44, 17),
                        (40, 22), (30, 4), (11, 15), (46, 26)]:
        canvas.put(column, row, "w")
    canvas.wavy_band(43, "w", swing=1.0, waves=1.5, shift=0.3)
    canvas.dots([(3, 47), (10, 49), (30, 50), (41, 48), (17, 51), (36, 46)], "S", over="w")

    def swirl(cx, cy, radius, first, second):
        for row in range(height):
            for column in range(width):
                x, y = column + 0.5 - cx, row + 0.5 - cy
                if math.hypot(x, y) <= radius:
                    turn = math.atan2(y, x) + math.hypot(x, y) * 0.7
                    canvas.put(column, row, first if math.floor(turn / (math.pi / 3)) % 2 == 0 else second)

    # Lollipop trees.
    canvas.rect(4, 30, 1, 15, "w")
    swirl(4.5, 28.5, 4.3, "p", "w")
    canvas.rect(43, 28, 1, 17, "w")
    swirl(43.5, 27, 3.8, "t", "w")

    # Chimney, walls and roof.
    canvas.rect(30, 9, 4, 9, "h")
    canvas.rect(29, 8, 6, 2, "w")
    canvas.rect(12, 25, 24, 19, "h")
    canvas.polygon([(7, 26), (24, 8), (41, 26)], "H")
    for row in range(8, 26):  # icing along both edges of the roof
        for column in range(width):
            x, y = column + 0.5, row + 0.5
            edge = 24 - (y - 8) * 17 / 18
            if abs(x - edge) < 1.3 or abs(x - (48 - edge)) < 1.3:
                canvas.put(column, row, "w")
    for row in range(13, 25, 3):  # sweets on the roof
        reach = round((row - 8) * 17 / 18) - 3
        for index, column in enumerate(range(24 - reach, 24 + reach + 1, 3)):
            canvas.put(column, row, "rygps"[(index + row) % 5], over="H")
    canvas.rect(8, 26, 32, 1, "w")
    for column in range(9, 40, 2):  # icicles
        canvas.put(column, 27, "w")

    # Round window, door and two lit windows.
    canvas.circle(24, 20, 2.6, "w")
    canvas.circle(24, 20, 1.5, "p")
    canvas.rect(20, 33, 8, 11, "w")
    canvas.circle(24, 33, 4, "w")
    canvas.rect(21, 33, 6, 11, "r")
    canvas.circle(24, 33, 3, "r")
    canvas.put(25, 38, "y")
    canvas.dots([(23, 34), (24, 35), (25, 34), (24, 34)], "p")
    for left in (13, 30):
        canvas.rect(left, 30, 5, 5, "w")
        canvas.rect(left + 1, 31, 3, 3, "Y")
        canvas.put(left + 2, 32, "y")
        canvas.dots([(left, 36), (left + 2, 36), (left + 4, 36)], "r")
        canvas.dots([(left + 1, 37), (left + 3, 37)], "g")
    for index, column in enumerate(range(12, 36, 2)):  # gumdrops along the wall
        if not 20 <= column <= 27:
            canvas.put(column, 43, "rgyvo"[index % 5])
            canvas.put(column, 42, "rgyvo"[index % 5])
    canvas.rect(12, 40, 8, 1, "w")
    canvas.rect(28, 40, 8, 1, "w")

    cane = sprite([".wr.", "r..w", "w..r", "...w", "...r", "...w", "...r", "...w", "...r", "...w", "...r"])
    canvas.stamp(cane, 7, 33)
    canvas.stamp([row[::-1] for row in cane], 37, 33)
    for cx, cy in [(24, 46), (22, 48.5), (25, 51)]:  # biscuit stepping stones
        canvas.ellipse(cx, cy, 2.6, 1.1, "a")
    canvas.stamp(GINGERBREAD_MAN, 31, 42)
    canvas.rect(11, 47, 3, 2, "v")  # big gumdrops in the snow
    canvas.put(12, 46, "v")
    canvas.rect(15, 49, 3, 2, "g")
    canvas.put(16, 48, "g")
    canvas.rect(41, 49, 3, 2, "o")
    canvas.put(42, 48, "o")
    return canvas.rows()


def pancakes():
    """A stack of pancakes with butter, syrup and berries, and a glass of orange juice."""
    size = 48
    canvas = Canvas(size, size, "Y")
    for column in range(3, size, 6):  # striped wallpaper
        canvas.rect(column, 0, 1, 30, "y")
    canvas.rect(0, 30, size, 18, "s")  # tablecloth with white spots
    canvas.rect(0, 30, size, 1, "b")
    for row in range(33, size, 4):
        for column in range(1 + (row // 4 % 2) * 3, size, 6):
            canvas.put(column, row, "w")

    # Juice with a striped straw, behind the plate.
    canvas.rect(37, 13, 8, 15, "S")
    canvas.rect(38, 16, 6, 11, "o")
    canvas.rect(38, 16, 6, 1, "a")
    canvas.rect(37, 28, 8, 1, "x")
    for step in range(11):
        canvas.put(43 + (step + 1) // 4, 15 - step, "r" if step % 2 else "w")

    canvas.ellipse(23, 39, 21, 6.2, "w")  # plate
    canvas.fill(lambda x, y: 0.62 <= ((x - 23) / 21) ** 2 + ((y - 39) / 6.2) ** 2 <= 0.76, "X")

    # Five pancakes, bottom to top.
    for level in range(5):
        top = 34 - level * 4
        reach = 14 - level * 0.4
        canvas.ellipse(23, top + 3.2, reach, 3.3, "O")
        canvas.rect(math.ceil(23 - reach), top, math.floor(reach * 2), 3, "o")
        canvas.ellipse(23, top + 2.2, reach, 3.3, "o")
        canvas.ellipse(23, top, reach, 3.3, "a")

    # Syrup running down, and a pat of butter.
    canvas.ellipse(23, 17.5, 9.5, 2.3, "h")
    for column, length in [(11, 5), (15, 10), (20, 4), (27, 13), (32, 7), (35, 3)]:
        canvas.rect(column, 19, 2, length, "h")
        canvas.put(column, 19 + length, "h")
    canvas.rect(20, 15, 6, 3, "W")
    canvas.rect(20, 17, 6, 1, "y")

    # Strawberries and blueberries.
    for cx, cy in [(5, 37), (9, 41)]:
        canvas.polygon([(cx - 2.5, cy - 1.5), (cx + 2.5, cy - 1.5), (cx, cy + 3)], "r")
        canvas.rect(cx - 2, cy - 2, 4, 1, "g")
        canvas.dots([(cx - 1, cy), (cx, cy - 1)], "P")
    for cx, cy in [(38.5, 39.5), (41.5, 37.5), (36.5, 42), (40.5, 41.5), (29.5, 15.5), (17.5, 16)]:
        canvas.circle(cx, cy, 1.4, "B")
        canvas.put(math.floor(cx - 0.5), math.floor(cy - 0.5), "v")
    canvas.rect(1, 44, 1, 4, "x")  # fork
    for column in (0, 2):
        canvas.rect(column, 40, 1, 4, "x")
    canvas.rect(1, 43, 1, 1, "x")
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


def race_car():
    """A red racing car speeding past the grandstand toward the checkered flag."""
    width, height = 60, 36
    canvas = Canvas(width, height, "s")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 44, 1)
    canvas.stamp(sprite([".www..", "wwwwww"]), 24, 2)

    # Grandstand full of people.
    canvas.rect(14, 6, 46, 1, "d")
    canvas.rect(14, 7, 46, 7, "x")
    for row in range(7, 14):
        for column in range(14, width):
            pick = (column * 37 + row * 91 + column * row * 5) % 23
            if pick < 7 and (column + row) % 2 == 0:
                canvas.put(column, row, "rybwpog"[pick])
    canvas.rect(0, 14, width, 2, "w")
    for column in range(0, width, 12):
        canvas.rect(column + 2, 14, 6, 2, "b")

    # Checkered flag.
    canvas.rect(2, 1, 1, 15, "k")
    for row in range(2, 9):
        for column in range(3, 13):
            canvas.put(column, row, "k" if (column // 2 + row // 2) % 2 else "w")

    # Track with striped kerbs, then grass.
    canvas.rect(0, 16, width, 18, "d")
    for column in range(0, width, 3):
        canvas.rect(column, 16, 3, 1, "r" if column % 6 == 0 else "w")
        canvas.rect(column, 33, 3, 1, "w" if column % 6 == 0 else "r")
    canvas.rect(0, 34, width, 2, "g")
    for column in range(2, width, 10):
        canvas.rect(column, 31, 5, 1, "w")
    for row, start, length in [(21, 0, 6), (24, 1, 4), (27, 0, 3)]:  # speed lines
        canvas.rect(start, row, length, 1, "X")

    # The car: rear wing, body, cockpit and nose.
    canvas.rect(8, 16, 2, 6, "k")
    canvas.rect(4, 13, 8, 2, "w")
    canvas.rect(4, 12, 2, 7, "R")
    canvas.polygon([(7, 28), (9, 21), (20, 20), (24, 17), (33, 17), (37, 21), (52, 24), (56, 26.5), (56, 28)], "r")
    canvas.polygon([(21, 20), (23, 13), (27, 13), (27, 20)], "R")
    canvas.rect(10, 24, 42, 1, "y", over="r")
    canvas.circle(30, 16.5, 2.5, "b")
    canvas.rect(30, 16, 3, 1, "k")
    canvas.put(29, 15, "w")
    canvas.rect(24, 22, 5, 2, "k")  # air intake
    canvas.circle(37.5, 23.5, 2.3, "w")
    canvas.rect(37, 22, 1, 3, "k")
    canvas.rect(52, 27, 7, 1, "w")  # front wing
    canvas.rect(58, 24, 1, 4, "R")
    canvas.rect(13, 28, 30, 1, "k")

    for cx in (16.5, 45.5):
        canvas.circle(cx, 27, 4.3, "k")
        canvas.circle(cx, 27, 2.2, "x")
        canvas.circle(cx, 27, 0.9, "y")
    return canvas.rows()


def airplane():
    """A jet airliner cruising above the clouds, past the sun and a rainbow."""
    width, height = 56, 44
    canvas = Canvas(width, height, "s")
    canvas.rect(0, 26, width, 18, "S")
    canvas.circle(47.5, 7.5, 4.6, "Y")
    canvas.circle(47.5, 7.5, 3.3, "y")
    canvas.dots([(30, 4), (31, 3), (32, 4), (37, 9), (38, 8), (39, 9)], "k")  # birds

    # A rainbow rising out of the clouds.
    for row in range(height):
        for column in range(width):
            distance = math.hypot(column + 0.5 - 45, row + 0.5 - 50)
            band = math.floor(distance - 14)
            if 0 <= band < 6:
                canvas.put(column, row, "vbgyor"[band])

    def cloud(cx, cy, scale, key="w"):
        for dx, dy, radius in [(-4, 0.6, 2.4), (-1.4, -0.8, 3.2), (2.2, -0.2, 2.8), (5, 0.9, 2.0)]:
            canvas.circle(cx + dx * scale, cy + dy * scale, radius * scale, key)
        canvas.rect(round(cx - 5.5 * scale), round(cy + 1 * scale), round(11.5 * scale), round(2 * scale), key)

    cloud(10, 38, 1.5, "X")
    cloud(46, 41, 1.3, "X")
    cloud(25, 41, 1.6)
    cloud(4, 42, 1.2)
    cloud(52, 43, 1.1)
    cloud(19, 6, 0.9)

    # The airliner: far wing, tail, fuselage, near wing and engine.
    canvas.polygon([(27, 17), (34, 17), (28, 10), (24.5, 10)], "X")
    canvas.polygon([(5, 18), (2.5, 7), (8, 7), (15, 17)], "r")
    canvas.polygon([(4, 8), (8, 7), (9.5, 9.5), (4.5, 10)], "R")
    canvas.polygon([(1, 16.5), (8, 17), (8, 19), (3, 19)], "x")
    canvas.polygon([(13, 16.5), (4, 18.5), (4, 20.5), (13, 24)], "w")
    canvas.rect(12, 17, 31, 7, "w")
    canvas.ellipse(43, 20.5, 6.6, 3.5, "w")
    canvas.fill(lambda x, y: 4 <= x <= 49.6 and 22 <= y <= 24 and ((x - 43) / 6.6) ** 2 + ((y - 20.5) / 3.5) ** 2 <= 1
                or (12 <= x <= 43 and 22 <= y <= 24), "X")
    canvas.rect(6, 21, 41, 1, "b", over="wX")
    for column in range(14, 41, 2):
        canvas.put(column, 19, "B")
    canvas.rect(44, 18, 3, 2, "B")
    canvas.put(47, 19, "B")
    canvas.rect(24, 26, 8, 3, "d")
    canvas.rect(32, 26, 1, 3, "k")
    canvas.rect(24, 27, 8, 1, "r")
    canvas.polygon([(24, 22), (34, 22), (23, 32), (18, 32)], "x")
    canvas.polygon([(18, 32), (23, 32), (22, 33.5), (18, 33.5)], "r")
    canvas.line(25, 23, 20, 31, "d")
    return canvas.rows()


def monster_truck():
    """A monster truck with giant tires and flames down its side."""
    width, height = 52, 44
    canvas = Canvas(width, height, "s")
    canvas.circle(45.5, 9.5, 3.4, "y")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 4, 8)
    canvas.stamp(sprite([".www..", "wwwwww"]), 28, 12)

    # Bunting across the top.
    flags = "rybgpo"
    for column in range(width):
        sag = round(2 + 2.0 * math.sin(column / width * math.pi))
        canvas.put(column, sag, "k")
        flag = column // 4
        offset = column % 4
        if offset < 3:
            canvas.put(column, sag + 1, flags[flag % len(flags)])
        if offset == 1:
            canvas.put(column, sag + 2, flags[flag % len(flags)])

    canvas.wavy_band(27, "l", swing=1.4, waves=1.2, shift=0.3)
    canvas.rect(0, 36, width, 8, "h")  # the dirt arena
    canvas.dots([(3, 39), (10, 41), (18, 38), (25, 42), (31, 39), (40, 42), (47, 38), (50, 41), (7, 43), (36, 43)],
                "H", over="h")
    canvas.dots([(5, 41), (14, 43), (22, 40), (29, 43), (44, 40), (48, 43)], "a", over="h")
    for cx, cy, radius in [(2.5, 34.5, 2.2), (5.5, 32.5, 1.6), (1.5, 31, 1.2)]:  # dust kicked up behind
        canvas.circle(cx, cy, radius, "e")

    # Body, cab and windows.
    canvas.polygon([(5, 21), (5, 13), (21, 13), (25, 6), (37, 6), (41, 13), (48, 14.5), (49, 21)], "b")
    canvas.polygon([(26.3, 8), (30, 8), (30, 13), (23.5, 13)], "S")
    canvas.polygon([(32, 8), (36, 8), (38.6, 13), (32, 13)], "S")
    canvas.rect(5, 20, 44, 1, "B")
    canvas.polygon([(47, 15.5), (38, 15.5), (33, 17), (37, 17.5), (29, 19.5), (47, 19.5)], "o")  # flames
    canvas.polygon([(47, 16.5), (41, 16.5), (38, 18), (47, 18.5)], "y")
    canvas.rect(48, 15, 1, 2, "Y")
    canvas.rect(49, 19, 2, 2, "x")
    canvas.rect(7, 15, 12, 1, "w")
    canvas.rect(28, 4, 7, 2, "k")  # roof lights
    canvas.dots([(29, 4), (31, 4), (33, 4)], "Y")
    canvas.rect(20, 3, 1, 10, "x")  # exhaust stack
    canvas.dots([(20, 1), (21, 0)], "w")
    canvas.rect(6, 5, 1, 8, "k")  # flag
    for row in range(5, 9):
        for column in range(7, 13):
            canvas.put(column, row, "r" if (column + row) % 2 else "w")

    # Springs and axles, then the wheels.
    for cx in (14, 38):
        canvas.rect(cx - 4, 21, 1, 6, "y")
        canvas.rect(cx + 3, 21, 1, 6, "y")
        canvas.dots([(cx - 4, 22), (cx - 4, 24), (cx + 3, 22), (cx + 3, 24)], "o")
    canvas.rect(14, 26, 25, 2, "d")
    for cx in (14, 38):
        for row in range(height):
            for column in range(width):
                x, y = column + 0.5 - cx, row + 0.5 - 30
                radius = math.hypot(x, y)
                if radius <= 8:
                    notch = math.floor(math.degrees(math.atan2(y, x)) % 360 / 15) % 2
                    canvas.put(column, row, "d" if radius > 6.6 and notch else "k")
        canvas.circle(cx, 30, 3.4, "x")
        canvas.circle(cx, 30, 1.5, "r")
        canvas.dots([(cx - 3, 29), (cx + 2, 29), (cx - 1, 27), (cx - 1, 32)], "d")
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


def lighthouse():
    """A striped lighthouse shining out over the sea as the sun goes down."""
    width, height = 44, 56
    canvas = Canvas(width, height, "y")
    for row in range(33):  # the sky, from night at the top to the glow on the horizon
        for column in range(width):
            level = row + 1.3 * math.sin(column / 6.0 + row / 5.0)
            for limit, key in [(8, "n"), (15, "V"), (21, "v"), (26, "p"), (30, "o")]:
                if level < limit:
                    canvas.put(column, row, key)
                    break
    for column, row in [(3, 2), (11, 5), (19, 1), (40, 3), (6, 10), (15, 9), (42, 11), (1, 6)]:
        canvas.put(column, row, "w")
    canvas.circle(8.5, 33, 4.4, "Y")  # the setting sun

    # The sea, with the sun's path across it and a boat far out.
    canvas.rect(0, 33, width, 3, "b")
    canvas.rect(0, 36, width, 20, "B")
    for row in range(34, 56, 2):
        reach = 2 + (row - 34) // 5
        canvas.rect(8 - reach, row, reach * 2 + 1, 1, "y" if row < 42 else "o")
    for row, start, length in [(38, 18, 5), (41, 2, 4), (44, 14, 6), (47, 1, 5), (50, 12, 5), (53, 3, 6),
                               (40, 26, 3), (46, 20, 3)]:
        canvas.rect(start, row, length, 1, "s")
    canvas.rect(15, 34, 5, 1, "H")
    canvas.polygon([(17, 29), (17, 34), (20.5, 34)], "w")

    # Lit from the lantern, the sky brightens along the beam.
    brighter = {"n": "V", "V": "v", "v": "u", "p": "P", "w": "w"}
    for row in range(height):
        for column in range(width):
            x, y = column + 0.5, row + 0.5
            if x < 30 and abs(y - (11 - (30 - x) * 0.12)) <= 0.8 + (30 - x) * 0.17:
                key = canvas.cells[row][column]
                canvas.put(column, row, brighter.get(key, key))

    # The headland and its rocks.
    canvas.polygon([(17, 56), (21, 46), (27, 41), (44, 39), (44, 56)], "d")
    canvas.polygon([(27, 41), (44, 39), (44, 41), (26, 43)], "g")
    canvas.polygon([(21, 46), (27, 41), (26, 43), (22, 49)], "x")
    canvas.dots([(30, 46), (36, 44), (41, 48), (33, 51), (26, 52), (39, 54), (24, 48)], "x", over="d")
    canvas.dots([(28, 49), (35, 47), (42, 52), (31, 54), (37, 51)], "k", over="d")
    canvas.dots([(16, 55), (17, 53), (18, 51), (19, 49), (15, 54), (20, 47)], "w")
    canvas.rect(10, 51, 4, 2, "d")
    canvas.rect(9, 53, 6, 1, "w")

    # The keeper's cottage, then the tower in red and white bands.
    canvas.rect(38, 34, 6, 6, "c")
    canvas.polygon([(37, 34), (41, 30), (45, 34)], "O")
    canvas.put(40, 36, "y")
    canvas.rect(42, 37, 1, 3, "H")
    for row in range(16, 41):
        half = 3.0 + (row - 16) * 1.6 / 24
        for column in range(width):
            x = column + 0.5 - 33
            if abs(x) <= half:
                red = ((row - 16) // 4) % 2 == 0
                shaded = x > half * 0.35
                canvas.put(column, row, ("R" if shaded else "r") if red else ("X" if shaded else "w"))
    canvas.rect(32, 37, 2, 4, "H")
    canvas.dots([(33, 22), (32, 30)], "k")
    canvas.rect(28, 14, 10, 2, "k")
    for column in range(28, 38, 2):
        canvas.put(column, 13, "k")
    canvas.rect(30, 9, 6, 5, "Y")
    canvas.rect(32, 10, 2, 3, "y")
    canvas.rect(30, 9, 1, 5, "k")
    canvas.rect(35, 9, 1, 5, "k")
    canvas.polygon([(29, 9), (33, 4.5), (37, 9)], "R")
    canvas.put(32, 3, "k")
    canvas.dots([(22, 20), (23, 19), (24, 20), (12, 16), (13, 15), (14, 16)], "w")  # gulls
    return canvas.rows()


def volcano():
    """A volcano erupting at night, pouring rivers of lava down toward the jungle."""
    size = 52
    canvas = Canvas(size, size, "n")
    for column, row in [(2, 3), (7, 12), (4, 22), (47, 4), (50, 15), (45, 24), (1, 31), (49, 33), (10, 2), (42, 1)]:
        canvas.put(column, row, "w")

    # The ash cloud, glowing underneath.
    puffs = [(26, 6, 6.2), (17, 5.5, 4.6), (35, 5.5, 4.6), (10, 8, 3.2), (42, 8, 3.2)]
    for cx, cy, radius in puffs:
        canvas.circle(cx, cy, radius, "d")
    for cx, cy, radius in puffs:
        canvas.circle(cx - 0.8, cy - 1.2, radius - 2.0, "x")
    canvas.dots([(20, 10), (23, 12), (29, 12), (32, 10), (26, 12), (15, 9), (37, 9)], "o", over="dx")

    # The cone.
    canvas.polygon([(1, 45), (20, 17), (32, 17), (51, 45)], "H")
    for start, end in [((17, 24), (9, 36)), ((36, 25), (44, 38)), ((14, 32), (10, 40)), ((39, 33), (42, 41))]:
        canvas.line(*start, *end, "h")
    canvas.dots([(13, 30), (40, 30), (8, 40), (45, 41), (20, 26), (33, 28)], "k", over="H")

    # Fire shooting up, and sparks raining down either side.
    canvas.polygon([(22, 17), (24.5, 8), (27.5, 8), (30, 17)], "o")
    canvas.polygon([(24.5, 17), (25.5, 10), (26.5, 10), (27.5, 17)], "y")
    for side in (-1, 1):
        for throw, key in [(5, "y"), (8, "o"), (11, "r"), (14, "o")]:
            for step in range(1, 6):
                along = step / 5
                x = 26 + side * throw * along
                y = 15 - 6 * math.sin(along * math.pi) * (throw / 9) + along * 6
                if step > 1:
                    canvas.put(math.floor(x), math.floor(y), key)

    # Three rivers of lava: red at the edges, yellow in the middle.
    def river(points, width):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for row in range(y0, y1):
                centre = x0 + (x1 - x0) * (row - y0) / (y1 - y0) + 0.9 * math.sin(row / 2.2)
                for column in range(size):
                    offset = abs(column + 0.5 - centre)
                    if offset <= width:
                        canvas.put(column, row, "y" if offset < width * 0.3 else "o" if offset < width * 0.7 else "r")

    canvas.rect(21, 16, 10, 2, "o")
    canvas.rect(23, 16, 6, 1, "y")
    river([(26, 18), (27, 32), (25, 46)], 2.6)
    river([(22, 18), (15, 31), (9, 46)], 1.7)
    river([(30, 18), (36, 30), (43, 46)], 1.7)

    # The jungle below, a lava pool, palms and a dinosaur looking on.
    canvas.wavy_band(45, "G", swing=1.2, waves=2.0, shift=0.1)
    canvas.ellipse(25, 48.5, 6.5, 2.4, "o")
    canvas.ellipse(25, 48.5, 4, 1.2, "y")
    canvas.ellipse(25, 48.5, 6.5, 2.4, "r", over="G")
    for foot, top in [(5, 34), (46, 36)]:
        canvas.line(foot, 47, foot + 1, top, "h")
        for dx, dy in [(-5, 1), (-4, -2), (0, -3), (4, -2), (5, 1)]:
            canvas.line(foot + 1, top, foot + 1 + dx, top + dy, "g")
        canvas.dots([(foot - 4, top + 2), (foot + 6, top + 2)], "g")
    canvas.stamp(sprite([
        ".........gg.",
        ".........gkg",
        ".........gg.",
        "........gg..",
        "..ggggggg...",
        ".ggggggggg..",
        "gg.gg..gg...",
        "g..gg..gg...",
    ]), 33, 43)
    canvas.dots([(12, 49), (15, 51), (38, 50), (3, 50), (48, 49), (20, 51), (30, 51)], "g", over="G")
    return canvas.rows()


def tulip_fields():
    """Stripes of tulips in every color, running away to a windmill and a farmhouse."""
    width, height = 56, 44
    canvas = Canvas(width, height, "s")
    canvas.circle(49.5, 5.5, 3.4, "y")
    canvas.stamp(sprite(["..www...", ".wwwwww.", "wwwwwwww"]), 30, 3)
    canvas.stamp(sprite([".www..", "wwwwww"]), 0, 15)
    canvas.stamp(sprite([".www..", "wwwwww"]), 36, 1)
    canvas.dots([(36, 9), (37, 8), (38, 9), (26, 12), (27, 11), (28, 12)], "k")  # birds

    horizon = 20
    canvas.wavy_band(horizon - 2, "G", swing=0.7, waves=3.0, shift=0.2)
    lanes = "rgygpgsgogvgwg"
    for row in range(horizon, height):
        for column in range(width):
            depth = row - horizon + 1.5
            if depth < 6:
                canvas.put(column, row, "gpyrg"[row - horizon])  # fields too far away to tell apart
            else:
                lane = math.floor((column + 0.5 - 31) / depth * 3.7 + 70)
                canvas.put(column, row, lanes[lane % len(lanes)])

    # The farmhouse and its trees.
    canvas.rect(42, 14, 9, 5, "w")
    canvas.polygon([(41, 14), (46.5, 9.5), (52, 14)], "O")
    canvas.rect(46, 16, 2, 3, "H")
    canvas.dots([(43, 16), (50, 16)], "b")
    canvas.circle(38.5, 15.5, 2.6, "G")
    canvas.rect(38, 17, 1, 2, "H")
    canvas.circle(54, 15, 2.2, "g")
    canvas.rect(53, 17, 1, 2, "H")

    # The windmill: tower, cap, then four lattice sails.
    for row in range(11, 23):
        half = 2.6 + (row - 11) * 2.6 / 11
        for column in range(width):
            x = column + 0.5 - 16
            if abs(x) <= half:
                canvas.put(column, row, "e" if x > half * 0.4 else "c")
    canvas.circle(16, 11, 3.1, "H")
    canvas.rect(15, 19, 2, 4, "H")
    canvas.dots([(15, 15), (16, 17)], "b")
    for quarter in range(4):
        turn = math.radians(38 + 90 * quarter)

        def along(x, y):
            return (x - 16) * math.cos(turn) + (y - 11) * math.sin(turn)

        def across(x, y):
            return (y - 11) * math.cos(turn) - (x - 16) * math.sin(turn)

        canvas.fill(lambda x, y: 3 <= along(x, y) <= 10.5 and 0.5 < across(x, y) <= 3.2, "w")
        canvas.fill(lambda x, y: 3 <= along(x, y) <= 10.5 and 0.5 < across(x, y) <= 3.2
                    and math.floor(along(x, y)) % 3 == 0, "X")
        canvas.fill(lambda x, y: 0 <= along(x, y) <= 10.5 and abs(across(x, y)) <= 0.55, "H")
    canvas.circle(16, 11, 1.2, "r")
    return canvas.rows()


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


def dragon():
    """A friendly green dragon guarding a heap of treasure."""
    width, height = 56, 48
    canvas = Canvas(width, height, "u")
    for row in range(height):  # evening sky
        for column in range(width):
            level = row + 1.2 * math.sin(column / 7.0)
            if level < 7:
                canvas.put(column, row, "v")
            elif level > 24:
                canvas.put(column, row, "P")
    for column, row in [(3, 2), (12, 4), (30, 2), (33, 6), (52, 3), (1, 9)]:
        canvas.put(column, row, "w")
    canvas.circle(5.5, 5.5, 3.2, "Y")
    canvas.polygon([(0, 36), (0, 30), (7, 21), (14, 31), (23, 18), (33, 32), (42, 22), (50, 31), (56, 25), (56, 36)],
                   "V")
    canvas.polygon([(5, 23.5), (7, 21), (9, 23.5)], "w")
    canvas.polygon([(41, 23.5), (42, 22), (44, 24)], "w")
    canvas.rect(0, 36, width, 12, "l")
    canvas.dots([(3, 38), (24, 44), (33, 46), (47, 45), (52, 41), (20, 39), (50, 37), (34, 43)], "g", over="l")

    # Wing first, so the body overlaps where it joins.
    canvas.polygon([(34, 26), (38, 4), (44, 12), (50, 7), (51, 17), (55, 15), (49, 26), (41, 29)], "o")
    for end in [(38, 5), (49, 8), (54, 15)]:
        canvas.line(35, 25, *end, "O")
    canvas.polygon([(38, 4), (44, 12), (40, 12)], "a", over="o")
    canvas.polygon([(50, 7), (51, 17), (47, 15)], "a", over="o")

    # Tail, curling up to an arrow tip.
    points = [(45, 35), (50, 38.5), (54, 36), (53.5, 31), (50.5, 29)]
    for (x0, y0), (x1, y1), (thick, thin) in zip(points, points[1:], [(2.4, 2.0), (2.0, 1.6), (1.6, 1.2), (1.2, 0.9)]):
        for step in range(13):
            along = step / 12
            canvas.circle(x0 + (x1 - x0) * along, y0 + (y1 - y0) * along, thick + (thin - thick) * along, "g")
    canvas.polygon([(51.5, 31), (47, 28.5), (51, 26)], "r")

    # Body with a striped belly, hind leg, neck and head.
    canvas.ellipse(36, 31, 11, 8.6, "g")
    for row in range(height):
        for column in range(width):
            x, y = column + 0.5, row + 0.5
            if ((x - 36) / 11) ** 2 + ((y - 31) / 8.6) ** 2 <= 1 and ((x - 31) / 7) ** 2 + ((y - 35) / 6) ** 2 <= 1:
                canvas.put(column, row, "y" if row % 2 else "Y")
    canvas.polygon([(26, 28), (33, 24), (24, 9), (16, 13)], "g")
    for row in range(height):
        for column in range(width):
            x, y = column + 0.5, row + 0.5
            if 13 < y < 30 and 0 <= x - (16 + (y - 13) * 10 / 15) < 3.2 and canvas.cells[row][column] == "g":
                canvas.put(column, row, "y" if row % 2 else "Y")
    canvas.ellipse(41.5, 35.5, 4.6, 5, "g")
    canvas.fill(lambda x, y: abs(math.hypot((x - 41.5) / 4.6, (y - 35.5) / 5) - 1) < 0.14 and x < 42, "G")
    canvas.rect(37, 40, 9, 2, "g")
    canvas.rect(27, 36, 3, 5, "g")
    canvas.rect(25, 40, 6, 2, "g")
    canvas.dots([(37, 41), (39, 41), (41, 41), (25, 41), (27, 41), (29, 41)], "c")
    canvas.polygon([(21, 9), (25, 3), (23.5, 10)], "c")  # horns
    canvas.polygon([(17.5, 8.5), (19.5, 2.5), (20.5, 9)], "c")
    canvas.polygon([(21, 12), (27, 9), (25, 15)], "o")  # frill
    canvas.ellipse(17, 13, 6.4, 4.6, "g")
    canvas.ellipse(11, 14.5, 4.6, 3.1, "g")
    canvas.rect(15, 10, 3, 3, "w")
    canvas.rect(15, 11, 2, 2, "k")
    canvas.rect(14, 9, 5, 1, "G")
    canvas.put(8, 13, "G")
    canvas.line(8, 16, 15, 16, "G")
    canvas.dots([(10, 17), (13, 17)], "w")
    for column, row in [(26, 11), (28, 14), (30, 17), (32, 20), (35, 21), (39, 21), (43, 23)]:  # spines
        canvas.dots([(column, row), (column + 1, row - 1)], "r")

    # A puff of flame.
    canvas.polygon([(7.5, 13.5), (7.5, 17), (1, 21.5), (0, 16), (2.5, 14)], "o")
    canvas.polygon([(7, 14.5), (7, 16.5), (3, 18.5), (3, 15.5)], "y")
    canvas.dots([(0, 22), (2, 22), (0, 14), (1, 19)], "r")

    # The treasure: gold, jewels and a crown.
    canvas.ellipse(11, 44.5, 10.5, 6, "y")
    canvas.dots([(4, 43), (8, 41), (13, 42), (17, 44), (10, 46), (5, 46), (15, 47), (19, 46), (7, 44)], "a",
                over="y")
    canvas.dots([(6, 42), (11, 40), (15, 43), (12, 45), (3, 45), (18, 42)], "Y", over="y")
    for (column, row), key in zip([(4, 40), (14, 40), (16, 45), (8, 46)], "rbtv"):
        canvas.rect(column, row, 2, 2, key)
    canvas.stamp(sprite(["o.o.o", "ooroo", "ooooo"]), 8, 36)
    return canvas.rows()


def ferris_wheel():
    """A big wheel lit up at the fair as the evening sky turns pink."""
    width, height = 52, 56
    canvas = Canvas(width, height, "a")
    for row in range(47):
        for column in range(width):
            level = row + 1.3 * math.sin(column / 6.5 + row / 6.0)
            for limit, key in [(11, "n"), (21, "V"), (31, "v"), (39, "p")]:
                if level < limit:
                    canvas.put(column, row, key)
                    break
    for column, row in [(2, 2), (9, 6), (46, 3), (50, 9), (4, 13), (48, 16), (15, 1), (38, 1)]:
        canvas.put(column, row, "w")
    canvas.rect(0, 47, width, 9, "G")
    canvas.rect(0, 50, width, 6, "e")
    canvas.dots([(4, 52), (11, 54), (19, 52), (30, 54), (37, 52), (45, 54), (49, 51), (25, 51)], "x", over="e")

    # Legs behind the wheel.
    cx, cy, reach = 26, 23, 19
    canvas.polygon([(cx - 1, cy), (cx + 1, cy), (40, 48), (37, 48)], "d")
    canvas.polygon([(cx - 1, cy), (cx + 1, cy), (15, 48), (12, 48)], "d")
    canvas.rect(10, 47, 32, 2, "x")

    # Spokes and two rims.
    for spoke in range(12):
        angle = math.radians(spoke * 30)
        canvas.line(cx, cy, math.floor(cx + reach * math.cos(angle)), math.floor(cy + reach * math.sin(angle)), "x")
    canvas.fill(lambda x, y: 18.4 <= math.hypot(x - cx - 0.5, y - cy - 0.5) <= 19.7, "w")
    canvas.fill(lambda x, y: 10.6 <= math.hypot(x - cx - 0.5, y - cy - 0.5) <= 11.5, "x")
    canvas.circle(cx + 0.5, cy + 0.5, 2.7, "r")
    canvas.circle(cx + 0.5, cy + 0.5, 1.2, "y")

    # Twelve cars in six colors, each with a lit window.
    for car in range(12):
        angle = math.radians(car * 30 + 15)
        column = math.floor(cx + 0.5 + reach * math.cos(angle))
        row = math.floor(cy + 0.5 + reach * math.sin(angle))
        key = "roygbv"[car % 6]
        canvas.rect(column - 1, row - 1, 3, 1, "k")
        canvas.rect(column - 1, row, 3, 3, key)
        canvas.put(column, row + 1, "Y")
    for light in range(24):  # bulbs around the rim
        angle = math.radians(light * 15)
        canvas.put(math.floor(cx + 0.5 + 19 * math.cos(angle)), math.floor(cy + 0.5 + 19 * math.sin(angle)), "y",
                   over="w")

    # A ticket booth, a sweet stall, and balloons.
    for left, first, roof in [(1, "r", "y"), (42, "b", "p")]:
        for column in range(left, left + 9):
            canvas.rect(column, 41, 1, 9, first if (column - left) % 2 == 0 else "w")
        canvas.polygon([(left - 1, 41), (left + 4.5, 36), (left + 10, 41)], roof)
        canvas.rect(left + 2, 43, 5, 3, "k")
        canvas.rect(left + 2, 46, 5, 1, "h")
    canvas.dots([(4, 44), (6, 44)], "c")
    canvas.dots([(45, 44), (47, 44)], "c")
    for column, row, key in [(15, 39, "r"), (18, 41, "y"), (35, 40, "g"), (38, 38, "p")]:
        canvas.circle(column + 0.5, row + 0.5, 1.6, key)
        canvas.line(column, row + 2, column, row + 7, "k")
    return canvas.rows()


def christmas_tree():
    """A Christmas tree hung with baubles and tinsel, with presents underneath."""
    width, height = 44, 56
    canvas = Canvas(width, height, "W")
    for row in range(2, 46, 5):  # wallpaper
        for column in range(1 + (row // 5 % 2) * 3, width, 6):
            canvas.put(column, row, "c")
    canvas.rect(0, 46, width, 10, "h")  # floorboards
    for row in (48, 51, 54):
        canvas.rect(0, row, width, 1, "H")
    canvas.ellipse(23, 51, 17, 4, "r")
    canvas.fill(lambda x, y: 0.82 <= ((x - 23) / 17) ** 2 + ((y - 51) / 4) ** 2 <= 1, "w")

    # A window onto a snowy night.
    canvas.rect(1, 8, 11, 15, "h")
    canvas.rect(2, 9, 9, 13, "n")
    canvas.rect(6, 9, 1, 13, "h")
    canvas.rect(2, 15, 9, 1, "h")
    canvas.dots([(3, 10), (9, 11), (4, 13), (8, 14), (3, 18), (9, 17), (5, 20), (8, 20)], "w")
    canvas.rect(2, 21, 9, 1, "w")

    # The tree, in four tiers.
    centre = 24
    canvas.rect(22, 44, 4, 6, "H")
    for top, bottom, reach in [(30, 46, 16), (21, 37, 13), (13, 27, 10), (5, 18, 7)]:
        for row in range(top, bottom):
            half = (row - top + 1.5) / (bottom - top) * reach
            for column in range(width):
                if abs(column + 0.5 - centre) <= half:
                    canvas.put(column, row, "G" if row == bottom - 1 else "g")
    for start, end in [((19, 13), (30, 16)), ((31, 21), (15, 25)), ((12, 31), (36, 35)), ((38, 39), (10, 44))]:
        canvas.line(*start, *end, "y", over="gG")  # tinsel
    baubles = [(22, 10), (27, 14), (17, 22), (24, 19), (31, 24), (14, 32), (21, 29), (28, 31), (34, 34), (11, 42),
               (18, 39), (25, 41), (32, 40), (37, 43)]
    for index, (column, row) in enumerate(baubles):
        canvas.circle(column + 0.5, row + 0.5, 1.5, "rbpovsw"[index % 7], over="gGy")
    canvas.dots([(20, 16), (26, 22), (20, 26), (33, 28), (17, 35), (24, 34), (30, 37), (14, 38), (22, 43),
                 (35, 39), (28, 44), (24, 8)], "Y", over="g")
    canvas.stamp(sprite(["..y..", ".yyy.", "yyyyy", ".yyy.", ".y.y."]), 22, 0)

    # Presents.
    def present(left, top, wide, tall, paper, ribbon):
        canvas.rect(left, top, wide, tall, paper)
        canvas.rect(left + wide // 2, top, 1, tall, ribbon)
        canvas.rect(left, top + tall // 2, wide, 1, ribbon)
        canvas.dots([(left + wide // 2 - 1, top - 1), (left + wide // 2 + 1, top - 1)], ribbon)

    present(2, 43, 9, 9, "b", "y")
    present(33, 45, 9, 7, "p", "w")
    present(12, 48, 7, 5, "v", "y")
    present(27, 49, 5, 4, "o", "b")
    return canvas.rows()


def quilt():
    """A patchwork quilt of pinwheels, stars, hearts and squares."""
    size = 56
    canvas = Canvas(size, size, "W")
    canvas.rect(0, 0, size, 1, "b")
    canvas.rect(0, size - 1, size, 1, "b")
    canvas.rect(0, 0, 1, size, "b")
    canvas.rect(size - 1, 0, 1, size, "b")

    def turned(dx, dy, side):
        """Folds a block's four quarters onto its top-left one, so a motif repeats turned each time."""
        half = side // 2
        x, y = dx % half, dy % half
        quarter = (dx // half) + 2 * (dy // half)
        return [(x, y), (y, half - 1 - x), (half - 1 - y, x), (half - 1 - x, half - 1 - y)][quarter]

    def pinwheel(dx, dy, first, second, third):
        x, y = turned(dx, dy, 12)
        return first if x > y else second

    def star(dx, dy, first, second, third):
        unit_x, unit_y = dx // 4, dy // 4
        if (unit_x, unit_y) == (1, 1):
            return second
        if unit_x != 1 and unit_y != 1:
            return third
        x, y = dx % 4, dy % 4
        depth, offset = {(1, 0): (y, x), (1, 2): (3 - y, x), (0, 1): (x, y), (2, 1): (3 - x, y)}[(unit_x, unit_y)]
        return first if abs(offset - 1.5) <= (depth + 1) * 0.5 else third

    heart_rows = ["............", "..xxx..xxx..", ".xxxxxxxxxx.", ".xxxxxxxxxx.", ".xxxxxxxxxx.", ".xxxxxxxxxx.",
                  "..xxxxxxxx..", "...xxxxxx...", "....xxxx....", ".....xx.....", "............", "............"]

    def heart(dx, dy, first, second, third):
        if heart_rows[dy][dx] == "x":
            return second if 3 <= dy <= 5 and 4 <= dx <= 7 else first
        return third

    def frames(dx, dy, first, second, third):
        ring = min(dx, dy, 11 - dx, 11 - dy) // 2
        return (first, second, third)[ring]

    blocks = [pinwheel, star, heart, frames]
    schemes = [("r", "P", "W"), ("b", "y", "S"), ("p", "w", "Y"), ("g", "L", "y"),
               ("v", "o", "u"), ("t", "r", "c"), ("o", "Y", "S"), ("B", "s", "w")]
    for index in range(16):
        across, down = index % 4, index // 4
        block = blocks[(across + down) % 4]
        first, second, third = schemes[(across * 3 + down * 5) % len(schemes)]
        left, top = 1 + across * 14, 1 + down * 14
        for dy in range(12):
            for dx in range(12):
                canvas.put(left + dx, top + dy, block(dx, dy, first, second, third))
    for line in (13, 27, 41):  # squares where the strips between the blocks cross
        for other in (13, 27, 41):
            canvas.rect(line, other, 2, 2, "y")
    return canvas.rows()


# --- Christmas ---------------------------------------------------------------

def sprinkle(canvas, count, key, over, seed=1, top=0, bottom=None):
    """Scatters `count` single cells (snowflakes, stars) over the given colors.

    The scatter comes from a fixed sequence, so a picture is the same on every run.
    """
    bottom = canvas.height if bottom is None else bottom
    state = seed * 7919 + 13
    for _ in range(count):
        state = (state * 1103515245 + 12345) % 2147483648
        column = (state >> 8) % canvas.width
        state = (state * 1103515245 + 12345) % 2147483648
        canvas.put(column, top + (state >> 8) % (bottom - top), key, over)


def stroke(canvas, points, thickness, key, over=None):
    """A line through `points`, `thickness` cells wide."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for step in range(steps + 1):
            along = step / steps
            canvas.circle(x0 + (x1 - x0) * along, y0 + (y1 - y0) * along, thickness / 2, key, over)


def holly(canvas, cx, cy, key="G", vein="g", berries="r"):
    """Two holly leaves with three berries where they meet."""
    leaf(canvas, cx - 3.5, cy - 0.5, 7, 3.4, 15, key, vein=vein)
    leaf(canvas, cx + 3.5, cy - 0.5, 7, 3.4, -15, key, vein=vein)
    canvas.dots([(int(cx) - 1, int(cy)), (int(cx), int(cy) - 1), (int(cx), int(cy))], berries)


def bow(canvas, cx, cy, size, key, shade):
    """A ribbon bow: two loops, two tails and a knot."""
    for side in (-1, 1):
        canvas.polygon([(cx, cy + 0.5), (cx + side * size * 0.3, cy + size * 1.35),
                        (cx + side * size * 0.85, cy + size * 1.2)], key)
        canvas.polygon([(cx, cy), (cx + side * size, cy - size * 0.62), (cx + side * size, cy + size * 0.62)], key)
        canvas.polygon([(cx + side * size * 0.3, cy), (cx + side * size * 0.8, cy - size * 0.24),
                        (cx + side * size * 0.8, cy + size * 0.24)], shade)
    canvas.circle(cx, cy, size * 0.27, shade)


def santa():
    """Santa Claus, with a snowy beard, rosy cheeks and holly in his hat."""
    width, height = 48, 56
    canvas = Canvas(width, height, "B")
    for column in range(width):
        canvas.rect(column, 0, 1, round(13 + 1.6 * math.sin(column / 5.0)), "n")
    sprinkle(canvas, 46, "w", "nB", seed=1)
    sprinkle(canvas, 22, "S", "nB", seed=2)

    # Coat, fur trim, belt and buckle.
    canvas.ellipse(24, 62, 26, 19, "r")
    canvas.rect(21, 43, 6, 13, "w")
    canvas.rect(0, 51, width, 3, "k", over="rw")
    canvas.rect(20, 50, 8, 5, "y")
    canvas.rect(22, 51, 4, 3, "k")

    # Beard, with a scalloped edge and a few curls.
    canvas.ellipse(24, 34, 15, 13.5, "w")
    for cx in (12.5, 18, 24, 30, 35.5):
        canvas.circle(cx, 33 + 13.5 * math.sqrt(1 - ((cx - 24) / 15) ** 2), 3.1, "w")
    for column, row in [(13, 35), (17, 39), (22, 42), (27, 39), (32, 36), (15, 43), (30, 44), (24, 46), (20, 36),
                        (34, 40)]:
        canvas.dots([(column, row), (column + 1, row + 1), (column + 2, row + 1)], "X", over="w")

    # Face.
    canvas.ellipse(24, 25, 11.5, 7.5, "c")
    canvas.circle(16.5, 27.5, 2.2, "P")
    canvas.circle(31.5, 27.5, 2.2, "P")
    canvas.ellipse(19, 31, 5.5, 2.6, "X")   # moustache
    canvas.ellipse(29, 31, 5.5, 2.6, "X")
    canvas.circle(24, 28, 2.3, "p")
    canvas.rect(22, 33, 4, 2, "R")
    for left in (18, 28):
        canvas.rect(left, 22, 2, 3, "k")
        canvas.put(left, 22, "w")
        canvas.rect(left - 1, 21, 4, 1, "X")

    # Hat: the tip flops over to a pompom.
    canvas.polygon([(10, 17), (13, 9), (22, 3), (33, 4), (40, 10), (38, 17)], "r")
    canvas.polygon([(33, 4), (42, 7), (46, 16), (43, 18), (38, 10)], "r")
    canvas.line(34, 6, 39, 11, "R")
    canvas.line(35, 6, 40, 11, "R")
    canvas.line(15, 9, 13, 15, "R")
    canvas.rect(8, 16, 30, 5, "w")
    canvas.circle(8.5, 18.5, 2.5, "w")
    canvas.circle(37.5, 18.5, 2.5, "w")
    canvas.dots([(11, 17), (17, 19), (23, 17), (29, 19), (35, 17)], "X")
    canvas.circle(44.5, 19.8, 2.8, "w")
    holly(canvas, 15, 18, key="g", vein="G")
    return canvas.rows()


def reindeer():
    """A reindeer with fairy lights strung between its antlers."""
    width, height = 52, 56
    canvas = Canvas(width, height, "s")
    for column in range(width):
        edge = round(30 + 1.5 * math.sin(column / 6.0))
        canvas.rect(column, edge, 1, height - edge, "S")
    canvas.wavy_band(47, "w", swing=1.4, waves=1.3, shift=0.2)
    pine(canvas, 5, 33, 13, "G", snow="w")
    pine(canvas, 47, 31, 15, "G", snow="w")
    pine(canvas, 12, 39, 7, "g", snow="w")
    sprinkle(canvas, 44, "w", "sS", seed=3, bottom=46)

    # Neck and chest, with a collar of bells.
    canvas.polygon([(19, 34), (33, 34), (38, 56), (14, 56)], "h")
    canvas.ellipse(26, 54, 6, 8, "e")
    canvas.polygon([(18, 40), (34, 40), (35, 44), (17, 44)], "r")
    for cx in (20.5, 26, 31.5):
        canvas.circle(cx, 45.5, 1.8, "y")
        canvas.put(int(cx), 46, "k")

    # Antlers, then the string of lights between them.
    for side in (-1, 1):
        def at(dx, y):
            return (26 + side * dx, y)
        stroke(canvas, [at(5, 18), at(9, 12), at(13, 3)], 2.2, "H")
        stroke(canvas, [at(8, 13), at(4, 8)], 1.8, "H")
        stroke(canvas, [at(10, 10), at(16, 9), at(19, 5)], 1.8, "H")
        stroke(canvas, [at(12, 6), at(8, 2)], 1.6, "H")
    for column in range(13, 40):
        row = round(4 + 6 * (1 - ((column + 0.5 - 26) / 13) ** 2))
        canvas.put(column, row, "k")
        if column % 3 == 2:
            canvas.rect(column, row + 1, 1, 2, "rybgp"[column // 3 % 5])

    # Head: ears, muzzle, nose and eyes.
    for side in (-1, 1):
        canvas.polygon([(26 + side * 8, 21), (26 + side * 18, 16), (26 + side * 15, 25), (26 + side * 9, 26)], "h")
        canvas.polygon([(26 + side * 10.5, 21.5), (26 + side * 16, 18.5), (26 + side * 14, 23.5)], "P")
    canvas.ellipse(26, 26, 10, 9.5, "h")
    canvas.polygon([(24, 17), (28, 17), (26, 21)], "H")
    canvas.ellipse(26, 32.5, 7.5, 5.5, "e")
    canvas.ellipse(26, 30, 3.2, 2.3, "k")
    canvas.put(24, 29, "w")
    canvas.dots([(22, 34), (23, 35), (24, 36), (25, 36), (26, 36), (27, 36), (28, 35), (29, 34)], "H")
    canvas.rect(19, 22, 3, 3, "w")
    canvas.rect(30, 22, 3, 3, "w")
    canvas.rect(20, 23, 2, 2, "k")
    canvas.rect(30, 23, 2, 2, "k")
    return canvas.rows()


def snowman():
    """A big snowman in a top hat, scarf and mittens."""
    width, height = 44, 56
    canvas = Canvas(width, height, "b")
    for column in range(width):
        edge = round(31 + 1.5 * math.sin(column / 5.0 + 1))
        canvas.rect(column, edge, 1, height - edge, "s")
    canvas.wavy_band(46, "S", swing=0.8, waves=1.5, shift=0.3)
    pine(canvas, 5, 30, 16, "G", snow="w")
    pine(canvas, 39, 34, 12, "G", snow="w")
    sprinkle(canvas, 40, "w", "bs", seed=5, bottom=46)
    canvas.dots([(3, 50), (9, 53), (35, 51), (40, 54), (31, 49), (12, 49)], "w", over="S")

    # Twig arms with mittens.
    canvas.line(14, 27, 6, 20, "H")
    canvas.line(9, 23, 8, 19, "H")
    canvas.line(30, 27, 38, 20, "H")
    canvas.line(35, 23, 36, 19, "H")
    canvas.circle(5, 19, 2.3, "t")
    canvas.circle(39, 19, 2.3, "t")

    # Three snowballs, shaded on one side.
    for centre_y, radius in [(42.5, 11), (27.5, 8), (15, 6.2)]:
        canvas.circle(22, centre_y, radius, "X")
        canvas.circle(21.4, centre_y - 0.5, radius - 0.9, "w")

    # Hat, face, scarf and buttons.
    canvas.rect(17, 2, 10, 7, "k")
    canvas.rect(14, 9, 16, 2, "k")
    canvas.rect(17, 6, 10, 2, "r")
    canvas.rect(21, 6, 2, 2, "y")
    canvas.rect(19, 13, 2, 2, "k")
    canvas.rect(24, 13, 2, 2, "k")
    canvas.polygon([(21.5, 15.2), (21.5, 17.8), (29, 16.5)], "o")
    canvas.dots([(17, 17), (18, 18), (20, 19), (22, 19), (24, 19)], "k")
    for column in range(15, 29):
        canvas.rect(column, 20, 1, 3, "g" if column // 2 % 2 else "r")
    for row in range(23, 33):
        canvas.rect(26, row, 4, 1, "g" if row // 2 % 2 else "r")
    canvas.dots([(26, 33), (28, 33)], "r")
    for row in (25, 29, 38, 43, 48):
        canvas.rect(21, row, 2, 2, "k")
    return canvas.rows()


def wreath():
    """A leafy wreath with berries, baubles and a big red bow, hung on a door."""
    size = 52
    canvas = Canvas(size, size, "h")
    for column in (6, 19, 32, 45):
        canvas.rect(column, 0, 1, size, "H")
    canvas.rect(25, 0, 2, 7, "r")

    cx, cy = 26, 24
    canvas.fill(lambda x, y: 10.5 <= math.hypot(x - cx, y - cy) <= 19, "G")
    for index in range(24):
        for ring, (radius, key) in enumerate([(17.3, "g"), (14.6, "l"), (11.9, "g")]):
            degrees = index * 15 + ring * 7.5
            turn = math.radians(degrees)
            lean = 40 if (index + ring) % 2 else -40
            leaf(canvas, cx + radius * math.cos(turn), cy + radius * math.sin(turn), 6.5, 2.8, degrees + 90 + lean, key)

    def around(degrees, radius):
        turn = math.radians(degrees)
        return cx + radius * math.cos(turn), cy + radius * math.sin(turn)

    for degrees in (20, 75, 140, 200, 250, 310):
        x, y = around(degrees, 15)
        canvas.circle(x, y, 1.3, "r")
        canvas.circle(x + 2.2, y + 1.4, 1.3, "r")
    for index, degrees in enumerate((45, 105, 165, 225, 285, 345)):
        x, y = around(degrees, 14.5)
        canvas.circle(x, y, 2.3, "y" if index % 2 == 0 else "b")
        canvas.put(int(x) - 1, int(y) - 1, "w")
    sprinkle(canvas, 60, "w", "gl", seed=4)
    bow(canvas, 26, 41, 8, "r", "R")
    return canvas.rows()


def fireplace():
    """Stockings hung by a crackling fire, and the cat asleep on the rug."""
    width, height = 56, 52
    canvas = Canvas(width, height, "S")
    for row in range(1, 44, 4):  # wallpaper
        for column in range(2 + (row // 4 % 2) * 3, width, 6):
            canvas.put(column, row, "w")
    canvas.rect(0, 44, width, 8, "h")
    for row in (46, 49):
        canvas.rect(0, row, width, 1, "H")

    # Stonework, in courses of blocks.
    left, top = 8, 14
    for row in range(top, 42):
        course = (row - top) // 3
        for column in range(left, 48):
            shifted = column - left + (3 if course % 2 else 0)
            if (row - top) % 3 == 2 or shifted % 6 == 5:
                canvas.put(column, row, "x")
            else:
                canvas.put(column, row, "e" if (shifted // 6 + course * 2) % 3 == 0 else "X")
    canvas.rect(5, 42, 46, 2, "d")
    canvas.rect(5, 11, 46, 3, "H")
    canvas.rect(4, 11, 48, 1, "h")

    # The fire.
    canvas.rect(19, 26, 18, 16, "k")
    canvas.rect(20, 25, 16, 1, "k")
    canvas.rect(22, 24, 12, 1, "k")
    canvas.polygon([(21, 40), (22, 33), (24.5, 36), (27.5, 27), (30.5, 35), (32.5, 31), (35, 40)], "r")
    canvas.polygon([(23, 40), (24, 35), (26, 37), (27.5, 31), (30, 37), (31.5, 34), (33, 40)], "o")
    canvas.polygon([(25, 40), (26.5, 36), (27.5, 34), (29.5, 37), (31, 40)], "y")
    canvas.dots([(23, 30), (32, 28), (29, 26), (21, 28)], "o", over="k")
    canvas.rect(21, 39, 14, 3, "h")
    canvas.rect(21, 39, 1, 3, "H")
    canvas.rect(34, 39, 1, 3, "H")
    canvas.rect(24, 40, 8, 1, "H")

    # Four stockings.
    for left, key, trim in [(10, "r", "g"), (20, "g", "r"), (30, "b", "y"), (40, "v", "y")]:
        canvas.rect(left + 1, 13, 1, 1, "y")
        canvas.rect(left, 14, 5, 2, "w")
        canvas.rect(left, 16, 5, 4, key)
        canvas.rect(left, 20, 7, 3, key)
        canvas.rect(left + 5, 20, 2, 3, trim)
        canvas.rect(left, 21, 2, 2, trim)
        canvas.rect(left, 17, 5, 1, trim)

    # On the mantel: a garland, two candles and a clock.
    canvas.rect(24, 3, 8, 8, "h")
    canvas.rect(25, 2, 6, 1, "h")
    canvas.circle(28, 6.5, 2.8, "W")
    canvas.line(28, 6, 28, 5, "k")
    canvas.put(29, 6, "k")
    for column in range(12, 44):
        canvas.rect(column, 9 + round(0.8 * math.sin(column / 2.2)), 1, 2, "G" if column % 3 == 0 else "g")
    for column in range(13, 44, 6):
        canvas.put(column, 10, "r")
        canvas.put(column + 3, 9, "y")
    for left in (7, 47):
        canvas.rect(left, 5, 2, 5, "r")
        canvas.rect(left - 1, 10, 4, 1, "y")
        canvas.rect(left, 3, 2, 2, "y")
        canvas.put(left, 2, "o")

    # A present on the hearth, and the cat on the rug.
    canvas.rect(40, 37, 6, 5, "v")
    canvas.rect(42, 37, 2, 5, "y")
    canvas.dots([(41, 36), (44, 36)], "y")
    canvas.rect(10, 46, 38, 5, "r")
    canvas.rect(10, 47, 38, 1, "w")
    canvas.rect(10, 49, 38, 1, "w")
    for row in (46, 48, 50):
        canvas.dots([(9, row), (48, row)], "y")
    canvas.ellipse(22, 47, 5.5, 2.4, "o")
    canvas.circle(16, 46.5, 2.3, "o")
    canvas.dots([(14, 44), (17, 44)], "o")
    canvas.dots([(20, 45), (22, 45), (24, 45), (21, 47), (23, 47), (25, 47)], "O", over="o")
    canvas.dots([(15, 46), (17, 46)], "k")
    canvas.line(27, 48, 29, 46, "o")
    return canvas.rows()


def santas_sleigh():
    """Santa and his reindeer flying past the moon, high above a snowy village."""
    width, height = 60, 44
    canvas = Canvas(width, height, "n")
    canvas.circle(30, 14, 13, "Y")
    for cx, cy, radius in [(25, 8, 2.2), (35, 19, 2.6), (27, 21, 1.6), (37, 7, 1.4)]:
        canvas.circle(cx, cy, radius, "c")
    sprinkle(canvas, 30, "w", "n", seed=7, bottom=27)

    # The village: far hills, houses under snowy roofs, a church and firs.
    canvas.wavy_band(31, "B", swing=1.6, waves=1.3, shift=0.4)
    canvas.wavy_band(39, "w", swing=0.8, waves=2.0, shift=0.1)

    def house(left, top, wide, wall, peak):
        canvas.rect(left, top, wide, 40 - top, wall)
        canvas.polygon([(left - 1, top), (left + wide / 2, top - peak), (left + wide + 1, top)], "w")
        canvas.rect(left - 1, top, wide + 2, 1, "S")
        canvas.rect(left + 1, top + 2, 2, 2, "y")
        canvas.rect(left + wide - 3, top + 2, 2, 2, "y")
        canvas.rect(left + wide // 2 - 1, 37, 2, 3, "H")

    canvas.rect(26, 27, 2, 5, "d")   # chimney, with smoke
    canvas.dots([(26, 26), (26, 25), (27, 24), (27, 23), (28, 22), (28, 21)], "x")
    house(3, 33, 10, "d", 5)
    house(18, 32, 11, "R", 5)
    house(33, 34, 9, "d", 4)
    canvas.rect(46, 33, 12, 7, "V")
    canvas.polygon([(45, 33), (52, 28), (59, 33)], "w")
    canvas.rect(50, 22, 4, 12, "V")
    canvas.polygon([(49.5, 22), (52, 16), (54.5, 22)], "w")
    canvas.rect(51, 24, 2, 3, "y")
    canvas.rect(47, 35, 2, 3, "y")
    canvas.rect(55, 35, 2, 3, "y")
    canvas.rect(51, 36, 2, 4, "H")
    pine(canvas, 15, 31, 7, "G", snow="w")
    pine(canvas, 31, 32, 6, "G", snow="w")
    pine(canvas, 44, 31, 7, "G", snow="w")
    canvas.dots([(5, 41), (16, 42), (27, 41), (38, 42), (49, 41), (56, 42), (10, 43), (33, 43)], "S", over="w")

    # The team, climbing to the right.
    deer = sprite([
        "......H.H.",
        ".......H..",
        "......hhh.",
        "h.....hhhH",
        "hhhhhhhh..",
        "hhhhhhhh..",
        ".h.h..h.h.",
        "h..h..h..h",
    ])
    canvas.line(15, 19, 46, 11, "R")
    for left, top in [(18, 12), (29, 9), (40, 6)]:
        canvas.stamp(deer, left, top)
    canvas.stamp(sprite([
        ".....rw.......",
        "....rrr.......",
        "....ccc.......",
        "gg..www.......",
        "ggg.rrrr......",
        "RRRRRRRRR...R.",
        "rrrrrrrrrr.rr.",
        ".rrrrrrrrrrr..",
        "..y......y....",
        "yyyyyyyyyyyyy.",
    ]), 2, 14)
    return canvas.rows()


def nutcracker():
    """A wooden nutcracker soldier standing to attention."""
    canvas = Canvas(20, 60, "s")   # the left half; the right half mirrors it
    sprinkle(canvas, 16, "w", "s", seed=6)
    canvas.rect(18, 0, 2, 3, "r")            # plume
    canvas.rect(12, 3, 8, 12, "k")           # hat
    canvas.rect(12, 3, 8, 1, "y")
    canvas.rect(12, 12, 8, 3, "y")
    canvas.dots([(13, 13), (16, 13), (19, 13)], "r")
    canvas.circle(20, 8, 2.4, "y")
    canvas.rect(19, 7, 1, 2, "r")
    canvas.rect(13, 5, 1, 6, "x")
    canvas.rect(10, 15, 2, 12, "w")          # hair
    canvas.rect(12, 15, 8, 11, "c")          # face
    canvas.rect(13, 16, 4, 1, "k")
    canvas.rect(14, 17, 3, 3, "w")
    canvas.rect(15, 18, 2, 2, "k")
    canvas.circle(13.5, 20.5, 1.3, "p")
    canvas.rect(18, 19, 2, 3, "a")
    canvas.rect(13, 22, 7, 1, "k")           # moustache
    canvas.put(12, 21, "k")
    canvas.rect(16, 23, 4, 2, "w")           # teeth
    canvas.rect(15, 25, 5, 1, "R")

    canvas.rect(9, 26, 11, 18, "r")          # jacket
    canvas.polygon([(13, 26), (20, 26), (20, 31), (17, 31)], "w")   # beard
    canvas.rect(5, 29, 4, 12, "r")           # arm
    canvas.rect(9, 30, 1, 12, "R")
    canvas.rect(5, 27, 5, 2, "y")            # epaulette
    canvas.dots([(5, 29), (7, 29), (9, 29)], "y")
    canvas.rect(5, 39, 4, 2, "y")
    canvas.rect(5, 41, 4, 3, "c")
    for row in (33, 36, 39):
        canvas.rect(12, row, 5, 1, "y")
        canvas.rect(17, row - 1, 2, 2, "y")
    canvas.rect(9, 42, 11, 3, "k")           # belt
    canvas.rect(17, 42, 3, 3, "y")
    canvas.put(19, 43, "k")
    canvas.rect(10, 45, 9, 8, "B")           # trousers
    canvas.rect(19, 45, 1, 2, "B")
    canvas.rect(10, 45, 1, 8, "y")
    canvas.rect(9, 53, 10, 4, "k")           # boots
    canvas.rect(9, 53, 10, 1, "y")
    canvas.rect(4, 57, 16, 3, "G")           # stand
    canvas.rect(4, 57, 16, 1, "g")
    return canvas.rows(mirror=True)


def candy_stick(canvas, points, thickness, first="r", second="w", band=2.0):
    """A striped stick through `points`, as for a candy cane."""
    travelled = 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        steps = int(length * 3) + 1
        for step in range(steps + 1):
            along = step / steps
            key = first if int((travelled + length * along) / band) % 2 == 0 else second
            canvas.circle(x0 + (x1 - x0) * along, y0 + (y1 - y0) * along, thickness / 2, key)
        travelled += length


def elf():
    """One of Santa's elves, with a candy cane in one hand and a present in the other."""
    width, height = 44, 56
    canvas = Canvas(width, height, "u")
    sprinkle(canvas, 30, "w", "u", seed=8, bottom=52)
    canvas.rect(0, 53, width, 3, "h")
    canvas.rect(0, 53, width, 1, "H")

    # Striped stockings and curly-toed shoes.
    for left in (16, 24):
        for row in range(42, 50):
            canvas.rect(left, row, 4, 1, "r" if row % 2 else "w")
    for left, toe in [(13, 12), (24, 31)]:
        canvas.rect(left, 50, 7, 3, "G")
        canvas.dots([(toe, 50), (toe, 49)], "G")
        canvas.put(toe, 48, "y")

    # Tunic with a zigzag hem, belt and buckle.
    canvas.polygon([(15, 28), (29, 28), (33, 43), (11, 43)], "g")
    for column in range(10, 34, 4):
        canvas.polygon([(column, 43), (column + 4, 43), (column + 2, 45.6)], "g")
    canvas.rect(11, 37, 22, 2, "k", over="g")
    canvas.rect(20, 36, 4, 4, "y")
    canvas.rect(21, 37, 2, 2, "k")
    canvas.rect(21, 33, 2, 2, "y")

    # One arm up with a candy cane, the other holding a present.
    candy_stick(canvas, [(5, 25), (5, 9), (4, 6.5), (2.5, 5.5), (1.2, 7), (1.2, 9)], 2)
    stroke(canvas, [(15, 30), (10, 27), (6.5, 22.5)], 3, "g")
    canvas.circle(6, 20.5, 1.9, "c")
    canvas.rect(33, 31, 10, 9, "b")
    canvas.rect(37, 31, 2, 9, "y")
    canvas.rect(33, 35, 10, 1, "y")
    canvas.dots([(36, 30), (39, 30), (37, 29), (38, 29)], "y")
    stroke(canvas, [(29, 30), (33, 34)], 3, "g")
    canvas.circle(34, 35.5, 1.9, "c")
    for column in range(12, 32, 4):   # collar of points, each with a bell
        canvas.polygon([(column, 28), (column + 4, 28), (column + 2, 32.5)], "r")
        canvas.rect(column + 1, 31, 2, 1, "y")

    # Head, with pointed ears, and the hat.
    for side in (-1, 1):
        canvas.polygon([(22 + side * 7.5, 18), (22 + side * 13.5, 14.5), (22 + side * 8, 24.5)], "c")
        canvas.polygon([(22 + side * 9, 19.5), (22 + side * 11.8, 17.2), (22 + side * 9.3, 22)], "P")
    canvas.ellipse(22, 21, 8.5, 7.5, "c")
    canvas.rect(14, 16, 16, 1, "o")
    canvas.dots([(14, 17), (15, 17), (17, 17), (20, 17), (23, 17), (26, 17), (28, 17), (29, 17)], "o")
    for left in (18, 24):
        canvas.rect(left, 19, 2, 3, "k")
        canvas.put(left, 19, "w")
    canvas.circle(16.5, 24, 1.6, "p")
    canvas.circle(27.5, 24, 1.6, "p")
    canvas.rect(21, 22, 2, 2, "a")
    canvas.dots([(19, 25), (20, 26), (21, 26), (22, 26), (23, 26), (24, 25)], "R")
    canvas.polygon([(13, 14), (31, 14), (24, 5), (15, 1)], "g")
    canvas.line(18, 4, 16, 12, "G")
    canvas.rect(12, 13, 20, 3, "r")
    for column in range(13, 32, 4):
        canvas.put(column, 14, "y")
    canvas.circle(14.5, 1.5, 1.6, "y")
    return canvas.rows()


def presents():
    """A pile of presents, each wrapped in a different paper."""
    size = 52
    canvas = Canvas(size, size, "W")
    for row in range(2, 48, 5):
        for column in range(2 + (row // 5 % 2) * 3, size, 6):
            canvas.put(column, row, "Y")
    canvas.rect(0, 48, size, 4, "h")
    canvas.rect(0, 48, size, 1, "H")

    def gift(left, top, wide, tall, paper, second, pattern, ribbon, knot=None):
        for dy in range(tall):
            for dx in range(wide):
                canvas.put(left + dx, top + dy, second if pattern(dx, dy) else paper)
        middle = left + wide // 2
        canvas.rect(middle - 1, top, 2, tall, ribbon)
        canvas.rect(left, top + tall // 2 - 1, wide, 2, ribbon)
        if knot:
            bow(canvas, middle, top - 1, 3.5, ribbon, knot)

    def spots(dx, dy):
        return (dx % 4 == 1 and dy % 4 == 1) or (dx % 4 == 3 and dy % 4 == 3)

    gift(3, 28, 22, 20, "r", "w", spots, "g")
    gift(27, 32, 22, 16, "b", "s", lambda dx, dy: (dx + dy) % 4 < 2, "y")
    gift(5, 16, 16, 12, "v", "u", lambda dx, dy: (dx // 2 + dy // 2) % 2 == 0, "y")
    gift(30, 21, 15, 11, "y", "o", lambda dx, dy: (dy + abs(dx % 6 - 3)) % 4 == 0, "r")
    gift(8, 6, 10, 10, "t", "w", spots, "p", knot="R")
    gift(33, 12, 9, 9, "p", "P", lambda dx, dy: dy % 3 == 0, "b", knot="B")
    gift(21, 39, 9, 9, "g", "l", lambda dx, dy: (dx - dy) % 4 < 2, "r", knot="R")
    return canvas.rows()


def penguin():
    """A penguin in a Santa hat and scarf, carrying a present across the ice."""
    width, height = 44, 52
    canvas = Canvas(width, height, "s")
    canvas.polygon([(0, 40), (0, 30), (6, 22), (12, 31), (18, 26), (24, 33), (31, 24), (38, 32), (44, 27), (44, 40)],
                   "S")
    canvas.polygon([(4, 24.5), (6, 22), (8, 25)], "w")
    canvas.polygon([(29, 26.5), (31, 24), (33, 27)], "w")
    canvas.rect(0, 38, width, 5, "b")
    canvas.wavy_band(42, "w", swing=1.0, waves=1.5)
    canvas.dots([(3, 46), (9, 50), (36, 48), (41, 45), (31, 50), (6, 48)], "S", over="w")
    sprinkle(canvas, 34, "w", "s", seed=9, bottom=28)
    for row in range(22, 44):   # the North Pole itself
        canvas.rect(2, row, 2, 1, "r" if row // 2 % 2 else "w")
    canvas.circle(3, 20.5, 1.9, "y")

    canvas.ellipse(22, 49.5, 13, 1.6, "S")
    canvas.ellipse(17, 47.5, 4.2, 1.8, "o")
    canvas.ellipse(27, 47.5, 4.2, 1.8, "o")
    canvas.rect(34, 33, 8, 8, "v")   # the present
    canvas.rect(37, 33, 2, 8, "y")
    canvas.rect(34, 36, 8, 2, "y")
    canvas.dots([(36, 32), (39, 32), (37, 31), (38, 31)], "y")
    canvas.polygon([(11, 27), (5, 36), (8, 38.5), (13.5, 33)], "k")
    canvas.polygon([(33, 27), (39, 34), (37, 37), (30.5, 33)], "k")
    canvas.ellipse(22, 32, 12, 15, "k")
    canvas.ellipse(22, 35.5, 8, 11.5, "w")
    canvas.circle(22, 17, 9, "k")
    canvas.circle(18.5, 18, 4, "w")
    canvas.circle(25.5, 18, 4, "w")
    canvas.ellipse(22, 20.5, 5, 3, "w")
    canvas.rect(18, 17, 2, 2, "k")
    canvas.rect(24, 17, 2, 2, "k")
    canvas.polygon([(19.5, 20), (24.5, 20), (22, 23.6)], "o")
    canvas.dots([(16, 20), (27, 20)], "p")
    canvas.dots([(16, 21), (27, 21)], "p")

    # Scarf.
    for column in range(12, 33):
        canvas.rect(column, 24, 1, 3, "g" if column // 2 % 2 else "y")
    for row in range(27, 36):
        canvas.rect(27, row, 4, 1, "g" if row // 2 % 2 else "y")
    canvas.dots([(27, 36), (29, 36)], "g")

    # Santa hat.
    canvas.polygon([(13, 9), (31, 9), (29, 3), (23, 0), (17, 2)], "r")
    canvas.polygon([(25, 0), (33, 2), (36, 8), (33, 9.5), (30, 4)], "r")
    canvas.line(30, 3, 33, 7, "R")
    canvas.line(18, 3, 16, 7, "R")
    canvas.rect(12, 8, 20, 3, "w")
    canvas.circle(12.5, 9.5, 1.5, "w")
    canvas.circle(31.5, 9.5, 1.5, "w")
    canvas.circle(35.5, 11, 2.3, "w")
    return canvas.rows()


def snow_globe():
    """A snow globe with a little house and fir trees inside."""
    width, height = 48, 56
    canvas = Canvas(width, height, "G")
    for row in range(2, 50, 5):
        for column in range(2 + (row // 5 % 2) * 3, width, 6):
            canvas.put(column, row, "g")
    canvas.rect(0, 50, width, 6, "h")
    canvas.rect(0, 50, width, 1, "H")
    canvas.rect(0, 53, width, 1, "H")

    cx, cy = 24, 23
    canvas.circle(cx, cy, 20.5, "S")
    canvas.circle(cx, cy, 19, "s")
    canvas.fill(lambda x, y: math.hypot(x - cx, y - cy) <= 19 and y > 33 + 1.2 * math.sin(x / 4.0), "w")
    canvas.fill(lambda x, y: 15.5 <= math.hypot(x - cx, y - cy) <= 17
                and -160 <= math.degrees(math.atan2(y - cy, x - cx)) <= -112, "w")
    sprinkle(canvas, 34, "w", "s", seed=10, top=5, bottom=33)

    # Inside: a fir, a house with a smoking chimney, and a little tree.
    pine(canvas, 14, 19, 13, "G", snow="w")
    canvas.rect(32, 20, 2, 4, "R")
    canvas.dots([(32, 19), (33, 19)], "w")
    canvas.dots([(33, 17), (34, 16), (34, 15), (33, 14), (33, 13), (34, 12)], "X")
    canvas.rect(24, 26, 10, 8, "c")
    canvas.polygon([(22.5, 26), (29, 20), (35.5, 26)], "r")
    canvas.line(23, 25, 28, 20, "w")
    canvas.line(29, 20, 34, 25, "w")
    canvas.rect(28, 30, 2, 4, "h")
    canvas.rect(25, 28, 2, 2, "y")
    canvas.rect(31, 28, 2, 2, "y")
    pine(canvas, 38, 27, 5, "g", snow="w")

    # The stand, and holly on the table.
    canvas.polygon([(9, 55), (39, 55), (36, 42), (12, 42)], "r")
    canvas.rect(11, 45, 26, 2, "y")
    canvas.rect(9, 53, 30, 2, "R")
    canvas.rect(20, 48, 8, 3, "y")
    canvas.rect(21, 49, 6, 1, "o")
    holly(canvas, 5, 52, key="g", vein=None)
    holly(canvas, 43, 52, key="g", vein=None)
    return canvas.rows()


def christmas_train():
    """A steam engine bringing a Christmas tree and a wagon of presents through the snow."""
    width, height = 60, 40
    canvas = Canvas(width, height, "s")
    canvas.circle(5.5, 5.5, 3.3, "y")
    canvas.wavy_band(19, "S", swing=1.8, waves=1.2, shift=0.1)
    canvas.wavy_band(27, "w", swing=0.8, waves=2.0, shift=0.5)
    sprinkle(canvas, 30, "w", "sS", seed=11, bottom=26)
    canvas.rect(0, 35, width, 2, "X")
    for column in range(0, width, 3):
        canvas.rect(column, 35, 2, 1, "H")
    canvas.rect(0, 34, width, 1, "x")
    canvas.dots([(4, 38), (13, 39), (22, 38), (31, 39), (40, 38), (49, 39), (57, 38)], "S", over="w")

    # Smoke drifting back from the chimney.
    for cx, cy, radius in [(53, 7.5, 2.2), (48, 5.2, 2.8), (41, 4, 3.2), (33, 5, 2.6), (27, 3.5, 2.0)]:
        canvas.circle(cx, cy, radius, "w")
    canvas.dots([(48, 6), (49, 6), (41, 5), (42, 5), (43, 5), (33, 6), (34, 6), (27, 4)], "X", over="w")

    # A flat wagon with the tree, and a wagon piled with presents.
    canvas.rect(1, 26, 14, 3, "b")
    canvas.rect(1, 28, 14, 1, "B")
    pine(canvas, 8, 11, 14, "g")
    canvas.rect(7, 25, 3, 1, "H")
    canvas.stamp(sprite([".y.", "yyy", ".y."]), 7, 8)
    for index, (column, row) in enumerate([(8, 14), (6, 17), (10, 18), (5, 21), (8, 21), (11, 22), (3, 24), (7, 24),
                                           (12, 24), (9, 16)]):
        canvas.put(column, row, "rypb"[index % 4])
    canvas.rect(15, 28, 2, 1, "k")
    canvas.rect(17, 21, 16, 8, "r")
    canvas.rect(17, 21, 16, 1, "R")
    canvas.rect(17, 25, 16, 1, "y")
    for left, top, wide, key, ribbon in [(18, 15, 5, "b", "y"), (24, 13, 4, "p", "w"), (29, 16, 3, "v", "y"),
                                         (23, 18, 6, "t", "r")]:
        canvas.rect(left, top, wide, 21 - top, key)
        canvas.rect(left + wide // 2, top, 1, 21 - top, ribbon)
    canvas.rect(33, 28, 2, 1, "k")

    # The engine: cab, boiler, smokebox and chimney, with a wreath on the front.
    canvas.ellipse(48.5, 18.5, 2.2, 2.4, "y")
    canvas.rect(35, 13, 8, 16, "g")
    canvas.rect(34, 12, 10, 1, "k")
    canvas.rect(34, 11, 10, 1, "w")
    canvas.rect(37, 15, 4, 4, "Y")
    canvas.rect(43, 19, 11, 10, "g")
    for column in (45, 51):
        canvas.rect(column, 19, 1, 10, "y")
    canvas.rect(35, 26, 19, 1, "r")
    canvas.rect(54, 18, 3, 11, "k")
    canvas.rect(53, 12, 3, 6, "k")
    canvas.rect(52, 11, 5, 1, "r")
    canvas.circle(55.5, 23.5, 1.9, "G")
    canvas.rect(55, 23, 1, 1, "r")
    canvas.dots([(57, 20), (57, 21)], "Y")
    canvas.rect(35, 29, 23, 1, "k")
    canvas.polygon([(57, 30), (60, 34), (57, 34)], "d")

    def wheel(cx, cy, radius):
        canvas.circle(cx, cy, radius, "k")
        canvas.circle(cx, cy, radius - 1.1, "x")
        canvas.circle(cx, cy, 0.8, "r")

    for cx in (4.5, 11.5, 21.5, 28.5, 48.5, 53.5):
        wheel(cx, 31.6, 2.4)
    wheel(39.5, 30.5, 3.5)
    canvas.rect(39, 30, 10, 1, "y")
    return canvas.rows()


def cozy_cabin():
    """A log cabin strung with lights on a snowy Christmas Eve."""
    width, height = 56, 48
    canvas = Canvas(width, height, "n")
    for column in range(width):   # northern lights
        canvas.rect(column, round(5 + 2.5 * math.sin(column / 6.0)), 1, 2, "t")
        canvas.rect(column, round(9 + 2.0 * math.sin(column / 5.0 + 2)), 1, 1, "v")
    canvas.circle(48, 6.5, 3.6, "Y")
    canvas.circle(49.6, 5.6, 3.0, "n")
    sprinkle(canvas, 34, "w", "n", seed=18, bottom=24)

    # Mountains, a line of firs, and the snow.
    canvas.polygon([(0, 32), (0, 22), (8, 14), (16, 24), (26, 12), (37, 25), (46, 17), (56, 26), (56, 32)], "B")
    for apex_x, apex_y in [(8, 14), (26, 12), (46, 17)]:
        canvas.polygon([(apex_x, apex_y), (apex_x - 3, apex_y + 4), (apex_x - 1.2, apex_y + 3.2), (apex_x, apex_y + 5),
                        (apex_x + 1.5, apex_y + 3.2), (apex_x + 3, apex_y + 4)], "w")
    for index, centre in enumerate(range(2, width, 5)):
        pine(canvas, centre, 22 + index % 2 * 2, 8 - index % 2 * 2, "G", snow="w")
    canvas.wavy_band(31, "S", swing=1.0, waves=1.5)
    canvas.wavy_band(42, "w", swing=1.2, waves=1.2, shift=0.3)
    canvas.polygon([(25, 40), (30, 40), (37, 48), (21, 48)], "X")

    # The cabin: chimney, log walls, a gable under a snowy roof.
    canvas.rect(34, 12, 3, 10, "R")
    canvas.rect(33, 11, 5, 1, "w")
    for cx, cy, radius in [(36.5, 8, 1.5), (38.5, 5, 1.8), (41.5, 2.5, 2.0)]:
        canvas.circle(cx, cy, radius, "x")
    canvas.rect(14, 26, 26, 14, "h")
    canvas.polygon([(14, 26), (27, 16), (40, 26)], "h")
    for row in range(28, 40, 3):
        canvas.rect(14, row, 26, 1, "H")
    stroke(canvas, [(11, 27), (27, 14), (43, 27)], 2.6, "w")
    canvas.circle(27, 22, 2.1, "y")
    for index, column in enumerate(range(15, 40, 2)):   # fairy lights under the eaves
        row = round(27 - (column - 11) * 13 / 16 + 2.4) if column < 27 else round(14 + (column - 27) * 13 / 16 + 2.4)
        canvas.rect(column, row, 1, 2, "rybgp"[index % 5], over="h")
    canvas.rect(25, 31, 5, 9, "R")
    canvas.rect(26, 32, 3, 3, "g")
    canvas.put(27, 33, "R")
    canvas.put(28, 36, "y")
    for left in (17, 33):
        canvas.rect(left, 31, 5, 5, "y")
        canvas.rect(left + 2, 31, 1, 5, "o")
        canvas.rect(left, 33, 5, 1, "o")
        canvas.rect(left - 1, 36, 7, 1, "w")

    # A snowy fir on one side and a decorated tree on the other.
    pine(canvas, 6, 28, 12, "G", snow="w")
    pine(canvas, 49, 24, 16, "g")
    canvas.stamp(sprite([".y.", "yyy", ".y."]), 48, 21)
    for index, (column, row) in enumerate([(49, 27), (48, 30), (51, 31), (47, 33), (50, 34), (53, 35), (46, 36),
                                           (49, 37), (52, 38), (45, 39), (55, 39), (50, 29), (48, 35), (51, 36),
                                           (54, 37)]):
        canvas.put(column, row, "rybp"[index % 4], over="g")
    return canvas.rows()


def angel():
    """A Christmas angel with a golden halo, holding a star."""
    canvas = Canvas(22, 56, "B")   # the left half; the right half mirrors it
    for column in range(22):
        canvas.rect(column, 0, 1, round(16 + 2 * math.sin(column / 4.0)), "n")
    sprinkle(canvas, 16, "w", "nB", seed=12, bottom=46)
    for column, row in [(3, 4), (10, 1), (2, 40)]:
        canvas.stamp(sprite([".y.", "yyy", ".y."]), column, row)

    # A cloud to stand on.
    for cx, cy, radius in [(4, 52.5, 3.6), (11, 51.5, 4.2), (18, 52.5, 4.4)]:
        canvas.circle(cx, cy, radius, "w")
    canvas.rect(0, 53, 22, 3, "w")
    canvas.dots([(3, 54), (4, 54), (10, 53), (11, 53), (12, 53), (17, 54), (18, 54)], "X")

    # Wing, gown and sleeve.
    canvas.polygon([(16, 20), (10, 9), (4, 7), (0, 13), (1, 28), (6, 37), (13, 30)], "w")
    for start, end in [((4, 10), (2, 27)), ((8, 11), (6, 33)), ((12, 15), (10, 31))]:
        canvas.line(*start, *end, "X")
    canvas.polygon([(22, 18), (16, 18), (12, 26), (5, 50), (22, 50)], "S")
    canvas.line(17, 29, 13, 45, "s")
    canvas.line(20, 29, 19, 45, "s")
    canvas.fill(lambda x, y: y > 46, "y", over="Ss")
    canvas.dots([(7, 48), (10, 48), (13, 48), (16, 48), (19, 48)], "o")
    canvas.rect(12, 27, 10, 2, "y", over="S")
    canvas.polygon([(16, 19), (11, 27), (14, 31), (22, 28), (22, 24)], "s")
    canvas.rect(18, 25, 2, 3, "w")
    canvas.rect(20, 25, 2, 3, "c")
    canvas.stamp(sprite(["...y", "..yy", "yyyy", ".yyy", "..yy", ".yy."]), 18, 18)

    # Head, hair and halo.
    canvas.fill(lambda x, y: 7.6 <= math.hypot(x - 22, y - 10) <= 8.9 and y < 11, "y")
    canvas.circle(22, 11, 6.3, "a")
    canvas.rect(15, 11, 2, 8, "a")
    canvas.circle(22, 12.5, 4.8, "c")
    canvas.rect(18, 8, 4, 2, "a")
    canvas.rect(19, 12, 1, 2, "k")
    canvas.dots([(17, 14), (18, 14), (21, 15)], "p")
    return canvas.rows(mirror=True)


def christmas_sweater():
    """A knitted pattern of reindeer, snowflakes, fir trees and hearts."""
    size = 56
    canvas = Canvas(size, size, "W")

    def repeat(rows, top, key, every, shift=0):
        for dy, row in enumerate(rows):
            for dx, symbol in enumerate(row):
                if symbol != EMPTY:
                    for left in range(shift - every, size, every):
                        canvas.put(left + dx, top + dy, key)

    def dotted(top, key, dots):
        canvas.rect(0, top, size, 3, key)
        for column in range(0, size, 2):
            canvas.put(column, top + 1, dots)

    for row in range(3):
        for column in range(size):
            canvas.put(column, row, "r" if (abs(column % 6 - 3) + row) % 3 == 0 else "w")
    canvas.rect(0, 3, size, 12, "r")
    repeat([
        "......w.w.w.",
        ".......www..",
        "........w...",
        ".......www..",
        "w......www..",
        "wwwwwwwww...",
        ".wwwwwwww...",
        ".wwwwwwww...",
        ".w.w..w.w...",
        ".w.w..w.w...",
    ], 4, "w", 14, shift=1)
    dotted(15, "g", "y")
    canvas.rect(0, 18, size, 13, "b")
    repeat([
        "..w..w..w..",
        "...w.w.w...",
        "w...www...w",
        ".w...w...w.",
        "..ww.w.ww..",
        "wwwwwwwwwww",
        "..ww.w.ww..",
        ".w...w...w.",
        "w...www...w",
        "...w.w.w...",
        "..w..w..w..",
    ], 19, "w", 14, shift=1)
    repeat([".S.", "SSS", ".S."], 23, "S", 14, shift=13)
    dotted(31, "G", "l")
    repeat([
        "....yy....",
        "....gg....",
        "...gggg...",
        "..gggggg..",
        "...gggg...",
        "..gggggg..",
        ".gggggggg.",
        "..gggggg..",
        ".gggggggg.",
        "gggggggggg",
    ], 35, "g", 14, shift=2)
    repeat(["....yy...."], 35, "y", 14, shift=2)
    repeat(["....hh...."], 45, "h", 14, shift=2)
    repeat(["rr", "rr"], 39, "r", 14, shift=13)
    dotted(47, "B", "s")
    canvas.rect(0, 50, size, 6, "r")
    repeat([".w.w.", "wwwww", ".www.", "..w.."], 51, "w", 7, shift=1)
    return canvas.rows()


def poinsettia():
    """A red poinsettia in full bloom."""
    size = 52
    canvas = Canvas(size, size, "W")
    sprinkle(canvas, 44, "Y", "W", seed=13)
    cx = cy = 26

    def ring(count, distance, length, wide, key, vein, start):
        for index in range(count):
            degrees = start + index * 360 / count
            turn = math.radians(degrees)
            leaf(canvas, cx + distance * math.cos(turn), cy + distance * math.sin(turn), length, wide, degrees, key,
                 vein=vein)

    ring(6, 16.5, 17, 9, "G", "g", 30)
    ring(6, 12, 22, 10, "R", "r", 0)
    ring(6, 8.5, 15, 8, "r", "R", 30)
    ring(5, 5, 8, 4.6, "p", "r", 18)
    canvas.circle(cx, cy, 3.0, "y")
    canvas.dots([(24, 24), (27, 25), (25, 27), (27, 27), (25, 25)], "g")
    return canvas.rows()


def jingle_bells():
    """Two golden bells tied up with holly and a red bow."""
    size = 48
    canvas = Canvas(size, size, "L")
    sprinkle(canvas, 36, "w", "L", seed=14)
    note = sprite(["..nn", "..n.", "..n.", "nnn.", "nnn."])
    for column, row in [(3, 27), (41, 5), (5, 5), (42, 40)]:
        canvas.stamp(note, column, row)
    leaf(canvas, 11, 9, 13, 5.6, 20, "G", vein="g")
    leaf(canvas, 37, 9, 13, 5.6, -20, "G", vein="g")
    leaf(canvas, 24, 5, 10, 5, 90, "G", vein="g")

    def bell(cx, top, tall, lean):
        for row in range(top, top + tall):
            along = (row - top + 0.5) / tall
            half = 2.6 + 6.6 * along ** 0.55 + (2.2 if along > 0.86 else 0)
            centre = cx + lean * (row - top)
            for column in range(size):
                offset = column + 0.5 - centre
                if abs(offset) <= half:
                    key = "y"
                    if -half * 0.75 < offset < -half * 0.45:
                        key = "Y"
                    if offset > half * 0.55:
                        key = "a"
                    if along > 0.86:
                        key = "o"
                    canvas.put(column, row, key)
        canvas.circle(cx + lean * tall, top + tall + 1.2, 2.4, "O")

    bell(20, 16, 24, -0.25)
    bell(28, 16, 24, 0.25)
    bow(canvas, 24, 13, 8, "r", "R")
    for cx, cy in [(19, 6.5), (29, 6.5), (24, 8.5)]:
        canvas.circle(cx, cy, 1.4, "r")
    return canvas.rows()


def hot_cocoa():
    """A mug of hot chocolate with whipped cream, marshmallows and a candy cane."""
    width, height = 48, 52
    canvas = Canvas(width, height, "B")
    sprinkle(canvas, 30, "s", "B", seed=15, bottom=40)
    for row in range(41, height):   # a gingham cloth
        for column in range(width):
            canvas.put(column, row, "wlg"[column // 3 % 2 + (row - 41) // 3 % 2])
    for row in range(3, 14):   # steam
        canvas.put(round(8 + 1.5 * math.sin(row / 1.5)), row, "S")
    for row in range(1, 10):
        canvas.put(round(14 + 1.5 * math.sin(row / 1.5 + 2)), row, "S")
    canvas.ellipse(22, 43.5, 17, 3.2, "X")
    canvas.ellipse(22, 43, 14, 2.2, "w")

    # The mug, with its handle and a heart on the front.
    canvas.fill(lambda x, y: 4.2 <= math.hypot(x - 33.5, y - 31) <= 7 and x >= 33, "r")
    canvas.polygon([(11, 22), (33, 22), (33, 39), (30, 42), (14, 42), (11, 39)], "r")
    canvas.rect(31, 26, 2, 12, "R")
    canvas.rect(11, 25, 22, 1, "w")
    canvas.rect(11, 38, 22, 1, "w")
    canvas.stamp(sprite([".ww.ww.", "wwwwwww", "wwwwwww", ".wwwww.", "..www..", "...w..."]), 18, 29)
    canvas.ellipse(22, 22, 11, 2.6, "H")

    # A candy cane, then the cream piled on top.
    candy_stick(canvas, [(29, 21), (34, 8), (33, 5), (30.5, 4), (28.5, 6)], 2.2)
    canvas.ellipse(22, 19.5, 9, 4, "w")
    canvas.circle(21, 15, 4.2, "w")
    canvas.circle(22.5, 11.5, 2.4, "w")
    canvas.line(15, 20, 27, 18, "X")
    canvas.line(18, 15, 24, 14, "X")
    canvas.dots([(20, 17), (24, 16), (18, 21), (25, 21), (21, 12)], "h")
    canvas.rect(13, 20, 3, 2, "P")
    canvas.rect(26, 19, 3, 2, "P")
    canvas.rect(21, 20, 3, 2, "P")

    # A gingerbread man and two marshmallows on the side.
    canvas.stamp(GINGERBREAD_MAN, 39, 40)
    canvas.rect(3, 45, 3, 2, "P")
    canvas.rect(7, 47, 3, 2, "P")
    return canvas.rows()


def christmas_cookies():
    """A tray of iced Christmas cookies."""
    size = 52
    canvas = Canvas(size, size, "r")
    canvas.fill(lambda x, y: (int(x) // 2 + int(y) // 2) % 2 == 0, "w")
    canvas.rect(2, 2, 48, 48, "d")
    canvas.rect(3, 3, 46, 46, "x")
    canvas.rect(5, 5, 42, 42, "W")

    def place(across, down):
        return 12.5 + across * 14, 12.5 + down * 14

    # Star.
    cx, cy = place(0, 0)
    for outer, key in [(7.0, "a"), (4.9, "y")]:
        points = []
        for index in range(10):
            radius = outer if index % 2 == 0 else outer * 0.46
            turn = math.radians(-90 + index * 36)
            points.append((cx + radius * math.cos(turn), cy + 0.6 + radius * math.sin(turn)))
        canvas.polygon(points, key)
    canvas.dots([(12, 11), (11, 13), (13, 14)], "r")

    # Fir tree.
    cx, cy = place(1, 0)
    for scale, key in [(1.0, "a"), (0.68, "g")]:
        canvas.polygon([(cx + dx * scale, cy + 0.4 + dy * scale) for dx, dy in [
            (0, -7), (3.4, -2.2), (1.8, -2.2), (5, 2), (3, 2), (6.6, 5.6), (-6.6, 5.6), (-3, 2), (-5, 2), (-1.8, -2.2),
            (-3.4, -2.2)]], key)
    canvas.dots([(26, 10), (25, 13), (28, 14)], "r")
    canvas.dots([(27, 11), (24, 15), (27, 16)], "y")

    # Gingerbread man.
    cx, cy = place(2, 0)
    canvas.stamp(sprite([
        "....hhh....",
        "...hhhhh...",
        "...hdhdh...",
        "...hhhhh...",
        "....hrh....",
        ".hhhhhhhhh.",
        "hhhhhrhhhhh",
        "ww.hhhhh.ww",
        "...hhrhh...",
        "...hhhhh...",
        "..hhh.hhh..",
        "..www.www..",
    ]), int(cx) - 5, int(cy) - 6)

    # Candy cane.
    cx, cy = place(0, 1)
    cane = [(cx + 2.5, cy + 6), (cx + 2.5, cy - 2), (cx + 1.3, cy - 4.4), (cx - 1.2, cy - 5.2), (cx - 3.4, cy - 3.6),
            (cx - 3.6, cy - 1)]
    stroke(canvas, cane, 4.6, "a")
    candy_stick(canvas, cane, 2.6, band=2.2)

    # Bell.
    cx, cy = place(1, 1)
    for scale, key in [(1.0, "a"), (0.7, "b")]:
        canvas.polygon([(cx + dx * scale, cy - 0.4 + dy * scale) for dx, dy in [
            (-1.6, -6.4), (1.6, -6.4), (4.2, -1), (4.8, 3), (7, 5), (-7, 5), (-4.8, 3), (-4.2, -1)]], key)
    canvas.circle(cx, cy + 5.6, 1.6, "a")
    canvas.rect(int(cx) - 2, int(cy), 5, 1, "w")
    canvas.put(int(cx), int(cy) + 5, "y")
    canvas.put(int(cx), int(cy) + 6, "y")

    # Snowflake.
    cx, cy = place(2, 1)
    canvas.circle(cx, cy, 6.6, "a")
    canvas.circle(cx, cy, 5.2, "S")
    for reach in range(-4, 5):
        canvas.put(int(cx) + reach, int(cy), "w")
        canvas.put(int(cx), int(cy) + reach, "w")
        if abs(reach) <= 3:
            canvas.put(int(cx) + reach, int(cy) + reach, "w")
            canvas.put(int(cx) + reach, int(cy) - reach, "w")

    # Heart.
    cx, cy = place(0, 2)
    for scale, key in [(5.7, "a"), (4.2, "p")]:
        def inside(x, y, scale=scale):
            u, v = (x - cx) / scale, (cy + 0.6 - y) / scale + 0.1
            return (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0
        canvas.fill(inside, key)
    canvas.dots([(10, 39), (14, 39), (12, 41), (11, 37), (14, 37)], "w")

    # Stocking.
    cx, cy = place(1, 2)
    canvas.stamp(sprite([
        "..aaaaaa...",
        "..awwwwa...",
        "..awwwwa...",
        "..arrrra...",
        "..arrrra...",
        "..arrrra...",
        "..arrrraaa.",
        "..arrrrrraa",
        "..arrrrrrra",
        "..aarrrrrra",
        "...aaaaaaaa",
    ]), int(cx) - 6, int(cy) - 5)

    # Wreath.
    cx, cy = place(2, 2)
    canvas.fill(lambda x, y: 1.4 <= math.hypot(x - cx, y - cy) <= 6.6, "a")
    canvas.fill(lambda x, y: 2.5 <= math.hypot(x - cx, y - cy) <= 5.4, "g")
    canvas.dots([(40, 36), (44, 38), (43, 43), (37, 42), (36, 38)], "r")
    canvas.rect(39, 44, 3, 1, "r")
    return canvas.rows()


def snowflake():
    """One big snow crystal, the same from every side."""
    size = 56
    half = size // 2
    canvas = Canvas(size, size, "n")
    for row in range(size):
        for column in range(size):
            dx = abs(column - half + 0.5) - 0.5   # 0, 1, 2 ... counting out from the middle
            dy = abs(row - half + 0.5) - 0.5
            a, b = int(max(dx, dy)), int(min(dx, dy))   # every eighth of the picture folds onto one
            far = math.hypot(dx + 0.5, dy + 0.5)
            ring = max(a, (a + b) * 0.7071)
            key = "n" if far > 25 else "B" if far > 16 else "b"
            if abs(a - 22) + abs(b - 10) <= 1:
                key = "X"
            if abs(ring - 11) < 0.8:
                key = "s"
            if b == a - 9 and 1 <= b <= 6 or b == a - 15 and 1 <= b <= 5 or b == a - 20 and 1 <= b <= 3:
                key = "w"
            if b in (9, 14) and b < a <= b + 4:
                key = "S"
            if a - b <= 1 and a <= 18:
                key = "S"
            if a - b <= 1 and 18 < a <= 20:
                key = "u"
            if b == 0 and a <= 25:
                key = "w"
            if abs(a - 25) + b <= 2:
                key = "u"
            if ring <= 4:
                key = "w"
            if ring <= 2:
                key = "t"
            canvas.put(column, row, key)
    return canvas.rows()


def ornaments():
    """Baubles hanging from a fir branch, each with its own pattern."""
    size = 52
    canvas = Canvas(size, size, "W")
    for cx, cy, radius in [(5, 20, 2.6), (47, 45, 3.4), (21, 48, 2.4), (48, 16, 2.2), (4, 44, 2.6), (30, 22, 2.0)]:
        canvas.circle(cx, cy, radius, "Y")

    def bauble(cx, cy, radius, key, pattern):
        top = int(cy - radius)
        canvas.rect(int(cx), 5, 1, top - 6, "h")
        canvas.rect(int(cx) - 1, top - 1, 3, 2, "x")
        for row in range(size):
            for column in range(size):
                dx, dy = column + 0.5 - cx, row + 0.5 - cy
                if math.hypot(dx, dy) <= radius:
                    canvas.put(column, row, pattern(dx, dy) or key)
        canvas.rect(int(cx - radius * 0.5), int(cy - radius * 0.6), 2, 1, "w")

    def banded(dx, dy):
        if abs(dy) <= 2.5:
            return "r" if int(dx + 40) % 4 == 0 and abs(dy) < 0.6 else "w"
        return "y" if 3 < abs(dy) < 4 else None

    def zigzag(dx, dy):
        wave = abs((dx + 40) % 6 - 3) - 1.5
        return "o" if abs(dy - wave) < 1 else "r" if abs(dy - wave - 4) < 0.6 else None

    bauble(12.5, 31.5, 9, "r", banded)
    bauble(30.5, 38.5, 10, "b", lambda dx, dy: "s" if int(dx + dy + 60) % 6 < 2 else None)
    bauble(43.5, 28.5, 7.5, "y", zigzag)
    bauble(22.5, 17.5, 4.5, "p", lambda dx, dy: "P" if abs(dy) < 1.1 else None)
    bauble(37.5, 15.5, 4.2, "t", lambda dx, dy: "w" if int(dx + 20) % 3 == 0 and int(dy + 20) % 3 == 0 else None)

    # The branch across the top.
    for column in range(-2, size + 5):
        top = round(4 + 1.5 * math.sin(column / 6.0))
        key = "G" if column // 2 % 2 else "g"
        canvas.line(column, top, column - 4, top + 5 + column % 3, key)
        canvas.line(column, top, column - 3, top - 4, key)
    for column in range(size):
        canvas.put(column, round(4 + 1.5 * math.sin(column / 6.0)), "h")
    return canvas.rows()


def stocking():
    """A Christmas stocking with a teddy bear and a candy cane peeping out."""
    canvas = Canvas(24, 28, "S")
    sprinkle(canvas, 14, "w", "S", seed=16)
    canvas.dots([(7, 1), (8, 1), (11, 1), (12, 1)], "h")   # teddy
    canvas.circle(10, 4.5, 3.1, "h")
    canvas.dots([(8, 4), (11, 4)], "k")
    canvas.rect(8, 5, 4, 2, "e")
    canvas.dots([(9, 5), (10, 5)], "k")
    candy_stick(canvas, [(15, 9), (15, 3.5), (16.5, 1.6), (18.6, 2.6)], 1.8, band=1.6)
    canvas.rect(15, 5, 2, 3, "y")   # loop to hang it by
    canvas.rect(6, 11, 10, 9, "r")
    canvas.rect(6, 19, 13, 6, "r")
    canvas.circle(18.5, 22, 3.05, "g")
    canvas.rect(6, 22, 3, 3, "g")
    canvas.rect(6, 13, 10, 1, "g")
    canvas.rect(6, 17, 10, 1, "g")
    canvas.dots([(7, 15), (10, 15), (13, 15), (11, 21), (14, 22), (12, 23)], "y")
    canvas.rect(5, 7, 12, 4, "w")
    canvas.dots([(6, 10), (9, 10), (12, 10), (15, 10)], "X")
    return canvas.rows()


def candy_cane():
    """A candy cane tied with a green bow, and a peppermint."""
    canvas = Canvas(24, 28, "L")
    sprinkle(canvas, 12, "w", "L", seed=17)
    candy_stick(canvas, [(9, 25.5), (9, 9), (10.5, 5.5), (13.5, 4), (16.5, 5.5), (18, 9), (18, 12)], 3.6, band=2.6)
    bow(canvas, 9, 16, 5, "g", "G")

    def swirl(x, y):
        return math.hypot(x - 17.5, y - 21.5) <= 3.6
    canvas.polygon([(13.5, 21.5), (11, 19.5), (11, 23.5)], "P")
    canvas.polygon([(21.5, 21.5), (24, 19.5), (24, 23.5)], "P")
    canvas.fill(swirl, "w")
    canvas.fill(lambda x, y: swirl(x, y) and int((math.degrees(math.atan2(y - 21.5, x - 17.5)) + 360) / 45) % 2 == 0,
                "r")
    return canvas.rows()


def gingerbread_man():
    """A gingerbread man with icing cuffs, buttons and a bow tie."""
    canvas = Canvas(12, 28, "P")   # the left half; the right half mirrors it
    sprinkle(canvas, 7, "w", "P", seed=19)
    stroke(canvas, [(10, 14.5), (3, 12.5)], 3.6, "h")    # arm
    stroke(canvas, [(10.5, 20), (7.5, 25)], 4.0, "h")    # leg
    canvas.rect(8, 11, 4, 11, "h")
    canvas.circle(12, 6.5, 5.3, "h")
    canvas.dots([(2, 11), (3, 12), (2, 13), (3, 14)], "w")
    canvas.dots([(5, 25), (6, 24), (7, 25), (8, 24), (9, 25)], "w", over="h")
    canvas.rect(9, 5, 1, 2, "k")
    canvas.dots([(7, 8), (8, 8)], "p")
    canvas.dots([(10, 9), (11, 10)], "w")
    canvas.dots([(9, 11), (9, 12), (9, 13), (10, 12), (11, 12)], "r")
    canvas.rect(11, 15, 1, 2, "g")
    canvas.rect(11, 19, 1, 2, "y")
    return canvas.rows(mirror=True)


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
    ("giraffe", "Giraffe", "animals", giraffe()),
    ("chameleon", "Chameleon", "animals", chameleon()),
    ("toucan", "Toucan", "animals", toucan()),
    ("fish", "Fish", "sea", FISH),
    ("whale", "Whale", "sea", WHALE),
    ("crab", "Crab", "sea", CRAB),
    ("octopus", "Octopus", "sea", OCTOPUS),
    ("under-the-sea", "Under the Sea", "sea", under_the_sea()),
    ("sea-turtle", "Sea Turtle", "sea", sea_turtle()),
    ("coral-reef", "Coral Reef", "sea", coral_reef()),
    ("submarine", "Submarine", "sea", submarine()),
    ("jellyfish", "Jellyfish", "sea", jellyfish()),
    ("dolphins", "Dolphins", "sea", dolphins()),
    ("rocket", "Rocket", "space", ROCKET),
    ("planet", "Planet", "space", PLANET),
    ("alien", "Alien", "space", ALIEN),
    ("blast-off", "Blast Off", "space", blast_off()),
    ("astronaut", "Astronaut", "space", astronaut()),
    ("solar-system", "Solar System", "space", solar_system()),
    ("galaxy", "Galaxy", "space", galaxy()),
    ("flying-saucer", "Flying Saucer", "space", flying_saucer()),
    ("ice-cream", "Ice Cream", "food", ICE_CREAM),
    ("cupcake", "Cupcake", "food", CUPCAKE),
    ("watermelon", "Watermelon", "food", WATERMELON),
    ("apple", "Apple", "food", APPLE),
    ("burger", "Burger", "food", burger()),
    ("pizza", "Pizza", "food", pizza()),
    ("birthday-cake", "Birthday Cake", "food", birthday_cake()),
    ("donuts", "Donuts", "food", donuts()),
    ("lollipops", "Lollipops", "food", lollipops()),
    ("fruit-bowl", "Fruit Bowl", "food", fruit_bowl()),
    ("gingerbread-house", "Gingerbread House", "food", gingerbread_house()),
    ("pancakes", "Pancakes", "food", pancakes()),
    ("car", "Car", "vehicles", CAR),
    ("sailboat", "Sailboat", "vehicles", SAILBOAT),
    ("train", "Train", "vehicles", TRAIN),
    ("balloon", "Hot Air Balloon", "vehicles", BALLOON),
    ("fire-truck", "Fire Truck", "vehicles", fire_truck()),
    ("pirate-ship", "Pirate Ship", "vehicles", pirate_ship()),
    ("digger", "Digger", "vehicles", digger()),
    ("steam-train", "Steam Train", "vehicles", steam_train()),
    ("balloon-festival", "Balloon Festival", "vehicles", balloon_festival()),
    ("race-car", "Race Car", "vehicles", race_car()),
    ("airplane", "Airplane", "vehicles", airplane()),
    ("monster-truck", "Monster Truck", "vehicles", monster_truck()),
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
    ("lighthouse", "Lighthouse", "nature", lighthouse()),
    ("volcano", "Volcano", "nature", volcano()),
    ("tulip-fields", "Tulip Fields", "nature", tulip_fields()),
    ("heart", "Heart", "fun", HEART),
    ("robot", "Robot", "fun", ROBOT),
    ("castle", "Castle", "fun", castle()),
    ("unicorn", "Unicorn", "fun", unicorn()),
    ("fireworks", "Fireworks", "fun", fireworks()),
    ("mandala", "Mandala", "fun", mandala()),
    ("dragon", "Dragon", "fun", dragon()),
    ("ferris-wheel", "Ferris Wheel", "fun", ferris_wheel()),
    ("quilt", "Patchwork Quilt", "fun", quilt()),
    ("christmas-tree", "Christmas Tree", "christmas", christmas_tree()),
    ("stocking", "Stocking", "christmas", stocking()),
    ("candy-cane", "Candy Cane", "christmas", candy_cane()),
    ("gingerbread-man", "Gingerbread", "christmas", gingerbread_man()),
    ("santa", "Santa", "christmas", santa()),
    ("reindeer", "Reindeer", "christmas", reindeer()),
    ("snowman", "Snowman", "christmas", snowman()),
    ("wreath", "Wreath", "christmas", wreath()),
    ("fireplace", "Fireplace", "christmas", fireplace()),
    ("santas-sleigh", "Santa's Sleigh", "christmas", santas_sleigh()),
    ("nutcracker", "Nutcracker", "christmas", nutcracker()),
    ("elf", "Elf", "christmas", elf()),
    ("presents", "Presents", "christmas", presents()),
    ("santa-penguin", "Santa Penguin", "christmas", penguin()),
    ("snow-globe", "Snow Globe", "christmas", snow_globe()),
    ("christmas-train", "Christmas Train", "christmas", christmas_train()),
    ("cozy-cabin", "Cozy Cabin", "christmas", cozy_cabin()),
    ("angel", "Angel", "christmas", angel()),
    ("christmas-sweater", "Sweater", "christmas", christmas_sweater()),
    ("poinsettia", "Poinsettia", "christmas", poinsettia()),
    ("jingle-bells", "Jingle Bells", "christmas", jingle_bells()),
    ("hot-cocoa", "Hot Cocoa", "christmas", hot_cocoa()),
    ("christmas-cookies", "Cookies", "christmas", christmas_cookies()),
    ("snowflake", "Snowflake", "christmas", snowflake()),
    ("ornaments", "Ornaments", "christmas", ornaments()),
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
