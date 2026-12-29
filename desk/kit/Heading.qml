import QtQuick
import qs.core
// The name of a group: a small stone, the words, and a line that fades out. Things in it go to the right end.
Item { id: h; property string text; property string note: ""; default property alias kids: end.data
    implicitHeight: 34; implicitWidth: 300
    Rectangle { id: gem; x: 2; anchors.verticalCenter: parent.verticalCenter; width: 7; height: 7; rotation: Theme.block ? 0 : 45; color: Theme.accent }
    Text { id: t; x: 20; anchors.verticalCenter: parent.verticalCenter; text: h.text; color: Theme.accent; textFormat: Text.PlainText; font { family: Theme.titleFont; pixelSize: Theme.fs + 1; weight: Font.Bold } }
    Label { id: n; anchors { left: t.right; leftMargin: 12; verticalCenter: parent.verticalCenter } text: h.note; faint: true; add: -2 }
    Rectangle { x: n.x + n.width + (h.note ? 14 : 2); width: Math.max(0, end.x - x - (end.width ? 14 : 0)); height: 1; anchors.verticalCenter: parent.verticalCenter; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Qt.alpha(Theme.edge, .5) } GradientStop { position: 1; color: Qt.alpha(Theme.edge, end.width ? .3 : 0) } } }
    Row { id: end; anchors { right: parent.right; verticalCenter: parent.verticalCenter } spacing: 8 }
}
