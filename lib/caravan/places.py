"""Where things are."""
import os
import re

HOME = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
CACHE = os.environ.get("XDG_CACHE_HOME", HOME + "/.cache") + "/mosslight/caravan.json"
RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp/caravan-" + str(os.getuid())) + "/mosslight-caravan"
# The one program that runs as root. install.sh puts it there; it belongs to root and is not in anybody's home folder.
HAND = "/usr/local/lib/mosslight-caravan/hand"

PACKAGE = re.compile(r"[A-Za-z0-9@_+][A-Za-z0-9@._+-]*")


def package(name):
    """The name itself if it can be a package, so that nothing else ever reaches a command line."""
    if not PACKAGE.fullmatch(name):
        raise ValueError(f'"{name}" is not the name of a package')
    return name


def private(folder):
    """Makes a folder that nobody else can look into. /tmp is everybody's, so there somebody could have been first."""
    os.makedirs(folder, mode=0o700, exist_ok=True)
    s = os.lstat(folder)
    if s.st_uid != os.getuid() or not os.path.isdir(folder) or os.path.islink(folder):
        raise PermissionError(folder + " belongs to somebody else")
    if s.st_mode & 0o077:
        os.chmod(folder, 0o700)


def write(path, text):
    """All of it or nothing: whoever is reading never sees half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w") as f:
        f.write(text)
    os.replace(path + ".new", path)
