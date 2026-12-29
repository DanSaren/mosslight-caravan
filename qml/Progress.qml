import QtQuick
import qs.core
import qs.kit

// How a job is getting on, with a way to call it off for as long as nothing has changed.
Item {
    id: p
    property var job: null
    implicitWidth: 200; implicitHeight: 30
    Surface { anchors.fill: parent; role: "field" }
    Rectangle {
        x: 3; y: 3; height: parent.height - 6; radius: Theme.block || Theme.art ? 2 : height / 2
        width: p.job ? Math.max(0, Math.min(1, p.job.part)) * (p.width - 6) : 0
        color: Qt.alpha(p.job && p.job.op === "remove" ? Theme.danger : Theme.accent, Theme.light ? .45 : .38)
        Behavior on width { NumberAnimation { duration: Theme.ms; easing.type: Easing.OutCubic } }
    }
    Label { anchors { left: parent.left; leftMargin: 12; right: cross.left; verticalCenter: parent.verticalCenter } elide: Text.ElideRight; add: -1; text: p.job ? Stock.saying(p.job) : "" }
    Btn { id: cross; visible: !!p.job && Stock.canStop(p.job); width: visible ? implicitWidth : 8; anchors { right: parent.right; rightMargin: 2; verticalCenter: parent.verticalCenter } flat: true; height: 26; icon: "cross"; iconSize: 14; tip: "Call it off"; onClicked: Stock.stop(p.job) }
}
