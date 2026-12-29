import QtQuick
import qs.core
import qs.kit

// The wagon by the road, in the light of the hour, with the name of the shop and what the keeper has to say.
Item {
    id: b
    property bool low: false            // a strip, while something else is being looked at
    signal update
    readonly property color ink: "#fff6e2"
    readonly property var greetings: ({
        dawn: "Fresh from the road. Have a look around.",
        day: "Good wares, honestly described.",
        dusk: "The lamps are lit, and there is plenty left.",
        night: "Take your time. The cat is asleep already."
    })
    clip: true

    Image {
        anchors.fill: parent; asynchronous: true
        source: Stock.root + "/art/caravan-" + Theme.phase + ".jpg"
        fillMode: Image.PreserveAspectCrop; verticalAlignment: b.low ? Image.AlignVCenter : Image.AlignBottom
        // in steps, so that resizing does not load it anew every time; a style made of pixels gets it in pixels
        readonly property bool chunky: Theme.scene === "pixel"
        smooth: !chunky; sourceSize.width: Math.min(2048, Math.ceil(width / 540) * 540) / (chunky ? 3 : 1)
    }
    // a shade on the quiet side of the picture, so that the words can be read at every hour
    Rectangle { width: parent.width * .55; height: parent.height; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#c8100b08" } GradientStop { position: .55; color: "#78100b08" } GradientStop { position: 1; color: "#00100b08" } } }
    Rectangle { width: parent.width; height: 2; anchors.bottom: parent.bottom; color: Qt.alpha(Theme.edge, .7) }

    Column {
        x: 28; anchors.verticalCenter: parent.verticalCenter; spacing: b.low ? 0 : 4
        Text { text: "Caravan"; color: b.ink; style: Text.Outline; styleColor: "#60000000"; font { family: Theme.titleFont; pixelSize: Theme.fs + (b.low ? 13 : 24); weight: Font.Bold } }
        Text { text: b.greetings[Theme.phase]; color: Qt.alpha(b.ink, .88); font { family: Theme.font; pixelSize: Theme.fs + (b.low ? 0 : 1) } }
        Item { visible: !b.low; width: 1; height: 8 }
        Row {
            visible: !b.low; spacing: 12
            readonly property var job: Stock.jobs.find(j => j.op === "update" && !Stock.over(j)) || null
            Btn { visible: !parent.job; icon: "potion"; text: "Update everything"; tip: "Brings the whole system up to date"; onClicked: b.update() }
            Text { visible: !parent.job && Stock.updated > 0; anchors.verticalCenter: parent.verticalCenter; text: "Last done " + Stock.ago(Stock.updated); color: Qt.alpha(b.ink, .7); font { family: Theme.font; pixelSize: Theme.fs - 1 } }
            Progress { visible: !!parent.job; job: parent.job; width: 280 }
        }
    }
}
