#!/bin/bash
# Paints art/caravan-<hour>.jpg afresh. Needs Mosslight beside it (or its folder as $MOSSLIGHT), gcc, libjpeg and zlib.
#   art/paint.sh                 all four hours, as they are in the repository
#   art/paint.sh dusk 960 225 /tmp   a small one to look at
here=$(dirname "$(realpath "$0")"); render=${MOSSLIGHT:-$HOME/mosslight}/render; out=${4:-$here}
[ -e "$render/world.h" ] || { echo "Where is Mosslight? Set MOSSLIGHT to its folder." >&2; exit 1; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
gcc -O3 -march=native -ffast-math -pthread -Wno-unused-function -Wno-format-truncation -o "$tmp/paint" "$render/worlds.c" "$here/caravan.c" -I"$render" -I"$render/worlds" -ljpeg -lz -lm || exit 1
for hour in ${1:-dawn day dusk night}; do
  MOSS_SCALE=${MOSS_SCALE:-1.25} "$tmp/paint" caravan "${2:-2048}" "${3:-480}" "$tmp" "$hour" && cp "$tmp/$hour.jpg" "$out/caravan-$hour.jpg"
done
