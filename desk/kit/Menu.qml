import QtQuick
import qs.core
// The body of a context menu. items: [{ t, icon, key, f, off, danger, on, line, row: [{t, f, on}] }]
Item {
    id: m
    property var items: []
    property int at: -1
    signal done
    implicitWidth: Math.max(210, Math.min(460, wide.reduce((a, b) => Math.max(a, b), 0) + 24)); implicitHeight: col.height + 20
    readonly property var wide: items.map(i => i.line ? 0 : met.advanceWidth(i.t) + 64 + (i.key ? met.advanceWidth(i.key) + 20 : 0) + (i.row ? i.row.reduce((a, b) => a + Math.max(28, met.advanceWidth(b.t) + 16) + 4, 0) : 0))
    FontMetrics { id: met; font { family: Theme.font; pixelSize: Theme.fs; weight: Font.Medium } }
    function pick(i) { if (!i || i.off || i.line || i.row) return; m.done(); i.f() }
    function step(d) { var n = at; for (var k = 0; k < items.length; k++) { n = (n + d + items.length) % items.length; if (!items[n].line && !items[n].off && !items[n].row) { at = n; return } } }
    Keys.onDownPressed: step(1)
    Keys.onUpPressed: { if (at < 0) at = 0; step(-1) }
    Keys.onReturnPressed: pick(items[at])
    Keys.onEscapePressed: done()
    Surface { anchors.fill: parent; role: "tip"; shadow: true }
    Column { id: col; x: 8; y: 10; width: parent.width - 16
        Repeater { model: m.items
            Item { id: it; required property var modelData; required property int index; readonly property var d: modelData; width: col.width; height: d.line ? 10 : 32; opacity: d.off ? .4 : 1
                Rectangle { visible: !!it.d.line; width: parent.width - 12; x: 6; height: 1; anchors.verticalCenter: parent.verticalCenter; color: Qt.alpha(Theme.edge, .5) }
                Rectangle { anchors.fill: parent; visible: !it.d.line && m.at === it.index; radius: Theme.r * .6; color: it.d.danger ? Qt.alpha(Theme.danger, .28) : Qt.alpha(Theme.accent, .2); Rectangle { width: 3; height: parent.height; color: it.d.danger ? Theme.danger : Theme.accent } }
                Icon { visible: !!it.d.icon; name: it.d.icon || "app"; size: 20; x: 10; anchors.verticalCenter: parent.verticalCenter }
                Label { visible: !it.d.line; x: 40; anchors.verticalCenter: parent.verticalCenter; text: (it.d.on ? "✓ " : "") + (it.d.t || ""); color: it.d.danger ? Theme.alarm : Theme.text }
                Label { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } text: it.d.key || ""; faint: true; add: -2 }
                MouseArea { anchors.fill: parent; enabled: !it.d.line; hoverEnabled: true; cursorShape: it.d.off || it.d.row ? Qt.ArrowCursor : Qt.PointingHandCursor; onEntered: m.at = it.d.off || it.d.row ? -1 : it.index; onClicked: m.pick(it.d) }
                Row { visible: !!it.d.row; anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } spacing: 4; Repeater { model: it.d.row || []; Btn { required property var modelData; width: Math.max(28, met.advanceWidth(modelData.t) + 16); height: 26; text: modelData.t; on: !!modelData.on; onClicked: { m.done(); modelData.f() } } } } } } }
}
