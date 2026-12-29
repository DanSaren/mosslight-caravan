"""Where the Caravan is parked: with Mosslight, or on an Arch of any other kind. Everything that differs between the two
is asked here, and nothing else in the engine knows a desktop by name."""
import glob
import os
from functools import lru_cache

from .places import HOME, ROOT

OWN = {"base", "pacman", "python", "sudo"}  # without these there is no Caravan, or no Arch


@lru_cache
def mosslight():
    """The folder of Mosslight, or "" where there is none: we lie in its addons, or it left a link for the terminal."""
    for at in (os.path.dirname(os.path.dirname(ROOT)), os.path.dirname(os.path.dirname(os.path.realpath(HOME + "/.local/bin/mosslight")))):
        if os.path.exists(at + "/bin/mosslight") and os.path.isdir(at + "/install/packages"):
            return at
    return ""


def kept(folder=""):
    """The packages that must stay, from lists (*.txt) with one name per line and remarks after #"""
    out = set(OWN)
    for at in {os.path.realpath(f) for f in (folder, mosslight() and mosslight() + "/install/packages") if f}:
        for path in glob.glob(at + "/*.txt"):
            with open(path) as f:
                out |= {line.split("#")[0].strip() for line in f}
    return out - {""}


def shell():
    """The shell that tools can move into: bash, zsh, fish, or "" for one we do not know. Mosslight's terminals are bash."""
    name = "bash" if mosslight() else os.path.basename(os.environ.get("SHELL", ""))
    return name if name in ("bash", "zsh", "fish") else ""


def hooks():
    """The folder for the small files that let tools into the shell."""
    if mosslight():
        return HOME + "/.config/mosslight/terminal/rc.d"  # every Mosslight terminal reads what lies there
    config = os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config"
    return config + ("/fish/conf.d" if shell() == "fish" else "/caravan/" + (shell() or "rc") + ".d")


def startup():
    """The file that needs a line before those are read, or "" where they are read anyway."""
    if mosslight():
        return ""
    return {"bash": HOME + "/.bashrc", "zsh": (os.environ.get("ZDOTDIR") or HOME) + "/.zshrc"}.get(shell(), "")


def about():
    """The same in words, for the windows."""
    at = startup().replace(HOME, "~")
    return {
        "mosslight": bool(mosslight()), "shell": shell(),
        "hooks": "Every Mosslight terminal reads it" if mosslight() else f"It takes one line in your {at}" if at else "Every new fish reads it" if shell() else "",
    }
