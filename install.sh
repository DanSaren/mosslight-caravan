#!/bin/bash
# Puts the one part of the Caravan that runs as root where only root can change it, and tells polkit about it.
# Mosslight runs this after fetching the Caravan. It asks for your password only when there is something to do.
#   ./install.sh           set it up            ./install.sh --remove   take it out again
here=$(dirname "$(realpath "$0")"); hand=/usr/local/lib/mosslight-caravan/hand
rule=io.github.dansaren.mosslight-caravan.policy; rules=/usr/share/polkit-1/actions
if [ "$1" = --remove ]; then
  if [ -e "$hand" ] || [ -e "$rules/$rule" ]; then sudo rm -f "$hand" "$rules/$rule" && sudo rmdir "${hand%/*}"; fi
  rm -f ~/.config/mosslight/terminal/rc.d/caravan-*.sh ~/.cache/mosslight/caravan.json
  exit
fi
cmp -s "$here/root/hand" "$hand" && cmp -s "$here/root/$rule" "$rules/$rule" && [ "$(stat -c '%U %a' "$hand")" = "root 755" ] && exit 0
sudo install -Dm755 -o root -g root "$here/root/hand" "$hand" && sudo install -Dm644 -o root -g root "$here/root/$rule" "$rules/$rule"
