"""What pacman knows. Everything in here only reads, and none of it needs a password."""
import configparser
import glob
import os
import re
import subprocess
import time

LOCAL = "/var/lib/pacman/local"
SYNC = "/var/lib/pacman/sync"
UNITS = {"B": 1, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3}
MENU = "usr/share/applications/"


def ask(*args):
    """pacman's answer and whether it was content. In plain English, whatever language the computer speaks."""
    r = subprocess.run(["pacman", *args], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})
    return r.stdout, r.returncode == 0, r.stderr.strip()


def size(text):
    """ "12.5 MiB" in bytes"""
    n, _, unit = text.partition(" ")
    return round(float(n) * UNITS.get(unit, 1)) if n else 0


def described(names):
    """{name: {version, repo, about, url, licence, load, room}} of what the repositories have; the rest is left out."""
    if not names:
        return {}
    text, _, _ = ask("-Si", "--", *names)
    out = {}
    for block in text.split("\n\n"):
        d = dict(re.findall(r"^(\S[^:\n]*?)\s*: (.*)$", block, re.M))
        if "Name" in d and d["Name"] not in out:
            out[d["Name"]] = {
                "version": d.get("Version", ""), "repo": d.get("Repository", ""), "about": d.get("Description", ""),
                "url": d.get("URL", ""), "licence": re.sub(r"\s{2,}", ", ", d.get("Licenses", "")),
                "load": size(d.get("Download Size", "")), "room": size(d.get("Installed Size", "")),
            }
    return out


def installed():
    """{name: version}"""
    return dict(line.split(" ", 1) for line in ask("-Q")[0].splitlines())


def menu_entries():
    """{package: [ids of the programs it put in the menu]}"""
    out = {}
    for path in glob.glob(LOCAL + "/*/files"):
        with open(path, errors="replace") as f:
            text = f.read()
        if MENU in text:
            ids = [m.replace("/", "-") for m in re.findall(rf"^{MENU}(.+)\.desktop$", text, re.M)]
            ids = [i for i in ids if shown(i)]
            if ids:
                out[os.path.basename(os.path.dirname(path)).rsplit("-", 2)[0]] = ids
    return out


def entry(i):
    c = configparser.RawConfigParser(strict=False, interpolation=None, delimiters=("=",), comment_prefixes=("#",))
    c.optionxform = str
    try:
        c.read(f"/{MENU}{i}.desktop", encoding="utf-8")
        return dict(c["Desktop Entry"])
    except (configparser.Error, UnicodeDecodeError, KeyError):
        return {}


def shown(i):
    """Whether somebody would find it in a menu"""
    d = entry(i)
    only = d.get("OnlyShowIn", "")
    return d.get("Type") == "Application" and "true" not in (d.get("NoDisplay"), d.get("Hidden")) and not only


def stamp():
    """Changes whenever something was installed, removed or looked up afresh."""
    return [[p, os.stat(p).st_mtime] for p in [LOCAL, *sorted(glob.glob(SYNC + "/*.db"))]]


def updated():
    """When the whole system was last brought up to date (seconds since 1970), or 0."""
    try:
        with open("/var/log/pacman.log", "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 400_000))
            found = re.findall(rb"^\[([^\]]+)\] \[PACMAN\] starting full system upgrade", f.read(), re.M)
        return time.mktime(time.strptime(found[-1][:19].decode(), "%Y-%m-%dT%H:%M:%S")) if found else 0
    except (OSError, ValueError):
        return 0


def weigh_install(name):
    """What installing it would fetch: {load, with: [names]}"""
    text, ok, why = ask("-Sp", "--needed", "--print-format", "%n %s", "--", name)
    if not ok:
        return {"ok": False, "why": why}
    rows = [line.split() for line in text.splitlines() if re.fullmatch(r"\S+ \d+", line)]
    return {"ok": True, "load": sum(int(s) for _, s in rows), "with": [n for n, _ in rows if n != name]}


def weigh_remove(name):
    """What removing it would take along: {room, with: [names]}, or which others still need it: {needed: [names]}"""
    text, ok, why = ask("-Rsp", "--print-format", "%n %s", "--", name)
    if not ok:
        return {"ok": False, "why": why, "needed": sorted(set(re.findall(r"required by (\S+)", text + why)))}
    rows = [line.split() for line in text.splitlines() if re.fullmatch(r"\S+ \d+", line)]
    return {"ok": True, "room": sum(int(s) for _, s in rows), "with": [n for n, _ in rows if n != name]}


# parts of other packages that nobody looks for by themselves
PARTS = re.compile(r"-(i18n|l10n|docs?|debug|headers|data|common|langpack)(-|$)|^(lib32|haskell|perl|ruby|python|lib)-|-(git|svn)$")


def seek(words, most=60):
    """Packages whose name or description has all the words, best names first."""
    words = [re.escape(w) for w in words if w.strip()]
    if not words:
        return []
    text, _, _ = ask("-Ss", "--", *words)
    found = re.findall(r"^([^/\s]+)/(\S+) (\S+)(.*)\n    (.*)$", text, re.M)
    first = words[0].lower()

    def rank(f):
        n = f[1].lower()
        return (n != first, not n.startswith(first), first not in n, len(n), n)

    out = []
    for repo, name, version, _, about in sorted((f for f in found if not PARTS.search(f[1])), key=rank)[:most]:
        out.append({"pkg": name, "name": name, "hint": about, "about": about, "version": version, "repo": repo})
    return out
