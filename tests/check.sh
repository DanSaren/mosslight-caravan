#!/bin/bash
# Everything that can be checked without installing anything: the shop list, the scripts, and the engine with a stand-in
# for pacman's root part. On Arch it also asks whether every package still exists.
cd "$(dirname "$(realpath "$0")")/.." || exit 1; bad=0
no() { echo "NOT OK  $1"; bad=1; }
for f in install.sh root/hand art/paint.sh tests/check.sh tools/release.sh; do bash -n "$f" || no "$f"; [ -x "$f" ] || no "$f cannot be run (chmod +x)"; done
command -v shellcheck > /dev/null && { shellcheck -S warning install.sh root/hand art/paint.sh tests/check.sh tools/release.sh || no "shellcheck"; }
python3 -I tests/catalogue.py || bad=1
python3 -I tests/engine.py || bad=1
if command -v xmllint > /dev/null; then xmllint --noout --nonet root/*.policy 2> /dev/null || no "the polkit policy"; fi
[ $bad = 0 ] && echo "All fine."; exit $bad
