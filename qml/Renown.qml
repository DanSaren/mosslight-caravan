import QtQuick
import qs.core
import qs.kit

// How well known it is: a cut stone in the colour of its rank, and the word.
Item {
    id: r
    property var ware: ({})
    readonly property var rank: Stock.rank(ware)
    implicitWidth: row.width; implicitHeight: row.height
    Row {
        id: row; spacing: 7; visible: !!r.rank
        Rectangle { anchors.verticalCenter: parent.verticalCenter; width: 8; height: 8; rotation: Theme.block ? 0 : 45; color: r.rank ? Stock.ink(r.rank) : "transparent" }
        Label { text: r.rank ? r.rank.name : ""; color: r.rank ? Stock.ink(r.rank) : Theme.dim; add: -2 }
    }
    Label { visible: !r.rank; text: r.ware.kind === "wild" ? "From Arch" : ""; faint: true; add: -2 }
    HoverHandler { id: h }
    HoverTip { over: h.hovered; text: r.rank ? Math.round(r.ware.users) + " in 100 Arch users have it" : "" }
}
