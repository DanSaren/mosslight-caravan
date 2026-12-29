import QtQuick
import qs.core
Item {
    id: b
    property string text; property string icon; property bool on; property bool danger; property int iconSize: 20; property bool flat: false; property string tip: ""
    property bool spin: false   // the icon turns once when it is pressed
    property alias hovered: a.containsMouse
    signal clicked; signal menu(real x, real y); signal wheel(int steps)
    implicitWidth: row.width + (text ? 26 : 16); implicitHeight: 34
    activeFocusOnTab: true; opacity: enabled ? 1 : .4
    readonly property string look: a.pressed ? "down" : on ? "on" : a.containsMouse || activeFocus ? "hover" : ""
    Surface { anchors.fill: parent; role: "btn"; shadow: false; look: b.look; line: b.danger ? Theme.danger : Theme.edge; opacity: b.flat && !b.look ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms * .7 } } }
    Rectangle { visible: b.danger; anchors { fill: parent; margins: 3 } radius: Theme.r * .5; color: Qt.alpha(Theme.danger, Theme.light ? .10 : .22) }
    Row { id: row; anchors.centerIn: parent; anchors.verticalCenterOffset: a.pressed ? 1 : 0; spacing: 8
        Icon { id: bi; RotationAnimation { id: turn; target: bi; from: 0; to: 360; duration: 520; easing.type: Easing.OutBack; easing.overshoot: .7 } visible: b.icon !== ""; name: b.icon || "app"; size: b.iconSize; anchors.verticalCenter: parent.verticalCenter; scale: a.containsMouse && !a.pressed ? 1.12 : 1; Behavior on scale { NumberAnimation { duration: Theme.ms; easing.type: Easing.OutBack } } }
        Text { visible: b.text !== ""; text: b.text; color: b.danger ? Theme.alarm : Theme.text; anchors.verticalCenter: parent.verticalCenter; font { family: Theme.font; pixelSize: Theme.fs; weight: Font.DemiBold } textFormat: Text.PlainText } }
    MouseArea { id: a; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: m => m.button === Qt.RightButton ? b.menu(m.x, m.y) : (b.spin && Theme.ms ? turn.restart() : 0, b.clicked()); onWheel: w => { if (w.angleDelta.y) b.wheel(w.angleDelta.y > 0 ? 1 : -1); w.accepted = false } }
    HoverTip { text: b.tip; over: a.containsMouse }
    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()
    Accessible.role: Accessible.Button; Accessible.name: text || tip || icon
}
