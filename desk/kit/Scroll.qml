import QtQuick
import qs.core
// A draggable scroll bar, and the mouse wheel for what it scrolls (Glide). Put it beside a Flickable, ListView or GridView with the same parent.
Item {
    id: s
    required property Flickable target
    property bool across: false
    readonly property real size: across ? target.visibleArea.widthRatio : target.visibleArea.heightRatio
    readonly property real pos: across ? target.visibleArea.xPosition : target.visibleArea.yPosition
    readonly property real run: across ? width : height
    readonly property real thumb: Math.max(30, run * size)
    visible: target.visible && size > 0 && size < .999
    x: across ? target.x : target.x + target.width + 3; y: across ? target.y + target.height + 3 : target.y
    width: across ? target.width : 11; height: across ? 11 : target.height
    Glide { id: gl; view: s.target }
    function go(p) { gl.stop(); var f = Math.max(0, Math.min(1, p / Math.max(1, run - thumb))); if (across) target.contentX = target.originX + f * (target.contentWidth - target.width); else target.contentY = target.originY + f * (target.contentHeight - target.height) }
    Rectangle { anchors.fill: parent; radius: Theme.art || Theme.block ? 0 : 5.5; color: Qt.alpha(Theme.bg, .6); opacity: m.containsMouse || m.pressed ? 1 : .4 }
    Item { id: th; readonly property real p: s.size < 1 ? s.pos / (1 - s.size) * (s.run - s.thumb) : 0; x: s.across ? p : 1; y: s.across ? 1 : p; width: s.across ? s.thumb : 9; height: s.across ? 9 : s.thumb
        Surface { visible: Theme.art; role: "thumb"; look: m.containsMouse || m.pressed ? "hover" : ""; anchors.fill: parent }
        Rectangle { visible: !Theme.art; anchors.fill: parent; radius: Theme.block ? 0 : 4.5; color: m.pressed ? Theme.accent : m.containsMouse ? Theme.edge : Qt.alpha(Theme.edge, .7) } }
    MouseArea { id: m; anchors { fill: parent; leftMargin: -2; rightMargin: -3 } hoverEnabled: true; preventStealing: true; property real grab: 0
        function at(e) { return s.across ? e.x : e.y }
        onPressed: e => { var q = at(e), t = th.p; grab = q >= t && q <= t + s.thumb ? q - t : s.thumb / 2; s.go(q - grab) }
        onPositionChanged: e => { if (pressed) s.go(at(e) - grab) }
        onWheel: w => gl.by(-w.angleDelta.y / 120 * gl.notch, true) }
}
