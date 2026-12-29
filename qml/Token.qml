import QtQuick
import qs.core
import qs.kit

// What a ware looks like when it is small: a program's own icon, or for a terminal tool the word you type.
Item {
    id: t
    property var ware: ({}); property int size: 52
    readonly property bool typed: !!ware.word
    width: size; height: size

    Rectangle {
        visible: t.typed; anchors.fill: parent; radius: Theme.block ? 0 : 6
        color: Qt.darker(Theme.bg, 1.35); border { width: 1; color: Qt.alpha(Theme.edge, .6) }
        Text { x: 6; y: 4; text: "~"; color: Theme.dim; font { family: Theme.mono; pixelSize: t.size * .2 } }
        Text { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: t.size * .2 } width: parent.width - 6; horizontalAlignment: Text.AlignHCenter; text: t.ware.word || ""; color: Theme.accent; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 7; font { family: Theme.mono; weight: Font.Bold; pixelSize: t.size * .32 } }
    }
    Image {
        visible: !t.typed && t.ware.kind === "programs"; anchors.fill: parent; asynchronous: true; smooth: true; mipmap: true
        source: visible ? Stock.iconOf(t.ware) : ""; sourceSize: Qt.size(t.size * 2, t.size * 2)
    }
    Icon { visible: !t.typed && t.ware.kind !== "programs"; size: t.size; name: "archive"; img: t.ware.img || "" }
}
