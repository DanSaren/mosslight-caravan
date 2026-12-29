#!/usr/bin/python3
"""Gathers what others think of the wares, and their icons. Run by hand or by .github/workflows/regard.yml.

    tools/gather.py            writes catalogue/regard.json, and catalogue/icons/<package>.png where one is missing
    tools/gather.py --icons    all icons afresh

users    of a hundred Arch users who share their list of packages, how many have it (pkgstats.archlinux.de)
stars    the average of `votes` reviews from GNOME Software and KDE Discover (odrs.gnome.org)

Needs ffmpeg with JPEG XL, and tar with zstd. No key, no account, and nothing about this computer is sent anywhere."""
import concurrent.futures
import glob
import gzip
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SHELVES, ICONS, OUT = ROOT + "/catalogue/*/*.json", ROOT + "/catalogue/icons", ROOT + "/catalogue/regard.json"
MIRROR = "https://geo.mirror.pkgbuild.com/extra/os/x86_64/"


def get(url):
    ask = urllib.request.Request(url, headers={"User-Agent": "mosslight-caravan"})
    with urllib.request.urlopen(ask, timeout=120) as r:
        return r.read()


def users(pkg):
    return json.loads(get("https://pkgstats.archlinux.de/api/packages/" + pkg))["popularity"]


def reviews(table, ids):
    """All the stars given under any of these ids, which come with and without .desktop"""
    given = [0] * 6
    for key in {k for i in ids for k in (i.removesuffix(".desktop"), i.removesuffix(".desktop") + ".desktop")}:
        for n in range(1, 6):
            given[n] += table.get(key, {}).get(f"star{n}", 0)
    votes = sum(given)
    return {"stars": round(sum(n * k for n, k in enumerate(given)) / votes, 1), "votes": votes} if votes >= 20 else {}


def appstream(folder):
    """Unpacks Arch's list of programs, and gives {package: [ids]}"""
    name = max(re.findall(r'href="(archlinux-appstream-data-[\d.]+-\d+-any\.pkg\.tar\.zst)"', get(MIRROR).decode()))
    subprocess.run(["tar", "--zstd", "-x", "-C", folder], input=get(MIRROR + name), check=True)
    ids = {}
    for path in glob.glob(folder + "/usr/share/swcatalog/xml/*.xml.gz"):
        with gzip.open(path) as f:
            for c in ET.parse(io.BytesIO(f.read())).getroot().iter("component"):
                ids.setdefault(c.findtext("pkgname"), []).append(c.findtext("id"))
    return ids


def icon(folder, ware):
    """Its icon, 128 pixels wide. `picture` in the catalogue chooses when a package has several."""
    pkg = ware["pkg"]
    found = sorted(glob.glob(f"{folder}/usr/share/swcatalog/icons/*/128x128/{glob.escape(pkg)}_*"))
    best = next((p for p in found if ware.get("picture", pkg) in p.rsplit("_", 1)[-1]), found[0] if found else None)
    if not best:
        return print(f"  no icon for {pkg}: put one in catalogue/icons yourself")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", best, "-pix_fmt", "rgba", f"{ICONS}/{pkg}.png"], check=True)


def main():
    wares = []
    for path in sorted(glob.glob(SHELVES)):
        with open(path) as f:
            wares += [{**w, "kind": path.split("/")[-2]} for w in json.load(f)["wares"]]
    os.makedirs(ICONS, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(6) as pool:
        ids, table = appstream(folder), json.loads(get("https://odrs.gnome.org/1.0/reviews/api/ratings"))
        share = dict(zip([w["pkg"] for w in wares], pool.map(users, [w["pkg"] for w in wares])))
        for w in wares:
            if w["kind"] == "programs" and ("--icons" in sys.argv or not os.path.exists(f"{ICONS}/{w['pkg']}.png")):
                icon(folder, w)
    regard = {w["pkg"]: {"users": round(share[w["pkg"]], 1), **(reviews(table, ids.get(w["pkg"], [])) if w["kind"] == "programs" else {})} for w in wares}
    with open(OUT, "w") as f:
        f.write('{ "about": "Written by tools/gather.py. users: percent of pkgstats.archlinux.de; stars, votes: odrs.gnome.org", "wares": {\n')
        f.write(",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(regard.items())))
        f.write("\n} }\n")
    print(f"{len(regard)} wares")


if __name__ == "__main__":
    main()
