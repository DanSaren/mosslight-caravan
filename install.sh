#!/bin/bash
# Sets up the Caravan that lies in this folder. Safe to run again at any time.
#   ./install.sh               what this computer needs: Mosslight runs this after fetching the Caravan
#   ./install.sh --terminal    without Mosslight: the shop in the terminal. Nothing of it belongs to root
#   ./install.sh --window      without Mosslight: that, and the window
#   ./install.sh --upgrade     the newest release               (caravan upgrade)
#   ./install.sh --remove      take it out again; programs that came from the shop stay
# --yes answers every question
here=$(dirname "$(realpath "$0")"); hand=/usr/local/lib/mosslight-caravan/hand
rule=io.github.dansaren.mosslight-caravan.policy; rules=/usr/share/polkit-1/actions
word=~/.local/bin/caravan; entry=${XDG_DATA_HOME:-$HOME/.local/share}/applications/io.github.dansaren.caravan.desktop
stop() { echo "$1" >&2; exit 1; }
yes=0; what=
for a; do case $a in --yes|-y) yes=1 ;; --terminal|--window|--upgrade|--remove) what=${a#--} ;; *) stop "$(sed -n '2,9s/^# \{0,1\}//p' "$0")" ;; esac; done
# the question goes straight to the terminal, so that nothing can swallow it; without a terminal the answer is no
ask() {
  local a=
  if [ $yes = 0 ]; then { : < /dev/tty; } 2> /dev/null || return 1; printf '\n%s [Y/n] ' "$1" > /dev/tty; read -r a < /dev/tty || return 1; fi
  ! [[ $a =~ ^[Nn] ]]
}
root() { if [ "$EUID" = 0 ]; then "$@"; else sudo "$@"; fi; }
need() {
  local l silent=(); mapfile -t l < <(pacman -T "$@"); [ ${#l[@]} -gt 0 ] || return 0
  echo "Needed from Arch: ${l[*]}"; [ $yes = 0 ] || silent=(--noconfirm)
  root pacman -S --needed "${silent[@]}" "${l[@]}" || stop "That did not work. An update first often helps: sudo pacman -Syu"
}
mosslight() { [ -e "$here/../../bin/mosslight" ] || [ -e ~/.local/bin/mosslight ]; }
[ -n "$what" ] || mosslight || { if [ -e "$entry" ]; then what=window; else what=terminal; fi; }

# the one part that runs as root, where only root can change it. Asks for the password only when there is something to do
rooted() {
  cmp -s "$here/root/hand" "$hand" && cmp -s "$here/root/$rule" "$rules/$rule" && [ "$(stat -c '%U %a' "$hand")" = "root 755" ] && return
  root install -Dm755 -o root -g root "$here/root/hand" "$hand" && root install -Dm644 -o root -g root "$here/root/$rule" "$rules/$rule"
}
# the word "caravan", unless it is somebody else's
named() {
  [ ! -e "$word" ] || [ -L "$word" ] || return 0
  mkdir -p "${word%/*}"; ln -sfn "$here/bin/caravan" "$word"
}

case $what in
  "") named; rooted ;;
  terminal|window)
    mosslight && stop "The Caravan comes with Mosslight: mosslight-update fetches it."
    need python; [ "$EUID" = 0 ] || need sudo
    named
    if [ $what = window ]; then
      need quickshell polkit ttf-crimson-pro adwaita-fonts libnotify; rooted || exit 1
      mkdir -p "${entry%/*}"
      printf '[Desktop Entry]\nType=Application\nName=Caravan\nComment=Good programs and terminal tools, to install with one click\nExec="%s" window\nIcon=%s\nCategories=System;PackageManager;\nKeywords=store;shop;apps;software;install;remove;packages;\n' \
        "$here/bin/caravan" "$here/desk/icons/realm/caravan.png" > "$entry"
    fi
    how="Type caravan"
    case ":$PATH:" in
      *":${word%/*}:"*) ;;
      *) case ${SHELL##*/} in
          fish) fish -c 'fish_add_path ~/.local/bin'; how="Type caravan in a new terminal" ;;
          bash|zsh) rc=~/.${SHELL##*/}rc; [ "${SHELL##*/}" = bash ] || rc=${ZDOTDIR:-$HOME}/.zshrc
            # shellcheck disable=SC2016
            line='export PATH="$HOME/.local/bin:$PATH"'
            if grep -qsF "$line" "$rc" || { ask "Your shell does not look for programs in ~/.local/bin yet. Add that to $rc?" && printf '%s\n' "$line" >> "$rc"; }
            then how="Type caravan in a new terminal. In this one, first: source $rc"; else how="Type $word"; fi ;;
          *) how="Type $word" ;;
        esac ;;
    esac
    echo; echo "The Caravan is here. $how"; [ $what = terminal ] || echo "The window is in your menu." ;;
  upgrade)
    mosslight && exec ~/.local/bin/mosslight-update
    cd "$here" || exit 1
    git symbolic-ref -q HEAD > /dev/null && stop "This copy follows a branch, so somebody works on it: git pull"
    new=$(git ls-remote --tags --refs origin 'v*' | sed 's|.*refs/tags/||' | grep -E '^v[0-9]+(\.[0-9]+)*$' | sort -V | tail -1)
    [ -n "$new" ] || stop "Could not reach $(git remote get-url origin)."
    if [ "$new" = "v$(cat VERSION)" ]; then echo "Caravan ${new#v} is the newest."
    else
      echo "Fetching Caravan $new"
      git fetch -q --depth 1 origin "refs/tags/$new:refs/tags/$new" && git -c advice.detachedHead=false checkout -q "$new" || stop "Could not fetch $new. Did you change files in $here?"
    fi
    # also when nothing is new: the first time may have been cut short
    [ $yes = 0 ] || exec ./install.sh --yes
    exec ./install.sh ;;
  remove)
    "$here/bin/caravan" hook all off 2> /dev/null || rm -f ~/.config/mosslight/terminal/rc.d/caravan-*.sh
    if [ -e "$hand" ] || [ -e "$rules/$rule" ]; then root rm -f "$hand" "$rules/$rule" && root rmdir "${hand%/*}"; fi
    [ "$(readlink "$word")" != "$here/bin/caravan" ] || rm -f "$word"
    rm -f "$entry" "${XDG_CACHE_HOME:-$HOME/.cache}/mosslight/caravan.json"
    # the folder that get.sh made; any other belongs to whoever put it there
    if ! mosslight && [ "$here" = "$(realpath -m "${XDG_DATA_HOME:-$HOME/.local/share}/caravan")" ]; then rm -rf -- "$here"; echo "The Caravan has moved on."; fi ;;
esac
