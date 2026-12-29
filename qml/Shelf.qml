import QtQuick
import qs.core
import qs.kit

// The wares themselves, as many columns as fit. Only the cards in sight exist.
FocusScope {
    id: s
    property var wares: []
    property bool samples: false        // large cards that show what a terminal tool looks like
    property bool packed: false         // what is installed: with a way to remove it
    property string nothing: ""
    signal chosen(string pkg); signal remove(var ware)
    function enter() { if (!wares.length) return; grid.forceActiveFocus(); if (grid.currentIndex < 0) grid.currentIndex = 0 }
    property string place: ""            // which shelf this is: a new one starts at its top, a changed one stays where it was
    property string last: ""
    function fill() {
        var y = grid.contentY - grid.originY, stay = place === last
        grid.model = wares; last = place
        if (!stay) grid.currentIndex = -1
        grid.contentY = grid.originY + (stay ? Math.max(0, Math.min(y, grid.contentHeight + grid.bottomMargin - grid.height)) : 0)
    }
    onWaresChanged: fill()

    GridView {
        id: grid
        readonly property int across: Math.max(1, Math.floor(width / 316))
        width: parent.width - 14; height: parent.height; bottomMargin: 18
        clip: true; boundsBehavior: Flickable.StopAtBounds; reuseItems: true
        cellWidth: Math.floor(width / across); cellHeight: s.samples ? 256 : 122
        currentIndex: -1; keyNavigationEnabled: true; highlightFollowsCurrentItem: false
        Keys.onReturnPressed: if (currentIndex >= 0) s.chosen(s.wares[currentIndex].pkg)
        delegate: Card {
            required property var modelData; required property int index
            ware: modelData; sample: s.samples; packed: s.packed
            chosen: grid.activeFocus && grid.currentIndex === index
            width: grid.cellWidth - 12; height: grid.cellHeight - 12
            onOpened: s.chosen(modelData.pkg)
            onRemove: s.remove(modelData)
        }
    }
    Scroll { target: grid }

    Column {
        visible: !s.wares.length; anchors.centerIn: parent; spacing: 10
        Icon { anchors.horizontalCenter: parent.horizontalCenter; name: "satchel"; size: 52; faded: true }
        Label { text: s.nothing; faint: true }
    }
}
