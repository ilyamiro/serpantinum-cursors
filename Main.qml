import QtQuick
import Quickshell.Io
import qs as Shell
import qs.sdk

PluginMain {
    id: root

    readonly property bool allowed: plugin !== null && plugin.permissions.has("exec")
    readonly property bool online: plugin !== null && plugin.permissions.has("network")
    readonly property string state: plugin ? plugin.dataDir + "/before.json" : ""
    readonly property string store: "https://api.pling.com/ocs/v1/content/data?categories=107&format=json&pagesize=20"

    readonly property var chosen: plugin ? plugin.setting("chosen", null) : null
    readonly property int size: plugin ? plugin.setting("size", 24) : 24
    readonly property string mode: plugin ? plugin.setting("mode", "shell") : "shell"
    readonly property var custom: plugin ? plugin.setting("custom", { "fill": "#ffffff", "line": "#1a1a1a", "accent": "#e0483e" }) : null
    readonly property var modes: ["shell", "accent", "dark", "light", "custom"]
    readonly property var colors: {
        if (!plugin) return null;
        const theme = plugin.theme;
        if (mode === "custom") return custom;
        if (mode === "dark") return { "fill": "#1a1a1a", "line": "#ffffff", "accent": hex(theme.mauve) };
        if (mode === "light") return { "fill": "#ffffff", "line": "#1a1a1a", "accent": hex(theme.mauve) };
        if (mode === "accent") return { "fill": hex(theme.mauve), "line": hex(theme.crust), "accent": hex(theme.text) };
        return { "fill": hex(theme.text), "line": hex(theme.crust), "accent": hex(theme.mauve) };
    }
    readonly property string paint: colors ? JSON.stringify(colors) : ""

    property bool ready: false
    property bool popupShown: false
    property var themes: []
    property var designs: []
    property var picks: []
    property string current: ""

    property string tab: "designs"
    property string query: ""
    property var selected: null
    property int variant: 0
    property var shapes: []

    property var jobs: []
    property var running: null
    property bool drawing: false
    property bool redraw: false
    property bool painting: false
    property bool paintAgain: false
    property var painted: []
    property string problem: ""
    property string hint: ""
    property string line: ""

    property var offers: []
    property int page: 0
    property bool more: true
    property bool loading: false
    property bool outdated: false
    property bool unreachable: false
    property bool newest: false

    readonly property var installed: themes.filter(theme => !theme.info.design).map(theme => fromTheme(theme))
    readonly property var shown: {
        if (tab === "store") return offers;
        const words = query.trim().toLowerCase();
        const list = tab === "installed" ? installed : (tab === "designs" ? designs : picks);
        return words === "" ? list : list.filter(one => (one.title + " " + one.author).toLowerCase().includes(words));
    }
    readonly property bool installing: running !== null && running.slow

    function hex(value) {
        return String(value).replace(/^#..(?=.{6}$)/, "#");
    }

    function engine(args, done) {
        const started = plugin.exec(["python3", "-I", plugin.path + "/cursors.py"].concat(args.map(String)), (code, out) => {
            let answer = { "error": code === -1 ? "python" : "failed", "detail": "" };
            try {
                answer = JSON.parse(out);
            } catch (error) {
            }
            if (answer.error) plugin.log.warn(args[0] + ": " + answer.error + " " + (answer.detail || ""));
            done(answer);
        });
        if (!started) done({ "error": "blocked", "detail": "" });
    }

    function differ(one, other) {
        return JSON.stringify(one) !== JSON.stringify(other);
    }

    function add(name, slow, work) {
        jobs = jobs.filter(job => job.name !== name).concat([{ "name": name, "slow": slow, "work": work }]);
        next();
    }

    function next() {
        if (running || jobs.length === 0) return;
        const job = jobs[0];
        jobs = jobs.slice(1);
        running = job;
        problem = "";
        line = "";
        job.work(answer => {
            if (answer && answer.error) fail(answer);
            running = null;
            next();
        });
    }

    function fail(answer) {
        line = answer.error === "read_only" ? answer.detail : "";
        problem = errorText(answer);
    }

    function errorText(answer) {
        if (answer.error === "blocked") return plugin.t("blocked", "Allow this plugin to run programs and use the internet in its settings");
        if (answer.error === "python") return plugin.t("missing", "Install {program} to change cursors").replace("{program}", "python3");
        if (answer.error === "read_only") return plugin.t("read_only", "Your niri config can't be changed from here. Add this line to it:");
        if (answer.error === "niri_config") return plugin.t("niri_config", "niri rejected the change, so its config was left as it was");
        if (answer.error === "compositor") return plugin.t("no_compositor", "The compositor did not accept this cursor");
        if (answer.error === "offline") return plugin.t("offline", "The download did not finish");
        if (answer.error === "changed") return plugin.t("changed", "The file behind this link has changed, so it was not installed");
        if (answer.error === "too_big") return plugin.t("too_big", "This file is too big");
        if (answer.error === "unknown_file") return plugin.t("unknown_file", "This file can't be opened as a cursor");
        if (answer.error === "not_cursor") return plugin.t("not_cursor", "There is no cursor theme in this file");
        if (answer.error === "gone") return plugin.t("gone", "This cursor is not on the computer any more");
        return plugin.t("failed", "Something went wrong. The plugin's log says more");
    }

    function apply(wanted) {
        plugin.setSetting("chosen", wanted);
        put();
    }

    function put() {
        if (!chosen || !allowed) return;
        add("apply", false, done => {
            if (!chosen) {
                done(null);
                return;
            }
            if (!chosen.design) {
                use(chosen.theme, done);
                return;
            }
            const design = chosen.design;
            engine(["paint", design, paint], answer => {
                if (answer.error) done(answer);
                else use(answer.theme, done);
            });
        });
    }

    function use(theme, done) {
        engine(["apply", Shell.Compositor.name, theme, size, state], answer => {
            if (!answer.error) {
                current = theme;
                line = answer.line;
                hint = answer.line !== "" ? plugin.t("add_line", "To keep this cursor after the compositor reloads its config, add this line to it:")
                    : (answer.held !== "" ? plugin.t("held", "Some apps keep {theme}, because XCURSOR_THEME is set in your config").replace("{theme}", answer.held)
                    : (answer.skipped.length > 0 ? plugin.t("skipped", "Some apps may keep the old cursor, because {file} can't be changed").replace("{file}", answer.skipped[0].replace(Shell.Caching.home, "~")) : ""));
            }
            if (answer.error) done(answer);
            else engine(["tidy", theme], tidied => {
                if (tidied.removed && tidied.removed.length > 0) refresh(() => done(null));
                else done(null);
            });
        });
    }

    function choose(one, at) {
        if (one.kind === "design") apply({ "design": one.id });
        else if (one.kind === "theme") apply({ "theme": one.id });
        else {
            const installed = themeOf(one, at);
            if (installed) apply({ "theme": installed.id });
            else download(one, at);
        }
    }

    function download(one, at) {
        if (!online) {
            fail({ "error": "blocked" });
            return;
        }
        const offer = one.variants[at];
        const request = {
            "url": offer.url,
            "name": offer.name,
            "within": offer.within,
            "title": one.kind === "pick" ? (one.title + " " + offer.title).trim() : one.title,
            "info": { "from": one.id, "variant": offer.title, "author": one.author, "license": one.license, "page": one.page }
        };
        if (offer.sha256) request.sha256 = offer.sha256;
        if (offer.file256) request.file256 = offer.file256;
        bring(["get", request], false);
    }

    function renew(request, done) {
        const id = request.info.from.replace(/^pling-/, "");
        if (id === request.info.from) {
            done();
            return;
        }
        plugin.fetch("https://api.pling.com/ocs/v1/content/data/" + id + "?format=json", {}, (status, text, json) => {
            const fresh = json && Array.isArray(json.data) && json.data.length > 0 ? offer(json.data[0]).variants.find(one => one.name === request.name) : null;
            if (fresh) request.url = fresh.url;
            done();
        });
    }

    function bring(args, show) {
        add("bring", true, done => {
            if (args[0] === "get") renew(args[1], () => fetched(["get", JSON.stringify(args[1])], show, done));
            else fetched(args, show, done);
        });
    }

    function fetched(args, show, done) {
        engine(args, answer => {
            if (answer.error) {
                done(answer);
                return;
            }
            refresh(() => {
                if (show || answer.themes.length > 1) {
                    tab = "installed";
                    query = "";
                    selected = installed.find(theme => theme.id === answer.themes[0]) || null;
                }
                apply({ "theme": answer.themes[0] });
                done(null);
            });
        });
    }

    function importFile(path) {
        bring(["import", path], true);
    }

    function remove(theme) {
        add("remove " + theme, false, done => engine(["remove", theme], answer => {
            refresh(() => {
                if (selected && selected.kind === "theme" && selected.id === theme) selectCurrent();
                done(answer);
            });
        }));
    }

    function reset() {
        const before = chosen;
        plugin.setSetting("chosen", null);
        add("apply", false, done => engine(["reset", Shell.Compositor.name, state], answer => {
            if (answer.error) {
                plugin.setSetting("chosen", before);
                done(answer);
                return;
            }
            hint = "";
            if (answer.theme) {
                current = answer.theme;
                plugin.setSetting("size", answer.size);
            }
            refresh(() => {
                selectCurrent();
                done(null);
            });
        }));
    }

    function setSize(value) {
        if (value === size) return;
        plugin.setSetting("size", value);
        if (chosen) put();
        else if (themes.some(theme => theme.id === current)) apply({ "theme": current });
    }

    function setMode(value) {
        plugin.setSetting("mode", value);
    }

    function setCustom(part, value) {
        const next = Object.assign({}, custom);
        next[part] = value;
        plugin.setSetting("custom", next);
        setMode("custom");
    }

    function refresh(done) {
        engine(["list", plugin.cacheDir + "/themes"], answer => {
            if (!answer.themes) fail(answer);
            else if (differ(answer.themes, themes)) themes = answer.themes;
            if (done) done();
        });
    }

    function refreshDesigns(done) {
        if (done) painted = painted.concat([done]);
        if (painting) {
            paintAgain = true;
            return;
        }
        painting = true;
        paintAgain = false;
        engine(["designs", plugin.cacheDir + "/designs", paint], answer => {
            painting = false;
            if (paintAgain) {
                refreshDesigns();
                return;
            }
            const fresh = (answer.designs || []).map(one => Object.assign({ "kind": "design", "variants": [] }, one));
            if (answer.designs && differ(fresh, designs)) {
                designs = fresh;
                if (selected && selected.kind === "design") selected = designs.find(one => one.id === selected.id) || null;
            }
            const waiting = painted;
            painted = [];
            waiting.forEach(call => call());
        });
    }

    function open() {
        if (!selected && designs.length > 0) selectCurrent();
        let waiting = 2;
        const done = () => {
            waiting--;
            if (waiting === 0 && !selected) selectCurrent();
        };
        refresh(done);
        refreshDesigns(done);
        draw();
        if (tab === "store" && offers.length === 0) find(true);
    }

    function selectCurrent() {
        const design = chosen && chosen.design ? designs.find(one => one.id === chosen.design) : null;
        const theme = installed.find(one => one.id === current) || null;
        selected = design || theme || designs[0] || null;
        if (selected) tab = selected.kind === "design" ? "designs" : "installed";
    }

    function draw() {
        if (!popupShown || !selected) return;
        if (drawing) {
            redraw = true;
            return;
        }
        const one = selected;
        const theme = one.kind === "theme" ? one : themeOf(one, variant);
        if (!theme && one.kind !== "design") {
            shapes = [];
            return;
        }
        drawing = true;
        redraw = false;
        const folder = plugin.cacheDir + "/shapes";
        engine(theme ? ["shapes", theme.id, folder] : ["preview", one.id, paint, folder], answer => {
            drawing = false;
            if (redraw) draw();
            else if (selected === one && differ(answer.shapes || [], shapes)) shapes = answer.shapes || [];
        });
    }

    function plain(text) {
        return text.replace(/<|&(?=lt;)/g, "$&\u2060");
    }

    function fromTheme(theme) {
        return {
            "kind": "theme",
            "id": theme.id,
            "title": plain(theme.title),
            "author": theme.info.author || "",
            "license": theme.info.license || "",
            "page": theme.info.page || "",
            "strip": theme.strip,
            "mine": theme.mine,
            "variants": []
        };
    }

    function themeOf(one, at) {
        const offer = one.variants[at];
        return offer ? themes.find(theme => theme.info.from === one.id && theme.info.variant === offer.title) || null : null;
    }

    function inUse(one, at) {
        if (!one) return false;
        if (one.kind === "design") return chosen !== null && chosen.design === one.id;
        if (one.kind === "theme") return !(chosen && chosen.design) && current === one.id;
        const theme = themeOf(one, at);
        return theme !== null && !(chosen && chosen.design) && current === theme.id;
    }

    function find(again) {
        if (!online) {
            unreachable = true;
            return;
        }
        if (loading) {
            outdated = outdated || again;
            return;
        }
        if (again) {
            page = 0;
            more = true;
        }
        if (!more) return;
        loading = true;
        outdated = false;
        const words = query.trim();
        plugin.fetch(store + "&sortmode=" + (newest ? "new" : "high") + "&page=" + page + (words === "" ? "" : "&search=" + encodeURIComponent(words)), {}, (status, text, json) => {
            loading = false;
            if (outdated) {
                find(true);
                return;
            }
            unreachable = json === null || !Array.isArray(json.data);
            if (unreachable) return;
            const known = page === 0 ? [] : offers;
            const fresh = json.data.map(offer).filter(one => one.variants.length > 0 && !known.some(other => other.id === one.id));
            more = json.data.length > 0 && (page + 1) * 20 < json.totalitems;
            page++;
            offers = known.concat(fresh);
            if (more && offers.length < 8) find(false);
        });
    }

    function offer(data) {
        const variants = [];
        for (let at = 1; data["downloadlink" + at] !== undefined; at++) {
            const name = String(data["downloadname" + at] || "");
            const url = String(data["downloadlink" + at]);
            if (/^https:/.test(url) && /\.(zip|tar|tgz|tar\.\w+|7z|rar)$/i.test(name) && !/hyprcursor/i.test(name)) variants.push({ "title": plain(name.replace(/\.(tar\.\w+|\w+)$/i, "")), "name": name, "url": url });
        }
        variants.sort((a, b) => /windows/i.test(a.name) - /windows/i.test(b.name));
        return {
            "kind": "store",
            "id": "pling-" + data.id,
            "title": plain(String(data.name)),
            "author": String(data.personid || ""),
            "license": "",
            "page": /^https:/.test(data.detailpage) ? data.detailpage : "",
            "image": /^https:/.test(data.smallpreviewpic1) ? data.smallpreviewpic1 : "",
            "downloads": Number(data.downloads) || 0,
            "variants": variants
        };
    }

    function byName(name) {
        const words = name.trim().toLowerCase();
        const same = one => one.id.toLowerCase() === words || one.title.toLowerCase() === words;
        return designs.find(same) || installed.find(same) || picks.find(same) || null;
    }

    onLoaded: {
        ready = true;
        picks = JSON.parse(picksFile.text()).map(one => Object.assign({ "kind": "pick" }, one));
        if (!allowed) return;
        if (chosen) put();
        engine(["current"], answer => {
            if (answer.error || current !== "") return;
            current = answer.theme;
            if (!chosen && plugin.setting("size", 0) === 0) plugin.setSetting("size", answer.size);
        });
        refresh();
        refreshDesigns();
    }
    onAllowedChanged: if (ready && allowed) put()
    onPaintChanged: {
        if (!ready) return;
        Qt.callLater(repaint);
    }
    onSelectedChanged: {
        variant = selected ? Math.max(0, selected.variants.findIndex((one, at) => inUse(selected, at))) : 0;
        Qt.callLater(draw);
    }
    onVariantChanged: Qt.callLater(draw)
    onThemesChanged: Qt.callLater(draw)
    onPopupShownChanged: {
        if (popupShown) {
            open();
            return;
        }
        problem = "";
        if (line === "") hint = "";
    }
    onTabChanged: if (tab === "store" && offers.length === 0) find(true)
    onQueryChanged: if (tab === "store") Qt.callLater(find, true)
    onNewestChanged: find(true)

    function repaint() {
        if (chosen && chosen.design) put();
        if (!popupShown) return;
        refreshDesigns();
    }

    FileView {
        id: picksFile

        path: root.plugin ? root.plugin.path + "/picks.json" : ""
        blockLoading: true
    }

    Ipc {
        function use(name: string): string {
            root.refresh(() => root.refreshDesigns(() => {
                const one = root.byName(name);
                if (one) root.choose(one, 0);
                else root.plugin.log.warn("no cursor named " + name);
            }));
            return "";
        }

        function size(value: int): string {
            if (value < 16 || value > 96) return "16-96";
            root.setSize(value);
            return "";
        }

        function reset() {
            root.reset();
        }

        function status(): string {
            return root.current + " " + root.size;
        }
    }
}
