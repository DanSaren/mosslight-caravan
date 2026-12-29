"""Tools that want a line in the shell's setup get a small file of their own in Mosslight's rc.d, which every new
terminal reads. Taking the file away takes the tool out again; ~/.bashrc is never touched."""
import os
import shlex

from . import catalogue
from .places import HOOKS, package


def path(pkg):
    return f"{HOOKS}/caravan-{package(pkg)}.sh"


def ware(pkg):
    return next((w for w in catalogue.wares() if w["pkg"] == pkg and "hook" in w), None)


def on(pkg):
    return os.path.exists(path(pkg))


def put(pkg, wanted=True):
    w = ware(pkg)
    if wanted and w:
        os.makedirs(HOOKS, exist_ok=True)
        with open(path(pkg), "w") as f:
            f.write(f"# {w['name']}, from the Caravan: {w['hook']['about']}\n"
                    f"if command -v {shlex.quote(w.get('program', w['word']))} > /dev/null; then\n  {w['hook']['sh']}\nfi\n")
    elif on(pkg):
        os.remove(path(pkg))


def after_install(pkg):
    w = ware(pkg)
    if w and w["hook"].get("auto"):
        put(pkg)
