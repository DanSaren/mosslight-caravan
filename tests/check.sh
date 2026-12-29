#!/bin/bash
# Everything that can be checked without installing anything: the shop list, the scripts, and the engine with a stand-in
# for pacman's root part. On Arch it also asks whether every package still exists.
cd "$(dirname "$(realpath "$0")")/.." || exit 1; bad=0
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
no() { echo "NOT OK  $1"; bad=1; }
scripts=(install.sh get.sh root/hand art/paint.sh tests/check.sh tests/window.sh tools/borrow.sh tools/release.sh)
for f in "${scripts[@]}"; do bash -n "$f" || no "$f"; [ -x "$f" ] || no "$f cannot be run (chmod +x)"; done
command -v shellcheck > /dev/null && { shellcheck -S warning "${scripts[@]}" || no "shellcheck"; }
python3 -I tests/catalogue.py || bad=1
# these have nothing to do with each other
python3 -I tests/engine.py > "$tmp/engine" 2>&1 & e=$!
python3 -I tests/terminal.py > "$tmp/terminal" 2>&1 & t=$!
python3 -I tests/install.py > "$tmp/install" 2>&1 & i=$!
tools/borrow.sh --check || no "desk/ was changed by hand (tools/borrow.sh)"
wait $e || bad=1; wait $t || bad=1; wait $i || bad=1; cat "$tmp/engine" "$tmp/terminal" "$tmp/install"
if command -v xmllint > /dev/null; then xmllint --noout --nonet root/*.policy 2> /dev/null || no "the polkit policy"; fi
[ $bad = 0 ] && echo "All fine."; exit $bad
