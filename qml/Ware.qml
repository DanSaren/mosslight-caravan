import Quickshell.Io
import QtQuick
import qs.core
import qs.kit

// Everything about one ware: why it is on the wagon, what to know first, what it weighs, and the deal.
Item {
    id: p
    property var ware: ({}); property string backTo: ""
    signal back; signal remove; signal update; signal opened(string pkg)
    readonly property bool tool: !!ware.word
    readonly property var failed: Stock.job(ware) ? null : Stock.failure(ware)
    readonly property bool roomy: width > 820

    // the real size of the download, with everything it needs and this computer lacks
    property var weight: null
    onWareChanged: { weight = null; fl.contentY = 0; scales.running = false; if (ware.pkg && !ware.here && !ware.absent) { scales.command = [Stock.tool, "weigh", "install", ware.pkg]; scales.running = true } }
    Process { id: scales; stdout: StdioCollector { onStreamFinished: try { p.weight = JSON.parse(text) } catch (e) { } } }

    // a few of the best known others from the same shelf
    readonly property int across: Math.max(1, Math.floor(fl.width / 316))
    readonly property var others: ware.shelf ? Stock.wares.filter(w => w.shelf === ware.shelf && w.kind === ware.kind && w.pkg !== ware.pkg && !w.here).sort((a, b) => (b.users || 0) - (a.users || 0)).slice(0, across) : []

    readonly property var facts: [
        ["Version", ware.here || ware.version],
        ["Download", ware.here || ware.absent ? "" : !weight ? Stock.bytes(ware.load) : !weight.ok ? "" : (Stock.bytes(weight.load) || "Fetched already") + (weight.with.length ? ", with " + weight.with.length + (weight.with.length === 1 ? " helper" : " helpers") : "")],
        ["On disk", Stock.bytes(ware.room)],
        ["Users", ware.users === undefined ? "" : (ware.users < 1 ? "Fewer than 1" : Math.round(ware.users)) + " in 100 on Arch"],
        ["Reviews", ware.votes ? ware.stars.toFixed(1) + " of 5, from " + ware.votes : ""],
        ["Licence", ware.closed ? "Closed source" : ware.licence],
        ["Comes from", ware.repo ? "Arch's signed packages (" + ware.repo + ")" : ware.here ? "Outside the Arch repositories" : ""],
        ["Package", ware.pkg]
    ].filter(f => f[1])

    Flickable {
        id: fl; anchors { fill: parent; rightMargin: 14 } contentHeight: col.height + 40; clip: true; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col; y: 14; width: fl.width; spacing: 16

            Btn { flat: true; text: "‹  " + p.backTo; onClicked: p.back() }

            Item {
                width: parent.width; height: 100
                Token { id: token; size: 92; ware: p.ware; y: 4 }
                Column {
                    x: 114; width: deal.x - x - 16; anchors.verticalCenter: token.verticalCenter; spacing: 3
                    Text { width: parent.width; elide: Text.ElideRight; text: p.ware.name || ""; color: Theme.text; font { family: Theme.titleFont; pixelSize: Theme.fs + 13; weight: Font.Bold } }
                    Label { width: parent.width; elide: Text.ElideRight; text: p.ware.hint || ""; add: 1 }
                    Row { spacing: 14; Renown { ware: p.ware } Label { visible: !!p.ware.shelf; text: Stock.shelfName(p.ware.shelf); faint: true; add: -2 } }
                }
                Row {
                    id: deal; anchors { right: parent.right; verticalCenter: token.verticalCenter } spacing: 8
                    Btn { visible: !!p.ware.here && !p.ware.stays && !Stock.job(p.ware); height: 40; icon: "trash"; text: "Remove"; onClicked: p.remove() }
                    Deal { ware: p.ware; large: true; room: 260 }
                }
            }

            // what went wrong the last time, and what helps
            Plate {
                visible: !!p.failed || !Stock.ready; width: parent.width; pad: 14; border.color: Theme.danger
                Row {
                    spacing: 12; width: parent.width
                    Icon { size: 26; name: "bolt"; anchors.verticalCenter: parent.verticalCenter }
                    Label { width: parent.width - 38 - (cure.visible ? cure.width + 12 : 0); anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; text: !Stock.ready ? "One step is missing before the Caravan may install anything." : p.failed ? p.failed.why : "" }
                    Btn { id: cure; visible: !Stock.ready || !!p.failed && p.failed.cure === "update"; icon: Stock.ready ? "potion" : "key"; text: Stock.ready ? "Update and install" : "Finish setting up"; onClicked: Stock.ready ? p.update() : Stock.setUp() }
                }
            }

            Grid {
                width: parent.width; columns: p.roomy ? 2 : 1; columnSpacing: 16; rowSpacing: 16
                readonly property real half: p.roomy ? (width - 16) / 2 : width
                Column {
                    width: p.roomy && !p.tool ? parent.width * .58 - 16 : parent.half; spacing: 16
                    Sample { visible: p.tool; pkg: p.tool ? p.ware.pkg : ""; size: 13; width: parent.width; height: Math.max(120, tall + 16) }
                    Plate {
                        width: parent.width; visible: !!p.ware.why
                        Heading { width: parent.width; text: "Why it is on the wagon" }
                        Label { width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.2; text: p.ware.why || "" }
                        Heading { visible: !!p.ware.mind; width: parent.width; text: "Good to know" }
                        Label { visible: !!p.ware.mind; width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.2; text: p.ware.mind || "" }
                    }
                    Plate {
                        width: parent.width; visible: !p.ware.why
                        Label { width: parent.width; wrapMode: Text.Wrap; text: p.ware.about || p.ware.hint || "" }
                        Hint { width: parent.width; text: p.ware.kind === "wild" ? "We have not tried this one ourselves. It is built and signed by Arch like all the others." : "You had this before the Caravan came by." }
                    }
                }
                Column {
                    width: p.roomy && !p.tool ? parent.width * .42 : parent.half; spacing: 16
                    Plate {
                        visible: p.tool; width: parent.width
                        Heading { width: parent.width; text: "In the terminal" }
                        Label { width: parent.width; wrapMode: Text.Wrap; textFormat: Text.StyledText; text: "The word is <font color=\"" + Theme.accent + "\"><b>" + (p.ware.word || "") + "</b></font>." + (p.ware.try && p.ware.here ? " Try it opens a terminal and runs it." : "") }
                        Check {
                            visible: !!p.ware.hook && !!p.ware.here && !!Stock.host.shell; width: parent.width; text: "In every new terminal"; hint: p.ware.hook ? p.ware.hook.about : ""
                            on: Stock.hooked.includes(p.ware.pkg); onToggled: v => Stock.hook(p.ware, v)
                        }
                        Hint { visible: !!p.ware.hook && !p.ware.here && !!Stock.host.shell; width: parent.width; text: p.ware.hook ? (p.ware.hook.auto ? "Switched on when you install it: " : "Can be switched on once it is here: ") + p.ware.hook.about + "." + (Stock.host.mosslight ? "" : " " + Stock.host.hooks + ".") : "" }
                    }
                    Plate {
                        width: parent.width; spacing: 9
                        Repeater {
                            model: p.facts
                            Item {
                                required property var modelData; width: parent.width; height: v.height
                                Label { text: modelData[0]; faint: true; add: -1 }
                                Label { id: v; x: 104; width: parent.width - x; wrapMode: Text.Wrap; add: -1; text: modelData[1] }
                            }
                        }
                        Btn { visible: !!p.ware.url; flat: true; icon: "globe"; text: "Its web page"; onClicked: Qt.openUrlExternally(p.ware.url) }
                    }
                }
            }

            Heading { visible: p.others.length > 0; width: parent.width; text: "On the same shelf" }
            Row {
                spacing: 12
                Repeater { model: p.others; Card { required property var modelData; ware: modelData; width: Math.floor((fl.width - (p.across - 1) * 12) / p.across) - 1; height: 110; onOpened: p.opened(modelData.pkg) } }
            }
        }
    }
    Scroll { target: fl }
}
