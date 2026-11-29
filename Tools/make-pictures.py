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

    def put(self, x, y, key):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.cells[y][x] = key

    def rect(self, x, y, width, height, key):
        for row in range(y, y + height):
            for column in range(x, x + width):
                self.put(column, row, key)

    def circle(self, cx, cy, radius, key):
        """Fills every cell whose centre lies inside the circle."""
        for row in range(self.height):
            for column in range(self.width):
                if math.hypot(column + 0.5 - cx, row + 0.5 - cy) <= radius:
                    self.put(column, row, key)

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

    def seaweed(column, top, key):
        for row in range(top, 23):
            canvas.put(column + (1 if row % 4 < 2 else 0), row, key)

    seaweed(2, 13, "g")
    seaweed(4, 16, "l")
    seaweed(27, 11, "g")
    seaweed(29, 15, "l")
    seaweed(25, 18, "l")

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


PICTURES = [
    # id, title, category, rows
    ("cat", "Cat", "animals", CAT),
    ("frog", "Frog", "animals", FROG),
    ("ladybug", "Ladybug", "animals", LADYBUG),
    ("owl", "Owl", "animals", OWL),
    ("fox", "Fox", "animals", FOX),
    ("butterfly", "Butterfly", "animals", BUTTERFLY),
    ("fish", "Fish", "sea", FISH),
    ("whale", "Whale", "sea", WHALE),
    ("crab", "Crab", "sea", CRAB),
    ("octopus", "Octopus", "sea", OCTOPUS),
    ("under-the-sea", "Under the Sea", "sea", under_the_sea()),
    ("rocket", "Rocket", "space", ROCKET),
    ("planet", "Planet", "space", PLANET),
    ("alien", "Alien", "space", ALIEN),
    ("blast-off", "Blast Off", "space", blast_off()),
    ("ice-cream", "Ice Cream", "food", ICE_CREAM),
    ("cupcake", "Cupcake", "food", CUPCAKE),
    ("watermelon", "Watermelon", "food", WATERMELON),
    ("apple", "Apple", "food", APPLE),
    ("car", "Car", "vehicles", CAR),
    ("sailboat", "Sailboat", "vehicles", SAILBOAT),
    ("train", "Train", "vehicles", TRAIN),
    ("balloon", "Hot Air Balloon", "vehicles", BALLOON),
    ("flower", "Flower", "nature", FLOWER),
    ("tree", "Apple Tree", "nature", TREE),
    ("mushroom", "Mushroom", "nature", MUSHROOM),
    ("sun", "Sun", "nature", SUN),
    ("rainbow", "Rainbow", "nature", rainbow()),
    ("sunny-day", "Sunny Day", "nature", sunny_day()),
    ("heart", "Heart", "fun", HEART),
    ("robot", "Robot", "fun", ROBOT),
    ("castle", "Castle", "fun", castle()),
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
