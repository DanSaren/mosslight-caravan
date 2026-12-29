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
import termios
import time

from . import hooks, pacman
from .places import HAND, RUN, package, write

JOBS, STOP = RUN + "/jobs.json", RUN + "/stop"
OVER = ("done", "failed", "stopped")
CALLABLE = ("waiting", "asking", "fetching")  # before anything has changed


class Held:
    """A lock that only one process has at a time. With wait=False: .got says whether we have it."""

    def __init__(self, name, wait=True):
        os.makedirs(RUN, mode=0o700, exist_ok=True)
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


def add(op, pkg="", name=""):
    if op not in ("install", "remove", "update"):
        raise ValueError("unknown job " + op)
    with Held("list"):
        # what is over has been seen by now
        known = read()
        jobs = [j for j in known if j["stage"] not in OVER]
        if not any(j["op"] == op and j["pkg"] == pkg for j in jobs):
            n = max([time.time_ns() // 1_000_000, *(j["id"] + 1 for j in known)])  # never twice the same
            jobs.append({"id": n, "op": op, "pkg": pkg and package(pkg), "name": name or pkg, "stage": "waiting", "part": 0, "why": ""})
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


def work():
    """Does what is waiting until nothing is. Returns at once when somebody else is at it already."""
    mine = Held("work", wait=False)
    if not mine.got:
        mine.free()
        return
    with Held("list"):
        save(settled(read()))
    while True:
        with Held("list"):
            job = next((j for j in read() if j["stage"] == "waiting"), None)
            if not job:
                mine.free()  # while holding the list, so that a new job finds either us or an open door
                return
        do(job)


def do(job):
    try:
        os.remove(STOP)
    except OSError:
        pass
    note(job, stage="asking")
    code, said = follow(["pkexec", "--disable-internal-agent", HAND, job["op"], *([job["pkg"]] if job["pkg"] else [])], job)
    if code == 0:
        if job["op"] == "remove":
            hooks.put(job["pkg"], False)
        elif job["pkg"]:
            hooks.after_install(job["pkg"])
        note(job, stage="done", part=1)
    elif stopped(job):
        note(job, stage="stopped", part=0)
    else:
        why, cure = reason(code, said, job["op"])
        note(job, stage="stopped" if code == 126 else "failed", part=0, why=why, cure=cure)


def stopped(job):
    try:
        with open(STOP) as f:
            return f.read() == str(job["id"])
    except OSError:
        return False


def follow(command, job):
    """Runs it on a terminal of its own, because only there pacman says how far it is. Gives its exit code and its words."""
    pid, tty = pty.fork()
    if pid == 0:
        os.environ["TERM"] = "dumb"
        signal.signal(signal.SIGHUP, signal.SIG_DFL)  # we do not listen to it, but this one has to: see below
        try:
            os.execvp(command[0], command)
        except OSError:
            os._exit(127)
    fcntl.ioctl(tty, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 100, 0, 0))
    said, rest, last, asked = [], "", 0, 0
    while True:
        if select.select([tty], [], [], 0.3)[0]:
            try:
                data = os.read(tty, 65536)
            except OSError:  # it has finished
                break
            if not data:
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
        if not asked and job["stage"] in CALLABLE and stopped(job):
            asked = time.monotonic()
            os.write(tty, b"\x03")  # Ctrl+C, as if typed: pacman tidies up after itself
        if asked and job["stage"] == "asking" and time.monotonic() - asked > 0.5:
            break  # pkexec does not listen while it waits for the password; it goes when its terminal does
    os.close(tty)
    _, status = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(status), said + [rest.strip()]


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


REASONS = (
    (r"Not authorized", "The password was not accepted, so nothing was changed.", ""),
    (r"[Nn]o authentication agent", "Nothing could ask for the password. Log out and in again.", ""),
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
        return "Nobody gave the password, so nothing was changed.", ""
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


def ask(op, pkg="", name=""):
    ready()
    add(op, pkg, name)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    work()
