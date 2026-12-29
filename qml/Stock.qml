pragma Singleton
import Quickshell
import Quickshell.Io
import QtQuick
import qs.core

// What the Caravan knows and what it is doing. The only file here that talks to bin/caravan; everything else draws.
//   wares    [{ pkg, name, hint, why, mind, kind, shelf, users, stars, votes, version, load, room, here, menu, stays ... }]
//   jobs     [{ id, op, pkg, name, stage, part, why, cure }], written by the job runner, which outlives this window
Singleton {
    id: s
    readonly property string root: Qt.resolvedUrl("..").toString().replace(/^file:\/\//, "").replace(/\/$/, "")
    readonly property string tool: root + "/bin/caravan"
    readonly property var keep: ["--keep", App.bin + "../install/packages"]   // what the desktop itself is made of

    property var wares: []
    property var shelves: []
    property var hooked: []
    property var jobs: []
    property real updated: 0
    property bool ready: true      // whether the part that may install things is in place
    property bool loading: true
    property string trouble: ""

    readonly property var index: { var m = {}; wares.forEach(w => m[w.pkg] = w); return m }
    readonly property var pack: wares.filter(w => w.here && !w.stays && (w.kind !== "other" || (w.menu || []).length)).sort((a, b) => a.name.localeCompare(b.name))
    readonly property bool busy: jobs.some(j => !over(j))

    // ---- asking
    function load() { reader.running = true }
    Component.onCompleted: load()
    Process {
        id: reader; command: [s.tool].concat(s.keep, ["wares"])
        stdout: StdioCollector { onStreamFinished: {
            var d; try { d = JSON.parse(text) } catch (e) { s.trouble = "The shop list could not be read."; s.loading = false; return }
            s.wares = d.wares; s.shelves = d.shelves; s.hooked = d.hooked; s.updated = d.updated; s.ready = d.ready; s.trouble = ""; s.loading = false } }
        stderr: StdioCollector { onStreamFinished: if (text.trim()) App.note("Caravan", "error", text.trim()) }
    }

    // what the Arch repositories have besides the shelves; an answer that comes too late is dropped
    property var found: []
    property string sought: ""
    function seek(words) {
        words = words.trim(); if (words === sought) return
        sought = words; found = []; seeker.running = false
        if (words.length > 2) pause.restart(); else pause.stop()
    }
    Timer { id: pause; interval: 250; onTriggered: { seeker.command = [s.tool].concat(s.keep, ["seek"], s.sought.split(/\s+/)); seeker.running = true } }
    Process { id: seeker; stdout: StdioCollector { onStreamFinished: { try { s.found = JSON.parse(text).filter(w => !s.index[w.pkg]) } catch (e) { } } } }

    // ---- doing
    function ask(args) { Quickshell.execDetached([tool].concat(keep, ["ask"], args)) }
    function install(w) { ask(["install", w.pkg, w.name]) }
    function remove(w) { ask(["remove", w.pkg, w.name]) }
    function update(w) { ask(w ? ["update", w.pkg, w.name] : ["update"]) }
    function stop(j) { Quickshell.execDetached([tool, "stop", String(j.id)]) }
    function hook(w, on) { hooked = on ? hooked.concat([w.pkg]) : hooked.filter(p => p !== w.pkg); Quickshell.execDetached([tool, "hook", w.pkg, on ? "on" : "off"]) }
    function setUp() { App.terminal(["sh", "-c", "\"$1/install.sh\"; echo; echo 'Press Enter to close'; read _", "sh", root]) }

    function entry(w) { var ids = w.menu || []; return DesktopEntries.byId(ids.find(i => i === w.pkg) || ids[0] || "") }
    function canOpen(w) { return !!w.here && (!!(w.menu || []).length || !!w.try) }
    function open(w) {
        var e = entry(w)
        if (e) App.launchApp(e)
        else if (w.try) App.terminal(["bash", "-c", "printf '\\e[2m$ %s\\e[0m\\n' \"$1\"; bash -c \"$1\"; printf '\\n\\e[2mType %s in any terminal. Enter closes this one.\\e[0m ' \"$2\"; read -r _", "caravan", w.try, w.word])
    }

    // ---- jobs
    function over(j) { return j.stage === "done" || j.stage === "failed" || j.stage === "stopped" }
    function job(w) { return jobs.find(j => j.pkg === w.pkg && !over(j)) || null }
    function failure(w) { return jobs.find(j => j.pkg === w.pkg && j.stage === "failed") || null }
    function canStop(j) { return ["waiting", "asking", "fetching"].includes(j.stage) }
    function saying(j) {
        var share = j.part > 0 && j.part < 1 ? "  " + Math.round(j.part * 100) + "%" : ""
        return ({ waiting: "In line", asking: "Your password, please", fetching: "Fetching" + share, working: (j.op === "remove" ? "Removing" : j.op === "update" ? "Updating" : "Installing") + share })[j.stage] || ""
    }
    property bool seen: false      // what was over before the first look is old news
    FileView {
        id: ledger; path: s.loading ? "" : Quickshell.env("XDG_RUNTIME_DIR") + "/mosslight-caravan/jobs.json"   // bin/caravan makes it, and only what exists can be watched
        watchChanges: true; printErrors: false
        onFileChanged: reload()
        onLoaded: s.look()
    }
    function look() {
        var now; try { now = JSON.parse(ledger.text()).jobs } catch (e) { return }
        var was = jobs, first = !seen; jobs = now; seen = true
        if (first) return
        now.filter(j => over(j) && !was.some(o => o.id === j.id && over(o))).forEach(finished)
    }
    function finished(j) {
        load()
        if (j.stage === "stopped") return
        if (j.stage === "failed") { App.blip("close"); App.notify((j.name || "The update") + (j.op === "remove" ? " is still here" : " did not make it"), j.why); return }
        App.blip("done")
        if (j.op === "install") App.notify(j.name + " is in your pack", index[j.pkg] && index[j.pkg].word ? "Type " + index[j.pkg].word + " in a terminal." : "You will find it in the start menu.")
        else if (j.op === "remove") App.notify(j.name + " is gone", "Your own files and settings stayed where they were.")
        else App.notify("Everything is up to date", j.pkg ? j.name + " came along with it." : "Restart the computer when it suits you.")
    }

    // ---- words
    function bytes(b) { return !b ? "" : b < 1e6 ? Math.max(1, Math.round(b / 1e3)) + " kB" : b < 1e9 ? (b < 1e7 ? (b / 1e6).toFixed(1) : Math.round(b / 1e6)) + " MB" : (b / 1e9).toFixed(1) + " GB" }
    function ago(t) { var d = Math.floor((Date.now() / 1000 - t) / 86400); return !t ? "" : d < 1 ? "today" : d === 1 ? "yesterday" : d < 60 ? d + " days ago" : Math.round(d / 30) + " months ago" }
    // how well known something is, by the share of Arch users who have it
    readonly property var ranks: [{ from: 40, name: "Legendary", color: "#ff9a2e" }, { from: 20, name: "Renowned", color: "#b668ff" }, { from: 8, name: "Trusted", color: "#4a9dff" }, { from: 2, name: "Known", color: "#4fd35a" }, { from: 0, name: "Hidden gem", color: "#7fd8cf" }]
    function rank(w) { return w.users === undefined ? null : ranks.find(r => w.users >= r.from) }
    function ink(r) { return Theme.light ? Qt.darker(r.color, 1.9) : r.color }
    function shelfName(id) { var f = shelves.find(x => x.id === id); return f ? f.name : "" }
    function iconOf(w) { return w.kind === "programs" ? "file://" + root + "/catalogue/icons/" + w.pkg + ".png" : "" }
}
