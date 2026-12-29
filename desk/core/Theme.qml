pragma Singleton
import Quickshell
import QtQuick

// The colours and pieces the shop is drawn with: Mosslight's Old realms, or its Dawn chapel where the desktop is a light one.
Singleton {
    id: t
    readonly property bool light: Qt.styleHints.colorScheme === Qt.Light
    readonly property var p: light
        ? { bg: "#efe6d2", panel: "#e5d8bd", raised: "#f6eedb", edge: "#b08a3e", text: "#3a2a18", dim: "#6b5840", accent: "#a35f0c", accent2: "#2f7f86", danger: "#b8322a" }
        : { bg: "#12100d", panel: "#1f1a15", raised: "#352b20", edge: "#8c6a38", text: "#f5e9cd", dim: "#c6b48f", accent: "#edb54a", accent2: "#8fb567", danger: "#e0604a" }
    readonly property color bg: p.bg
    readonly property color panel: p.panel
    readonly property color raised: p.raised
    readonly property color edge: p.edge
    readonly property color text: p.text
    readonly property color dim: p.dim
    readonly property color accent: p.accent
    readonly property color accent2: p.accent2
    readonly property color danger: p.danger
    readonly property color alarm: light ? danger : Qt.lighter(danger, 1.25)

    readonly property string dir: "file://" + Quickshell.shellDir + "/styles/" + (light ? "dawn" : "realms") + "/"
    function pic(name) { return dir + name + ".png" }
    readonly property string surface: "art"
    readonly property bool art: true
    readonly property bool block: false
    readonly property string scene: "rendered"
    readonly property string icons: "realm"
    readonly property var look: ({ opacity: 100, gloss: 14, line: 50, lineWidth: 1 })
    readonly property bool shadows: true
    readonly property int r: 4
    readonly property int ms: 180

    readonly property int fs: 17
    readonly property string font: "Crimson Pro"
    readonly property string titleFont: "Cinzel"
    readonly property string mono: "Adwaita Mono"
    FontLoader { source: "file://" + Quickshell.shellDir + "/fonts/Cinzel-Bold.ttf" }

    // the same hours as Mosslight keeps
    readonly property string phase: clock.hours < 6 || clock.hours >= 20 ? "night" : clock.hours < 9 ? "dawn" : clock.hours < 17 ? "day" : "dusk"
    SystemClock { id: clock; precision: SystemClock.Hours }
}
