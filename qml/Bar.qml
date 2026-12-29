import QtQuick
import qs.core
import qs.kit

// Where to look: the three pages, the search, and the shelves of the page that is open.
Item {
    id: b
    property string page; property string shelf
    property alias text: find.text
    signal turned(string page); signal picked(string shelf); signal leave
    function focusSearch() { find.input.forceActiveFocus() }
    implicitHeight: shelves.visible ? shelves.y + shelves.height : 38

    Choice {
        id: pages; value: find.text ? "" : b.page
        options: [["programs", "Programs", "windows"], ["tools", "Terminal tools", "tablet"], ["pack", "Your pack" + (Stock.pack.length ? "  " + Stock.pack.length : ""), "satchel"]]
        onChosen: v => b.turned(v)
    }
    Field {
        id: find; anchors.right: parent.right; width: Math.min(300, b.width - pages.width - 16); height: 36; icon: "lens"; hint: "Search all of Arch"; focus: true
        input.Keys.onDownPressed: b.leave()
        onAccepted: b.leave()
    }
    Flow {
        id: shelves; y: 50; width: parent.width; spacing: 4
        visible: !find.text && b.page !== "pack"
        Btn { flat: true; text: "Everything"; on: b.shelf === ""; onClicked: b.picked("") }
        Repeater {
            model: Stock.shelves.filter(s => s.kind === b.page)
            Btn { required property var modelData; flat: true; icon: modelData.icon; text: modelData.name; on: b.shelf === modelData.id; onClicked: b.picked(on ? "" : modelData.id) }
        }
    }
}
