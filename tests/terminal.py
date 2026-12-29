"""The shop in the terminal, used the way somebody would: keys go in, and what is read is the screen.

    tests/terminal.py                    with a stand-in for sudo, so nothing is installed
    tests/terminal.py --real PASSWORD    with the real sudo: installs and removes the package sl. For CI"""
import codecs
import fcntl
import os
import pty
import re
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
BOX = tempfile.TemporaryDirectory()
REAL = sys.argv[2] if sys.argv[1:2] == ["--real"] else ""
SUDO = """#!/bin/bash
for i in 1 2 3; do
  word=$("$SUDO_ASKPASS" "Password: ") || { echo "sudo: no password was provided"; exit 1; }
  [ "$word" = moss ] && break; echo "Sorry, try again."
done
echo "$4 $5" >> "$HOME/done"
echo ":: Processing package changes..."; printf '(1/1) installing it [##--]  50%%\\r\\n'; sleep .4
"""
TOKEN = re.compile(r"\x1b\[([?0-9;]*)([A-Za-z])|\x1b\][^\x07]*\x07|\x1b.|(.)", re.S)
HALF = re.compile(r"\x1b(\[[?0-9;]*|\][^\x07]*)?$")


class Shop:
    """The program, and the screen it believes in"""

    def __init__(self, wide=100, high=30, **env):
        self.wide, self.high, self.raw, self.rest, self.code = wide, high, "", "", None
        self.grid, self.x, self.y = [[" "] * wide for _ in range(high)], 0, 0
        self.words = codecs.getincrementaldecoder("utf-8")("replace")
        env = {**os.environ, "HOME": BOX.name, "XDG_CACHE_HOME": BOX.name + "/cache", "SHELL": "/bin/bash", "TERM": "xterm-256color", "LANG": "C.UTF-8", "CARAVAN_STILL": "1", **env}
        env["XDG_RUNTIME_DIR"] = BOX.name + "/run"
        if not REAL:
            env["PATH"] = BOX.name + "/bin:" + env["PATH"]
        self.pid, self.tty = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", high, wide, 0, 0))
            os.execve(ROOT + "/bin/caravan", ["caravan"], env)

    def listen(self, seconds):
        until = time.time() + seconds
        while self.code is None and time.time() < until:
            if select.select([self.tty], [], [], .03)[0]:
                try:
                    data = os.read(self.tty, 65536)
                except OSError:
                    self.code = os.waitstatus_to_exitcode(os.waitpid(self.pid, 0)[1])
                    return
                self.draw(self.words.decode(data))

    def draw(self, text):
        self.raw += text
        text, self.rest = self.rest + text, ""
        half = HALF.search(text)
        if half:
            text, self.rest = text[:half.start()], half[0]
        for m in TOKEN.finditer(text):
            if m[2] == "H":
                self.y, self.x = (int(n) - 1 for n in m[1].split(";")) if m[1] else (0, 0)
            elif m[2] == "J":
                self.grid = [[" "] * self.wide for _ in range(self.high)]
            elif m[3]:
                if not (0 <= self.x < self.wide and 0 <= self.y < self.high):
                    if m[3] not in "\r\n":
                        raise AssertionError(f"wrote {m[3]!r} outside of the screen at {self.x},{self.y}")
                    continue
                self.grid[self.y][self.x] = m[3]
                self.x += 1

    def screen(self):
        return "\n".join("".join(r).rstrip() for r in self.grid)

    def type(self, *keys):
        for k in keys:
            os.write(self.tty, {"enter": "\r", "escape": "\x1b", "down": "\x1b[B", "up": "\x1b[A", "right": "\x1b[C", "tab": "\t"}.get(k, k).encode())
            self.listen(.12)

    def see(self, words, seconds=12):
        until = time.time() + seconds
        while words not in self.screen():
            self.listen(.05)
            if time.time() > until or self.code is not None:
                raise AssertionError(f'never saw "{words}" on\n{self.screen()}')

    def leave(self):
        if self.code is None:
            self.type("escape", "escape", "q")
            self.listen(3)
        return self.code


def setUpModule():
    os.makedirs(BOX.name + "/run", 0o700)
    os.makedirs(BOX.name + "/bin")
    with open(BOX.name + "/bin/sudo", "w") as f:
        f.write(SUDO)
    os.chmod(BOX.name + "/bin/sudo", 0o755)


class Keys(unittest.TestCase):
    def test_what_comes_in(self):
        """Keys, a paste, the mouse, and answers to questions that another program asked the terminal"""
        sys.path.insert(0, ROOT + "/lib")
        from caravan.tui.screen import Screen
        s = Screen.__new__(Screen)
        s.rest = "\x1b]11;rgb:1010/1010/1010\x1b\\j\x1b[A\x1b[24;80R\x1b[200~a\nb\x1b[201~\x1b[<0;3;4M\x00\x1b"
        self.assertEqual(s.read(), [("text", "j"), ("key", "up"), ("text", "a b"), ("mouse", "press", 2, 3), ("key", "escape")])
        s.rest = "".join(map(chr, range(256)))  # rubbish is no reason to fall over
        s.read()


class Looking(unittest.TestCase):
    def test_every_size(self):
        """Nothing is ever written outside, and it always leaves as it should"""
        for size in ((20, 6), (40, 12), (60, 22), (72, 24), (80, 24), (200, 60)):
            s = Shop(*size)
            s.see("more room" if size[0] < 40 else "ripgrep")
            s.type("down", "enter", "escape", "right", "?", "escape", "tab", "/", "xyzzy", "escape")
            self.assertEqual(s.leave(), 0, size)
            self.assertTrue(s.raw.rstrip().endswith("\x1b[?1049l"), size)

    def test_growing(self):
        s = Shop(80, 24)
        s.see("ripgrep")
        s.wide, s.high = 120, 40
        fcntl.ioctl(s.tty, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
        s.listen(.6)
        self.assertIn("leave", s.grid[39] and "".join(s.grid[39]))
        s.leave()

    def test_plain_terminals(self):
        for env, no in (({"TERM": "linux"}, r"38;[25]|[◆✓╭…]"), ({"NO_COLOR": "1"}, r"\x1b\[[0-9;]*;[349][0-7](;[0-9;]*)?m"), ({"TERM": "vt100"}, r"38;[25]"),
                        ({"LC_ALL": "", "LANG": "", "PYTHONIOENCODING": "latin-1", "PYTHONUTF8": "0"}, None)):
            s = Shop(**env)
            s.see("ripgrep")
            s.type("enter")
            if no:
                self.assertIsNone(re.search(no, s.raw), env)
            s.leave()

    def test_searching(self):
        s = Shop()
        s.see("ripgrep")
        s.type("/", "z")
        s.see("zoxide")
        s.type("oxide", "enter", "enter")
        s.see("moves into your shell")
        s.type("escape", "escape")
        s.see("Finding")
        s.leave()

    def test_mouse(self):
        s = Shop()
        s.see("ripgrep")
        y = next(i for i, r in enumerate(s.screen().splitlines()) if "eza" in r[:20])
        s.type(f"\x1b[<0;6;{y + 1}M")
        s.see("good sense")
        s.type(f"\x1b[<0;6;{y + 1}M")
        s.see("Install")
        s.leave()


class Buying(unittest.TestCase):
    def test_gate(self):
        """Wrong, right, and not at all. The password is never on the screen."""
        word = REAL or "moss"
        s = Shop()
        s.see("ripgrep")
        s.type("/", "sl", "enter")
        s.see("type sl")
        s.type("i", "enter")
        s.see("sudo checks it")
        s.type("wrong", "enter")
        s.see("That was not it")
        s.type(*word)
        self.assertNotIn(word, s.screen())
        s.type("enter")
        s.see("sl is in your pack", 60)
        if REAL:
            self.assertEqual(subprocess.run(["pacman", "-Q", "sl"], capture_output=True).returncode, 0)
            s.type("x")
            s.see("come free")
            s.type("down", "enter")
            s.see("sl is gone", 30)  # without asking a second time
            self.assertNotEqual(subprocess.run(["pacman", "-Q", "sl"], capture_output=True).returncode, 0)
        s.leave()

    def test_nobody_at_the_gate(self):
        s = Shop()
        s.see("ripgrep")
        s.type("enter")
        if "Try it" in s.screen():
            self.skipTest("ripgrep is here")
        s.type("enter")
        s.see("sudo checks it")
        s.type("escape")
        s.see("called off")
        self.assertEqual(s.leave(), 0)
        self.assertEqual([f for f in os.listdir(BOX.name + "/run/mosslight-caravan") if f.startswith("door")], [])


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
