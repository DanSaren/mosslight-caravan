import QtQuick
import Quickshell
import qs.core
// Put inside anything: shows "text" beside the pointer after a moment. Works in panels, windows and overlays.
Item { id: h; property string text; property string title: ""; property bool over: false; property bool show: false
    anchors.fill: parent
    onOverChanged: { if (over && (text || title)) wait.restart(); else { wait.stop(); show = false } }
    Timer { id: wait; interval: 550; onTriggered: h.show = h.over }
    Loader { active: h.show && App.menuAt === null; sourceComponent: PopupWindow { visible: true; color: "transparent"; grabFocus: false; mask: Region {}
        anchor { item: h; edges: Edges.Top; gravity: Edges.Top; margins { top: -6; bottom: -6 } adjustment: PopupAdjustment.Flip | PopupAdjustment.Slide }
        implicitWidth: tx.width + 28; implicitHeight: tx.height + 18
        Surface { role: "tip"; anchors.fill: parent; shadow: false }
        Column { id: tx; anchors.centerIn: parent; Label { visible: h.title !== ""; text: h.title; strong: true; color: Theme.accent } Label { visible: text !== ""; text: h.text; add: -1; width: Math.min(300, implicitWidth); wrapMode: Text.Wrap } } } } }
