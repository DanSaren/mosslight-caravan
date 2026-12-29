pragma Singleton
import Quickshell
import Quickshell.Io
import QtQuick

// What the shop and the parts in kit/ ask of the desktop around them, by the names Mosslight has for it.
Singleton {
    id: a
    property var popup: null            // the menu that is open
    readonly property var menuAt: null  // Mosslight's desktop has menus of its own as well
    function closePopup() { if (popup) popup.open = false }
    function closed(ctx) { Qt.quit() }  // one window, and that is all there is

    function run(cmd) { Quickshell.execDetached(cmd) }
    function notify(title, body) { run(["notify-send", "-a", "Caravan", "-i", Quickshell.shellDir + "/icons/realm/caravan.png", title, body || ""]) }
    function note(where, level, text) { console.warn(where + ": " + text) }
    function blip(name) { }             // no sounds outside of Mosslight
    function launchApp(e) { if (e.runInTerminal) terminal(e.command); else e.execute() }

    // Every desktop has its own terminal, and each wants to be told differently what to run
    readonly property string finder: `
for t in "$TERMINAL" xdg-terminal-exec foot kitty alacritty ghostty wezterm konsole ptyxis kgx gnome-terminal xfce4-terminal xterm; do
  [ -n "$t" ] && command -v "$t" > /dev/null || continue
  case \${t##*/} in
    xdg-terminal-exec|foot|kitty) exec "$t" "$@" ;;
    ptyxis|kgx|gnome-terminal) exec "$t" -- "$@" ;;
    wezterm) exec "$t" start -- "$@" ;;
    xfce4-terminal) exec "$t" -x "$@" ;;
    *) exec "$t" -e "$@" ;;
  esac
done
notify-send -a Caravan "No terminal found" "Set TERMINAL to the one you use."`
    function terminal(args) { run(["sh", "-c", finder, "caravan"].concat(args)) }
}
