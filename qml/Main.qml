import Quickshell
import QtQuick
import qs.core
import qs.kit

// The Caravan: good programs and terminal tools, to install and remove with one click.
// It opens on what it was asked for: App.launch("caravan", { show: "krita" }) or App.launch("caravan", { seek: "chess" })
FloatingWindow {
    id: w
    property var ctx
    title: "Caravan"; implicitWidth: 1080; implicitHeight: 780; minimumSize: Qt.size(700, 480); color: Theme.bg
    onVisibleChanged: if (!visible) App.closed(ctx)

    property string page: "programs"     // programs, tools, pack
    property string shelf: ""
    property string picked: ""           // the package whose own page is open
    readonly property var ware: Stock.index[picked] || Stock.found.find(f => f.pkg === picked) || null
    readonly property string query: bar.text.trim().toLowerCase()

    function receive(arg) { if (!arg) return; if (arg.show) picked = arg.show; if (arg.seek) { picked = ""; bar.text = arg.seek } }
    Component.onCompleted: { Stock.load(); receive(ctx.arg); bar.focusSearch() }

    // the best known first; what was looked for comes from all shelves, and from the rest of Arch after them
    function byRegard(a, b) { return (b.users || 0) - (a.users || 0) || a.name.localeCompare(b.name) }
    function fits(i) { var t = [i.name, i.pkg, i.hint, i.word, i.about, Stock.shelfName(i.shelf)].join(" ").toLowerCase(); return query.split(/\s+/).every(x => t.includes(x)) }
    function closeness(i) { var n = i.name.toLowerCase(); return n === query || i.word === query ? 0 : n.startsWith(query) ? 1 : n.includes(query) ? 2 : 3 }
    readonly property var shown: {
        if (query) return Stock.wares.filter(fits).sort((a, b) => closeness(a) - closeness(b) || byRegard(a, b)).concat(Stock.found)
        if (page === "pack") return Stock.pack
        return Stock.wares.filter(i => i.kind === page && (!shelf || i.shelf === shelf)).sort(byRegard)
    }
    onQueryChanged: { picked = ""; Stock.seek(query) }

    Item {
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: if (ask.open) ask.open = false; else if (w.picked) w.picked = ""; else if (bar.text) bar.text = ""

        Banner { id: banner; width: parent.width; height: w.ware ? 96 : Math.max(120, Math.min(210, parent.height * .27)); low: !!w.ware; onUpdate: ask.about("update") }

        Bar {
            id: bar; anchors { top: banner.bottom; topMargin: 16; left: parent.left; right: parent.right; margins: 24 }
            visible: !w.ware; height: visible ? implicitHeight : 0
            page: w.page; shelf: w.shelf
            onTurned: p => { w.page = p; w.shelf = ""; text = "" }
            onPicked: id => w.shelf = id
            onLeave: grid.enter()
        }

        Shelf {
            id: grid; visible: !w.ware
            anchors { top: bar.bottom; topMargin: 14; bottom: parent.bottom; left: parent.left; right: parent.right; leftMargin: 24; rightMargin: 12 }
            place: w.page + "/" + w.shelf + "/" + w.query; wares: w.shown; samples: w.page === "tools" && !w.query; packed: w.page === "pack" && !w.query
            nothing: Stock.trouble || (Stock.loading ? "Unpacking..." : w.query ? "Nobody on this road sells that" : "Your pack is empty")
            onChosen: pkg => w.picked = pkg
            onRemove: i => ask.about("remove", i)
        }

        Ware {
            visible: !!w.ware; ware: w.ware || ({})
            anchors { top: banner.bottom; bottom: parent.bottom; left: parent.left; right: parent.right; leftMargin: 24; rightMargin: 12 }
            backTo: w.query ? "Search" : w.page === "tools" ? "Terminal tools" : w.page === "pack" ? "Your pack" : "Programs"
            onBack: w.picked = ""
            onOpened: pkg => w.picked = pkg
            onRemove: ask.about("remove", w.ware)
            onUpdate: ask.about("update", w.ware)
        }

        Ask { id: ask; anchors.fill: parent }
    }
}
