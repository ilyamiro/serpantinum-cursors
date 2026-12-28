import QtQuick
import QtQuick.Layouts
import qs as Shell
import qs.sdk
import qs.reusables

PluginCard {
    id: root

    required property var modelData
    property var plugin: null
    readonly property var main: plugin.main
    readonly property bool picked: main.selected !== null && main.selected.kind === modelData.kind && main.selected.id === modelData.id
    readonly property bool used: main.current !== "" && (modelData.variants.length === 0 ? main.inUse(modelData, 0) : modelData.variants.some((one, at) => main.inUse(modelData, at)))
    readonly property bool fromStore: modelData.kind === "store"
    readonly property string about: {
        if (fromStore) return plugin.t("downloads", "{count} downloads").replace("{count}", modelData.downloads.toLocaleString(Qt.locale(), "f", 0));
        return modelData.author;
    }

    signal chosen()

    baseColor: picked ? plugin.theme.surface1 : (area.containsMouse ? Qt.tint(plugin.theme.surface0, Qt.alpha(plugin.theme.surface1, 0.5)) : plugin.theme.surface0)

    Behavior on baseColor { ColorAnimation { duration: 150 } }

    MouseArea {
        id: area

        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.chosen()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: plugin.s(root.fromStore ? 8 : 12)
        spacing: plugin.s(8)

        Item {
            id: view

            Layout.fillWidth: true
            Layout.fillHeight: true

            Loader {
                anchors.fill: parent
                active: root.fromStore
                sourceComponent: photo
            }

            Loader {
                anchors.fill: parent
                active: !root.fromStore
                sourceComponent: strip
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: plugin.s(root.fromStore ? 4 : 0)
            Layout.rightMargin: Layout.leftMargin
            Layout.bottomMargin: Layout.leftMargin
            spacing: plugin.s(1)

            MarqueeText {
                Layout.fillWidth: true
                horizontalAlignment: Shell.I18n.textAlignment
                text: root.modelData.title
                color: root.used ? plugin.theme.mauve : plugin.theme.text
                font.pixelSize: plugin.s(13)
                font.bold: true
                active: area.containsMouse
            }

            PluginText {
                Layout.fillWidth: true
                horizontalAlignment: Shell.I18n.textAlignment
                text: root.about
                textFormat: Text.PlainText
                color: plugin.theme.subtext0
                font.pixelSize: plugin.s(11)
                elide: Text.ElideRight
            }
        }
    }

    Component {
        id: strip

        Item {
            Image {
                readonly property int shapes: 5
                readonly property real side: Math.min(parent.height, parent.width / shapes)

                anchors.centerIn: parent
                width: parent.width
                height: side
                sourceClipRect: Qt.rect(0, 0, 64 * shapes, 64)
                source: root.modelData.kind === "pick" ? root.plugin.dir + "previews/" + root.modelData.variants[0].strip : "file://" + root.modelData.strip
                fillMode: Image.PreserveAspectFit
                retainWhileLoading: true
                asynchronous: true
                mipmap: true
            }
        }
    }

    Component {
        id: photo

        Photo {
            plugin: root.plugin
            source: root.modelData.image
            color: root.picked ? root.plugin.theme.surface2 : root.plugin.theme.surface1
        }
    }
}
