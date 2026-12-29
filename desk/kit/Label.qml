import QtQuick
import qs.core
Text { property bool faint: false; property bool strong: false; property int add: 0
    color: faint ? Theme.dim : Theme.text; textFormat: Text.PlainText; font { family: Theme.font; pixelSize: Theme.fs + add; weight: strong ? Font.Bold : Font.Medium } }
