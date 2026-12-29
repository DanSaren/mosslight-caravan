"""What is on the shelves: catalogue/<kind>/<order>-<shelf>.json. A new file is a new shelf; nothing is registered."""
import glob
import json
import os

from .places import ROOT

KINDS = ("programs", "tools")


def files():
    return sorted(glob.glob(ROOT + "/catalogue/*/*.json")) + [ROOT + "/catalogue/regard.json"]


def regard():
    """How the users of Arch and of the software centres think about each (tools/gather.py)."""
    try:
        with open(ROOT + "/catalogue/regard.json") as f:
            return json.load(f)["wares"]
    except (OSError, ValueError, KeyError):
        return {}


def shelves():
    out = []
    for kind in KINDS:
        for path in sorted(glob.glob(f"{ROOT}/catalogue/{kind}/*.json")):
            with open(path) as f:
                shelf = json.load(f)
            shelf.update(id=os.path.basename(path)[:-5].split("-", 1)[-1], kind=kind)
            out.append(shelf)
    return out


def wares():
    known, out = regard(), []
    for shelf in shelves():
        for w in shelf["wares"]:
            out.append({**w, **known.get(w["pkg"], {}), "kind": shelf["kind"], "shelf": shelf["id"]})
    return out
