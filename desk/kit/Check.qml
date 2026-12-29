import QtQuick
import qs.core
Item {
    id: c
    property string text; property string hint; property bool on
    signal toggled(bool v)
    implicitHeight: hint ? 48 : 34; implicitWidth: 420; activeFocusOnTab: true
    Switch { on: c.on; hot: c.activeFocus || a.containsMouse; anchors.verticalCenter: parent.verticalCenter }
    Column { x: 60; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 60; Label { width: parent.width; elide: Text.ElideRight; text: c.text } Label { visible: c.hint !== ""; text: c.hint; faint: true; add: -2; width: parent.width; elide: Text.ElideRight } }
    MouseArea { id: a; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.toggled(!c.on) }
    Keys.onSpacePressed: toggled(!on)
    Accessible.role: Accessible.CheckBox; Accessible.name: text; Accessible.checked: on
}
