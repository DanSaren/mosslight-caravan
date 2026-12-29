"""The shop list: complete, tidy, and nothing on it that Arch no longer has."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
KNOWN = {"pkg", "name", "hint", "why", "mind", "closed", "picture", "word", "program", "try", "hook"}
bad = []


def no(what):
    bad.append(what)
    print("NOT OK ", what)


seen = {}
for path in sorted(glob.glob(ROOT + "/catalogue/*/*.json")):
    kind = path.split("/")[-2]
    if kind not in ("programs", "tools"):
        continue
    if not re.fullmatch(r"\d\d-[a-z]+\.json", os.path.basename(path)):
        no(f"{path}: should be called like 10-web.json")
    with open(path) as f:
        shelf = json.load(f)
    if not {"name", "icon", "wares"} <= set(shelf):
        no(f"{path}: needs name, icon and wares")
    for w in shelf["wares"]:
        p = w.get("pkg", "?")
        if p in seen:
            no(f"{p} is on two shelves")
        seen[p] = kind
        for key in ("pkg", "name", "hint", "why") + (("word",) if kind == "tools" else ()):
            if not w.get(key):
                no(f"{p}: {key} is missing")
        for key in set(w) - KNOWN:
            no(f"{p}: nobody knows what {key} means")
        for key, most in (("hint", 50), ("why", 130), ("mind", 130)):
            if len(w.get(key, "")) > most:
                no(f"{p}: {key} is longer than {most} letters")
        if w.get("hint", "").endswith("."):
            no(f"{p}: a hint has no full stop")
        if "hook" in w:
            h = w["hook"]
            if "about" not in h or ("sh" in h) == ("init" in h) or not {"about", "sh", "fish", "init", "auto", "prompt"} >= set(h):
                no(f"{p}: a hook needs about, and either init or sh (with fish)")
            elif subprocess.run(["bash", "-n", "-c", h.get("sh", "")], capture_output=True).returncode:
                no(f"{p}: its hook is not proper bash")
        need = f"catalogue/icons/{p}.png" if kind == "programs" else f"catalogue/samples/{p}.json"
        if not os.path.exists(f"{ROOT}/{need}"):
            no(f"{p}: {need} is missing (tools/{'gather' if kind == 'programs' else 'samples'}.py)")

for path in glob.glob(ROOT + "/catalogue/samples/*.json"):
    with open(path) as f:
        if not json.load(f)["rows"]:
            no(path + " is empty")
    if seen.get(os.path.basename(path)[:-5]) != "tools":
        no(path + " belongs to nothing")
with open(ROOT + "/catalogue/regard.json") as f:
    for p in set(seen) - set(json.load(f)["wares"]):
        no(f"{p}: nobody was asked about it (tools/gather.py)")

if shutil.which("pacman"):
    r = subprocess.run(["pacman", "-Si", "--", *seen], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})
    gone = set(re.findall(r"package '(\S+)' was not found", r.stderr))
    # Steam is in multilib, which not every computer uses
    for p in sorted(gone - {"steam"}):
        no(f"{p}: Arch no longer has it")
print(f"{len(seen)} wares")
sys.exit(bool(bad))
