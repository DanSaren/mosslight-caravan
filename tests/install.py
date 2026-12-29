"""Installing the way a person does: the line from the README, in a terminal, without --yes. Whatever happens, the last
thing on the screen is either the end or a question. Everything goes into a home folder of its own.

    tests/install.py                     needs git, python and sudo to be there, and installs no packages"""
import os
import pty
import re
import select
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
GET = f"cat '{ROOT}/get.sh' | bash"  # as from curl: the script itself sits where questions are usually answered
QUESTION = r"\[Y/n\] $"


class Person:
    """Somebody at a terminal"""

    def __init__(self, home, command, **env):
        self.seen = ""
        env = {"HOME": home, "PATH": "/usr/bin", "SHELL": "/bin/bash", "TERM": "linux", "LANG": "C.UTF-8", "CARAVAN_REPO": f"file://{home}/origin", **env}
        self.pid, self.tty = pty.fork()
        if self.pid == 0:
            os.chdir(home)
            signal.signal(signal.SIGINT, signal.SIG_DFL)  # what check.sh starts in the background is deaf to Ctrl+C
            os.execve("/bin/bash", ["bash", "-c", command], env)

    def wait(self, words, seconds=15):
        """Reads until the words are there, or the end if words is None"""
        until = time.time() + seconds
        while time.time() < until:
            if words and re.search(words, self.seen):
                return
            if select.select([self.tty], [], [], .1)[0]:
                try:
                    self.seen += os.read(self.tty, 65536).decode(errors="replace").replace("\r", "")
                except OSError:
                    self.code = os.waitstatus_to_exitcode(os.waitpid(self.pid, 0)[1])
                    if words is None or re.search(words, self.seen):
                        return
                    break
        raise AssertionError(f"waited for {words or 'the end'}, and this is all there was:\n{self.seen}")

    def say(self, what):
        os.write(self.tty, what.encode())


class Installing(unittest.TestCase):
    def setUp(self):
        box = tempfile.TemporaryDirectory(prefix="caravan.")
        self.addCleanup(box.cleanup)
        self.home = box.name
        work = self.home + "/work"
        for c in (["cp", "-r", ROOT, work], ["rm", "-rf", work + "/.git"], ["git", "-C", work, "init", "-q"], ["git", "-C", work, "add", "-A"],
                  ["git", "-C", work, "-c", "user.name=x", "-c", "user.email=x", "commit", "-qm", "x"], ["git", "-C", work, "tag", "v" + self.version(ROOT)],
                  ["git", "clone", "-q", "--bare", work, self.home + "/origin"], ["rm", "-rf", work]):
            subprocess.run(c, check=True, capture_output=True)
        with open(self.home + "/.bashrc", "w") as f:
            f.write("# mine\n")

    @staticmethod
    def version(at):
        with open(at + "/VERSION") as f:
            return f.read().strip()

    def works(self):
        r = subprocess.run(["bash", "-ic", "caravan --version"], capture_output=True, text=True, env={"HOME": self.home, "PATH": "/usr/bin", "TERM": "linux"})
        self.assertIn("Caravan " + self.version(ROOT), r.stdout, r.stderr)

    def test_yes(self):
        p = Person(self.home, GET)
        p.wait(QUESTION)
        self.assertNotIn("not a commit", p.seen)
        p.say("\n")
        p.wait(None)
        self.assertEqual(p.code, 0, p.seen)
        self.assertIn("The Caravan is here", p.seen)
        self.works()

    def test_no(self):
        p = Person(self.home, GET)
        p.wait(QUESTION)
        p.say("n\n")
        p.wait(None)
        self.assertIn("/.local/bin/caravan", p.seen.split("is here.")[-1])  # what to type instead
        with open(self.home + "/.bashrc") as f:
            self.assertEqual(f.read(), "# mine\n")

    def test_cut_short(self):
        for again in (GET, self.home + "/.local/share/caravan/install.sh"):
            p = Person(self.home, GET)
            p.wait(QUESTION)
            p.say("\x03")
            p.wait(None)
            p = Person(self.home, again)
            p.wait(QUESTION)
            p.say("y\n")
            p.wait(None)
            self.assertIn("The Caravan is here", p.seen)
            self.works()
            with open(self.home + "/.bashrc", "w") as f:
                f.write("# mine\n")

    def test_with_a_desktop(self):
        p = Person(self.home, GET, WAYLAND_DISPLAY="x")
        p.wait("window with pictures as well.*" + QUESTION)
        p.say("n\n")
        p.wait("Fetching[^$]*" + QUESTION)
        p.say("\n")
        p.wait(None)
        self.works()

    def test_nobody_there(self):
        """Without a terminal nothing waits for an answer"""
        r = subprocess.run(["setsid", "bash", "-c", GET], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL,
                           env={"HOME": self.home, "PATH": "/usr/bin", "SHELL": "/bin/bash", "CARAVAN_REPO": f"file://{self.home}/origin"})
        self.assertIn("The Caravan is here", r.stdout, r.stderr)


if __name__ == "__main__":
    unittest.main()
