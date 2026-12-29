import QtQuick
import Quickshell
import qs.core
// A context menu inside a window: put it in an item and call show(x, y) with that item's coordinates.
Item { id: p; property var items: []; property bool open: false; property point at; anchors.fill: parent
    // a menu that is only just closing has to be gone before the next one can open
    function show(x, y) { at = Qt.point(x, y); App.popup = p; if (open || gone.running) { open = false; soon.restart() } else open = true }
    onOpenChanged: if (!open) gone.restart()
    Timer { id: gone; interval: 60 } Timer { id: soon; interval: 70; onTriggered: { App.popup = p; p.open = true } }
    Component.onDestruction: if (App.popup === p) App.popup = null
    // The system only closes a menu for clicks in other programs. For the rest of our own window this sheet lies over
    // everything while the menu is open (App.closePopup does it for the desktop, the taskbar and our other windows): a click there closes it, and a right click goes on to open the next one
    MouseArea { parent: p.QsWindow.contentItem || p; anchors.fill: parent; z: 100000; visible: p.open; enabled: p.open; hoverEnabled: true; acceptedButtons: Qt.AllButtons
        onPressed: m => { p.open = false; if (m.button === Qt.RightButton) m.accepted = false }
        onWheel: w => { p.open = false; w.accepted = false } }
    Loader { active: p.open; sourceComponent: PopupWindow { id: w; visible: true; color: "transparent"; grabFocus: true; onVisibleChanged: if (!visible && !soon.running) p.open = false
        anchor { item: p; rect: Qt.rect(p.at.x, p.at.y, 1, 1); edges: Edges.Bottom | Edges.Right; gravity: Edges.Bottom | Edges.Right; adjustment: PopupAdjustment.All }
        implicitWidth: mn.implicitWidth + 16; implicitHeight: mn.implicitHeight + 16
        Menu { id: mn; items: p.items; focus: true; x: 4; y: 2; width: implicitWidth; height: implicitHeight; onDone: p.open = false; Component.onCompleted: { forceActiveFocus(); if (Theme.ms) rise.start() }
            ParallelAnimation { id: rise; NumberAnimation { target: mn; property: "opacity"; from: 0; to: 1; duration: Theme.ms * .7 } NumberAnimation { target: mn; property: "y"; from: -8; to: 2; duration: Theme.ms; easing.type: Easing.OutCubic } } } } } }
