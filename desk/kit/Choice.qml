import QtQuick
import qs.core
// One of a few, side by side in one strip: options are [value, words] or [value, words, icon]. Wraps when there is no room.
Item { id: c; property var options: []; property var value; property int most: 10000; signal chosen(var v)
    readonly property real full: { var s = 6; for (var i = 0; i < rp.count; i++) s += rp.itemAt(i) ? rp.itemAt(i).width + 2 : 0; return s }
    implicitWidth: Math.min(most, full); implicitHeight: fl.height + 6
    Surface { anchors.fill: parent; role: "field" }
    Flow { id: fl; x: 3; y: 3; width: parent.width - 4; spacing: 2
        Repeater { id: rp; model: c.options; Item { id: o; required property var modelData; readonly property bool on: c.value === modelData[0]; width: Math.ceil(r.width) + 26; height: 30; activeFocusOnTab: true
            Rectangle { anchors.fill: parent; radius: Theme.block ? 0 : Theme.art ? 3 : Theme.r * .6; color: o.on ? Qt.alpha(Theme.accent, Theme.light ? .34 : .24) : Qt.alpha(Theme.accent, a.containsMouse || o.activeFocus ? .1 : 0); border { width: o.on ? 1 : 0; color: Qt.alpha(Theme.accent, .75) } Behavior on color { ColorAnimation { duration: Theme.ms * .6 } } }
            Row { id: r; anchors.centerIn: parent; spacing: 6; Icon { visible: !!o.modelData[2]; name: o.modelData[2] || "app"; size: 20; anchors.verticalCenter: parent.verticalCenter } Label { anchors.verticalCenter: parent.verticalCenter; text: o.modelData[1]; add: -1; strong: o.on; faint: !o.on && !a.containsMouse } }
            MouseArea { id: a; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.chosen(o.modelData[0]) }
            Keys.onSpacePressed: c.chosen(modelData[0])
            Keys.onReturnPressed: c.chosen(modelData[0]) } } }
}
