import QtQuick
import qs.core
Item {
    id: f
    property alias text: i.text; property alias input: i; property string hint; property string icon: ""
    signal accepted
    implicitHeight: 34; implicitWidth: 200; clip: true
    Surface { anchors.fill: parent; role: "field"; look: i.activeFocus ? "on" : "" }
    Icon { id: ic; visible: f.icon !== ""; name: f.icon || "lens"; size: 20; x: 9; anchors.verticalCenter: parent.verticalCenter }
    TextInput { id: i; anchors { fill: parent; leftMargin: f.icon ? 36 : 11; rightMargin: x_.visible ? 30 : 11 } clip: true; verticalAlignment: TextInput.AlignVCenter; color: Theme.text; selectByMouse: true; selectionColor: Theme.accent; selectedTextColor: Theme.bg; font { family: Theme.font; pixelSize: Theme.fs } onAccepted: f.accepted()
        Label { visible: !i.text; text: f.hint; faint: true; anchors.verticalCenter: parent.verticalCenter; font: i.font; width: parent.width; elide: Text.ElideRight } }
    HoverHandler { cursorShape: Qt.IBeamCursor }
    Label { id: x_; visible: f.icon === "lens" && i.text !== ""; text: "✕"; faint: !xa.containsMouse; anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } MouseArea { id: xa; anchors { fill: parent; margins: -8 } hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { i.text = ""; i.forceActiveFocus() } } }
    // right-click: cut, copy, paste
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.RightButton; onClicked: m => { i.forceActiveFocus(); pop.show(m.x, m.y) } }
    MenuPopup { id: pop; items: [ { t: "Cut", icon: "scissors", key: "Ctrl + X", off: !i.selectedText, f: () => i.cut() }, { t: "Copy", icon: "copy", key: "Ctrl + C", off: !i.selectedText, f: () => i.copy() }, { t: "Paste", icon: "paste", key: "Ctrl + V", off: !i.canPaste, f: () => i.paste() }, { line: true }, { t: "Select all", key: "Ctrl + A", off: !i.text, f: () => i.selectAll() } ] }
}
