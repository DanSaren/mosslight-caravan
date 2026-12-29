#!/bin/bash
# The Caravan for any Arch Linux, with or without a desktop:
#   curl -fsSL https://raw.githubusercontent.com/DanSaren/mosslight-caravan/main/get.sh | bash
# It asks whether you want the window as well. To say so beforehand:   ... | bash -s -- --terminal     (or --window; --yes)
main() {
  set -e
  local repo=${CARAVAN_REPO:-https://github.com/DanSaren/mosslight-caravan} dir=${XDG_DATA_HOME:-$HOME/.local/share}/caravan v=$CARAVAN_VERSION a=
  stop() { echo "$1" >&2; exit 1; }
  command -v pacman > /dev/null || stop "The Caravan sells what Arch Linux has; there is no pacman here."
  [ "$EUID" = 0 ] || command -v sudo > /dev/null || stop "The Caravan installs with sudo. As root: pacman -S sudo, then allow your user to use it (visudo)."
  if [ -e ~/.local/bin/mosslight ]; then echo "You have Mosslight, and the Caravan comes with it."; exec ~/.local/bin/mosslight-update; fi
  if [ -e "$dir/.git" ]; then echo "It is here already; bringing it up to date."; "$dir/install.sh" --upgrade; [ $# = 0 ] || exec "$dir/install.sh" "$@"; exit; fi
  if [ -r /dev/tty ] && { : < /dev/tty; } 2> /dev/null; then exec < /dev/tty; fi   # questions go to you, not to curl
  if ! [[ " $* " =~ " --window "|" --terminal " ]]; then
    # a window only makes sense where windows are
    if [ -n "$WAYLAND_DISPLAY$DISPLAY" ] && ! [[ " $* " =~ " --yes "|" -y " ]]; then read -rp "The Caravan lives in your terminal. A window with pictures as well? [Y/n] " a || a=n; else a=n; fi
    if [[ $a =~ ^[Nn] ]]; then set -- "$@" --terminal; else set -- "$@" --window; fi
  fi
  root() { if [ "$EUID" = 0 ]; then "$@"; else sudo "$@"; fi; }
  command -v git > /dev/null || root pacman -S --needed --noconfirm git || stop "Git is needed. An update first often helps: sudo pacman -Syu"
  [ -n "$v" ] || v=$(git ls-remote --tags --refs "$repo" 'v*' | sed 's|.*refs/tags/||' | grep -E '^v[0-9]+(\.[0-9]+)*$' | sort -V | tail -1)
  [ -n "$v" ] || stop "Could not find a release at $repo."
  echo "Fetching Caravan $v into $dir (a few megabytes)"
  git -c advice.detachedHead=false clone --progress --depth 1 -b "$v" "$repo" "$dir"
  exec "$dir/install.sh" "$@"
}
main "$@"   # at the very end, so that half a download does nothing
