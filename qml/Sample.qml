import Quickshell.Io
import QtQuick
import qs.core

// What a terminal tool puts on the screen, taken from the real thing (tools/samples.py), in the colours of this desktop.
Rectangle {
    id: s
    property string pkg; property int size: 10
    readonly property alias tall: words.implicitHeight
    color: Qt.darker(Theme.bg, 1.35); radius: Theme.block ? 0 : Math.max(3, Theme.r * .6); clip: true
    // the sixteen colours of Mosslight's terminal
    readonly property var paint: ["#12100f", Theme.danger, Theme.accent2, Theme.accent, Theme.edge, "#c08bff", "#6fd3d6", Theme.text, Theme.dim, Theme.danger, Theme.accent2, Theme.accent, Theme.edge, "#d2abff", "#9ae8e8", Theme.text]
    function ink(c) { return typeof c === "number" ? String(paint[c]) : c }
    function safe(t) { return t.replace(/&/g, "&amp;").replace(/</g, "&lt;") }

    FileView { id: f; path: s.pkg ? Stock.root + "/catalogue/samples/" + s.pkg + ".json" : ""; blockLoading: true; printErrors: false }
    readonly property var rows: { try { return JSON.parse(f.text()).rows } catch (e) { return [] } }

    // only whole lines
    readonly property real line: rows.length ? words.implicitHeight / rows.length : 14
    Item {
        x: 9; y: 7; width: parent.width - 12; clip: true
        height: Math.max(0, Math.floor((parent.height - 12) / s.line) * s.line)
        Text {
            id: words; textFormat: Text.RichText; color: Theme.text; font { family: Theme.mono; pixelSize: s.size }
            text: s.rows.map(r => "<p style='margin:0; white-space:pre'>" + (r.map(p => {
                var look = (p[1] !== null ? "color:" + s.ink(p[1]) + ";" : "") + (p[2] !== null ? "background-color:" + s.ink(p[2]) + ";" : "") + (p[3] ? "font-weight:bold;" : "")
                return look ? "<span style='" + look + "'>" + s.safe(p[0]) + "</span>" : s.safe(p[0])
            }).join("") || " ") + "</p>").join("")
        }
    }
}
