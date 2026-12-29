"""The wagon by the road, in letters, in the light of the hour. Nothing in it is in a hurry: stars take seconds to fade."""
import math
import random
import time
from functools import lru_cache

from .screen import mix

# the hills behind, the hills in front, the grass, stars or clouds, and how brightly the wagon is lit
HOURS = {
    "night": ("#2c3a5e", "#3f5a4c", "#5f7a4e", "#fff4d8", .82),
    "dawn": ("#7a5a78", "#5d6b58", "#8a9a5c", "#e8b8a0", .95),
    "day": ("#4f7f96", "#5f8f5c", "#9ab060", "#c8dce0", 1),
    "dusk": ("#83465a", "#6a5a4a", "#8a8450", "#f0c090", .92),
}
GREETINGS = {
    "dawn": "Fresh from the road. Have a look around.",
    "day": "Good wares, honestly described.",
    "dusk": "The lamps are lit, and there is plenty left.",
    "night": "Take your time. The cat is asleep already.",
}
LETTERS = {  # the name of the shop, four rows high
    "C": ("  ___ ", " / __|", "| (__ ", " \\___|"), "A": ("   _   ", "  /_\\  ", " / _ \\ ", "/_/ \\_\\"), "R": (" ___  ", "| _ \\ ", "|   / ", "|_|_\\ "),
    "V": ("__   __", "\\ \\ / /", " \\ V / ", "  \\_/  "), "N": (" _  _ ", "| \\| |", "| .` |", "|_|\\_|"),
}
MOON = (" ,-,", "/.(", "\\ {", " `-`")
SUN = ("\\ | /", "- O -", "/ | \\")
PINE = (" /\\ ", "/^^\\", " || ")
# The wagon, and below each row what its letters are made of: r and c the stripes of the canopy, g gilded, w wood,
# n the wheels, b bottles, p pots, h bread, l the lamp. X turns
WAGON = (
    ("           _.-===========-._        ", "           ggggggggggggggggg        "),
    ("        .-'###/:::|###|:::\\###'-.     ", "        gggrrrgcccgrrrgcccgrrrggg     "),
    ("      .'#####/::::|###|::::\\#####'.   ", "      ggrrrrrgccccgrrrgccccgrrrrrgg   "),
    ("     /\\_/\\_/\\_/\\_/\\_/\\_/\\_/\\_/\\_/\\  ", "     ggggggggggggggggggggggggggggg  "),
    ("      |  i  U  6  i  @  I  u  i  |*  ", "      w  b  p  h  b  h  b  p  b  wl  "),
    ("      |___.-.___==========___.-.___|__ ", "      wwwwnnnwwwggggggggggwwwnnnwwwwww "),
    ("         ( X )            ( X )      `.", "         nnnnn            nnnnn      ww"),
    ("          '-'              '-'         ", "          nnn              nnn         "),
)
TALL = len(WAGON)
WIDE = 38


def hour():
    """The same hours as Mosslight keeps"""
    h = time.localtime().tm_hour
    return "night" if h < 6 or h >= 20 else "dawn" if h < 9 else "day" if h < 17 else "dusk"


def ridge(c, ground, up, seed, stretch, ink, start=0):
    """The outline of hills. A letter sits high or low in its cell, so a row of them can climb in thirds: _ . - ' """
    for x in range(start, c.wide):
        far = x / stretch
        h = up + math.sin(far * .11 + seed) * 1.2 + math.sin(far * .043 + seed * 2.3) * 1.1
        row = math.floor(h)
        if h > 0:
            c.put(x, ground - row, "_.-'"[min(3, int((h - row) * 4))], ink)


@lru_cache(8)
def stars(wide, high):
    r = random.Random(11)
    return [(r.randrange(wide), r.randrange(high), r.choice("....'+*"), r.random() * 6.3, .25 + r.random() * .4) for _ in range(wide * high // 22)]


def draw(c, high, when, t, rolled=0.0, home=None, quiet=0):
    """Paints the first rows of a canvas. t: seconds; rolled: how far the wagon still is from its place, in letters;
    quiet: up to where words will stand, so that nothing shines there."""
    far, near, grass, sky, light = HOURS[when]
    wide, ground, back = c.wide, high - 1, c.ground
    if when != "day":
        for x, y, ch, start, speed in stars(wide, max(1, high - 2)):
            glow = (math.sin(t * speed + start) + 1) / 2 * (1 if when == "night" else .5)
            if x > quiet or y > high - 3:
                c.put(x, y, ch, mix(back, sky, round(.12 + glow * .7, 1)))
    ridge(c, ground, 2.4, 1.7, 1, far, quiet)
    ridge(c, ground, 1.3, 4.0, 1.4, near)
    at = wide - WIDE - 2 if home is None else home
    # what hangs in the sky, between the name and the wagon
    if at > 66:
        for j, row in enumerate(SUN if when == "day" else MOON):
            c.put(at - 9, j + (when == "dawn"), row, mix(back, "#ffd76a" if when == "day" else "#ffeab8", .9), bold=True)
    r = random.Random(5)
    for x in range(wide):
        c.put(x, ground, r.choice("____,_.__\"_'__"), mix(back, grass, .55 + .45 * r.random()))
    wagon(c, at + round(rolled), high - TALL, t, light, when, rolled)


def wagon(c, left, top, t, light, when, rolled):
    back = c.ground
    turn = "X+"[int(abs(rolled) // 2) % 2]
    made = {"r": ("#d8483a", 1), "c": ("#efe0c0", 7), "w": ("#a8703c", 3), "g": ("#e2ad4c", 11), "n": ("#cf9a58", 3), "b": ("#86d0a8", 10), "p": ("#e08a5a", 9), "h": ("#eac27e", 15), "l": ("#ffd36a", 11)}
    lamp = round(.7 + .3 * math.sin(t * .9), 1) if when != "day" else .45
    for j, (letters, stuff) in enumerate(WAGON):
        first, last = len(letters) - len(letters.lstrip()), len(letters.rstrip()) - 1
        for i in range(first, last + 1):
            ch, s = letters[i], stuff[i] if i < len(stuff) else " "
            if j < 6 or ch != " ":  # nothing shines through the wagon, but between the wheels one can see the meadow
                glow = lamp if s == "l" else light
                c.put(left + i, top + j, turn if ch == "X" else ch, mix(back, made.get(s, back), glow), back, s in "rgnbphl")


def title(c, x, y, ink, shine):
    """The name of the shop in big letters. Gives the place after it."""
    for ch in "CARAVAN":
        for j, row in enumerate(LETTERS[ch]):
            c.put(x, y + j, row, mix(shine, ink, round(j / 3, 1)), bold=True)
        x += len(LETTERS[ch][0]) + 1
    return x
