import QtQuick
import qs.core
// Things that belong together lie on one plate. "pad" keeps them off its edge; rows that bring their own padding use 0.
Rectangle { id: p; property int pad: 18; property alias spacing: c.spacing; default property alias kids: c.data; readonly property alias column: c
    implicitHeight: c.height + 2 * pad; implicitWidth: 400; radius: Theme.block ? 0 : Math.max(Theme.r, 5)
    color: Qt.alpha(Theme.panel, .62); border { width: 1; color: Qt.alpha(Theme.edge, .26) }
    Column { id: c; x: p.pad; y: p.pad; width: p.width - 2 * p.pad; spacing: 12 }
}
