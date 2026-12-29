import QtQuick
import qs.core
// Only the switch. Check.qml adds words to it.
Item { id: c; property bool on; property bool hot: false; implicitWidth: 46; implicitHeight: 24
    Surface { anchors.fill: parent; role: "field"; look: c.hot ? "on" : "" }
    Rectangle { anchors { fill: parent; margins: 3 } radius: Theme.art ? 2 : Theme.block ? 0 : height / 2; color: Theme.accent2; opacity: c.on ? (Theme.art ? .35 : 1) : 0; Behavior on opacity { NumberAnimation { duration: Theme.ms } } }
    Item { x: c.on ? 23 : 1; width: 22; height: 24; Behavior on x { NumberAnimation { duration: Theme.ms; easing.type: Easing.OutBack } }
        Image { visible: Theme.art; anchors.centerIn: parent; source: Theme.pic(c.on ? "knob-on" : "knob") }
        Rectangle { visible: !Theme.art; anchors.centerIn: parent; width: 16; height: 16; radius: Theme.block ? 0 : 8; color: c.on ? Theme.bg : Theme.dim } } }
