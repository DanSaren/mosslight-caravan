import Quickshell.Io
import QtQuick
import qs.core
import qs.kit

// Asks once before something goes, or before everything changes, and says what that means.
Item {
    id: a
    property bool open: false; property string what: ""; property var ware: null; property var answer: null
    function about(op, w) { what = op; ware = w || null; answer = null; open = true; if (op === "remove") { scales.running = false; scales.command = [Stock.tool, "weigh", "remove", w.pkg]; scales.running = true } }
    readonly property bool needed: !!answer && !answer.ok
    readonly property var along: answer && answer.with || []
    function some(l) { return l.slice(0, 4).join(", ") + (l.length > 4 ? " and " + (l.length - 4) + " more" : "") }
    function yes() { open = false; if (what === "remove") Stock.remove(ware); else Stock.update(ware) }
    visible: open
    onOpenChanged: if (open) no.forceActiveFocus()

    Process { id: scales; stdout: StdioCollector { onStreamFinished: try { a.answer = JSON.parse(text) } catch (e) { a.answer = { ok: false, needed: [] } } } }

    Rectangle { anchors.fill: parent; color: "#a0080604" }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: a.open = false; onWheel: w => w.accepted = true }
    Surface {
        role: "panel"; anchors.centerIn: parent; width: Math.min(480, parent.width - 60); height: words.height + 56
        MouseArea { anchors.fill: parent }
        Column {
            id: words; x: 30; y: 28; width: parent.width - 60; spacing: 12
            Row {
                spacing: 14; width: parent.width
                Icon { size: 40; name: a.what === "remove" ? "trash" : "potion" }
                Text { width: parent.width - 54; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; color: Theme.accent; font { family: Theme.titleFont; pixelSize: Theme.fs + 6; weight: Font.Bold }
                    text: a.what === "update" ? "Update everything?" : a.needed ? (a.ware ? a.ware.name : "") + " has to stay" : "Remove " + (a.ware ? a.ware.name : "") + "?" }
            }
            Label {
                width: parent.width; wrapMode: Text.Wrap
                text: a.what === "update"
                    ? "Arch is always updated as a whole, so this can take a while. " + (a.ware ? a.ware.name + " is installed along with it. " : "") + "You can go on working. Restart the computer afterwards when it suits you."
                    : !a.answer ? "Looking what hangs on it..."
                    : a.needed ? (a.answer.needed && a.answer.needed.length ? "Still needed by " + some(a.answer.needed) + "." : "Something else on this computer still needs it.")
                    : (a.along.length ? "Nothing else needs " + some(a.along) + ", so " + (a.along.length === 1 ? "it goes" : "those go") + " too. " : "") + "That frees " + (Stock.bytes(a.answer.room) || "a little room") + ". Your own files and settings stay."
            }
            Row {
                anchors.right: parent.right; spacing: 8
                Btn { id: no; text: a.needed ? "All right" : a.what === "update" ? "Not now" : "Keep it"; onClicked: a.open = false }
                Btn { visible: !a.needed; enabled: a.what === "update" || !!a.answer; danger: a.what === "remove"; on: a.what === "update"; icon: a.what === "remove" ? "trash" : "potion"; text: a.what === "remove" ? "Remove" : "Update"; onClicked: a.yes() }
            }
        }
    }
}
