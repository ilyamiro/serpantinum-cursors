#!/usr/bin/env python3
"""Pins the recommended themes and draws their previews: art/picks.py <download folder>."""
import hashlib
import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import cursors


def release(repo, tag, *variants):
    return [(title, f"https://github.com/{repo}/releases/download/{tag}/{file}", within) for title, file, within in variants]


def tree(repo, commit, *variants):
    return [(title, f"https://codeload.github.com/{repo}/tar.gz/{commit}", within) for title, within in variants]


def named(pattern, *titles):
    return [(title, pattern.format(title.replace(" ", "-")), "") for title in titles]


PICKS = [
    ("bibata", "Bibata", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/Bibata_Cursor", release("ful1e5/Bibata_Cursor", "v2.0.7", *named(
        "Bibata-{}.tar.xz", "Modern Ice", "Modern Classic", "Modern Amber", "Original Ice", "Original Classic", "Original Amber"))),
    ("macos", "macOS", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/apple_cursor", release("ful1e5/apple_cursor", "v2.0.1", ("Black", "macOS.tar.xz", "macOS"), ("White", "macOS-White.tar.xz", "macOS-White"))),
    ("phinger", "Phinger", "Philipp Schaffrath", "CC-BY-SA-4.0", "phisch/phinger-cursors", release("phisch/phinger-cursors", "v2.2", *[
        (title, "phinger-cursors-variants.tar.bz2", within) for title, within in (("Dark", "phinger-cursors-dark"), ("Light", "phinger-cursors-light"))])),
    ("google-dot", "Google Dot", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/Google_Cursor", release("ful1e5/Google_Cursor", "v2.0.0", *named("GoogleDot-{}.tar.gz", "Blue", "Black", "White", "Red"))),
    ("posy", "Posy", "Michiel de Boer", "CC-BY-NC-4.0", "simtrami/posy-improved-cursor-linux", tree("simtrami/posy-improved-cursor-linux", "ffef15950490af620fd0f70cc98847880f63d96e",
        ("White", "Posy_Cursor"), ("Black", "Posy_Cursor_Black"), ("Mono", "Posy_Cursor_Mono"), ("Mono black", "Posy_Cursor_Mono_Black"))),
    ("catppuccin", "Catppuccin", "Catppuccin", "GPL-2.0", "catppuccin/cursors", release("catppuccin/cursors", "v2.0.0", *[
        (f"{flavour.title()} {accent}", f"catppuccin-{flavour}-{accent}-cursors.zip", "") for flavour, accent in (
            ("mocha", "mauve"), ("mocha", "dark"), ("mocha", "light"), ("mocha", "blue"), ("mocha", "peach"), ("latte", "mauve"), ("latte", "light"), ("frappe", "blue"), ("macchiato", "pink"))])),
    ("rose-pine", "Rosé Pine", "Rosé Pine", "GPL-3.0", "rose-pine/cursor", release("rose-pine/cursor", "v1.1.0", ("Main", "BreezeX-RosePine-Linux.tar.xz", ""), ("Dawn", "BreezeX-RosePineDawn-Linux.tar.xz", ""))),
    ("dracula", "Dracula", "Dracula Theme", "GPL-3.0", "dracula/gtk", release("dracula/gtk", "v4.0.0", ("", "Dracula-cursors.tar.xz", ""))),
    ("nordzy", "Nordzy", "Guillaume Boehm", "GPL-3.0", "guillaumeboehm/Nordzy-cursors", release("guillaumeboehm/Nordzy-cursors", "v2.4.0", ("Dark", "Nordzy-cursors.tar.gz", ""), ("White", "Nordzy-cursors-white.tar.gz", ""))),
    ("capitaine", "Capitaine", "Sainnhe Park", "LGPL-3.0", "sainnhe/capitaine-cursors", release("sainnhe/capitaine-cursors", "r5", *[
        (title, "Linux.zip", within) for title, within in (("Default", "Capitaine Cursors"), ("White", "Capitaine Cursors - White"), ("Gruvbox", "Capitaine Cursors (Gruvbox)"), ("Nord", "Capitaine Cursors (Nord)"), ("Palenight", "Capitaine Cursors (Palenight)"))])),
    ("breezex", "BreezeX", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/BreezeX_Cursor", release("ful1e5/BreezeX_Cursor", "v2.0.1", *named("BreezeX-{}.tar.xz", "Dark", "Black", "Light"))),
    ("fuchsia", "Fuchsia", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/fuchsia-cursor", release("ful1e5/fuchsia-cursor", "v2.0.1", ("Default", "Fuchsia.tar.xz", "Fuchsia"), ("Pop", "Fuchsia-Pop.tar.xz", ""), ("Amber", "Fuchsia-Amber.tar.xz", ""), ("Red", "Fuchsia-Red.tar.xz", ""))),
    ("notwaita", "Notwaita", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/notwaita-cursor", release("ful1e5/notwaita-cursor", "v1.0.0-alpha1", *named("Notwaita-{}.tar.xz", "Black", "White", "Gray"))),
    ("xcursor-pro", "XCursor Pro", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/XCursor-pro", release("ful1e5/XCursor-pro", "v2.0.2", *named("XCursor-Pro-{}.tar.xz", "Dark", "Light", "Red"))),
    ("whitesur", "WhiteSur", "Vince Liuice", "GPL-3.0", "vinceliuice/WhiteSur-cursors", tree("vinceliuice/WhiteSur-cursors", "e190baf618ed95ee217d2fd45589bd309b37672b", ("", "dist"))),
    ("vimix", "Vimix", "Vince Liuice", "GPL-3.0", "vinceliuice/Vimix-cursors", tree("vinceliuice/Vimix-cursors", "9bc292f40904e0a33780eda5c5d92eb9a1154e9c", ("Dark", "/dist"), ("White", "/dist-white"))),
    ("layan", "Layan", "Vince Liuice", "GPL-3.0", "vinceliuice/Layan-cursors", tree("vinceliuice/Layan-cursors", "b8c46895b64ac52ee538629d274a2787b3c0921e", ("Default", "/dist"), ("White", "/dist-white"), ("Border", "/dist-border"))),
    ("graphite", "Graphite", "Vince Liuice", "GPL-3.0", "vinceliuice/Graphite-cursors", tree("vinceliuice/Graphite-cursors", "0249b10b36d30746f08fcb925d456fedb3c54b9d", ("Dark", "/dist-dark"), ("Light", "/dist-light"), ("Dark Nord", "/dist-dark-nord"), ("Light Nord", "/dist-light-nord"))),
    ("arc", "Arc", "Yeyushengfan258", "GPL-3.0", "yeyushengfan258", [
        *tree("yeyushengfan258/ArcMidnight-Cursors", "7f7d140a41fc134e72747d1052965b2c308b99de", ("Midnight", "/dist")),
        *tree("yeyushengfan258/ArcAurora-Cursors", "9689e49487818bface315f8cf1d2c4f860f050a7", ("Aurora", "/dist")),
        *tree("yeyushengfan258/ArcStarry-Cursors", "3473335fdf2ea45ac57375352e5290ce273cba9c", ("Starry", "/dist"))]),
    ("future", "Future", "Yeyushengfan258", "GPL-3.0", "yeyushengfan258/Future-cursors", tree("yeyushengfan258/Future-cursors", "587c14d2f5bd2dc34095a4efbb1a729eb72a1d36", ("", "/dist"))),
    ("lyra", "Lyra", "Yeyushengfan258", "GPL-3.0", "yeyushengfan258/Lyra-Cursors", tree("yeyushengfan258/Lyra-Cursors", "c096c54034f95bd35699b3226250e5c5ec015d9a", ("", "/dist"))),
    ("mocu", "Mocu", "Severin Meyer", "CC0-1.0", "sevmeyer/mocu-xcursor", release("sevmeyer/mocu-xcursor", "1.1", *[
        (title, "mocu-xcursor-1.1.zip", within) for title, within in (("Black", "Mocu-Black-Right"), ("White", "Mocu-White-Right"))])),
    ("frost-ribbon", "Frost Ribbon", "amor-purus", "CC-BY-4.0", "amor-purus/FrostRibbon", release("amor-purus/FrostRibbon", "v1.0.0", ("", "FrostRibbon-Win11.zip", None))),
    ("cthulhu", "Cthulhu", "CYoJkoY", "CC-BY-4.0", "CYoJkoY/CthulhuCursor", release("CYoJkoY/CthulhuCursor", "v1.0.0", ("", "CthulhuCursor.zip", None))),
    ("banana", "Banana", "Abdulkaiz Khatri", "GPL-3.0", "ful1e5/banana-cursor", release("ful1e5/banana-cursor", "v2.0.0", ("Yellow", "Banana.tar.xz", "Banana"), ("Green", "Banana-Green.tar.xz", ""), ("Blue", "Banana-Blue.tar.xz", ""), ("Red", "Banana-Red.tar.xz", ""))),
]


def make(job):
    folder, key, title, variant, url, within = job
    name = url.rsplit("/", 1)[-1] if "/releases/" in url else url.rsplit("/", 1)[-1][:12] + ".tar.gz"
    file = folder / (re.sub(r"\W+", "_", url)[-80:] + "-" + name)
    if not file.exists():
        cursors.fetch(url, file.with_suffix(".part"))
        file.with_suffix(".part").rename(file)
    strip = re.sub(r"\W+", "-", f"{key} {variant}".lower()).strip("-") + ".png"
    with tempfile.TemporaryDirectory() as work:
        root = Path(work) / "out"
        if within is None:
            (theme,) = cursors.command_import(file, title)["themes"]
            cursors.draw_strip(cursors.ICONS / theme, HERE.parent / "previews" / strip)
            return {"title": variant, "url": url, "name": name, "file256": hashlib.sha256(file.read_bytes()).hexdigest(), "strip": strip}
        cursors.unpack(file, root / cursors.clean(re.sub(r"(?i)\.(tar\.\w+|\w+)$", "", name)))
        found = [one.parent for one, _, _ in cursors.inside(root) if one.name == "cursors"]
        wanted = [theme for theme in found if str(theme).endswith(within)]
        if len(wanted) != 1:
            return f"{key} {variant}: {len(wanted)} match {within!r} of {[str(theme.relative_to(root)) for theme in found][:30]}"
        cursors.draw_strip(wanted[0], HERE.parent / "previews" / strip)
        return {"title": variant, "url": url, "name": name, "within": within, "sha256": cursors.tree_hash(wanted[0]), "strip": strip}


def main():
    folder = Path(sys.argv[1])
    icons = tempfile.TemporaryDirectory()
    cursors.ICONS = Path(icons.name)
    folder.mkdir(exist_ok=True)
    jobs = [(folder, key, title, *variant) for key, title, _, _, _, variants in PICKS for variant in variants]
    first = {}
    for job in jobs:
        first.setdefault(job[4], job)
    with ThreadPoolExecutor(6) as pool:
        early = dict(zip(first, pool.map(attempt, first.values())))
        rest = [job for job in jobs if first[job[4]] is not job]
        late = dict(zip(((job[1], job[3]) for job in rest), pool.map(attempt, rest)))
    out = []
    for key, title, author, licence, page, variants in PICKS:
        made = []
        for variant, url, _ in variants:
            one = late.get((key, variant), early[url])
            made.append(one) if isinstance(one, dict) else print(one)
        out.append({"id": key, "title": title, "author": author, "license": licence, "page": f"https://github.com/{page}", "variants": made})
    (HERE.parent / "picks.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(sum(len(one["variants"]) for one in out), "of", len(jobs))


def attempt(job):
    try:
        return make(job)
    except Exception as error:
        return f"{job[1]} {job[3]}: {type(error).__name__} {error} {job[4]}"


if __name__ == "__main__":
    main()
