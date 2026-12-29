//@ pragma AppId io.github.dansaren.caravan
import Quickshell
import QtQuick
import qs.core   // named here, or Quickshell does not get them ready for the shop
import qs.kit

// The Caravan on a desktop that is not Mosslight. The shop itself (../qml) is the same; core/ stands in for the few things
// it asks of Mosslight, and kit/ are Mosslight's own parts (tools/borrow.sh).   caravan window
ShellRoot {
    id: root
    Component.onCompleted: {
        Quickshell.watchFiles = false
        var c = Qt.createComponent("file://" + Quickshell.shellDir + "/../qml/Main.qml")
        if (c.status !== Component.Ready) { console.error(c.errorString()); Qt.exit(1); return }
        c.createObject(root, { ctx: { id: 1 } })
    }
}
