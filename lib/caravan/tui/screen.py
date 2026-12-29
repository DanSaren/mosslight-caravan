"""The terminal: what comes in (keys, mouse, a new size) and what goes out (only the letters that changed).

A colour is "#rrggbb", or a pair of that and the number (0-15) that comes closest where a terminal has only sixteen."""
import os
import re
import select
import signal
import sys
import termios
import tty
from functools import lru_cache

KEYS = {
    "[A": "up", "[B": "down", "[C": "right", "[D": "left", "OA": "up", "OB": "down", "OC": "right", "OD": "left", "[H": "home", "[F": "end",
    "OH": "home", "OF": "end", "[1~": "home", "[4~": "end", "[7~": "home", "[8~": "end", "[5~": "pageup", "[6~": "pagedown", "[3~": "delete", "[Z": "backtab",
}
PLAIN = {"\r": "enter", "\n": "enter", "\t": "tab", "\x7f": "backspace", "\x08": "backspace", "\x03": "ctrl-c", "\x1a": "ctrl-z", "\x15": "ctrl-u", "\x0c": "ctrl-l"}
# the third is an answer to a question some other program asked the terminal; it means nothing to us
TOKEN = re.compile(r"\x1b\[<(\d+);(\d+);(\d+)([Mm])|\x1b(\[[0-9;?]*[ -/]*[@-~]|O[A-Za-z])|\x1b[\]P][^\x07\x1b]*(?:\x07|\x1b\\)|(.)", re.S)
VGA = ((0, 0, 0), (170, 0, 0), (0, 170, 0), (170, 85, 0), (0, 0, 170), (170, 0, 170), (0, 170, 170), (170, 170, 170),
       (85, 85, 85), (255, 85, 85), (85, 255, 85), (255, 255, 85), (85, 85, 255), (255, 85, 255), (85, 255, 255), (255, 255, 255))
# what the letters of a text console have to stand for; everything else outside of its set becomes a dot
SIMPLE = str.maketrans({"◆": "♦", "✓": "√", "›": ">", "‹": "<", "–": "-", "—": "-", "’": "'", "“": '"', "”": '"', "…": ".", "╭": "┌", "╮": "┐", "╰": "└", "╯": "┘", "━": "─", "┃": "│", "▪": "■", "●": "•", "╺": "─", "╸": "─"})
ARROWS = "↑↓←→♦•"  # in the font as well, though the code page has them where control characters are


def depth():
    """How many colours: 24 (bits), 8 (bits), 4 (bits) or 0. NO_COLOR is a wish many programs respect: no-color.org"""
    term = os.environ.get("TERM", "")
    if os.environ.get("NO_COLOR") or term in ("dumb", "vt100", "vt220"):
        return 0
    if term == "linux":
        return 4
    if os.environ.get("COLORTERM") in ("truecolor", "24bit") or re.search(r"direct|foot|kitty|alacritty|ghostty|wezterm", term):
        return 24
    return 8 if "256" in term else 4


@lru_cache(4096)
def rgb(c):
    c = c if isinstance(c, str) else c[0]
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


@lru_cache(4096)
def mix(a, b, t):
    """The colour between two, at t from 0 to 1. The stronger of the two decides which of sixteen it is."""
    c, strong = "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b))), b if t >= .5 else a
    return (c, strong[1]) if isinstance(strong, tuple) else c


@lru_cache(4096)
def code(c, bits, back):
    """The number(s) a terminal wants to hear for a colour"""
    if c is None or not bits:
        return "49" if back else "39"
    if isinstance(c, int):
        return str((40 if back else 30) + c if c < 8 else (100 if back else 90) + c - 8)
    r, g, b = rgb(c)
    if bits == 24:
        return f"{48 if back else 38};2;{r};{g};{b}"
    if bits == 8:
        cube = [0 if v < 48 else 1 if v < 115 else (v - 35) // 40 for v in (r, g, b)]
        steps = (0, 95, 135, 175, 215, 255)
        grey = max(0, min(23, round((sum((r, g, b)) / 3 - 8) / 10)))
        far = lambda q: sum((x - y) ** 2 for x, y in zip(q, (r, g, b)))  # noqa: E731
        n = 232 + grey if far((8 + 10 * grey,) * 3) < far([steps[v] for v in cube]) else 16 + 36 * cube[0] + 6 * cube[1] + cube[2]
        return f"{48 if back else 38};5;{n}"
    n = c[1] if isinstance(c, tuple) else min(range(16), key=lambda i: sum((x - y) ** 2 for x, y in zip(VGA[i], (r, g, b))))
    return code(n % 8 if back else n, bits, back)


class Canvas:
    """Letters in rows, each with its colours. Drawing outside of it is allowed and does nothing."""

    def __init__(self, wide, high, ink=None, ground=None):
        self.wide, self.high, self.ink, self.ground = wide, high, ink, ground
        self.rows = [[(" ", ink, ground, False)] * wide for _ in range(high)]

    def put(self, x, y, text, ink=None, ground=None, bold=False, most=None):
        """Writes from x to the right and gives the place after it. Without a ground, what is there shines through."""
        if most is not None and len(text) > most:
            text = text[:max(0, most - 1)] + "…" if most > 0 else ""
        if 0 <= y < self.high:
            row = self.rows[y]
            for i, ch in enumerate(text, x):
                if 0 <= i < self.wide:
                    row[i] = (ch if ch.isprintable() else " ", ink or self.ink, ground or row[i][2], bold)
        return x + len(text)

    def fill(self, x, y, wide, high, ground, ch=" ", ink=None):
        for j in range(max(0, y), min(self.high, y + high)):
            for i in range(max(0, x), min(self.wide, x + wide)):
                self.rows[j][i] = (ch, ink or self.ink, ground, False)

    def shade(self, ground, amount):
        """Everything steps back, so that something can stand in front of it."""
        for row in self.rows:
            for i, (ch, ink, back, _) in enumerate(row):
                row[i] = (ch, mix(ink, ground, amount) if isinstance(ink, (str, tuple)) else ink, mix(back, ground, amount) if back else back, False)

    def frame(self, x, y, wide, high, ink, ground=None):
        if ground:
            self.fill(x, y, wide, high, ground)
        self.put(x, y, "╭" + "─" * (wide - 2) + "╮", ink)
        for j in range(y + 1, y + high - 1):
            self.put(x, j, "│", ink)
            self.put(x + wide - 1, j, "│", ink)
        self.put(x, y + high - 1, "╰" + "─" * (wide - 2) + "╯", ink)


class Screen:
    """Use it with "with": however the program ends, the terminal gets back what it had."""

    def __init__(self):
        self.bits = depth()
        self.console = os.environ.get("TERM") == "linux"  # its font has 256 signs or so
        self.ascii = "utf" not in (sys.stdout.encoding or "").lower()
        self.shown, self.rest = None, ""
        self.wake, self.bell = os.pipe()
        os.set_blocking(self.wake, False)
        os.set_blocking(self.bell, False)

    def __enter__(self):
        self.before = termios.tcgetattr(0)
        self.signals = {n: signal.signal(n, self.leave) for n in (signal.SIGTERM, signal.SIGHUP)}
        self.signals[signal.SIGWINCH] = signal.signal(signal.SIGWINCH, lambda *_: self.nudge())
        self.open()
        return self

    def __exit__(self, *_):
        self.shut()
        for n, was in self.signals.items():
            signal.signal(n, was)

    @staticmethod
    def leave(*_):
        raise SystemExit(0)

    def open(self):
        tty.setraw(0)
        # another page, no cursor, the mouse, and pasted text marked as such; the last is a title for the window
        self.write("\x1b[?1049h\x1b[?25l\x1b[?1000h\x1b[?1006h\x1b[?2004h" + ("" if self.console else "\x1b]2;Caravan\x07"))
        self.shown = None

    def shut(self):
        self.write("\x1b[0m\x1b[?2004l\x1b[?1006l\x1b[?1000l\x1b[?25h\x1b[?1049l")
        termios.tcsetattr(0, termios.TCSAFLUSH, self.before)

    def write(self, text):
        data = text.encode(errors="replace")
        while data:
            try:
                data = data[os.write(1, data):]
            except BlockingIOError:
                select.select([], [1], [])

    def nudge(self):
        """Ends the waiting in events(), from another thread or a signal."""
        try:
            os.write(self.bell, b"x")
        except BlockingIOError:
            pass

    def size(self):
        try:
            wide, high = os.get_terminal_size(1)
        except OSError:
            wide, high = 80, 24
        return max(20, wide), max(6, high)

    def simple(self, ch):
        if ch < "\x7f":
            return ch
        if self.ascii:
            return {"│": "|", "─": "-", "◆": "*", "✓": "+", "›": ">", "‹": "<", "·": ".", "…": ".", "↑": "^", "↓": "v", "←": "<", "→": ">", "•": "*"}.get(ch, "+" if "┌" <= ch <= "╿" else "." if not ch.isalpha() else "?")
        ch = ch.translate(SIMPLE)
        if "\u2800" <= ch <= "\u28ff":  # dots of a curve
            return " ·░▒▓"[(bin(ord(ch) - 0x2800).count("1") + 1) // 2]
        if ch in ARROWS:
            return ch
        try:
            ch.encode("cp437")
            return ch
        except UnicodeEncodeError:
            return "·"

    def show(self, canvas):
        """Brings the terminal from what it shows to what is on the canvas."""
        old = self.shown if self.shown and (len(self.shown), len(self.shown[0])) == (canvas.high, canvas.wide) else None
        out, look, plain = [] if old else ["\x1b[0m\x1b[2J"], None, self.console or self.ascii
        for y, row in enumerate(canvas.rows):
            at = None  # where the cursor is in this row
            for x, cell in enumerate(row):
                if old and old[y][x] == cell:
                    continue
                if at != x:
                    out.append(f"\x1b[{y + 1};{x + 1}H")
                ch, ink, ground, bold = cell
                if cell[1:] != look:
                    look = cell[1:]
                    # without colours, what stands on a ground of its own is turned around instead
                    turned = not self.bits and ground and ground != canvas.ground and isinstance(ground, tuple)
                    out.append(f"\x1b[0{';1' if bold else ''}{';7' if turned else ''};{code(ink, self.bits, False)};{code(self.ground(ground, canvas), self.bits, True)}m")
                out.append(self.simple(ch) if plain else ch)
                at = x + 1
        if out:
            self.write("\x1b[?2026h" + "".join(out) + "\x1b[?2026l" if not self.console else "".join(out))
        self.shown = canvas.rows

    def ground(self, c, canvas):
        """With few colours the terminal keeps its own background, except where something is marked."""
        return c if self.bits > 4 or isinstance(c, tuple) and c != canvas.ground else None

    def events(self, wait, others=()):
        """What happened: ("key", name), ("text", letters), ("mouse", what, x, y), ("ready", one of the others). Waits that long at most."""
        got = []
        for f in select.select([0, self.wake, *others], [], [], wait)[0]:
            if f == self.wake:
                os.read(self.wake, 4096)
            elif f != 0:
                got.append(("ready", f))
            else:
                data = os.read(0, 65536)
                if not data:
                    raise SystemExit(0)
                self.rest += data.decode(errors="ignore")
                # Escape by itself, or the beginning of an arrow key that is still on its way?
                while re.search(r"\x1b(\[[^@-~]*|O)?$", self.rest) and select.select([0], [], [], 0.04)[0]:
                    self.rest += os.read(0, 65536).decode(errors="ignore")
                got += self.read()
        return got

    def read(self):
        out, text, self.rest = [], self.rest, ""
        while text:
            if text.startswith("\x1b[200~"):
                pasted, _, text = text[6:].partition("\x1b[201~")
                out.append(("text", re.sub(r"[\x00-\x1f\x7f]+", " ", pasted)))
                continue
            m = TOKEN.match(text)
            text = text[m.end():]
            if m[1]:
                b = int(m[1])
                what = {64: "wheelup", 65: "wheeldown"}.get(b) or ("press" if b == 0 and m[4] == "M" else None)
                if what:
                    out.append(("mouse", what, int(m[2]) - 1, int(m[3]) - 1))
            elif m[5]:
                if m[5] in KEYS:
                    out.append(("key", KEYS[m[5]]))
            elif m[6] == "\x1b":
                out.append(("key", "escape"))
            elif m[6] in PLAIN:
                out.append(("key", PLAIN[m[6]]))
            elif m[6] and m[6].isprintable():
                out.append(("text", m[6]))
        return out
