#!/bin/bash
# The window looks the same on every desktop because it is made of Mosslight's own parts. This copies those it needs, and
# only those, from a Mosslight on this computer into desk/. They are never changed here: change them there, and run it again.
#   tools/borrow.sh [FOLDER]     (~/mosslight)          tools/borrow.sh --check     whether somebody did change them here
cd "$(dirname "$(realpath "$0")")/../desk" || exit 1
if [ "$1" = --check ]; then exec sha256sum --quiet -c BORROWED; fi
from=$(realpath "${1:-$HOME/mosslight}"); [ -d "$from/shell/kit" ] || { echo "There is no Mosslight in $from." >&2; exit 1; }
rm -rf kit icons styles fonts; mkdir -p kit icons/realm styles fonts
for k in Btn Check Choice Field Glide Heading Hint HoverTip Icon Label Menu MenuPopup Plate Scroll Surface Switch; do cp "$from/shell/kit/$k.qml" kit/; done
# every icon that is named in the window, in the parts themselves or on a shelf
names=$(cat ../qml/*.qml kit/*.qml ../catalogue/*/*.json | grep -oE '"[a-z]+"' | tr -d '"' | sort -u)
for i in $names app caravan; do [ -e "$from/shell/icons/realm/$i.png" ] && cp "$from/shell/icons/realm/$i.png" icons/realm/; done
for s in realms dawn; do mkdir styles/$s; for p in btn{,-down,-hover,-on} field{,-on} panel tip thumb{,-hover} knob{,-on}; do cp "$from/shell/styles/$s/$p.png" styles/$s/; done; done
cp "$from"/fonts/Cinzel* fonts/
{ echo "# From Mosslight $(cat "$from/VERSION") ($(git -C "$from" rev-parse --short HEAD)), by tools/borrow.sh. Not to be changed here."
  find kit icons styles fonts -type f | sort | xargs sha256sum; } > BORROWED
echo "$(grep -vc '^#' BORROWED) files, $(du -sh . | cut -f1)"
