"""Installing and removing, one after the other.

A job lives in RUN/jobs.json, which the window watches. Whoever adds the first one also does the work, detached from the
window, so that closing it (or restarting the desktop) never cuts a package in half.

    waiting -> asking (for the password) -> fetching -> working -> done | failed | stopped
"""
import fcntl
import json
import os
import pty
import re
import select
import signal
import struct
import subprocess
import termios
import time

from . import hooks, keys, pacman
from .places import HAND, RUN, package, private, write

JOBS, STOP = RUN + "/jobs.json", RUN + "/stop"
OVER = ("done", "failed", "stopped")
CALLABLE = ("waiting", "asking", "fetching")  # before anything has changed


class Held:
    """A lock that only one process has at a time. With wait=False: .got says whether we have it."""

    def __init__(self, name, wait=True):
        private(RUN)
        self.file, self.got = open(f"{RUN}/{name}.lock", "w"), True
        try:
            fcntl.flock(self.file, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except OSError:
            self.got = False

    def free(self):
        self.file.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.free()


def read():
    try:
        with open(JOBS) as f:
            return json.load(f)["jobs"]
    except (OSError, ValueError, KeyError):
        return []


def ready():
    """The window watches the file, so there has to be one, without jobs in it that nobody works on any more."""
    mine = Held("work", wait=False)
    if mine.got or not os.path.exists(JOBS):
        with Held("list"):
            save(settled(read()) if mine.got else read())
    mine.free()


def settled(jobs):
    """While nobody is working, whatever looks busy was left behind by a crash."""
    return [{**j, "stage": "failed", "why": "It was interrupted.", "cure": ""} if j["stage"] not in (*OVER, "waiting") else j for j in jobs]


def save(jobs):
    write(JOBS, json.dumps({"jobs": jobs}))


def note(job, **news):
    """Writes down how a job is getting on."""
    job.update(news)
    with Held("list"):
        save([job if j["id"] == job["id"] else j for j in read()])


def add(op, pkg="", name="", door=""):
    if op not in ("install", "remove", "update"):
        raise ValueError("unknown job " + op)
    with Held("list"):
        # what is over has been seen by now
        known = read()
        jobs = [j for j in known if j["stage"] not in OVER]
        if not any(j["op"] == op and j["pkg"] == pkg for j in jobs):
            n = max([time.time_ns() // 1_000_000, *(j["id"] + 1 for j in known)])  # never twice the same
            jobs.append({"id": n, "op": op, "pkg": pkg and package(pkg), "name": name or pkg, "stage": "waiting", "part": 0, "why": "", "door": door})
        save(jobs)


def stop(i):
    with Held("list"):
        jobs = read()
        for j in jobs:
            if j["id"] == i and j["stage"] == "waiting":
                j["stage"] = "stopped"
            elif j["id"] == i and j["stage"] in CALLABLE:
                write(STOP, str(i))
        save(jobs)


PATIENCE = 240  # seconds; sudo remembers the password for about as long


def work():
    """Does what is waiting until nothing is. Returns at once when somebody else is at it already."""
    mine = Held("work", wait=False)
    if not mine.got:
        mine.free()
        return
    with Held("list"):
        save(settled(read()))
    room, idle, door = None, 0, ""
    while True:
        with Held("list"):
            job = next((j for j in read() if j["stage"] == "waiting"), None)
            if not job:
                idle = idle or time.monotonic()
                if not (room and os.path.exists(door) and time.monotonic() - idle < PATIENCE):
                    mine.free()  # while holding the list, so that a new job finds either us or an open door
                    break
        if not job:
            time.sleep(0.2)
            continue
        # sudo remembers a password for one terminal, so everything that comes through the same door shares a room
        idle = 0
        if room and (room.closed or not door or job["door"] != door):
            room = room.close()
        room, door = room or Room(), job["door"]
        do(job, room)
    if room:
        room.close()


def do(job, room):
    try:
        os.remove(STOP)
    except OSError:
        pass
    note(job, stage="asking")
    command, env = keys.command(job["door"], [job["op"], *([job["pkg"]] if job["pkg"] else [])])
    code, said = follow(room, command, env, job)
    if code == 0:
        try:
            if job["op"] == "remove":
                hooks.put(job["pkg"], False)
            elif job["pkg"]:
                hooks.after_install(job["pkg"])
        except (OSError, ValueError):
            pass  # the package is what was asked for; the switch on its page shows that it is not in the shell
        note(job, stage="done", part=1)
    elif stopped(job):
        note(job, stage="stopped", part=0)
    else:
        why, cure = reason(code, said, job["op"])
        note(job, stage="stopped" if why == NOBODY else "failed", part=0, why=why, cure=cure)


class Room:
    """A terminal nobody sees, with a helper in it that runs one command after the other. Only on a terminal does pacman
    say how far it is, and sudo remember that it has asked. Closing it ends whatever still runs there."""

    def __init__(self):
        down, self.orders = os.pipe()
        self.codes, up = os.pipe()
        self.closed = False
        self.pid, self.tty = pty.fork()
        if self.pid == 0:
            os.close(self.orders)
            self.serve(down, up)
        os.close(down)
        os.close(up)
        fcntl.ioctl(self.tty, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 100, 0, 0))

    @staticmethod
    def serve(down, up):
        try:
            signal.signal(signal.SIGHUP, signal.SIG_DFL)  # we do not listen to it, but this one has to: see follow()
            signal.signal(signal.SIGINT, lambda *_: None)  # Ctrl+C is meant for the command
            with os.fdopen(down) as orders:
                for line in orders:
                    command, env = json.loads(line)
                    try:
                        code = subprocess.run(command, env={**os.environ, "TERM": "dumb", **env}).returncode
                    except OSError as e:
                        print(e.strerror, flush=True)
                        code = 127
                    os.write(up, b"%d\n" % code)
        finally:
            os._exit(0)

    def close(self):
        if not self.closed:
            self.closed = True
            for fd in (self.tty, self.orders, self.codes):
                os.close(fd)
            os.waitpid(self.pid, 0)


def follow(room, command, env, job):
    """Runs it, and writes down how far it is. Gives its exit code and its words."""
    os.write(room.orders, (json.dumps([command, env]) + "\n").encode())
    said, rest, last, asked, code = [], "", 0, 0, None
    while True:
        ready = select.select([room.tty] if code is not None else [room.tty, room.codes], [], [], 0.3 if code is None else 0.05)[0]
        if room.codes in ready:
            code = int(os.read(room.codes, 16) or 1)  # what it said last may still be on its way
        if room.tty in ready:
            try:
                data = os.read(room.tty, 65536)
            except OSError:  # the helper itself is gone
                code = 1 if code is None else code
                room.close()
                break
            *lines, rest = re.split(r"[\r\n]+", rest + re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "\n", data.decode(errors="replace")))
            said = (said + [t.strip() for t in lines if t.strip()])[-400:]
            stage, part = progress(lines + [rest], job["stage"], job["part"])
            if stage != job["stage"] or (part != job["part"] and time.monotonic() - last > 0.25):
                last = time.monotonic()
                try:
                    note(job, stage=stage, part=part)
                except OSError:  # a full disk is no reason to drop pacman in the middle of its work
                    job.update(stage=stage, part=part)
        elif code is not None:
            break
        if code is None and not asked and job["stage"] in CALLABLE and stopped(job):
            asked = time.monotonic()
            os.write(room.tty, b"\x03")  # Ctrl+C, as if typed: pacman tidies up after itself
        if code is None and asked and job["stage"] == "asking" and time.monotonic() - asked > 0.5:
            room.close()  # pkexec does not listen while it waits for the password; it goes when its terminal does
            return 1, said
    return code, said + [rest.strip()]


def stopped(job):
    try:
        with open(STOP) as f:
            return f.read() == str(job["id"])
    except OSError:
        return False


STEP = re.compile(r"^\(\s*(\d+)/(\d+)\) (installing|upgrading|reinstalling|downgrading|removing)\b")
SHARE = re.compile(r"(\d+)%\s*$")


def progress(lines, stage, part):
    """How far pacman is, from what it says. Fetching and working each go from 0 to 1."""
    for line in lines:
        line = line.strip()
        step = STEP.match(line)
        if step:
            here = SHARE.search(line)
            stage, part = "working", round((int(step[1]) - 1 + (int(here[1]) / 100 if here else 0)) / int(step[2]), 3)
        elif line.startswith(":: Processing package changes"):
            stage, part = "working", 0
        elif line.startswith((":: Retrieving packages", ":: Synchronizing")):
            stage, part = "fetching", 0
        elif line.startswith(("resolving dependencies", "checking dependencies", "Packages (")) and stage == "asking":
            stage, part = "fetching", 0
        elif stage == "fetching" and SHARE.search(line):
            # one package reports itself; for several there is a line for all of them
            if line.startswith("Total") or not any(x.strip().startswith("Total") for x in lines):
                if not line.startswith("("):
                    part = max(part, int(SHARE.search(line)[1]) / 100)
    return stage, part


NOBODY = "Nobody gave the password, so nothing was changed."
REASONS = (
    (r"no password was provided|password is required", NOBODY, ""),
    (r"not in the sudoers file|not allowed to execute", "You are not allowed to use sudo on this computer.", ""),
    (r"Not authorized|incorrect password attempt", "The password was not accepted, so nothing was changed.", ""),
    (r"[Nn]o authentication agent", "This desktop has nothing that asks for passwords (a polkit agent). The shop in the terminal asks by itself: type caravan.", ""),
    (r"failed retrieving file|404|failed to retrieve some files|could not resolve host", "The package on Arch's servers is newer than the list on this computer.", "update"),
    (r"target not found", "Arch does not have it, or not under this name on this computer's list.", "update"),
    (r"unable to lock database", "Another program is installing something right now. Try again when it is done.", ""),
    (r"not enough free disk space|No space left", "There is not enough room on the disk.", ""),
    (r"are in conflict", "It does not get along with something that is installed.", ""),
    (r"conflicting files|exists in filesystem", "Files that belong to nobody are in its way.", ""),
    (r"breaks dependency '[^']+' required by (\S+)", "{0} still needs it.", ""),
    (r"invalid or corrupted package|signature .* is", "Its signature could not be confirmed, so nothing was installed.", "update"),
    (r"No such file or directory", "The Caravan is not set up yet: run install.sh in its folder.", "setup"),
)


def reason(code, said, op="install"):
    """Why it did not work, in a sentence, and what would help: "update", "setup" or nothing."""
    if code == 126:
        return NOBODY, ""
    if op == "remove" and any("target not found" in t for t in said):
        return "It is not installed any more.", ""
    text = "\n".join(said)
    for pattern, words, cure in REASONS:
        m = re.search(pattern, text)
        if m:
            return words.format(*m.groups()), cure
    if code == 127 and not os.path.exists(HAND):
        return REASONS[-1][1:]
    errors = [t.removeprefix("error: ") for t in said if t.startswith("error:")]
    return (errors[-1].capitalize() if errors else "Pacman gave up without saying why."), ""


def ask(op, pkg="", name="", door=""):
    ready()
    add(op, pkg, name, door)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    work()
