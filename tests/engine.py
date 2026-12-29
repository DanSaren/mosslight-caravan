"""The engine, in a home folder and a runtime folder of its own, with something harmless in place of pkexec."""
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
BOX = tempfile.TemporaryDirectory()
os.environ.update(HOME=BOX.name, XDG_RUNTIME_DIR=BOX.name + "/run", XDG_CACHE_HOME=BOX.name + "/cache", PATH=BOX.name + "/bin:" + os.environ["PATH"])
sys.path.insert(0, ROOT + "/lib")
from caravan import host, hooks, jobs, keys, pacman, places  # noqa: E402

PKEXEC = r"""#!/bin/bash
# pkexec --disable-internal-agent HAND OP [PACKAGE]
echo "$3 $4" >> "$HOME/done"
case $4 in
  gone) echo "error: target not found: gone"; exit 1 ;;
  stale) echo "error: failed retrieving file 'stale.zst' from mirror : The requested URL returned error: 404"; exit 1 ;;
  shy) echo "Error executing command as another user: Not authorized"; exit 127 ;;
  closed) exit 126 ;;
  deaf) trap '' INT; sleep 20 & wait ;;
  slow) trap 'exit 130' INT; echo ":: Retrieving packages..."; for i in $(seq 100); do sleep .1; done ;;
esac
echo ":: Retrieving packages..."; printf ' Total (1/2)   3.0 MiB  1.0 MiB/s 00:01 [##--]  50%%\r'; sleep .1
echo ":: Processing package changes..."; printf '(1/2) installing a  [####] 100%%\r\n(2/2) installing b  [##--]  50%%\r\n'; sleep .1
"""


SUDO = r"""#!/bin/bash
# sudo -A -- HAND OP [PACKAGE], which like the real one remembers the terminal it has asked at
ticket=$HOME/ticket-$(tty | tr / _)-$(ps -o sid= $$ | tr -d ' ')
for i in 1 2 3; do
  [ -e "$ticket" ] && break
  word=$("$SUDO_ASKPASS" "Password: ") || { echo "sudo: no password was provided"; exit 1; }
  [ "$word" = moss ] && touch "$ticket" || echo "Sorry, try again."
done
[ -e "$ticket" ] || { echo "sudo: 3 incorrect password attempts"; exit 1; }
echo "sudo $4 $5" >> "$HOME/done"; echo ":: Processing package changes..."
"""


def setUpModule():
    warnings.filterwarnings("ignore", "This process .* is multi-threaded")  # only here; the engine has one thread
    os.makedirs(BOX.name + "/bin")
    for name, text in (("pkexec", PKEXEC), ("sudo", SUDO)):
        with open(f"{BOX.name}/bin/{name}", "w") as f:
            f.write(text)
        os.chmod(f"{BOX.name}/bin/{name}", 0o755)


def job(pkg):
    return next(j for j in jobs.read() if j["pkg"] == pkg)


class Names(unittest.TestCase):
    def test_only_packages(self):
        for good in ("krita", "0ad", "gtk4-layer-shell", "libsigc++", "lib32-foo_bar.1", "@x"):
            self.assertEqual(places.package(good), good)
        for evil in ("", "-Syu", "--config=/x", "a b", "a;b", "../x", "extra/krita", "a\nb", "$(x)", ".x"):
            with self.assertRaises(ValueError):
                places.package(evil)

    def test_the_root_part_says_no(self):
        """All of these have to end before pacman is started, so this is safe to run anywhere."""
        for args in ([], ["install"], ["remove"], ["install", "-Syu"], ["install", "a b"], ["install", "a/b"], ["install", ""],
                     ["install", "a", "b"], ["remove", "--nodeps"], ["update", "--root=/x"], ["shell"], ["install", "a\n-x"]):
            r = subprocess.run([ROOT + "/root/hand", *args], capture_output=True, text=True)
            self.assertEqual(r.returncode, 64, args)


class Reading(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(pacman.size("12.50 MiB"), 13107200)
        self.assertEqual(pacman.size("0.00 B"), 0)

    def test_progress(self):
        go = jobs.progress
        self.assertEqual(go([":: Retrieving packages..."], "asking", 0), ("fetching", 0))
        self.assertEqual(go(["krita-6.0.5-1-x86_64  70.5 MiB  9 MiB/s 00:03 [###---]  42%"], "fetching", 0), ("fetching", .42))
        self.assertEqual(go(["Total ( 3/29)  50 MiB  9 MiB/s 00:03 [###---]  30%", "qt6-base  9 MiB [####]  99%"], "fetching", .2), ("fetching", .3))
        self.assertEqual(go(["(29/29) checking keys in keyring   [####] 100%"], "fetching", 1), ("fetching", 1))
        self.assertEqual(go(["( 2/4) installing krita    [##--]  50%"], "fetching", 1), ("working", .375))
        self.assertEqual(go(["(1/1) removing sl"], "asking", 0), ("working", 0))


class Working(unittest.TestCase):
    def test_one_after_the_other(self):
        jobs.ready()
        jobs.add("install", "one")
        jobs.add("install", "one")  # twice is once
        jobs.add("remove", "two", "Number Two")
        jobs.work()
        self.assertEqual([(j["pkg"], j["name"], j["stage"]) for j in jobs.read()], [("one", "one", "done"), ("two", "Number Two", "done")])
        with open(BOX.name + "/done") as f:
            self.assertEqual(f.read().splitlines()[-2:], ["install one", "remove two"])

    def test_reasons(self):
        for pkg, stage, words, cure in (("gone", "failed", "does not have it", "update"), ("stale", "failed", "newer than the list", "update"),
                                        ("shy", "failed", "password was not accepted", ""), ("closed", "stopped", "Nobody gave", "")):
            jobs.ask("install", pkg)
            self.assertEqual((job(pkg)["stage"], job(pkg)["cure"]), (stage, cure))
            self.assertIn(words, job(pkg)["why"])
        jobs.ask("remove", "gone")
        self.assertIn("not installed any more", job("gone")["why"])

    def test_calling_off(self):
        jobs.add("install", "slow")
        jobs.add("install", "later")
        t = threading.Thread(target=jobs.work)
        t.start()
        until = time.time() + 5
        while job("slow")["stage"] != "fetching" and time.time() < until:
            time.sleep(.05)
        jobs.stop(job("later")["id"])
        jobs.stop(job("slow")["id"])
        t.join(8)
        self.assertFalse(t.is_alive())
        self.assertEqual((job("slow")["stage"], job("later")["stage"]), ("stopped", "stopped"))

    def test_calling_off_the_password(self):
        jobs.add("install", "deaf")
        t = threading.Thread(target=jobs.work)
        t.start()
        until = time.time() + 5
        while not any(j["pkg"] == "deaf" and j["stage"] == "asking" for j in jobs.read()) and time.time() < until:
            time.sleep(.05)
        time.sleep(.3)
        jobs.stop(job("deaf")["id"])
        self.assertEqual(job("deaf")["stage"], "asking")
        t.join(5)
        self.assertFalse(t.is_alive())
        self.assertEqual(job("deaf")["stage"], "stopped")

    def test_after_a_crash(self):
        jobs.add("install", "half")
        jobs.note(job("half"), stage="working", part=.5)
        jobs.work()
        self.assertEqual((job("half")["stage"], job("half")["why"]), ("failed", "It was interrupted."))


class Door(unittest.TestCase):
    """The terminal version: sudo, and a password that is asked for through a socket."""

    address = BOX.name + "/door"

    def answer(self, *words):
        s = socket.socket(socket.AF_UNIX)
        s.bind(self.address)
        s.listen()
        self.knocks = []

        def serve():
            for word in words:
                c, _ = s.accept()
                self.knocks.append(word)
                with c:
                    c.sendall(word and word + b"\n")

        threading.Thread(target=serve, daemon=True).start()
        self.addCleanup(s.close)

    def tearDown(self):
        if os.path.exists(self.address):
            os.remove(self.address)

    def test_asked_once(self):
        self.answer(b"wrong", b"moss", b"never")
        jobs.ready()
        jobs.add("install", "one", "", self.address)
        t = threading.Thread(target=jobs.work)
        t.start()
        self.wait("one")
        jobs.add("remove", "two", "", self.address)  # while the runner still lingers
        self.wait("two")
        os.remove(self.address)  # the shop closes, so the runner goes home
        t.join(3)
        self.assertFalse(t.is_alive())
        self.assertEqual(self.knocks, [b"wrong", b"moss"])
        with open(BOX.name + "/done") as f:
            self.assertEqual(f.read().splitlines()[-2:], ["sudo install one", "sudo remove two"])

    def wait(self, pkg):
        until = time.time() + 6
        while job(pkg)["stage"] not in jobs.OVER and time.time() < until:
            time.sleep(.05)
        self.assertEqual(job(pkg)["stage"], "done")

    def test_no_and_wrong(self):
        for words, stage, why in (((b"",), "stopped", "Nobody gave"), ((b"a", b"b", b"c"), "failed", "not accepted")):
            self.answer(*words)
            jobs.add("install", "one", "", self.address)
            t = threading.Thread(target=jobs.work)
            t.start()
            until = time.time() + 6
            while job("one")["stage"] not in jobs.OVER and time.time() < until:
                time.sleep(.05)
            os.remove(self.address)
            t.join(3)
            self.assertEqual(job("one")["stage"], stage)
            self.assertIn(why, job("one")["why"])

    def test_root_needs_nobody(self):
        self.addCleanup(setattr, os, "getuid", os.getuid)
        os.getuid = lambda: 0
        self.assertEqual(keys.command("", ["install", "x"])[0][1:], ["install", "x"])


class Hooks(unittest.TestCase):
    def setUp(self):
        self.elsewhere("bash")

    def test_there_and_gone(self):
        jobs.ask("install", "zoxide")
        self.assertTrue(hooks.on("zoxide"))
        r = subprocess.run(["bash", "-n", hooks.path("zoxide")])
        self.assertEqual(r.returncode, 0)
        with open(hooks.path("zoxide")) as f:
            self.assertIn("command -v zoxide", f.read())  # the program, and not the word it brings
        jobs.ask("remove", "zoxide")
        self.assertFalse(hooks.on("zoxide"))
        jobs.ask("install", "starship")  # changes the prompt, so only when asked for
        self.assertFalse(hooks.on("starship"))

    def elsewhere(self, shell):
        """An Arch without Mosslight, with that shell"""
        host.mosslight.cache_clear()
        os.environ["SHELL"] = "/usr/bin/" + shell

    def test_other_shells(self):
        rc = BOX.name + "/.bashrc"
        with open(rc, "w") as f:
            f.write("alias x=y")  # without an end of line
        self.elsewhere("bash")
        hooks.put("zoxide")
        hooks.put("eza")
        with open(rc) as f:
            text = f.read()
        self.assertTrue(text.startswith("alias x=y\n"))
        self.assertEqual(text.count(hooks.LINE), 1)
        r = subprocess.run(["bash", "-c", f"zoxide() {{ echo 'z_is=here'; }}; . {rc}; echo $z_is"], capture_output=True, text=True)
        self.assertEqual((r.stdout, r.stderr), ("here\n", ""))
        hooks.put("zoxide", False)
        hooks.put("eza", False)
        with open(rc) as f:
            self.assertEqual(f.read(), "alias x=y\n")
        self.elsewhere("zsh")
        self.assertIn("zoxide init zsh", hooks.text(hooks.ware("zoxide")))
        self.elsewhere("fish")
        self.assertIn("zoxide init fish | source", hooks.text(hooks.ware("zoxide")))
        self.assertTrue(hooks.path("zoxide").endswith("/fish/conf.d/caravan-zoxide.fish"))
        self.elsewhere("tcsh")
        jobs.ask("install", "zoxide")
        self.assertEqual((job("zoxide")["stage"], hooks.on("zoxide")), ("done", False))
        with self.assertRaises(ValueError):
            hooks.put("zoxide")

    def test_with_mosslight(self):
        os.makedirs(BOX.name + "/ml/install/packages")
        os.makedirs(BOX.name + "/ml/bin")
        os.makedirs(BOX.name + "/.local/bin")
        open(BOX.name + "/ml/bin/mosslight", "w").close()
        with open(BOX.name + "/ml/install/packages/a.txt", "w") as f:
            f.write("foot  # the terminal\n")
        os.symlink(BOX.name + "/ml/bin/mosslight", BOX.name + "/.local/bin/mosslight")
        self.elsewhere("fish")
        self.addCleanup(host.mosslight.cache_clear)
        self.addCleanup(os.remove, BOX.name + "/.local/bin/mosslight")
        self.assertEqual((host.shell(), host.startup()), ("bash", ""))
        self.assertIn("/mosslight/terminal/rc.d/", hooks.path("zoxide"))
        self.assertIn("foot", host.kept())
        self.assertIn("ML_PROMPT=0; eval", hooks.text(hooks.ware("starship")))

    def test_command_line(self):
        r = subprocess.run([ROOT + "/bin/caravan", "hook", "../../x", "on"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        keep = BOX.name + "/keep"
        os.makedirs(keep)
        with open(keep + "/a.txt", "w") as f:
            f.write("# what the desktop needs\nfoot   # the terminal\n")
        r = subprocess.run([ROOT + "/bin/caravan", "--keep", keep, "ask", "remove", "foot"], capture_output=True, text=True)
        self.assertIn("itself needs foot", r.stderr)
        r = subprocess.run([ROOT + "/bin/caravan", "nonsense"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
