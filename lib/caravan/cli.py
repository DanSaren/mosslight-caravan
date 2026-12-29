"""What the window asks for, answered in JSON."""
import json
import os
import sys

from . import catalogue, hooks, host, jobs, pacman
from .places import CACHE, HAND, ROOT, package, write

FORM = 2  # of what "wares" says; a new one throws the cache away


def everything(keep):
    """All shelves, and what else is installed that somebody may want to open or remove."""
    here, menu = pacman.installed(), pacman.menu_entries()
    stock = catalogue.wares()
    known = pacman.described([w["pkg"] for w in stock])
    for w in stock:
        w.update(known.get(w["pkg"], {"absent": w["pkg"] not in here}))
        w["hint"] = w.get("hint") or w.get("about", "")
    names = {w["pkg"] for w in stock}
    others = [p for p in menu if p not in names]
    more = pacman.described(others)
    for p in others:
        d = pacman.entry(menu[p][0])
        stock.append({"pkg": p, "name": d.get("Name", p), "hint": d.get("Comment", ""), "kind": "other", "img": d.get("Icon", ""), **more.get(p, {})})
    for w in stock:
        if w["pkg"] in here:
            w["here"] = here[w["pkg"]]
            w["menu"] = menu.get(w["pkg"], [])
        if w["pkg"] in keep:
            w["stays"] = True
    shelves = [{k: s[k] for k in ("id", "kind", "name", "icon")} for s in catalogue.shelves()]
    return {"wares": stock, "shelves": shelves, "updated": pacman.updated()}


def wares(keep):
    """The same, from the cache for as long as nothing changed. What costs nothing to look up is always looked up."""
    keep = sorted(host.kept(keep))
    stamp = [FORM, keep, pacman.stamp(), [[f, os.stat(f).st_mtime] for f in catalogue.files() if os.path.exists(f)]]
    try:
        with open(CACHE) as f:
            old = json.load(f)
        data = old["data"] if old["stamp"] == stamp else None
    except (OSError, ValueError, KeyError):
        data = None
    if data is None:
        data = everything(keep)
        write(CACHE, json.dumps({"stamp": stamp, "data": data}))
    hooked = [w["pkg"] for w in data["wares"] if "hook" in w and hooks.on(w["pkg"])]
    return {**data, "hooked": hooked, "ready": os.access(HAND, os.X_OK), "host": host.about()}


def sought(words, keep):
    """What all of Arch has by that name"""
    here = pacman.installed()
    return [{**w, "kind": "wild", **({"here": here[w["pkg"]]} if w["pkg"] in here else {}), "stays": w["pkg"] in keep} for w in pacman.seek(words.split())]


def main(args, usage):
    keep = door = ""
    while args[:1] in (["--keep"], ["--door"]) and len(args) > 1:
        keep, door = (args[1], door) if args[0] == "--keep" else (keep, args[1])
        args = args[2:]
    try:
        match args:
            case [] if sys.stdin.isatty() and sys.stdout.isatty():
                from .tui import app
                return app.run(keep)
            case ["window"]:
                return window()
            case ["upgrade"]:
                os.execv(ROOT + "/install.sh", ["install.sh", "--upgrade"])
            case ["--help" | "-h" | "help"]:
                print(usage.strip())
                return 0
            case ["--version"]:
                with open(ROOT + "/VERSION") as f:
                    print("Caravan", f.read().strip())
                return 0
            case ["hook", "all", "off"]:
                for w in catalogue.wares():
                    hooks.put(w["pkg"], False)
                return 0
            case ["wares"]:
                jobs.ready()
                out = wares(keep)
            case ["seek", *words]:
                out = sought(" ".join(words), host.kept(keep))
            case ["weigh", "install", name]:
                out = pacman.weigh_install(package(name))
            case ["weigh", "remove", name]:
                out = pacman.weigh_remove(package(name))
            case ["ask", ("install" | "remove") as op, pkg, *name]:
                if op == "remove" and pkg in host.kept(keep):
                    raise ValueError(("The desktop" if host.mosslight() else "The Caravan") + " itself needs " + pkg)
                return jobs.ask(op, package(pkg), " ".join(name), door)
            case ["ask", "update", *rest]:
                return jobs.ask("update", *[*rest, "", ""][:2], door)
            case ["stop", number] if number.isdigit():
                return jobs.stop(int(number))
            case ["hook", pkg, ("on" | "off") as way]:
                return hooks.put(package(pkg), way == "on")
            case _:
                print(usage.strip(), file=sys.stderr)
                return 2
    except (OSError, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    print(json.dumps(out, ensure_ascii=False))
    return 0


def window():
    """The shop with pictures. Inside Mosslight it is one of the desktop's own windows; elsewhere it brings its own frame."""
    at = host.mosslight()
    command = [at + "/bin/mosslight-ipc", "launch", "caravan"] if at else ["qs", "-n", "-p", ROOT + "/desk"]
    try:
        os.execvp(command[0], command)
    except FileNotFoundError:
        raise ValueError("The window needs quickshell: sudo pacman -S quickshell") from None


__all__ = ["main", "ROOT"]
