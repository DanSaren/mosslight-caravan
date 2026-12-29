"""Tools that want to live in the shell get a small file of their own (host.hooks() says where). Taking the file away
takes the tool out again. Outside of Mosslight bash and zsh have to be told about those files, with one line in ~/.bashrc
or ~/.zshrc: it comes with the first tool and goes with the last."""
import glob
import os
import shlex

from . import catalogue, host
from .places import package

LINE = "# tools from the Caravan"  # at the end of our line, to find it again


def path(pkg):
    return f"{host.hooks()}/caravan-{package(pkg)}." + ("fish" if host.shell() == "fish" else "sh")


def ware(pkg):
    return next((w for w in catalogue.wares() if w["pkg"] == pkg and "hook" in w), None)


def text(w):
    """What goes into the file, in the words of this computer's shell; "" when the tool does not know that shell."""
    h, sh = w["hook"], host.shell()
    if not sh:
        return ""
    start = h["init"].format(shell=sh) if "init" in h else ""
    program = shlex.quote(w.get("program", w["word"]))
    if sh == "fish":
        body = start + " | source" if start else h.get("fish", "")
        return body and f"# {w['name']}, from the Caravan: {h['about']}\nif command -q {program}\n  {body}\nend\n"
    body = f'eval "$({start})"' if start else h["sh"]
    if h.get("prompt") and host.mosslight():
        body = "ML_PROMPT=0; " + body  # Mosslight steps aside with its own
    return f"# {w['name']}, from the Caravan: {h['about']}\nif command -v {program} > /dev/null; then\n  {body}\nfi\n"


def on(pkg):
    return os.path.exists(path(pkg))


def put(pkg, wanted=True):
    w = ware(pkg)
    if wanted and w:
        words = text(w)
        if not words:
            raise ValueError(f"{w['name']} cannot move into your shell; it knows bash, zsh and fish")
        os.makedirs(host.hooks(), exist_ok=True)
        with open(path(pkg), "w") as f:
            f.write(words)
    elif on(pkg):
        os.remove(path(pkg))
    else:
        return
    tell()


def tell():
    """Puts our line into the shell's own setup, or takes it out when there is nothing left to read."""
    rc = host.startup()
    if not rc:
        return
    try:
        with open(rc) as f:
            old = f.read()
    except FileNotFoundError:
        old = ""
    lines = [t for t in old.splitlines(keepends=True) if not t.rstrip().endswith(LINE)]
    if glob.glob(host.hooks() + "/caravan-*.sh"):
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        none = "(N)" if host.shell() == "zsh" else ""  # or zsh complains when somebody has emptied the folder
        lines.append(f'for f in {shlex.quote(host.hooks())}/caravan-*.sh{none}; do [ -r "$f" ] && . "$f"; done; unset f  {LINE}\n')
    if "".join(lines) != old:
        with open(rc, "w") as f:  # in place: it may be a link into somebody's dotfiles
            f.write("".join(lines))


def after_install(pkg):
    w = ware(pkg)
    if w and w["hook"].get("auto") and text(w):
        put(pkg)
