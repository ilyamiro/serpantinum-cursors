#!/usr/bin/env python3
"""Draws the bundled themes: art/build.py <sources> [name...]. Needs resvg and ImageMagick."""
import array
import io
import json
import re
import subprocess
import sys
import tarfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import cursors
from designs import ACCENT, FILL, LINE, OWN, mix

SIZES = (24, 32, 48, 64, 96)


def sheet(cells, unit, px):
    columns = 12
    rows = (len(cells) + columns - 1) // columns
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{columns * px}" height="{rows * px}">']
    for index, (body, _) in enumerate(cells):
        x, y = index % columns * px, index // columns * px
        parts.append(f'<svg x="{x}" y="{y}" width="{px}" height="{px}" viewBox="0 0 {unit} {unit}">{body}</svg>')
    png = subprocess.run(["resvg", "-", "-c"], input=("".join(parts) + "</svg>").encode(), capture_output=True, check=True).stdout
    data = subprocess.run(["magick", "png:-", "-depth", "8", "RGBA:-"], input=png, capture_output=True, check=True).stdout
    stride = columns * px
    pixels = array.array("I", (cursors.premultiply(*data[at:at + 4]) for at in range(0, len(data), 4)))
    out = []
    for index in range(len(cells)):
        x, y = index % columns * px, index // columns * px
        cell = array.array("I")
        for row in range(px):
            cell.extend(pixels[(y + row) * stride + x:(y + row) * stride + x + px])
        out.append(cell)
    return out


def from_vectors(shapes, unit=32, delay=30, share=0.75):
    names, cells = [], []
    for name, value in shapes.items():
        for frame in value if isinstance(value, list) else [value]:
            names.append((name, isinstance(value, list)))
            cells.append(frame)
    sizes = [(nominal, round(nominal / share)) for nominal in SIZES]
    with ThreadPoolExecutor(3) as pool:
        drawn = list(pool.map(lambda size: sheet(cells, unit, size[1]), sizes))
    images = {}
    for (nominal, px), sheet_cells in zip(sizes, drawn):
        for (name, moving), (_, hot), pixels in zip(names, cells, sheet_cells):
            images.setdefault(name, []).append(cursors.Image(nominal, px, px, int(hot[0] * px / unit), int(hot[1] * px / unit), delay if moving else 0, pixels))
    return images


def android(root):
    root = Path(root)
    table = {
        "default": "arrow", "pointer": "hand", "text": "text", "vertical-text": "vertical_text", "wait": "wait",
        "help": "help", "crosshair": "crosshair", "cell": "cell", "copy": "copy", "alias": "alias", "context-menu": "context_menu",
        "grab": "grab", "grabbing": "grabbing", "no-drop": "nodrop", "not-allowed": "nodrop", "all-scroll": "all_scroll",
        "ew-resize": "horizontal_double_arrow", "ns-resize": "vertical_double_arrow", "nwse-resize": "top_left_diagonal_double_arrow",
        "nesw-resize": "top_right_diagonal_double_arrow", "zoom-in": "zoom_in", "zoom-out": "zoom_out",
    }
    colors = {"Fill": FILL, "Stroke": LINE, "FillInverse": FILL, "StrokeInverse": LINE}

    def body(file, plain=None):
        text = (root / file).read_text()
        out, side = [], float(re.search(r'viewportWidth="([\d.]+)"', text)[1])
        for tag in re.findall(r"<path(.*?)/>", text, re.S):
            get = lambda key: (re.search(rf'android:{key}="([^"]*)"', tag, re.S) or [None, ""])[1]
            color = get("fillColor")
            found = re.search(r"pointerIconVector(\w+)", color)
            color = colors[found[1]] if found else plain(color) if color else ""
            if color:
                out.append(f'<path d="{re.sub(r"[ \n]+", " ", get("pathData"))}" fill="{color}" fill-opacity="{get("fillAlpha") or 1}"'
                           + (' fill-rule="evenodd"' if get("fillType") == "evenOdd" else "") + "/>")
        return f'<g transform="scale({24 / side})">{"".join(out)}</g>'

    shapes = {}
    for name, file in table.items():
        icon = (root / f"pointer_{file}_vector_icon.xml").read_text()
        hot = tuple(float(re.search(rf'hotSpot{axis}="([\d.]+)dp"', icon)[1]) for axis in "XY")
        if name == "wait":
            order = re.findall(r"@drawable/(pointer_wait_vector_\d+)", (root / "pointer_wait_vector.xml").read_text())
            frames = [body(f"{one}.xml", lambda color: ACCENT) for one in order[::2]]
            shapes[name] = [(f'<g stroke="{LINE}" stroke-width="1.6">{one}</g>{one}', hot) for one in frames]
        else:
            shapes[name] = (body(f"pointer_{file}_vector.xml", lambda color: LINE), hot)
    images = from_vectors(shapes, 24, 32, 0.875)
    images["progress"] = images["wait"]
    return images


def hvif(data):
    at = 4

    def byte():
        nonlocal at
        at += 1
        return data[at - 1]

    def coordinate():
        value = byte()
        return ((value & 127) << 8 | byte()) / 102 - 128 if value & 128 else value - 32

    def number():
        value = byte() << 16 | byte() << 8 | byte()
        if not value:
            return 0.0
        return (-1 if value >> 23 else 1) * 2.0 ** (((value & 0x7E0000) >> 17) - 32) * (1 + (value & 0x1FFFF) / 0x20000)

    styles, paths, out = [], [], []
    for _ in range(byte()):
        kind = byte()
        if kind == 1:
            styles.append((byte(), byte(), byte(), byte()))
        elif kind == 3:
            styles.append((byte(), byte(), byte(), 255))
        elif kind == 4:
            gray, alpha = byte(), byte()
            styles.append((gray, gray, gray, alpha))
        elif kind == 5:
            gray = byte()
            styles.append((gray, gray, gray, 255))
        elif kind == 2:
            shape, look, stops = byte(), byte(), byte()
            matrix = [number() for _ in range(6)] if look & 2 else [1, 0, 0, 1, 0, 0]
            tones = []
            for _ in range(stops):
                offset = byte() / 255
                if look & 16:
                    gray = byte()
                    tone = gray, gray, gray, 255 if look & 4 else byte()
                else:
                    tone = byte(), byte(), byte(), 255 if look & 4 else byte()
                tones.append(f'<stop offset="{offset:.3f}" stop-color="rgb{tone[:3]}" stop-opacity="{tone[3] / 255:.3f}"/>')
            unique = f"g{zlib.crc32(data)}n{len(styles)}"
            kind = "radialGradient" if shape == 1 else "linearGradient"
            span = 'cx="0" cy="0" r="64"' if shape == 1 else 'x1="-64" y1="0" x2="64" y2="0"'
            out.append(f'<defs><{kind} id="{unique}" gradientUnits="userSpaceOnUse" {span} gradientTransform="matrix({" ".join("%f" % one for one in matrix)})">{"".join(tones)}</{kind}></defs>')
            styles.append(unique)
        else:
            raise ValueError(f"style {kind}")
    for _ in range(byte()):
        flags, count = byte(), byte()
        points = []
        if flags & 8:
            for _ in range(count):
                point = coordinate(), coordinate()
                points.append((point, point, point))
        elif flags & 4:
            commands = [byte() for _ in range((count + 3) // 4)]
            last = (0, 0)
            for index in range(count):
                command = commands[index // 4] >> index % 4 * 2 & 3
                if command == 0:
                    last = coordinate(), last[1]
                elif command == 1:
                    last = last[0], coordinate()
                elif command == 2:
                    last = coordinate(), coordinate()
                else:
                    last = coordinate(), coordinate()
                    before = coordinate(), coordinate()
                    after = coordinate(), coordinate()
                    points.append((last, before, after))
                    continue
                points.append((last, last, last))
        else:
            points = [((coordinate(), coordinate()), (coordinate(), coordinate()), (coordinate(), coordinate())) for _ in range(count)]
        text = "M%.3f %.3f" % points[0][0]
        pairs = list(zip(points, points[1:])) + ([(points[-1], points[0])] if flags & 2 else [])
        for a, b in pairs:
            text += "C%.3f %.3f %.3f %.3f %.3f %.3f" % (*a[2], *b[1], *b[0])
        paths.append(text + ("Z" if flags & 2 else ""))
    for _ in range(byte()):
        if byte() != 10:
            raise ValueError("shape")
        style = styles[byte()]
        red, green, blue, alpha = (0, 0, 0, 255) if isinstance(style, str) else style
        d = "".join(paths[byte()] for _ in range(byte()))
        flags, place, stroke = byte(), "", None
        if flags & 2:
            place = "matrix(%f %f %f %f %f %f)" % tuple(number() for _ in range(6))
        elif flags & 32:
            place = f"translate({coordinate()} {coordinate()})"
        if flags & 8:
            byte(), byte()
        if flags & 16:
            for _ in range(byte()):
                kind = byte()
                if kind == 23:
                    width, options, _ = byte() - 128, byte(), byte()
                    stroke = width, options & 15, options >> 4
                elif kind == 21:
                    width, join, _ = byte() - 128, byte(), byte()
                    stroke = width * 2, join, None
                else:
                    raise ValueError(f"transformer {kind}")
        color = f"url(#{style})" if isinstance(style, str) else f"#{red:02x}{green:02x}{blue:02x}"
        look = f'fill="{color}" fill-rule="evenodd"'
        if stroke:
            joins = {0: "miter", 1: "miter", 2: "round", 3: "bevel"}
            look = f'stroke="{color}" stroke-width="{stroke[0]}" stroke-linejoin="{joins.get(stroke[1], "round")}" stroke-linecap="{ {0: "butt", 1: "square", 2: "round"}.get(stroke[2] or 0, "round")}" fill="{"none" if stroke[2] is not None else color}"'
        out.append(f'<path d="{d}" {look} opacity="{alpha / 255:.3f}" transform="{place or "scale(1)"}"/>')
    return "".join(out)


def haiku(root):
    source = (Path(root) / "src/servers/app/CursorData.cpp").read_text()
    icons = {m[1]: bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m[2]))
             for m in re.finditer(r"const (?:uint8|unsigned char) kCursor(\w+)\[\] = \{(.*?)\};", source, re.S)}
    table = {
        "default": ("SystemDefault", 1, 1), "context-menu": ("ContextMenu", 1, 1), "copy": ("Copy", 1, 1), "alias": ("CreateLink", 1, 1),
        "crosshair": ("CrossHair", 10, 10), "pointer": ("FollowLink", 5, 0), "grab": ("Grab", 1, 1), "grabbing": ("Grabbing", 1, 1),
        "help": ("Help", 0, 8), "text": ("IBeam", 7, 9), "vertical-text": ("IBeamHorizontal", 8, 8), "all-scroll": ("Move", 8, 8),
        "not-allowed": ("NotAllowed", 8, 8), "wait": ("Progress", 7, 10), "e-resize": ("ResizeEast", 8, 8), "ew-resize": ("ResizeEastWest", 8, 8),
        "n-resize": ("ResizeNorth", 8, 8), "ne-resize": ("ResizeNorthEast", 8, 8), "nesw-resize": ("ResizeNorthEastSouthWest", 8, 8),
        "ns-resize": ("ResizeNorthSouth", 8, 8), "nw-resize": ("ResizeNorthWest", 8, 8), "nwse-resize": ("ResizeNorthWestSouthEast", 8, 8),
        "s-resize": ("ResizeSouth", 8, 8), "se-resize": ("ResizeSouthEast", 8, 8), "sw-resize": ("ResizeSouthWest", 8, 8),
        "w-resize": ("ResizeWest", 8, 8), "zoom-in": ("ZoomIn", 6, 6), "zoom-out": ("ZoomOut", 6, 6),
    }
    return from_vectors({name: (hvif(icons[icon]), (x * 2, y * 2)) for name, (icon, x, y) in table.items()}, 44)


def kenney(root):
    root = Path(root) / "Vector/Outline"
    tones = {}

    def body(file):
        text = (root / f"{file}.svg").read_text()
        inner = re.search(r"<svg[^>]*>(.*)</svg>", text, re.S)[1]

        def tone(match):
            value = match[0].lower()
            red, green, blue = (int(value[at:at + 2], 16) for at in (1, 3, 5))
            return mix(LINE, FILL, (red + green + blue) / 765)

        inner = re.sub(r"#[0-9a-fA-F]{6}", tone, inner)
        tones[file] = len(tones)
        return re.sub(r'(id="|url\(#)', rf"\g<1>k{tones[file]}", inner)

    table = {
        "default": ("pointer_b", 9, 6), "pointer": ("hand_point", 9, 5), "grab": ("hand_open", 16, 16), "grabbing": ("hand_closed", 16, 16),
        "text": ("line_vertical", 16, 16), "vertical-text": ("line_horizontal", 16, 16), "crosshair": ("line_cross", 16, 16), "cell": ("cross_large", 16, 16),
        "help": ("cursor_help", 2, 2), "copy": ("cursor_copy", 2, 2), "alias": ("cursor_alias", 2, 2), "context-menu": ("cursor_menu", 2, 2),
        "no-drop": ("cursor_disabled", 2, 2), "not-allowed": ("disabled", 16, 16), "all-scroll": ("resize_a_cross", 16, 16),
        "ew-resize": ("resize_a_horizontal", 16, 16), "ns-resize": ("resize_a_vertical", 16, 16), "nwse-resize": ("resize_a_diagonal_mirror", 16, 16),
        "nesw-resize": ("resize_a_diagonal", 16, 16), "col-resize": ("resize_b_horizontal", 16, 16), "row-resize": ("resize_b_vertical", 16, 16),
        "zoom-in": ("zoom_in", 13, 13), "zoom-out": ("zoom_out", 13, 13), "color-picker": ("drawing_picker", 6, 6), "pencil": ("drawing_pencil", 6, 6),
        "up-arrow": ("arrow_n", 16, 5),
    }
    shapes = {name: (body(file), (x, y)) for name, (file, x, y) in table.items()}
    glass = body("busy_hourglass_outline_detail")
    turns = [0] * 14 + [180 * (1 - (1 - at / 10) ** 3) for at in range(1, 11)]
    shapes["wait"] = [(re.sub("k(\\d+)", rf"w{at}k\1", f'<g transform="rotate({turn:.2f} 16 16)">{glass}</g>') if "id=" in glass else f'<g transform="rotate({turn:.2f} 16 16)">{glass}</g>', (16, 16)) for at, turn in enumerate(turns)]
    small, cogs = body("pointer_b"), body("busy_circle")
    shapes["progress"] = [(f'<g transform="translate(-6 -5)">{small}</g><g transform="translate(23 23) scale(.6) rotate({at * 15}) translate(-16 -16)">{cogs}</g>', (3, 1)) for at in range(24)]
    return from_vectors(shapes, 32, 40)


def serenity(root):
    root = Path(root) / "Base/res/cursor-themes/Default"
    table = {
        "default": "arrow.x2y2", "pointer": "hand.x8y4", "text": "i-beam", "wait": "wait.f14t100", "crosshair": "crosshair", "help": "help.x1y1",
        "not-allowed": "disallowed", "all-scroll": "move", "grab": "drag", "copy": "drag-copy.x7y7", "ew-resize": "resize-horizontal",
        "ns-resize": "resize-vertical", "nwse-resize": "resize-diagonal-tlbr", "nesw-resize": "resize-diagonal-bltr", "col-resize": "resize-column",
        "row-resize": "resize-row", "color-picker": "eyedropper.x2y2", "zoom-in": "zoom.x0y0",
    }
    images = {}
    for name, file in table.items():
        hot = re.search(r"\.x(\d+)y(\d+)", file)
        frames = re.search(r"\.f(\d+)t(\d+)", file)
        count, delay = (int(frames[1]), int(frames[2])) if frames else (1, 0)
        for scale, suffix in ((1, ""), (2, "-2x")):
            path = root / f"{file}{suffix}.png"
            again = 1
            if not path.exists():
                path, again = root / f"{file}.png", scale
            width, height, pixels = cursors.read_png(path.read_bytes())
            wide = width // count
            for frame in range(count):
                cut = array.array("I")
                for y in range(height):
                    cut.extend(pixels[y * width + frame * wide:y * width + (frame + 1) * wide])
                base = cursors.Image(24, wide, height, 0, 0, delay, cut)
                for times in (1,) if scale == 1 else (1, 2):
                    grow = times * again
                    data = cursors.enlarge(base, grow) if grow > 1 else cut
                    w, h, total = wide * grow, height * grow, scale * times
                    x, y = (int(hot[1]) * total, int(hot[2]) * total) if hot else (w // 2, h // 2)
                    images.setdefault(name, []).append(cursors.Image(24 * total, w, h, x, y, delay, data))
    return {name: sorted(value, key=lambda image: image.nominal) for name, value in images.items()}


def graphen(root):
    folder = Path(root) / "Black"
    images = {}
    words = {"Normal": "default", "Background": "progress", "Busy": "wait", "Diagonal_1": "nwse-resize", "Diagonal_2": "nesw-resize", "Hand": "pointer",
             "Handwriting": "pencil", "Help": "help", "Horizontal": "ew-resize", "Move": "all-scroll", "Precision": "crosshair", "Text": "text",
             "Unavailable": "not-allowed", "Vertical": "ns-resize", "Alternative": "up-arrow"}
    for file in folder.iterdir():
        role = words.get(file.stem.replace("Graphen ", "").strip())
        if role and file.suffix in (".cur", ".ani"):
            images[role] = cursors.read_any(file)
    return images


ABOUT = {
    "serpent": (1, "Serpent", True, "Serpantinum", "MIT", ""),
    "facet": (2, "Facet", True, "Serpantinum", "MIT", ""),
    "sticker": (3, "Sticker", True, "Serpantinum", "MIT", ""),
    "android": (4, "Android", True, "The Android Open Source Project", "Apache-2.0", "https://android.googlesource.com/platform/frameworks/base/"),
    "kenney": (5, "Kenney", True, "Kenney", "CC0-1.0", "https://kenney.nl/assets/cursor-pack"),
    "haiku": (6, "Haiku", False, "Haiku, Inc.", "MIT", "https://github.com/haiku/haiku"),
    "serenity": (7, "SerenityOS", False, "The SerenityOS developers", "BSD-2-Clause", "https://github.com/SerenityOS/serenity"),
    "graphen": (8, "Graphen", False, "Alain Richel", "CC0-1.0", "https://github.com/AlainRichell/Graphen-Cursors"),
}


def pack(name, images):
    info = dict(zip(("order", "title", "paint", "author", "license", "page"), ABOUT[name]))
    files = {shape: cursors.write_xcursor(value) for shape, value in images.items()}
    links = cursors.complete(files)
    path = HERE.parent / "themes" / f"{name}.tar.xz"
    with tarfile.open(path, "w:xz", preset=9) as archive:
        for file, data in [("theme.json", json.dumps(info, indent=1).encode()), *sorted(files.items())]:
            entry = tarfile.TarInfo(file)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
        for link, to in sorted(links.items()):
            entry = tarfile.TarInfo(link)
            entry.type, entry.linkname = tarfile.SYMTYPE, to
            archive.addfile(entry)
    print(f"{name}: {len(files)} shapes, {path.stat().st_size // 1024} KB")


def main():
    sources = Path(sys.argv[1])
    adapted = {
        "android": lambda: android(sources / "src-android"),
        "kenney": lambda: kenney(sources / "k"),
        "haiku": lambda: haiku(sources / "src-haiku"),
        "serenity": lambda: serenity(sources / "src-serenity"),
        "graphen": lambda: graphen(sources / "w-graphen"),
    }
    for name in sys.argv[2:] or ABOUT:
        pack(name, from_vectors(OWN[name].shapes(), delay=OWN[name].delay) if name in OWN else adapted[name]())


if __name__ == "__main__":
    main()
