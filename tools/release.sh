#!/bin/bash
# Publishes a new release:   tools/release.sh 1.1.0
# First write what is new under "## 1.1.0" in CHANGELOG.md. Every Mosslight takes the newest release with its next
# mosslight-update, whatever its own version is; everybody else with caravan upgrade.
cd "$(dirname "$(realpath "$0")")/.." || exit 1
stop() { echo "$1" >&2; exit 1; }
v=$1; [[ $v =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || stop "Which version? For example: tools/release.sh 1.1.0 (now: $(cat VERSION))"
[ "$(git symbolic-ref -q --short HEAD)" = main ] || stop "Releases are made from main."
git rev-parse -q --verify "refs/tags/v$v" > /dev/null && stop "v$v exists already."
grep -q "^## $v\b" CHANGELOG.md || stop "CHANGELOG.md says nothing about $v."
other=$(git status --porcelain | grep -vE '^.. (CHANGELOG\.md|VERSION)$'); [ -z "$other" ] || stop "Commit these first:"$'\n'"$other"
git fetch -q origin main && [ "$(git rev-list --count HEAD..origin/main)" = 0 ] || stop "GitHub has something this copy does not. First: git pull --rebase"
tests/check.sh || stop "Not released."
echo "$v" > VERSION; git add VERSION CHANGELOG.md; git diff --cached --quiet || git commit -qm "Release $v"
# a plain tag: for one with a text of its own, a shallow clone warns that it "is not a commit"
git tag "v$v" && git push -q origin main "v$v" && echo "v$v is on its way."
