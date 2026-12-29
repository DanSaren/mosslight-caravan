import QtQuick
import qs.core
// Draws any piece of interface in the current style. The only place that knows how styles draw:
//   art    nine-slice pictures "<role><state>.png" from the style's folder
//   round  soft gradients and rounded corners        block  chunky notched pixels
//   *.qml  the style's own file, given role, state, fill and line
Item {
    id: f
    property string role: "panel"     // panel, tip, btn, field, slot, bar, thumb
    property string look: ""          // "", hover, down, on
    property color fill: role === "field" ? Theme.bg : role === "btn" ? Theme.raised : Theme.panel
    property color line: Theme.edge
    property bool shadow: role === "panel" || role === "tip"
    readonly property var cut: ({ panel: 24, tip: 8, btn: 12, field: 8, slot: 10, thumb: 5, bar: 20 })[role] || 10
    Loader { anchors.fill: parent; active: f.shadow && Theme.shadows && !Theme.block; sourceComponent: Item { Repeater { model: 6; Rectangle { required property int index; anchors { fill: parent; margins: -index * 3; topMargin: -index * 3 + 6; bottomMargin: -index * 3 - 6 } radius: Theme.r + 4 + index * 3; color: "#000000"; opacity: .045 } } } }
    Loader { anchors.fill: parent
        source: /\.qml$/.test(Theme.surface) ? Theme.dir + Theme.surface : ""
        sourceComponent: source != "" ? undefined : Theme.art ? art : Theme.block ? block : round
        onLoaded: if (source != "") ["role", "look", "fill", "line"].forEach(k => item[k] = Qt.binding(() => f[k])) }
    Component { id: art; BorderImage {
        source: Theme.pic(f.role + (f.look && !(f.role === "slot" || f.role === "tip" || f.role === "panel" || f.role === "bar") ? "-" + f.look : ""))
        border { left: f.role === "bar" ? 32 : f.cut; right: f.role === "bar" ? 32 : f.cut; top: f.cut; bottom: f.cut }
        horizontalTileMode: f.role === "panel" || f.role === "bar" ? BorderImage.Repeat : BorderImage.Stretch; verticalTileMode: f.role === "panel" ? BorderImage.Repeat : BorderImage.Stretch } }
    Component { id: round; Rectangle { radius: Math.min(f.role === "panel" ? Theme.r + 4 : Theme.r * .75, height / 2); readonly property bool big: f.role === "panel" || f.role === "tip" || f.role === "bar"; readonly property real solid: big ? Math.max(.3, Theme.look.opacity / 100) : f.role === "btn" || f.role === "slot" ? Math.max(.5, Theme.look.opacity / 100) : 1
        readonly property color c: f.look === "down" ? Theme.edge : f.look === "on" ? (f.role === "field" ? f.fill : Qt.tint(f.fill, Qt.alpha(Theme.accent, .3))) : f.look === "hover" ? Qt.lighter(f.fill, 1.25) : f.fill
        border { width: f.look === "on" ? Math.max(1.5, Theme.look.lineWidth) : Theme.look.lineWidth; color: f.look === "on" ? Theme.accent : Qt.alpha(f.line, Theme.look.line / 100) }
        gradient: Gradient { GradientStop { position: 0; color: Qt.alpha(Qt.lighter(c, 1 + Theme.look.gloss / 100), solid) } GradientStop { position: big ? .5 : 1; color: Qt.alpha(c, solid) } GradientStop { position: 1; color: Qt.alpha(c, solid) } } } }
    Component { id: block; Item { readonly property int u: f.role === "panel" ? 3 : 2; readonly property color l: f.look === "on" || f.look === "hover" ? Theme.accent : f.line; readonly property color c: f.look === "down" ? Theme.edge : f.look === "on" && f.role === "btn" ? Qt.tint(f.fill, Qt.alpha(Theme.accent, .35)) : f.fill
        Rectangle { x: u; width: parent.width - 2 * u; height: parent.height; color: l } Rectangle { y: u; width: parent.width; height: parent.height - 2 * u; color: l }
        Rectangle { x: 2 * u; y: u; width: parent.width - 4 * u; height: parent.height - 2 * u; color: c } Rectangle { x: u; y: 2 * u; width: parent.width - 2 * u; height: parent.height - 4 * u; color: c }
        Rectangle { visible: f.role === "btn"; x: 2 * u; y: u; width: parent.width - 4 * u; height: u; color: Qt.lighter(c, 1.4) } } }
}
