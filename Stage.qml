import QtQuick
import QtQuick.Layouts
import qs as Shell
import qs.sdk
import qs.reusables

PluginCard {
    id: root

    property var plugin: null
    property bool shown: false
    readonly property var main: plugin.main
    readonly property var one: main.selected
    readonly property var offer: one && one.variants.length > 0 ? one.variants[Math.min(main.variant, one.variants.length - 1)] : null
    readonly property var ready: one ? main.themeOf(one, main.variant) : null
    readonly property bool used: main.inUse(one, main.variant)
    readonly property bool paintable: one !== null && one.kind === "design" && one.paint
    readonly property string about: one ? [one.author, one.license, one.kind === "store" ? plugin.t("downloads", "{count} downloads").replace("{count}", one.downloads.toLocaleString(Qt.locale(), "f", 0)) : ""].filter(part => part !== "").join(" · ") : ""
    readonly property bool working: main.installing

    signal pickColor(string part)

    component Chips: Flickable {
        id: chips

        property alias model: all.model
        property alias delegate: all.delegate

        implicitHeight: Math.min(flow.implicitHeight, root.plugin.s(96))
        contentHeight: flow.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Flow {
            id: flow

            width: parent.width
            layoutDirection: Shell.I18n.layoutDirection
            spacing: root.plugin.s(6)

            Repeater {
                id: all
            }
        }
    }

    component Chip: PluginButton {
        property bool on: false

        height: root.plugin.s(28)
        horizontalPadding: root.plugin.s(10)
        maxWidth: root.width - root.plugin.s(32)
        accentColor: on ? root.plugin.theme.mauve : root.plugin.theme.surface1
        textColor: on ? root.plugin.theme.base : root.plugin.theme.text
    }

    ColumnLayout {
        id: body

        anchors.fill: parent
        anchors.margins: plugin.s(16)
        spacing: plugin.s(12)

        RowLayout {
            Layout.fillWidth: true
            layoutDirection: Shell.I18n.layoutDirection
            spacing: plugin.s(8)

            ColumnLayout {
                Layout.fillWidth: true
                spacing: plugin.s(2)

                MarqueeText {
                    Layout.fillWidth: true
                    horizontalAlignment: Shell.I18n.textAlignment
                    text: root.one ? root.one.title : plugin.t("name", "Cursors")
                    font.pixelSize: plugin.s(18)
                    font.weight: Font.Black
                    active: root.shown
                }

                PluginText {
                    Layout.fillWidth: true
                    horizontalAlignment: Shell.I18n.textAlignment
                    text: root.about
                    textFormat: Text.PlainText
                    color: plugin.theme.subtext0
                    font.pixelSize: plugin.s(12)
                    elide: Text.ElideRight
                }
            }

            PluginIconButton {
                visible: root.one !== null && root.one.page !== ""
                icon: "󰏌"
                accentColor: plugin.theme.surface1
                onClicked: plugin.openUrl(root.one.page)
            }

            PluginIconButton {
                visible: !root.used && !root.working && (root.ready !== null || (root.one !== null && root.one.kind === "theme" && root.one.mine))
                icon: "󰆴"
                accentColor: plugin.theme.surface1
                onClicked: root.main.remove(root.ready ? root.ready.id : root.one.id)
            }
        }

        Item {
            id: view

            readonly property int columns: 5
            readonly property var shapes: root.main.shapes.slice(0, 20)
            readonly property bool drawn: root.main.shapes.length > 0 && root.one !== null && (root.one.kind === "design" || root.one.kind === "theme" || root.ready !== null)
            readonly property bool photo: !drawn && root.one !== null && root.one.kind === "store" && root.ready === null

            Layout.fillWidth: true
            Layout.fillHeight: true

            Grid {
                anchors.centerIn: parent
                visible: view.drawn
                columns: Math.min(view.columns, view.shapes.length)
                layoutDirection: Shell.I18n.layoutDirection

                Repeater {
                    model: view.drawn ? view.shapes : []

                    Item {
                        id: cell

                        required property var modelData

                        width: view.width / view.columns
                        height: Math.min(width, view.height / Math.ceil(view.shapes.length / view.columns))

                        Item {
                            id: picture

                            property int frame: 0

                            anchors.centerIn: parent
                            width: plugin.s(52)
                            height: width
                            clip: true

                            Image {
                                x: -picture.frame * picture.width
                                width: picture.width * cell.modelData.frames
                                height: picture.height
                                source: "file://" + cell.modelData.file
                                asynchronous: true
                                mipmap: true
                            }

                            Timer {
                                interval: cell.modelData.delay
                                running: root.shown && cell.modelData.frames > 1
                                repeat: true
                                onTriggered: picture.frame = (picture.frame + 1) % cell.modelData.frames
                            }
                        }
                    }
                }
            }

            Photo {
                anchors.fill: parent
                visible: view.photo
                plugin: root.plugin
                source: view.photo ? root.one.image : ""
                whole: true
            }

            Column {
                id: strip

                readonly property string file: {
                    if (!root.one || view.drawn || view.photo) return "";
                    if (root.ready) return "file://" + root.ready.strip;
                    return root.one.kind === "pick" ? plugin.dir + "previews/" + root.offer.strip : "file://" + root.one.strip;
                }

                anchors.centerIn: parent
                spacing: plugin.s(24)

                Repeater {
                    model: strip.file !== "" ? 2 : 0

                    Image {
                        required property int index

                        width: Math.min(view.width, plugin.s(320))
                        height: width / 4
                        source: strip.file
                        sourceClipRect: Qt.rect(index * 256, 0, 256, 64)
                        asynchronous: true
                        mipmap: true
                    }
                }
            }
        }

        Chips {
            id: offers

            Layout.fillWidth: true
            visible: root.one !== null && root.one.variants.length > 1
            model: root.one ? root.one.variants : []
            delegate: Chip {
                required property var modelData
                required property int index

                text: modelData.title
                on: root.main.variant === index
                onClicked: root.main.variant = index
            }
        }

        Chips {
            id: paints

            Layout.fillWidth: true
            visible: root.paintable
            model: root.main.modes
            delegate: Chip {
                required property string modelData

                text: plugin.t("mode_" + modelData, modelData)
                on: root.main.mode === modelData
                onClicked: root.main.setMode(modelData)
            }
        }

        RowLayout {
            Layout.fillWidth: true
            visible: root.paintable && root.main.mode === "custom"
            layoutDirection: Shell.I18n.layoutDirection
            spacing: plugin.s(8)

            Repeater {
                model: ["fill", "line", "accent"]

                Rectangle {
                    id: swatch

                    required property string modelData

                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    implicitHeight: plugin.s(32)
                    radius: plugin.theme.borderRadius
                    color: plugin.theme.surface1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: plugin.s(8)
                        layoutDirection: Shell.I18n.layoutDirection
                        spacing: plugin.s(8)

                        Rectangle {
                            implicitWidth: plugin.s(16)
                            implicitHeight: implicitWidth
                            radius: width / 2
                            color: root.main.custom[swatch.modelData]
                        }

                        PluginText {
                            Layout.fillWidth: true
                            horizontalAlignment: Shell.I18n.textAlignment
                            text: plugin.t("color_" + swatch.modelData, swatch.modelData)
                            font.pixelSize: plugin.s(12)
                            elide: Text.ElideRight
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.pickColor(swatch.modelData)
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            layoutDirection: Shell.I18n.layoutDirection
            spacing: plugin.s(12)

            PluginText {
                text: plugin.t("size", "Size")
                font.pixelSize: plugin.s(13)
            }

            PluginSlider {
                id: sizes

                Layout.fillWidth: true
                from: 16
                to: 96
                stepSize: 4
                value: root.main.size
                defaultValue: 24
                onDragFinished: root.main.setSize(value)
                onMoved: value => {
                    if (!isDragging) root.main.setSize(value);
                }
            }

            PluginText {
                Layout.preferredWidth: plugin.s(24)
                horizontalAlignment: Text.AlignRight
                text: sizes.value
                font.pixelSize: plugin.s(13)
                color: plugin.theme.subtext0
            }
        }

        PluginButton {
            readonly property bool back: root.used && root.main.chosen !== null

            enabled: root.one !== null && !root.working && (!root.used || back)
            opacity: enabled ? 1 : 0.6
            Layout.fillWidth: true
            Layout.preferredHeight: plugin.s(40)
            maxWidth: body.width
            icon: root.working ? "󰇚" : (back ? "󰕌" : "󰄬")
            text: root.working ? plugin.t("working", "Installing") : (back ? plugin.t("restore", "Restore old cursor") : (root.used ? plugin.t("in_use", "In use") : plugin.t("use", "Use")))
            accentColor: root.used || root.working ? plugin.theme.surface1 : plugin.theme.mauve
            textColor: root.used || root.working ? plugin.theme.text : plugin.theme.base
            onClicked: {
                if (back) root.main.reset();
                else root.main.choose(root.one, root.main.variant);
            }
        }
    }
}
