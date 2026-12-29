import QtQuick
import qs.core
import qs.kit

// The one button that matters: Install, then how far it is, then Open.
Item {
    id: d
    property var ware: ({}); property int room: 200; property bool large: false
    readonly property var job: Stock.job(ware)
    readonly property bool wide: !!job
    implicitWidth: wide ? room : it.visible ? it.implicitWidth + (large ? 24 : 0) : have.width
    implicitHeight: large ? 40 : 30

    Loader { active: d.wide; anchors.fill: parent; sourceComponent: Progress { job: d.job } }
    Btn {
        id: it; anchors.fill: parent; visible: !d.wide && !have.visible; enabled: !d.ware.absent; on: !d.ware.here && d.large
        icon: d.ware.here ? (d.ware.word ? "tablet" : "door") : "download"; iconSize: d.large ? 24 : 18
        text: d.ware.absent ? "Not here" : !d.ware.here ? "Install" : d.ware.word ? "Try it" : "Open"
        tip: d.ware.absent ? "Not in the repositories this computer uses" : ""
        onClicked: d.ware.here ? Stock.open(d.ware) : Stock.install(d.ware)
    }
    Row {
        id: have; visible: !d.wide && !!d.ware.here && !Stock.canOpen(d.ware); anchors.verticalCenter: parent.verticalCenter; spacing: 6
        Icon { name: "tick"; size: 18 }
        Label { text: "In your pack"; add: -1; anchors.verticalCenter: parent.verticalCenter }
    }
}
