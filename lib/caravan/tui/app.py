"""The shop in the terminal: what is chosen, what is asked, and what the engine is doing meanwhile.

Nothing is installed in here. A job is left with "caravan ask", which works on by itself, also when the shop closes. When
sudo wants a password for it, it knocks at our door (askpass.py), and we ask."""
import os
import signal
import socket
import struct
import subprocess
import threading
import time

from .. import cli, hooks, host, jobs, keys, pacman
from ..places import ROOT, RUN, private
from . import scene, views, words
from .screen import Screen
from .views import DIM, GREEN, RED, TEXT

TOOL = ROOT + "/bin/caravan"


def version():
    with open(ROOT + "/VERSION") as f:
        return f.read().strip()


class Popup:
    """A question. options: (words, remark, what to do); lines(): what stands above them, asked for at every drawing."""
    asks = False
    keys = (("↑↓", "choose"), ("Enter", "take it"), ("Esc", "back"))

    def __init__(self, title, lines, options):
        self.title, self.options, self.at = title, options, 0
        self.lines = lines if callable(lines) else lambda: lines


class Password(Popup):
    asks = True
    keys = (("Enter", "hand it over"), ("Esc", "call it off"))

    def __init__(self, job, caller, again):
        what = {"install": "To install ", "remove": "To remove ", "update": "To update everything"}[job["op"]] + (job["name"] if job["op"] != "update" else "")
        first = ("That was not it. Try again.", RED) if again else (what + ", the Caravan needs your password.", TEXT)
        super().__init__("The gate", [first, ("sudo checks it. Nothing keeps it.", DIM)], [])
        self.caller, self.typed = caller, ""

    def answer(self, word=None):
        """None: nobody wants to say. sudo then gives up, and the job is called off."""
        try:
            if word is not None:
                self.caller.sendall(word.encode() + b"\n")
        except OSError:
            pass
        self.caller.close()
        self.typed = ""


class App:
    def __init__(self, screen, keep):
        self.screen, self.keep = screen, keep
        self.size, self.spots, self.popup = screen.size(), [], None
        self.page, self.query, self.typing = "shop", "", False
        self.stock, self.shelves, self.hooked, self.found = [], [], set(), []
        self.at, self.top, self.page_rows, self.places = 0, 0, 10, {}
        self.loading, self.seeking, self.trouble, self.news = True, False, keys.missing(), None
        self.weights, self.jobs, self.told = {}, [], {j["id"] for j in jobs.read() if j["stage"] in words.OVER}
        self.asked, self.stamp, self.scene_rows, self.last = None, None, 0, 0
        self.began, self.hour, self.clock, self.rolled = time.monotonic(), scene.hour(), 0.0, 0.0
        self.over, self.dirty, self.lock = False, True, threading.Lock()
        self.arrange()

    # ---- what is on the shelves. Asking pacman takes a moment, so it is done beside the drawing
    def beside(self, work, then):
        def run():
            try:
                got = work()
            except (OSError, ValueError, KeyError) as e:
                got = e
            with self.lock:
                self.late.append((then, got))
            self.screen.nudge()
        threading.Thread(target=run, daemon=True).start()

    late = []

    def load(self):
        self.beside(lambda: cli.wares(self.keep), self.loaded)

    def loaded(self, d):
        self.loading = False
        if isinstance(d, Exception):
            self.trouble = f"The shop list could not be read: {d}"
            return
        self.stock = sorted((w for w in d["wares"] if w["kind"] == "tools"), key=lambda w: (-w.get("users", 0), w["name"].lower()))
        self.shelves, self.hooked = [s for s in d["shelves"] if s["kind"] == "tools"], set(d["hooked"])
        self.arrange()

    @property
    def pack(self):
        return [w for w in self.stock if w.get("here")]

    @property
    def ware(self):
        return self.wares[self.at] if self.wares else None

    def arrange(self):
        """Puts out what belongs on the page, and keeps the chosen one if it is still there."""
        was = getattr(self, "wares", None) and self.ware["pkg"]
        words_ = self.query.lower().split()
        if words_:
            def close(w):
                n = w["name"].lower()
                return 0 if self.query.lower() in (n, w.get("word")) else 1 if n.startswith(words_[0]) else 2 if words_[0] in n else 3
            names = {s["id"]: s["name"] for s in self.shelves}
            fits = [w for w in self.stock if all(x in " ".join([w["name"], w["pkg"], w["hint"], w.get("word", ""), w.get("about", ""), names.get(w["shelf"], "")]).lower() for x in words_)]
            mine = {w["pkg"] for w in self.stock}
            wild = [w for w in self.found if w["pkg"] not in mine]
            groups = [("In the shop", sorted(fits, key=close)), ("Everything else in Arch", wild)]
        elif self.page == "pack":
            groups = [("Your pack", sorted(self.pack, key=lambda w: w["name"].lower()))]
        else:
            groups = [(s["name"], [w for w in self.stock if w["shelf"] == s["id"]]) for s in self.shelves]
        self.rows = [r for name, l in groups if l for r in [("head", name), *(("ware", w) for w in l)]]
        self.wares = [r[1] for r in self.rows if r[0] == "ware"]
        self.starts = [sum(len(l) for _, l in groups[:i]) for i, g in enumerate(groups) if g[1]]
        self.at = next((i for i, w in enumerate(self.wares) if w["pkg"] == was), min(self.at, max(0, len(self.wares) - 1)))
        self.dirty = True

    def weight(self, w):
        """What installing it would really fetch; None until that is known"""
        p = w["pkg"]
        if w.get("here") or w.get("absent"):
            return None
        if p not in self.weights and time.monotonic() - self.last > .25:  # not for each one that is only passed by
            self.weights[p] = None
            self.beside(lambda: pacman.weigh_install(p), lambda d: self.weights.__setitem__(p, d if isinstance(d, dict) else None))
        return self.weights.get(p)

    # ---- moving about
    def move(self, to):
        if self.wares:
            self.at, self.last = max(0, min(len(self.wares) - 1, to)), time.monotonic()

    def next_shelf(self, way):
        if way > 0:
            self.move(next((s for s in self.starts if s > self.at), self.at))
        else:
            self.move(max((s for s in self.starts if s < self.at), default=0))

    def turn(self, page):
        self.places[self.page] = self.at, self.top
        self.page, self.query, self.typing, self.found, self.wares = page, "", False, [], []
        self.at, self.top = self.places.get(page, (0, 0))
        self.arrange()

    def search(self):
        self.typing = True

    def sought(self, text):
        self.query, self.found, self.at, self.top, self.wares = text, [], 0, 0, []
        words_ = text.strip()
        self.seeking = len(words_) > 1
        if self.seeking:
            def look():
                time.sleep(.2)  # somebody is still typing
                return cli.sought(words_, host.kept(self.keep)) if self.query.strip() == words_ else None

            def then(got):
                if self.query.strip() == words_ and got is not None:
                    self.found, self.seeking = got if isinstance(got, list) else [], False
                    self.arrange()
            self.beside(look, then)
        self.arrange()

    def press(self, n):
        """With the mouse: the first time chooses, the second time opens."""
        self.typing = False
        if n == self.at:
            self.deal()
        else:
            self.move(n)

    # ---- the deal
    def job(self, w):
        return next((j for j in self.jobs if j["pkg"] == w["pkg"] and j["stage"] not in words.OVER), None)

    @property
    def busy(self):
        going = [j for j in self.jobs if j["stage"] not in words.OVER]
        return next((j for j in going if j["stage"] != "waiting"), going[0] if going else None)

    def can_hook(self, w):
        return "hook" in w and bool(hooks.text(w))

    def deal(self):
        w = self.ware
        if not w:
            return
        if self.job(w):
            self.popup = Popup(w["name"], lambda: [(words.saying(self.job(w)) if self.job(w) else "Done.", TEXT)], [("Let it go on", "", self.close), ("Call it off", "", self.call_off)])
            return
        words_ = [(w["hint"], TEXT)] + ([("", TEXT), (w["why"], DIM)] if w.get("why") else []) + ([("! " + w["mind"], DIM)] if w.get("mind") else [])
        if w.get("absent"):
            self.popup = Popup(w["name"], words_ + [("", TEXT), ("It is not in the repositories this computer uses.", RED)], [("Back", "", self.close)])
        elif not w.get("here"):
            self.install(w, words_)
        else:
            on, hook = w["pkg"] in self.hooked, w.get("hook")
            some = [("Try it", w["try"], self.attempt)] if w.get("try") else []
            if hook and self.can_hook(w):
                some.append(("Take it out of my shell" if on else "Let it into my shell", hook["about"], lambda: self.hook(w, not on)))
            if not w.get("stays"):
                some.append(("Remove", words.size(w.get("room")), lambda: self.remove(w)))
            self.popup = Popup(w["name"], words_, some + [("Back", "", self.close)])

    def install(self, w, before=()):
        def lines():
            d, out = self.weight(w), list(before)
            if self.trouble:
                return out + [("", TEXT), (self.trouble, RED)]
            if d and not d["ok"]:
                return out + [("", TEXT), ("Arch does not hand it out right now. Updating everything (u) may help.", RED)]
            load = words.size(d["load"] if d else w.get("load")) or "Nothing"
            out += [("", TEXT), (f"{load} to fetch" + (f", with {words.some(d['with'], 3)}" if d and d["with"] else "") + ".", GREEN)]
            if w.get("hook", {}).get("auto") and self.can_hook(w):
                rc = host.startup().replace(os.path.expanduser("~"), "~")
                out.append((f"It moves into your shell{f', with one line in {rc}' if rc else ''}: {w['hook']['about']}.", DIM))
            return out
        self.last = 0  # the scales may begin at once
        self.popup = Popup(w["name"], lines, [("Install", "", lambda: self.ask("install", w)), ("Back", "", self.close)] if not self.trouble else [("Back", "", self.close)])

    def remove(self, w):
        answer = {}

        def lines():
            if not answer:
                return [("Looking what goes along...", DIM)]
            if not answer.get("ok"):
                need = answer.get("needed")
                return [(f"{words.some(need)} still need{'s' if len(need) == 1 else ''} it, so it stays." if need else "Pacman would rather keep it.", RED)]
            return [(f"{words.size(answer['room'])} come free" + (f", and {words.some(answer['with'])} go{'es' if len(answer['with']) == 1 else ''} along, which nothing else needs" if answer["with"] else "") + ".", TEXT), ("Your own files and settings stay where they are.", DIM)]

        def weighed(d):
            answer.update(d if isinstance(d, dict) else {"ok": False})
            if not answer["ok"]:
                self.popup.options, self.popup.at = [("Back", "", self.close)], 0
        self.popup = Popup(f"Remove {w['name']}?", lines, [("Keep it", "", self.close), ("Remove it", "", lambda: self.ask("remove", w))])
        self.beside(lambda: pacman.weigh_remove(w["pkg"]), weighed)

    def update(self, w=None):
        days = pacman.updated()
        ago = f"The last time was {time.strftime('%d %B', time.localtime(days)).lstrip('0')}." if days else ""
        self.popup = Popup("Update everything?", [("This brings the whole system up to date, not only what comes from the shop." + (f" {w['name']} comes along with it." if w else ""), TEXT), (ago, DIM), ("Have a look at archlinux.org/news first if it has been a while.", DIM)],
                           [("Update", "", lambda: self.ask("update", w)), ("Back", "", self.close)])

    def ask(self, op, w):
        self.close()
        if self.trouble:
            self.news = self.trouble, False
            return
        self.news = None
        subprocess.Popen([TOOL, *(["--keep", self.keep] if self.keep else []), "--door", self.address, "ask", op, *([w["pkg"], w["name"]] if w else [])],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    def call_off(self):
        self.close()
        if self.busy:
            jobs.stop(self.busy["id"])

    def hook(self, w, on):
        self.close()
        try:
            hooks.put(w["pkg"], on)
        except (OSError, ValueError) as e:
            self.news = str(e), False
            return
        (self.hooked.add if on else self.hooked.discard)(w["pkg"])
        self.news = f"{w['name']} is {'in' if on else 'out of'} your shell. Open a new terminal to see it.", True

    def attempt(self):
        """The shop steps aside, and the tool has the terminal to itself."""
        w = self.ware
        self.close()
        self.screen.shut()
        print(f"\x1b[2m$ {w['try']}\x1b[0m", flush=True)
        was = signal.signal(signal.SIGINT, lambda *_: None)
        try:
            subprocess.run(["bash", "-c", w["try"]])
            input(f"\n\x1b[2mType {w['word']} in any terminal. Enter goes back to the shop.\x1b[0m ")
        except (EOFError, OSError, KeyboardInterrupt):
            pass
        finally:
            signal.signal(signal.SIGINT, was)
            self.screen.open()

    def help(self):
        self.popup = Popup("How it works", [
            ("Only packages from the repositories your computer already trusts. No account, and nothing about you is sent anywhere.", TEXT), ("", TEXT),
            ("arrows, h j k l, mouse   choose; left and right change the shelf", DIM), ("Enter   install, try, remove, or let it into your shell", DIM),
            ("i  install    t  try    x  remove    c  call off", DIM), ("/  search all of Arch    Tab  your pack    u  update everything", DIM), ("", TEXT),
            ("◆ how many Arch users have it. ✓ it is on this computer.", DIM), (f"This is version {version()}. " + ("mosslight-update" if host.mosslight() else "caravan upgrade") + " fetches a newer one.", DIM)], [("Back to the wares", "", self.close)])

    def close(self):
        self.popup = None

    def choose(self, n):
        p = self.popup
        if p.options:
            p.at = n
            p.options[n][2]()

    # ---- keys
    def key(self, k, text=""):
        if k in ("ctrl-c",):
            self.over = True
        elif k == "ctrl-l":
            self.screen.shown = None
        elif k == "ctrl-z":
            self.screen.shut()
            os.kill(os.getpid(), signal.SIGSTOP)
            self.screen.open()
        elif self.popup:
            self.key_popup(k, text)
        elif self.typing:
            self.key_search(k, text)
        else:
            self.key_shelf(k or text)

    def key_popup(self, k, text):
        p = self.popup
        if p.asks:
            if k == "enter":
                p.answer(p.typed)
                self.close()
            elif k == "escape":
                p.answer()
                self.close()
            elif k == "backspace":
                p.typed = p.typed[:-1]
            elif k == "ctrl-u":
                p.typed = ""
            elif text:
                p.typed += text
        elif k == "escape" or text in ("q", "h"):
            self.close()
        elif k in ("up", "backtab") or text == "k":
            p.at = (p.at - 1) % len(p.options)
        elif k in ("down", "tab") or text == "j":
            p.at = (p.at + 1) % len(p.options)
        elif k == "enter" or text in (" ", "l"):
            self.choose(p.at)

    def key_search(self, k, text):
        if text:
            self.sought(self.query + text)
        elif k == "backspace" and self.query:
            self.sought(self.query[:-1])
        elif k == "ctrl-u":
            self.sought("")
        elif k in ("enter", "down", "tab"):
            self.typing = False
        elif k in ("escape", "backspace"):
            self.turn(self.page)

    def key_shelf(self, k):
        w = self.ware
        step = {"up": -1, "k": -1, "down": 1, "j": 1, "pageup": -self.page_rows, "pagedown": self.page_rows, "home": -10**6, "g": -10**6, "end": 10**6, "G": 10**6}
        if k in step:
            if k in ("up", "k") and self.at == 0 and self.query:
                self.typing = True
            self.move(self.at + step[k])
        elif k in ("left", "h", "right", "l"):
            self.next_shelf(1 if k in ("right", "l") else -1)
        elif k in ("enter", " "):
            self.deal()
        elif k == "/":
            self.search()
        elif k in ("tab", "backtab"):
            self.turn("pack" if self.page == "shop" else "shop")
        elif k in ("escape", "backspace") and self.query:
            self.turn(self.page)
        elif k == "u":
            self.update()
        elif k == "c":
            self.call_off()
        elif k == "?":
            self.help()
        elif k == "q":
            self.over = True
        elif w and not self.job(w):
            if k == "i" and not w.get("here"):
                self.deal()
            elif k in ("x", "delete") and w.get("here") and not w.get("stays"):
                self.remove(w)
            elif k == "t" and w.get("here") and w.get("try"):
                self.attempt()

    def mouse(self, what, x, y):
        if what != "press":
            if self.popup and self.popup.options:
                self.popup.at = max(0, min(len(self.popup.options) - 1, self.popup.at + (1 if what == "wheeldown" else -1)))
            else:
                self.move(self.at + (3 if what == "wheeldown" else -3))
            return
        for sx, sy, wide, high, do in reversed(self.spots):
            if sx <= x < sx + wide and sy <= y < sy + high:
                do()
                return

    # ---- the engine, and the door
    def look(self):
        """What the job runner has written down since the last time"""
        try:
            s = os.stat(jobs.JOBS)
        except OSError:
            return
        if self.stamp == (s.st_mtime_ns, s.st_ino):
            return
        self.stamp, self.jobs, self.dirty = (s.st_mtime_ns, s.st_ino), jobs.read(), True
        for j in self.jobs:
            if j["stage"] in words.OVER and j["id"] not in self.told:
                self.told.add(j["id"])
                w = next((w for w in self.stock + self.found if w["pkg"] == j["pkg"]), None)
                self.news = words.finished(j, w)
                self.weights.clear()
                if w and j["stage"] == "done":  # at once; the shelves are read anew behind it, which finds are not
                    w.pop("here", None) if j["op"] == "remove" else w.update(here=w.get("version", "?"))
                self.load()
                if j["stage"] == "failed" and j.get("cure") == "update" and j["op"] == "install" and not self.popup:
                    self.popup = Popup(j["name"], [(j["why"], TEXT), ("Updating everything helps, and brings it along.", DIM)], [("Update and install", "", lambda: self.ask("update", w or {"pkg": j["pkg"], "name": j["name"]})), ("Not now", "", self.close)])

    def knock(self):
        """sudo wants a password. Only for a job of ours that is waiting for it, and only from ourselves."""
        caller, _ = self.door.accept()
        uid = struct.unpack("3i", caller.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
        self.look()
        j = next((j for j in self.jobs if j["stage"] == "asking" and j.get("door") == self.address), None)
        if uid != os.getuid() or not j:
            caller.close()
            return
        if self.popup and self.popup.asks:
            self.popup.answer()
        self.popup = Password(j, caller, again=self.asked == j["id"])
        self.asked = j["id"]

    # ---- the days of a shopkeeper
    def animate(self):
        """The scenery: the wagon rolls in once, and then only the stars and the lamp are alive. Gives how long to wait."""
        since = time.monotonic() - self.began
        still = os.environ.get("CARAVAN_STILL") or self.screen.bits == 0
        self.rolled = 0 if still or since > 1.6 else -46 * (1 - since / 1.6) ** 3
        if not self.scene_rows or still:
            return 1.0 if not self.busy else .25
        if since < 1.8:
            self.dirty = True
            return .05
        beat = int(since / .5)
        if beat != int(self.clock / .5):
            self.dirty = True
        self.clock = since
        return .25

    def run(self):
        private(RUN)
        self.address = f"{RUN}/door-{os.getpid()}"
        self.door = socket.socket(socket.AF_UNIX)
        self.door.bind(self.address)
        self.door.listen(4)
        self.load()
        try:
            while not self.over:
                wait = self.animate()
                self.look()
                if self.popup and self.popup.asks and not any(j["id"] == self.asked and j["stage"] == "asking" for j in self.jobs):
                    self.popup.answer()  # it was called off elsewhere
                    self.close()
                    self.dirty = True
                w = self.ware
                if w and w["pkg"] not in self.weights and not w.get("here"):
                    self.weight(w)
                if self.dirty or self.size != self.screen.size():
                    self.size, self.dirty, self.hour = self.screen.size(), False, scene.hour()
                    self.screen.show(views.picture(self))
                for what, *more in self.screen.events(wait, [self.door]):
                    self.dirty = True
                    if what == "key":
                        self.key(more[0])
                    elif what == "text":
                        # what is typed fast comes in one piece
                        self.key("", more[0])
                    elif what == "mouse":
                        self.mouse(*more)
                    elif what == "ready":
                        self.knock()
                with self.lock:
                    late, self.late = self.late, []
                for then, got in late:
                    then(got)
                    self.dirty = True
        finally:
            self.door.close()
            os.remove(self.address)


def run(keep=""):
    with Screen() as screen:
        app = App(screen, keep)
        app.run()
    going = [j for j in jobs.read() if j["stage"] in ("fetching", "working")]
    if going:
        print(f"The Caravan is still busy with {going[0]['name'] or 'the update'}, and finishes by itself.")
    return 0


__all__ = ["run"]
