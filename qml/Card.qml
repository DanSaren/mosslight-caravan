import QtQuick
import qs.core
import qs.kit

// One ware on the shelf. The whole card opens its page; the button at the end does the obvious thing.
Item {
    id: c
    property var ware: ({})
    property bool sample: false; property bool packed: false; property bool chosen: false
    signal opened; signal remove
    readonly property bool hot: over.containsMouse || chosen
    readonly property int shown: sample ? 132 : 0

    Rectangle {
        anchors.fill: parent; radius: Theme.block ? 0 : Math.max(Theme.r, 5)
        color: c.hot ? Theme.raised : Qt.alpha(Theme.panel, .8)
        border { width: 1; color: c.chosen ? Theme.accent : Qt.alpha(Theme.edge, c.hot ? .8 : .35) }
        Behavior on color { ColorAnimation { duration: Theme.ms * .6 } }
    }
    MouseArea {
        id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: m => m.button === Qt.RightButton ? menu.show(m.x, m.y) : c.opened()
    }

    Loader { active: c.sample; x: 6; y: 6; width: parent.width - 12; height: c.shown - 6; sourceComponent: Sample { pkg: c.ware.pkg || ""; size: 10 } }
    Token { id: token; visible: !c.sample; x: 14; y: 14; size: 52; ware: c.ware }

    Column {
        x: c.sample ? 16 : 80; y: c.shown + (c.sample ? 10 : 13); width: parent.width - x - 14; spacing: 1
        Row {
            width: parent.width; spacing: 8
            Label { text: c.ware.name || ""; strong: true; add: 1; width: Math.min(implicitWidth, parent.width); elide: Text.ElideRight }
            Label { visible: c.sample && c.ware.word !== c.ware.name; anchors.baseline: parent.children[0].baseline; text: c.ware.word || ""; color: Theme.accent2; add: -1; font.family: Theme.mono }
        }
        Label { width: parent.width; text: c.ware.hint || ""; faint: true; add: -1; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
    }
    Renown { anchors { left: parent.left; leftMargin: c.sample ? 16 : 80; bottom: parent.bottom; bottomMargin: 17 } ware: c.ware; visible: !c.packed && !deal.wide }
    Label { visible: c.packed && !deal.wide; anchors { left: parent.left; leftMargin: 80; bottom: parent.bottom; bottomMargin: 16 } text: Stock.bytes(c.ware.room); faint: true; add: -2 }

    Row {
        anchors { right: parent.right; rightMargin: 12; bottom: parent.bottom; bottomMargin: 10 } spacing: 6
        Btn { visible: c.packed && !deal.wide; flat: true; icon: "trash"; height: 30; tip: "Remove"; onClicked: c.remove() }
        Deal { id: deal; ware: c.ware; room: c.width - (c.sample ? 28 : 92) }
    }
    MenuPopup {
        id: menu
        items: [
            { t: "Look closer", icon: "lens", f: () => c.opened() },
            Stock.canOpen(c.ware) ? { t: "Open", icon: "door", f: () => Stock.open(c.ware) } : null,
            !c.ware.here ? { t: "Install", icon: "download", off: !!Stock.job(c.ware) || !!c.ware.absent, f: () => Stock.install(c.ware) } : null,
            c.ware.url ? { t: "Its web page", icon: "globe", f: () => Qt.openUrlExternally(c.ware.url) } : null,
            c.ware.here && !c.ware.stays ? { line: true } : null,
            c.ware.here && !c.ware.stays ? { t: "Remove", icon: "trash", danger: true, off: !!Stock.job(c.ware), f: () => c.remove() } : null
        ].filter(i => i)
    }
}
