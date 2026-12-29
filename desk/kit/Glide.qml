import QtQuick
import qs.core
// The mouse wheel for anything that scrolls. Scroll has one; put one beside a Flickable, ListView or GridView with a
// scroll bar of its own. One place for all windows, because Wayland reports a wheel as a touchpad, which a plain
// WheelHandler does not listen to.
Item { id: g
    required property Flickable view
    readonly property real least: view.originY; readonly property real most: Math.max(least, least + view.contentHeight - view.height)
    readonly property real notch: Math.max(60, Math.min(120, view.height * .25))   // how far one click of the wheel goes
    property real goal
    function by(d, soft) { goal = Math.max(least, Math.min(most, (run.running ? goal : view.contentY) + d)); if (soft && Theme.ms) run.restart(); else { run.stop(); view.contentY = goal } }
    function stop() { run.stop() }
    NumberAnimation { id: run; target: g.view; property: "contentY"; to: g.goal; duration: Theme.ms; easing.type: Easing.OutCubic }
    // Two fingers on a touchpad scroll in phases, and the page follows them; a wheel has none, and counts in clicks of 120.
    // Its pixelDelta is far too small to go by. Ctrl and wheel is left for zooming
    WheelHandler { parent: g.view; acceptedDevices: PointerDevice.AllDevices; acceptedModifiers: Qt.NoModifier; enabled: g.most > g.least
        onWheel: e => { if (e.phase !== Qt.NoScrollPhase) g.by(-e.pixelDelta.y, false); else if (e.angleDelta.y) g.by(-e.angleDelta.y / 120 * g.notch, true) } }
}
