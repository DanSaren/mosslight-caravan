#!/bin/bash
# Opens the window as it is without Mosslight, on a screen that does not exist, and photographs it.
#   tests/window.sh [PICTURE.png]      needs labwc, grim, wlr-randr and quickshell
root=$(dirname "$(dirname "$(realpath "$0")")"); pic=$(realpath -m "${1:-/tmp/caravan-window.png}"); rm -f "$pic"
t=$(mktemp -d /tmp/caravan.XXXX); trap 'rm -rf "$t"' EXIT; mkdir -p "$t/labwc" "$t/run"; chmod 700 "$t/run"
cat > "$t/labwc/autostart" <<A
wlr-randr --output HEADLESS-1 --custom-mode 1200x860
"$root/bin/caravan" window > "$t/log" 2>&1 &
for i in \$(seq 40); do sleep .5; grep -q 'Configuration Loaded' "$t/log" && break; done
sleep 5; grim "$pic"; labwc --exit
A
echo '<?xml version="1.0"?><labwc_config/>' > "$t/labwc/rc.xml"
env -i PATH=/usr/bin HOME="$t" LANG=C.UTF-8 SHELL=/bin/bash XDG_RUNTIME_DIR="$t/run" WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 LIBSEAT_BACKEND=noop \
  WLR_RENDERER=pixman QT_QUICK_BACKEND=software QT_QPA_PLATFORM=wayland timeout 60 dbus-run-session -- labwc -C "$t/labwc" > "$t/labwc.log" 2>&1
bad=$(sed 's/\x1b\[[0-9;]*m//g' "$t/log" | grep -E 'ReferenceError|TypeError|is not a type|not installed|Failed to load|Cannot open|SyntaxError')
[ -z "$bad" ] && [ -s "$pic" ] && grep -q 'Configuration Loaded' "$t/log" && { echo "The window works. Picture: $pic"; exit; }
echo "The window did not work."; cat "$t/log"; tail -5 "$t/labwc.log"; exit 1
