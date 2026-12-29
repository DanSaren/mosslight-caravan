import QtQuick
import Quickshell
import qs.core
// An item icon from icons/<set>/<name>.png, or an installed program's own icon ("img").
// To add one: drop a square picture in both icon folders, or sculpt it in render/icons.h.
Item {
    id: c
    property string name: "app"; property string img: ""; property int size: 24; property bool faded: false
    width: size; height: size; opacity: faded ? .45 : 1
    readonly property bool tiny: Theme.icons === "pixel"
    readonly property string found: img ? Quickshell.iconPath(img, true) : ""
    Image { anchors.centerIn: parent
        readonly property int px: c.tiny && !c.found ? 20 * Math.max(1, Math.round(c.size / 20)) : c.size
        width: px; height: px; smooth: !c.tiny || !!c.found; asynchronous: false
        sourceSize: c.tiny && !c.found ? undefined : Qt.size(px, px)
        source: c.found || Quickshell.shellDir + "/icons/" + Theme.icons + "/" + (Registry.hasIcon(Theme.icons, c.name) && !c.img ? c.name : "app") + ".png" }
}
