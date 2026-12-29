"""What the window asks for, answered in JSON."""
import glob
import json
import os
import sys

from . import catalogue, hooks, jobs, pacman
from .places import CACHE, HAND, ROOT, package, write

FORM = 1  # of what "wares" says; a new one throws the cache away


def kept(folder):
    """The packages that must stay, from lists with one name per line and remarks after #"""
    out = set()
    for path in glob.glob(folder + "/*.txt") if folder else ():
        with open(path) as f:
            out |= {line.split("#")[0].strip() for line in f}
    return out - {""}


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
    stamp = [FORM, keep, pacman.stamp(), [[f, os.stat(f).st_mtime] for f in catalogue.files() if os.path.exists(f)]]
    try:
        with open(CACHE) as f:
            old = json.load(f)
        data = old["data"] if old["stamp"] == stamp else None
    except (OSError, ValueError, KeyError):
        data = None
    if data is None:
        data = everything(kept(keep))
        write(CACHE, json.dumps({"stamp": stamp, "data": data}))
    hooked = [w["pkg"] for w in data["wares"] if "hook" in w and hooks.on(w["pkg"])]
    return {**data, "hooked": hooked, "ready": os.access(HAND, os.X_OK)}


def main(args, usage):
    keep = ""
    if args[:1] == ["--keep"] and len(args) > 1:
        keep, args = args[1], args[2:]
    try:
        match args:
            case ["wares"]:
                jobs.ready()
                out = wares(keep)
            case ["seek", *words]:
                here = pacman.installed()
                out = [{**w, "kind": "wild", **({"here": here[w["pkg"]]} if w["pkg"] in here else {}), "stays": w["pkg"] in kept(keep)} for w in pacman.seek(" ".join(words).split())]
            case ["weigh", "install", name]:
                out = pacman.weigh_install(package(name))
            case ["weigh", "remove", name]:
                out = pacman.weigh_remove(package(name))
            case ["ask", ("install" | "remove") as op, pkg, *name]:
                if op == "remove" and pkg in kept(keep):
                    raise ValueError("The desktop itself needs " + pkg)
                return jobs.ask(op, package(pkg), " ".join(name))
            case ["ask", "update", *rest]:
                return jobs.ask("update", *rest[:2])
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


__all__ = ["main", "ROOT"]
