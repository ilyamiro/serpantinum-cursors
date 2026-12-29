#!/usr/bin/env python3
import array
import configparser
import hashlib
import io
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tarfile
import tempfile
import unicodedata
import zlib
from pathlib import Path

HOME = Path.home()
DATA_HOME = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
LEGACY = HOME / ".icons"
SEARCHED = [os.path.realpath(os.path.expanduser(part)) for part in os.environ.get("XCURSOR_PATH", "").split(":") if part]
ICONS = LEGACY if os.path.realpath(LEGACY) in SEARCHED and os.path.realpath(DATA_HOME / "icons") not in SEARCHED else DATA_HOME / "icons"
HERE = Path(__file__).resolve().parent
MARK = ".serpantinum-cursor.json"
MAX_UNPACKED = 600 * 1024 * 1024
MAX_MEMBERS = 40000
SIZES = (24, 32, 48, 64, 96)

NAMES = {
    "default": "left_ptr arrow top_left_arrow top-left-arrow size-bdiag-arrow",
    "context-menu": "08ffe1cb5fe6fc01f906f1c063814ccf",
    "help": "question_arrow whats_this left_ptr_help gumby dnd-ask d9ce0ab605698f320427677b458ad60b 5c6cd98b3f3ebcb1f9c7f1c204630408",
    "pointer": "hand hand1 hand2 pointing_hand openhand9 e29285e634086352946a0e7090d73106 9d800788f1b08800ae810202380a0822",
    "progress": "left_ptr_watch half-busy 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599",
    "wait": "watch clock 0426c94ea35c87780ff01dc239897213",
    "cell": "plus",
    "crosshair": "cross cross_reverse diamond_cross tcross",
    "text": "xterm ibeam",
    "vertical-text": "048008013003cff3c00c801001200000",
    "alias": "link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8",
    "copy": "dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8",
    "move": "dnd-move 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f",
    "no-drop": "dnd-no-drop dnd-none 03b6e0fcb3499374a867c041f52298f0",
    "not-allowed": "crossed_circle forbidden circle pirate",
    "grab": "openhand",
    "grabbing": "closedhand fcf21c00b30f7e3f83fe0dfd12e71cff",
    "all-scroll": "fleur size_all all_scroll",
    "col-resize": "sb_h_double_arrow split_h 14fef782d02440884392942c11205230 043a9f68147c53184671403ffa811cc5",
    "row-resize": "sb_v_double_arrow split_v 2870a09082c103050810ffdffffe0204",
    "n-resize": "top_side sb_up_arrow",
    "e-resize": "right_side sb_right_arrow",
    "s-resize": "bottom_side sb_down_arrow",
    "w-resize": "left_side sb_left_arrow",
    "ne-resize": "top_right_corner ur_angle",
    "nw-resize": "top_left_corner ul_angle",
    "se-resize": "bottom_right_corner lr_angle",
    "sw-resize": "bottom_left_corner ll_angle",
    "ew-resize": "h_double_arrow size_hor size-hor 028006030e0e7ebffc7f7070c0600140",
    "ns-resize": "v_double_arrow double_arrow size_ver size-ver 00008160000006810000408080010102",
    "nesw-resize": "fd_double_arrow size_bdiag size-bdiag fcf1c3c7cd4491d801f1e1c78f100000 50585d75b494802d0151028115016902",
    "nwse-resize": "bd_double_arrow size_fdiag size-fdiag c7088f0f3e6c8088236ef8e1e3e70000 38c5dff7c7b8962045400281044508d2",
    "zoom-in": "zoom_in f41c0e382c94c0958e07017e42b00462",
    "zoom-out": "zoom_out f41c0e382c97c0938e07017e42800402",
    "color-picker": "pipette dropper",
    "up-arrow": "up_arrow center_ptr",
    "pencil": "draft",
    "right_ptr": "draft_large draft_small",
    "X_cursor": "x-cursor kill",
}
FALLBACK = {
    "context-menu": "default", "help": "default", "pointer": "default", "progress": "wait", "wait": "progress",
    "cell": "crosshair", "crosshair": "default", "text": "default", "vertical-text": "text", "alias": "default",
    "copy": "default", "move": "all-scroll", "no-drop": "not-allowed", "not-allowed": "default", "grab": "pointer",
    "grabbing": "all-scroll", "all-scroll": "default", "col-resize": "ew-resize", "row-resize": "ns-resize",
    "n-resize": "ns-resize", "e-resize": "ew-resize", "s-resize": "ns-resize", "w-resize": "ew-resize",
    "ne-resize": "nesw-resize", "nw-resize": "nwse-resize", "se-resize": "nwse-resize", "sw-resize": "nesw-resize",
    "ew-resize": "default", "ns-resize": "default", "nesw-resize": "default", "nwse-resize": "default",
    "zoom-in": "crosshair", "zoom-out": "crosshair", "color-picker": "crosshair", "up-arrow": "default",
    "pencil": "default", "right_ptr": "default", "X_cursor": "not-allowed",
}
SHOWN = ("default", "pointer", "text", "progress", "wait", "help", "crosshair", "move", "grab", "grabbing",
         "not-allowed", "copy", "alias", "ew-resize", "ns-resize", "nwse-resize", "nesw-resize", "zoom-in",
         "zoom-out", "context-menu", "color-picker")
STRIP = ("default", "pointer", "text", "wait", "grab", "move", "not-allowed", "nwse-resize")
WINDOWS = ("default", "help", "progress", "wait", "crosshair", "text", "pencil", "not-allowed", "ns-resize",
           "ew-resize", "nwse-resize", "nesw-resize", "all-scroll", "up-arrow", "pointer")
WINDOWS_KEYS = {
    "arrow": "default", "help": "help", "appstarting": "progress", "wait": "wait", "crosshair": "crosshair",
    "ibeam": "text", "nwpen": "pencil", "no": "not-allowed", "sizens": "ns-resize", "sizewe": "ew-resize",
    "sizenwse": "nwse-resize", "sizenesw": "nesw-resize", "sizeall": "all-scroll", "uparrow": "up-arrow",
    "hand": "pointer",
}
WINDOWS_WORDS = (
    (r"nwse|diag\w*[ _-]?(resize)?[ _-]?1|size[ _-]?nw|dgn1|lnwse", "nwse-resize"),
    (r"nesw|diag\w*[ _-]?(resize)?[ _-]?2|size[ _-]?ne|dgn2", "nesw-resize"),
    (r"app[ _-]?starting|background|working|work|progress", "progress"),
    (r"unavail|not[ _-]?allowed|forbid|^no$|\bno\b|denied|disallow", "not-allowed"),
    (r"i[ _-]?beam|text|beam", "text"),
    (r"cross|precision", "crosshair"),
    (r"horz|horiz|size[ _-]?we|\bew\b|^we$", "ew-resize"),
    (r"vert|size[ _-]?ns|^ns$", "ns-resize"),
    (r"size[ _-]?all|move", "all-scroll"),
    (r"up[ _-]?arrow|alternat|^up$|^alt$", "up-arrow"),
    (r"pen|handwrit", "pencil"),
    (r"busy|wait", "wait"),
    (r"help|question", "help"),
    (r"link|hand|^pointer$", "pointer"),
    (r"arrow|normal|default|pointer|cursor", "default"),
)


class Problem(Exception):
    def __init__(self, code, detail=""):
        super().__init__(detail or code)
        self.code = code


class Image:
    __slots__ = ("nominal", "width", "height", "x", "y", "delay", "pixels")

    def __init__(self, nominal, width, height, x, y, delay, pixels):
        self.nominal = nominal
        self.width = width
        self.height = height
        self.x = min(max(x, 0), width - 1)
        self.y = min(max(y, 0), height - 1)
        self.delay = delay
        self.pixels = pixels


def words(data):
    out = array.array("I", data)
    if sys.byteorder == "big":
        out.byteswap()
    return out


def raw(pixels):
    if sys.byteorder == "big":
        pixels = array.array("I", pixels)
        pixels.byteswap()
    return pixels.tobytes()


def premultiply(r, g, b, a):
    if a == 255:
        return 0xFF000000 | r << 16 | g << 8 | b
    if a == 0:
        return 0
    return a << 24 | (r * a + 127) // 255 << 16 | (g * a + 127) // 255 << 8 | (b * a + 127) // 255


class Straight(dict):
    def __missing__(self, pixel):
        a = pixel >> 24
        if a == 0:
            value = 0
        else:
            value = (min(255, (pixel >> 16 & 255) * 255 // a) | min(255, (pixel >> 8 & 255) * 255 // a) << 8
                     | min(255, (pixel & 255) * 255 // a) << 16 | a << 24)
        self[pixel] = value
        return value


STRAIGHT = Straight()


def read_xcursor(data, wanted=None):
    if data[:4] != b"Xcur" or len(data) < 16:
        raise ValueError("not an Xcursor file")
    count = struct.unpack_from("<I", data, 12)[0]
    if count > 65536:
        raise ValueError("too many images")
    entries = []
    for index in range(count):
        kind, nominal, position = struct.unpack_from("<III", data, 16 + index * 12)
        if kind == 0xFFFD0002:
            entries.append((nominal, position))
    if wanted is not None and entries:
        best = min({nominal for nominal, _ in entries}, key=lambda size: (abs(size - wanted), -size))
        entries = [entry for entry in entries if entry[0] == best]
    images = []
    for nominal, position in entries:
        width, height, x, y, delay = struct.unpack_from("<5I", data, position + 16)
        if not 0 < width <= 1024 or not 0 < height <= 1024:
            raise ValueError("bad size")
        pixels = data[position + 36:position + 36 + width * height * 4]
        if len(pixels) != width * height * 4:
            raise ValueError("cut off")
        images.append(Image(nominal, width, height, x, y, delay, words(pixels)))
    if not images:
        raise ValueError("no images")
    return images


def write_xcursor(images):
    out = [struct.pack("<4sIII", b"Xcur", 16, 0x10000, len(images))]
    position = 16 + 12 * len(images)
    bodies = []
    for image in images:
        out.append(struct.pack("<III", 0xFFFD0002, image.nominal, position))
        bodies.append(struct.pack("<9I", 36, 0xFFFD0002, image.nominal, 1, image.width, image.height, image.x, image.y, image.delay))
        bodies.append(raw(image.pixels))
        position += 36 + len(image.pixels) * 4
    return b"".join(out + bodies)


def write_png(path, width, height, pixels):
    data = raw(array.array("I", map(STRAIGHT.__getitem__, pixels)))
    stride = width * 4
    rows = b"".join(b"\0" + data[y * stride:(y + 1) * stride] for y in range(height))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    path = Path(path)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.new")
    temporary.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                          + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))
    temporary.replace(path)


def read_png(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    position, body, palette, alpha, header = 8, b"", b"", b"", None
    while position + 8 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, position)
        part = data[position + 8:position + 8 + length]
        position += 12 + length
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", part)
        elif kind == b"PLTE":
            palette = part
        elif kind == b"tRNS":
            alpha = part
        elif kind == b"IDAT":
            body += part
        elif kind == b"IEND":
            break
    if header is None:
        raise ValueError("broken PNG")
    width, height, depth, color, _, _, interlace = header
    if max(width, height) > 2048:
        raise Problem("too_big")
    if interlace or not width or not height or color not in (0, 2, 3, 4, 6):
        raise ValueError("unsupported PNG")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
    stride = (width * channels * depth + 7) // 8
    step = max(1, channels * depth // 8)
    unpacker = zlib.decompressobj()
    data = unpacker.decompress(body, (stride + 1) * height)
    if len(data) < (stride + 1) * height:
        raise ValueError("cut off")
    previous = bytearray(stride)
    pixels = array.array("I")
    for y in range(height):
        start = y * (stride + 1)
        mode = data[start]
        row = bytearray(data[start + 1:start + 1 + stride])
        if mode == 1:
            for i in range(step, stride):
                row[i] = (row[i] + row[i - step]) & 255
        elif mode == 2:
            for i in range(stride):
                row[i] = (row[i] + previous[i]) & 255
        elif mode == 3:
            for i in range(stride):
                row[i] = (row[i] + ((row[i - step] if i >= step else 0) + previous[i]) // 2) & 255
        elif mode == 4:
            for i in range(stride):
                a = row[i - step] if i >= step else 0
                b = previous[i]
                c = previous[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        previous = row
        if depth == 16:
            samples = row[::2]
        elif depth == 8:
            samples = row
        else:
            mask = (1 << depth) - 1
            samples = [row[i // (8 // depth)] >> (8 - depth - i % (8 // depth) * depth) & mask for i in range(width * channels)]
            if color == 0:
                samples = [value * 255 // mask for value in samples]
        for x in range(width):
            at = x * channels
            if color == 3:
                entry = samples[at]
                r, g, b = palette[entry * 3:entry * 3 + 3]
                a = alpha[entry] if entry < len(alpha) else 255
            elif color in (0, 4):
                r = g = b = samples[at]
                a = samples[at + 1] if color == 4 else 255
            else:
                r, g, b = samples[at:at + 3]
                a = samples[at + 3] if color == 6 else 255
            pixels.append(premultiply(r, g, b, a))
    return width, height, pixels


def read_dib(data):
    size, width, height, _, depth, compression = struct.unpack_from("<IiiHHI", data, 0)
    height //= 2
    if compression not in (0, 3) or not 0 < width <= 512 or not 0 < height <= 512 or depth not in (1, 4, 8, 24, 32):
        raise ValueError("unsupported cursor image")
    used = struct.unpack_from("<I", data, 32)[0]
    colors = (used or 1 << depth) if depth <= 8 else 0
    palette = [struct.unpack_from("<BBBB", data, size + index * 4) for index in range(colors)]
    position = size + colors * 4
    stride = (width * depth + 31) // 32 * 4
    mask_stride = (width + 31) // 32 * 4
    mask_at = position + stride * height
    has_alpha = depth == 32 and any(data[position + 3:mask_at:4])
    ones = array.array("I", bytes(width * height * 4))
    for y in range(height):
        row = position + (height - 1 - y) * stride
        mask = mask_at + (height - 1 - y) * mask_stride
        for x in range(width):
            if depth == 32:
                b, g, r, a = data[row + x * 4:row + x * 4 + 4]
            elif depth == 24:
                b, g, r = data[row + x * 3:row + x * 3 + 3]
                a = 255
            else:
                bit = x * depth
                index = data[row + bit // 8] >> (8 - depth - bit % 8) & (1 << depth) - 1
                b, g, r = palette[index][:3] if index < len(palette) else (0, 0, 0)
                a = 255
            if not has_alpha:
                at = mask + x // 8
                hidden = at < len(data) and data[at] >> (7 - x % 8) & 1
                if hidden:
                    a = 255 if r or g or b else 0
                    r = g = b = 0
                else:
                    a = 255
            ones[y * width + x] = premultiply(r, g, b, a)
    return width, height, ones


def read_cur(data, delay=0):
    reserved, kind, count = struct.unpack_from("<HHH", data, 0)
    if reserved != 0 or kind not in (1, 2) or not 0 < count <= 64:
        raise ValueError("not a cursor")
    images = {}
    for index in range(count):
        width, height, _, _, x, y, length, position = struct.unpack_from("<BBBBHHII", data, 6 + index * 16)
        body = data[position:position + length]
        try:
            width, height, pixels = read_png(body) if body[:4] == b"\x89PNG" else read_dib(body)
        except (ValueError, struct.error, IndexError):
            continue
        if kind == 1:
            x = y = 0
        images[max(width, height)] = Image(max(width, height), width, height, x, y, delay, pixels)
    if not images:
        raise ValueError("no usable image")
    return [images[size] for size in sorted(images)]


def read_ani(data):
    if data[:4] != b"RIFF" or data[8:12] != b"ACON":
        raise ValueError("not an animated cursor")
    frames, rates, order, rate = [], [], [], 10

    def walk(start, end):
        nonlocal rate
        position = start
        while position + 8 <= end:
            kind, length = struct.unpack_from("<4sI", data, position)
            body = position + 8
            stop = min(body + length, end)
            if kind == b"LIST":
                walk(body + 4, stop)
            elif kind == b"anih" and stop - body >= 32:
                rate = struct.unpack_from("<I", data, body + 28)[0] or 10
            elif kind == b"rate":
                rates.extend(struct.unpack_from("<%dI" % ((stop - body) // 4), data, body))
            elif kind == b"seq ":
                order.extend(struct.unpack_from("<%dI" % ((stop - body) // 4), data, body))
            elif kind == b"icon":
                frames.append(read_cur(data[body:stop]))
            position = body + length + (length & 1)

    walk(12, len(data))
    if not frames:
        raise ValueError("no frames")
    order = [index for index in order if index < len(frames)] or list(range(len(frames)))
    images = []
    for step, index in enumerate(order[:400]):
        ticks = rates[step] if step < len(rates) and rates[step] else rate
        for image in frames[index]:
            images.append(Image(image.nominal, image.width, image.height, image.x, image.y, max(16, ticks * 1000 // 60), image.pixels))
    return sorted(images, key=lambda image: image.nominal)


def resize(image, width, height):
    if (width, height) == (image.width, image.height):
        return image.pixels

    def spans(old, new):
        ratio = old / new
        for index in range(new):
            if ratio >= 1:
                low, high = index * ratio, (index + 1) * ratio
                span = [(at, min(at + 1, high) - max(at, low)) for at in range(int(low), min(old, int(high - 1e-9) + 1))]
            else:
                center = (index + 0.5) * ratio - 0.5
                at = int(center // 1)
                span = [(min(max(at, 0), old - 1), at + 1 - center), (min(at + 1, old - 1), center - at)]
            total = sum(weight for _, weight in span)
            weights = [round(weight * 256 / total) for _, weight in span]
            weights[weights.index(max(weights))] += 256 - sum(weights)
            yield [(at, weight) for (at, _), weight in zip(span, weights)]

    def blend(pixels, old, new, across):
        rows = []
        for y in range(old):
            wide = bytearray(across * 8)
            wide[::2] = pixels[y * across:(y + 1) * across].tobytes()
            rows.append(int.from_bytes(wide, "little"))
        half = int.from_bytes(b"\x80\0" * (across * 4), "little")
        out = array.array("I")
        for span in spans(old, new):
            out.frombytes(sum((rows[at] * weight for at, weight in span), half).to_bytes(across * 8, "little")[1::2])
        return out

    def turned(pixels, stride):
        out = array.array("I")
        for x in range(stride):
            out.extend(pixels[x::stride])
        return out

    down = blend(image.pixels, image.height, height, image.width)
    return turned(blend(turned(down, image.width), image.width, width, height), height)


def enlarge(image, times):
    out = array.array("I")
    for y in range(image.height):
        line = array.array("I")
        for pixel in image.pixels[y * image.width:(y + 1) * image.width]:
            line.extend([pixel] * times)
        out.extend(line * times)
    return out


def blocky(images):
    return all(image.width <= 48 and all(pixel >> 24 in (0, 255) for pixel in image.pixels) for image in images)


def for_linux(images):
    groups = {}
    for image in images:
        groups.setdefault(image.width, []).append(image)
    out = {}
    for width, group in groups.items():
        nominal = max(8, round(width * 0.75))
        out[nominal] = [Image(nominal, i.width, i.height, i.x, i.y, i.delay, i.pixels) for i in group]
    largest = groups[max(groups)]
    hard = blocky(largest)
    base = max(8, round(max(groups) * 0.75))
    for nominal in SIZES:
        if any(abs(size - nominal) <= 2 for size in out):
            continue
        times = nominal / base
        if hard and (times < 1 or times != int(times)):
            continue
        made = []
        for i in largest:
            if hard:
                width, height, pixels = i.width * int(times), i.height * int(times), enlarge(i, int(times))
            else:
                width, height = max(1, round(i.width * times)), max(1, round(i.height * times))
                pixels = resize(i, width, height)
            made.append(Image(nominal, width, height, int(i.x * times), int(i.y * times), i.delay, pixels))
        out[nominal] = made
    return [image for nominal in sorted(out) for image in out[nominal]]


def clean(name, fallback="Cursor"):
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9._+]+", "-", name).strip("-._")[:60]
    return name if name and name.lower() not in ("default", "hicolor") else fallback


def one_line(text):
    return re.sub(r"[\x00-\x1f\x7f]+", " ", str(text)).strip()[:200]


def write(path, text):
    path = Path(path)
    target = Path(os.path.realpath(path))
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = target.stat().st_mode & 0o777 if target.exists() else 0o644
    handle, temporary = tempfile.mkstemp(dir=target.parent, prefix="." + target.name)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(text if isinstance(text, bytes) else text.encode())
        os.chmod(temporary, mode)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def index_value(theme, key):
    try:
        lines = (Path(theme) / "index.theme").read_text(errors="replace").splitlines()
    except OSError:
        return ""
    inside = False
    for line in lines:
        line = line.strip()
        if line.startswith("["):
            inside = line == "[Icon Theme]"
        elif inside and line.partition("=")[0].strip() == key:
            return one_line(line.partition("=")[2])
    return ""


def save_theme(files, links, name, title, inherits="", info=None, extra=None):
    ICONS.mkdir(parents=True, exist_ok=True)
    info = {**(info or {}), "as": name}
    work = Path(tempfile.mkdtemp(dir=ICONS, prefix=".new-"))
    try:
        (work / "cursors").mkdir()
        for file, data in files.items():
            (work / "cursors" / file).write_bytes(data)
        for link, to in links.items():
            if link not in files:
                os.symlink(to, work / "cursors" / link)
        for file, data in (extra or {}).items():
            path = work / file
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        text = f"[Icon Theme]\nName={one_line(title)}\n"
        if inherits:
            text += f"Inherits={inherits}\n"
        (work / "index.theme").write_text(text)
        (work / MARK).write_text(json.dumps(info))
        os.chmod(work, 0o755)
        target, number = ICONS / name, 2
        used = [gsettings("cursor-theme"), *(index_value(path.parent, "Inherits") for path in default_files())]
        while os.path.lexists(target) and (not same_source(mark_of(target), info) or target.name in used and tree_hash(target) != tree_hash(work)):
            target = ICONS / f"{name}-{number}"
            number += 1
        if target.exists():
            old = Path(tempfile.mkdtemp(dir=ICONS, prefix=".old-"))
            os.replace(target, old / "theme")
            os.replace(work, target)
            shutil.rmtree(old, ignore_errors=True)
        else:
            os.replace(work, target)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return target.name


def complete(files):
    links = {}
    for name, aliases in NAMES.items():
        source = name
        while source not in files and source in FALLBACK:
            source = FALLBACK[source] if FALLBACK[source] in files or FALLBACK[source] != name else "default"
            if source == "wait" and "wait" not in files and "progress" not in files:
                source = "default"
                break
        if source not in files:
            source = "default"
        if source != name:
            links[name] = source
        for alias in aliases.split():
            links[alias] = source
    return links


def folders():
    listed = [os.path.expanduser(part) for part in os.environ.get("XCURSOR_PATH", "").split(":") if part]
    seen, out = set(), []
    for path in listed or [str(DATA_HOME / "icons"), str(LEGACY), "/usr/share/icons", "/usr/share/pixmaps"]:
        real = os.path.realpath(path)
        if real not in seen and os.path.isdir(path):
            seen.add(real)
            out.append(Path(path))
    return out


def shape_file(theme, shape):
    for name in [shape, *NAMES.get(shape, "").split()]:
        path = Path(theme) / "cursors" / name
        if path.is_file():
            return path
    return None


def find_theme(name):
    if not name or "/" in name or name in (".", ".."):
        return None
    for folder in folders():
        if shape_file(folder / name, "default"):
            return folder / name
    return None


def same_source(one, other):
    return one is not None and all(one.get(key) == other.get(key) for key in ("from", "variant", "design", "part"))


def mark_of(theme):
    try:
        data = json.loads((Path(theme) / MARK).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return None


def draw_strip(theme, path, box=64):
    sheet = array.array("I", bytes(box * box * len(STRIP) * 4))
    for column, shape in enumerate(STRIP):
        file = shape_file(theme, shape)
        if file is None:
            continue
        try:
            image = read_xcursor(file.read_bytes(), box * 3 // 4)[0]
        except (ValueError, struct.error, OSError):
            continue
        put(sheet, box * len(STRIP), column * box, 0, box, image)
    write_png(path, box * len(STRIP), box, sheet)


def trim(image):
    rows = [y for y in range(image.height) if any(image.pixels[y * image.width:(y + 1) * image.width])]
    if not rows:
        return 0, 0, image.width, image.height
    columns = [x for x in range(image.width) if any(image.pixels[x::image.width])]
    return columns[0], rows[0], columns[-1] + 1, rows[-1] + 1


def put(sheet, stride, left, top, box, image, bounds=None):
    x0, y0, x1, y1 = bounds or trim(image)
    width, height = x1 - x0, y1 - y0
    if width > box or height > box:
        scale = box / max(width, height)
        small = Image(1, max(1, round(image.width * scale)), max(1, round(image.height * scale)), 0, 0, 0,
                      resize(image, max(1, round(image.width * scale)), max(1, round(image.height * scale))))
        x0, y0 = int(x0 * scale), int(y0 * scale)
        width, height = min(box, round(width * scale)), min(box, round(height * scale))
        image = small
        width, height = min(width, image.width - x0), min(height, image.height - y0)
    dx, dy = left + (box - width) // 2, top + (box - height) // 2
    for y in range(height):
        start = (y0 + y) * image.width + x0
        at = (dy + y) * stride + dx
        sheet[at:at + width] = image.pixels[start:start + width]


def cache_key(theme):
    parts = []
    for name in ("cursors", "index.theme", MARK):
        try:
            status = os.stat(Path(theme) / name)
            parts.append(f"{status.st_ino}:{status.st_mtime_ns}")
        except OSError:
            parts.append("-")
    return hashlib.sha256(f"3|{os.path.realpath(theme)}|{'|'.join(parts)}".encode()).hexdigest()[:20]


def command_list(cache):
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    found, used = {}, set()
    for folder in folders():
        for theme in sorted(folder.iterdir()):
            name = theme.name
            if name in found or name == "default" or name.startswith("."):
                continue
            file = shape_file(theme, "default")
            if file is None:
                continue
            strip = cache / f"{cache_key(theme)}.png"
            used.add(strip.name)
            try:
                with open(file, "rb") as handle:
                    if handle.read(4) != b"Xcur":
                        continue
                if not strip.exists():
                    draw_strip(theme, strip)
            except (OSError, ValueError):
                continue
            mark = mark_of(theme)
            title = index_value(theme, "Name")
            found[name] = {
                "id": name,
                "title": title if title and title.lower() not in ("default", "cursors") else name,
                "strip": str(strip),
                "mine": mark is not None and theme.parent.resolve() == ICONS.resolve(),
                "info": mark or {},
            }
    for old in cache.glob("*.png"):
        if old.name not in used:
            old.unlink(missing_ok=True)
    return {"themes": sorted(found.values(), key=lambda theme: theme["title"].lower())}


def remembered(out, key, draw):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    known = out / f"{key}.json"
    try:
        answer = json.loads(known.read_text())
        if all(os.path.exists(shape["file"]) for shape in answer["shapes"]):
            os.utime(known)
            return answer
    except (OSError, ValueError, KeyError, TypeError):
        pass
    answer = draw()
    write(known, json.dumps(answer))
    recent = {path.stem for path in sorted(out.glob("*.json"), key=lambda path: path.stat().st_mtime_ns)[-12:]}
    for old in [*out.glob("*.png"), *out.glob("*.json")]:
        if old.name[:20] not in recent:
            old.unlink(missing_ok=True)
    return answer


def draw_shapes(theme, out, key, box=64):
    shapes, seen = [], {}
    for shape in SHOWN:
        file = shape_file(theme, shape)
        if file is None:
            continue
        real = os.path.realpath(file)
        try:
            data = file.read_bytes()
            digest = hashlib.sha256(data).digest()
            if digest in seen:
                continue
            images = read_xcursor(data, box * 3 // 4)[:120]
        except (ValueError, struct.error, OSError):
            continue
        seen[digest] = real
        if len({len(image.pixels) for image in images}) > 1:
            images = images[:1]
        path = Path(out) / f"{key}-{shape}.png"
        if not path.exists():
            bounds = [trim(image) for image in images]
            around = (min(b[0] for b in bounds), min(b[1] for b in bounds), max(b[2] for b in bounds), max(b[3] for b in bounds))
            sheet = array.array("I", bytes(box * box * len(images) * 4))
            for index, image in enumerate(images):
                put(sheet, box * len(images), index * box, 0, box, image, around)
            write_png(path, box * len(images), box, sheet)
        delays = [image.delay for image in images]
        shapes.append({"shape": shape, "file": str(path), "frames": len(images), "delay": max(16, sum(delays) // len(delays))})
    sizes = sorted({image.nominal for image in read_xcursor(shape_file(theme, "default").read_bytes())})
    return {"shapes": shapes, "sizes": sizes}


def command_shapes(name, out):
    theme = find_theme(name)
    if theme is None:
        raise Problem("gone")
    key = cache_key(theme)
    return remembered(out, key, lambda: draw_shapes(theme, out, key))


def color(text):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", text or ""):
        raise Problem("failed", f"not a color: {text}")
    return tuple(int(text[at:at + 2], 16) for at in (1, 3, 5))


class Paint(dict):
    def __init__(self, fill, line, accent):
        super().__init__()
        self.colors = fill, line, accent

    def __missing__(self, pixel):
        a = pixel >> 24
        if a == 0:
            value = 0
        else:
            parts = [pixel >> 16 & 255, pixel >> 8 & 255, pixel & 255]
            mixed = [min(a, round(sum(part * color[i] for part, color in zip(parts, self.colors)) / 255)) for i in range(3)]
            value = a << 24 | mixed[0] << 16 | mixed[1] << 8 | mixed[2]
        self[pixel] = value
        return value


def design_key(path, colors):
    return hashlib.sha256(f"{path.name[:-7]}|{path.stat().st_mtime_ns}|{path.stat().st_size}|{colors}".encode()).hexdigest()[:20]


def design_file(design):
    path = HERE / "themes" / f"{clean(design)}.tar.xz"
    if not path.is_file():
        raise Problem("gone")
    return path


def bundle(design):
    files, links = {}, {}
    with tarfile.open(design_file(design)) as archive:
        for member in archive:
            if member.issym():
                links[member.name] = member.linkname
            elif member.isfile():
                files[member.name] = archive.extractfile(member).read()
    return json.loads(files.pop("theme.json")), files, links


def painter(info, colors):
    if not info.get("paint"):
        return None, None
    colors = json.loads(colors)
    return colors, Paint(*(color(colors.get(key)) for key in ("fill", "line", "accent")))


def painted(data, paint, wanted=None):
    images = read_xcursor(data, wanted)
    if paint is not None:
        for image in images:
            image.pixels = array.array("I", map(paint.__getitem__, image.pixels))
    return images


def command_designs(cache, colors):
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    out, used = [], set()
    for path in sorted((HERE / "themes").glob("*.tar.xz")):
        design = path.name[:-7]
        strip = cache / f"{design_key(path, colors)}.png"
        known = strip.with_suffix(".json")
        try:
            info = json.loads(known.read_text()) if strip.exists() else None
        except (OSError, ValueError):
            info = None
        if not isinstance(info, dict):
            info, files, links = bundle(design)
            paint = painter(info, colors)[1]
            sheet = array.array("I", bytes(64 * 64 * len(STRIP) * 4))
            for column, shape in enumerate(STRIP):
                put(sheet, 64 * len(STRIP), column * 64, 0, 64, painted(files[links.get(shape, shape)], paint, 48)[0])
            write_png(strip, 64 * len(STRIP), 64, sheet)
            write(known, json.dumps(info))
        used |= {strip.name, known.name}
        out.append({"id": design, "strip": str(strip), **info})
    for old in [*cache.glob("*.png"), *cache.glob("*.json")]:
        if old.name not in used:
            old.unlink(missing_ok=True)
    return {"designs": sorted(out, key=lambda one: one["order"])}


def command_preview(design, colors, out):
    key = design_key(design_file(design), colors)
    return remembered(out, key, lambda: draw_design(design, colors, out, key))


def draw_design(design, colors, out, key):
    info, files, links = bundle(design)
    paint = painter(info, colors)[1]
    with tempfile.TemporaryDirectory(prefix="cursors-") as work:
        folder = Path(work) / "cursors"
        folder.mkdir()
        for shape in SHOWN:
            file = links.get(shape, shape)
            if not (folder / file).exists():
                (folder / file).write_bytes(write_xcursor(painted(files[file], paint, 48)))
            if file != shape:
                os.symlink(file, folder / shape)
        return {**draw_shapes(work, out, key), "sizes": list(SIZES)}


def command_paint(design, colors):
    info, files, links = bundle(design)
    colors, paint = painter(info, colors)
    name, mark = clean(info["title"]), {"design": design, "art": hashlib.sha256(b"".join(files.values())).hexdigest()[:16]}
    if paint is not None:
        name += "-" + "".join("%02x%02x%02x" % one for one in paint.colors)
        mark["colors"] = colors
    for theme in ICONS.iterdir() if ICONS.is_dir() else []:
        if mark_of(theme) == {**mark, "as": name}:
            return {"theme": theme.name}
    files = {file: write_xcursor(painted(data, paint)) for file, data in files.items()}
    return {"theme": save_theme(files, links, name, info["title"], info=mark)}


def command_tidy(keep):
    kept, removed = mark_of(ICONS / keep), []
    used = [keep, *(index_value(path.parent, "Inherits") for path in default_files())]
    for theme in ICONS.iterdir() if ICONS.is_dir() else []:
        mark = mark_of(theme)
        if theme.name in used or not mark:
            continue
        if mark.get("design") or kept and same_source(mark, kept) and mark.get("as") == kept.get("as"):
            shutil.rmtree(theme, ignore_errors=True)
            removed.append(theme.name)
    return {"removed": removed}


def unpack(path, into):
    import zipfile
    path, into = Path(path), Path(into)
    total = count = 0

    def place(name, read, size):
        nonlocal total, count
        parts = [part for part in name.replace("\\", "/").split("/") if part not in ("", ".")]
        if not parts or ".." in parts:
            return
        total += size
        count += 1
        if total > MAX_UNPACKED or count > MAX_MEMBERS:
            raise Problem("too_big")
        target = into.joinpath(*parts)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if os.path.lexists(target):
                return
            target.write_bytes(read())
        except OSError:
            return

    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            for member in archive.infolist():
                if member.is_dir() or member.flag_bits & 1:
                    continue
                if member.external_attr >> 28 == 0xA:
                    link(into, member.filename, archive.read(member).decode(errors="replace") if member.file_size < 4096 else "")
                else:
                    place(member.filename, lambda: archive.read(member), member.file_size)
        return
    try:
        with tarfile.open(path) as archive:
            for member in archive:
                if member.issym():
                    link(into, member.name, member.linkname)
                elif member.isfile():
                    place(member.name, lambda: archive.extractfile(member).read(), member.size)
        return
    except tarfile.TarError:
        pass
    tool = shutil.which("bsdtar") or shutil.which("7z") or shutil.which("7zz")
    if tool is None or path.suffix.lower() not in (".7z", ".rar"):
        raise Problem("unknown_file")
    into.mkdir(parents=True, exist_ok=True)
    arguments = [tool, "-xf", str(path), "-C", str(into)] if tool.endswith("bsdtar") else [tool, "x", "-y", f"-o{into}", str(path)]
    if subprocess.run(arguments, stdin=subprocess.DEVNULL, capture_output=True, timeout=120).returncode != 0:
        raise Problem("unknown_file")


def link(into, name, to):
    parts = [part for part in name.replace("\\", "/").split("/") if part not in ("", ".")]
    if not parts or ".." in parts or not to or "/" in to or to in (".", ".."):
        return
    target = into.joinpath(*parts)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not os.path.lexists(target):
            os.symlink(to, target)
    except OSError:
        pass


def inside(root):
    for folder, names, files in os.walk(root):
        names[:] = sorted(name for name in names if not name.startswith((".git", "__MACOSX")))
        yield Path(folder), names, sorted(files)


def take_xcursor(theme, info, title=""):
    files, links, extra = {}, {}, {}
    folder = theme / "cursors"
    for entry in sorted(folder.iterdir()):
        name = entry.name
        if entry.is_symlink():
            to = os.readlink(entry)
            if "/" not in to and to not in (".", ".."):
                links[name] = to
            elif entry.is_file() and folder.resolve() in entry.resolve().parents:
                files[name] = entry.read_bytes()
        elif entry.is_file():
            data = entry.read_bytes()
            if data[:4] == b"Xcur":
                files[name] = data
            elif len(data) < 256 and (folder / data.decode(errors="replace").strip()).is_file():
                links[name] = data.decode().strip()
    for name in list(files):
        try:
            read_xcursor(files[name], 24)
        except (ValueError, struct.error):
            del files[name]
    while True:
        dangling = [name for name, to in links.items() if to not in files and to not in links or to == name]
        if not dangling:
            break
        for name in dangling:
            del links[name]
    for name in list(links):
        steps, at = 0, name
        while at in links and at not in files and steps < 20:
            at, steps = links[at], steps + 1
        if at not in files:
            del links[name]
    known = {**files, **links}
    if not any(name in known for name in ["default", *NAMES["default"].split()]):
        raise Problem("not_cursor")
    for shape, aliases in NAMES.items():
        group = [shape, *aliases.split()]
        have = next((name for name in group if name in known), None)
        if have is not None:
            for name in group:
                if name not in known and not name.startswith("size"):
                    links[name] = have
    if (theme / "manifest.hl").is_file() and (theme / "hyprcursors").is_dir():
        extra["manifest.hl"] = (theme / "manifest.hl").read_bytes()
        for entry in sorted((theme / "hyprcursors").iterdir()):
            if entry.is_file() and not entry.is_symlink() and entry.suffix == ".hlc":
                extra[f"hyprcursors/{entry.name}"] = entry.read_bytes()
    folder_name = "" if re.match(r"(?i)(dist|theme|cursors?|default)\b", theme.name) else theme.name
    name = clean(title or folder_name or index_value(theme, "Name"))
    title = title or index_value(theme, "Name") or theme.name
    inherits = ",".join(filter(None, (clean(part, "") for part in re.split(r"[,;]", index_value(theme, "Inherits")))))
    if extra:
        manifest = extra["manifest.hl"].decode(errors="replace")
        extra["manifest.hl"] = re.sub(r"(?m)^(\s*name\s*=).*$", rf"\1 {name}", manifest).encode()
    return save_theme(files, links, name, title, inherits if inherits != name else "", info, extra)


def windows_roles(folder, files):
    lookup = {file.lower(): file for file in files}
    roles, title = {}, ""
    for file in files:
        if not file.lower().endswith(".inf"):
            continue
        data = (folder / file).read_bytes()
        text = data.decode("utf-16") if data[:2] in (b"\xff\xfe", b"\xfe\xff") else data.decode("utf-8-sig", "replace")
        strings = {}
        section = ""
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("["):
                section = line.strip("[]").lower()
            elif section == "strings" and "=" in line:
                key, _, value = line.partition("=")
                strings[key.strip().lower()] = value.partition(";")[0].strip().strip('"')

        def expand(value):
            for _ in range(4):
                value = re.sub(r"%([^%]+)%", lambda match: strings.get(match[1].lower(), "" if match[1].isdigit() else match[0]), value)
            return value

        for line in text.splitlines():
            if "control panel\\cursors" not in line.lower() or line.strip().startswith(";"):
                continue
            if "schemes" in line.lower():
                fields = re.findall(r'"([^"]*)"', line)
                if len(fields) >= 3:
                    title = title or expand(fields[1])
                    for role, value in zip(WINDOWS, expand(fields[-1]).split(",")):
                        name = value.replace("\\", "/").rsplit("/", 1)[-1].strip().lower()
                        if name in lookup:
                            roles.setdefault(role, lookup[name])
            else:
                fields = [field.strip().strip('"') for field in line.split(",")]
                role = WINDOWS_KEYS.get(fields[2].lower()) if len(fields) > 3 else None
                name = expand(fields[-1]).replace("\\", "/").rsplit("/", 1)[-1].strip().lower()
                if role and name in lookup:
                    roles.setdefault(role, lookup[name])
    if "default" not in roles:
        for file in files:
            stem, _, kind = file.lower().rpartition(".")
            if kind not in ("cur", "ani"):
                continue
            stem = stem.replace("_", " ")
            role = next((role for pattern, role in WINDOWS_WORDS if re.search(pattern, stem) and role not in roles), None)
            if role:
                roles[role] = file
    return roles, title


def read_any(path):
    data = Path(path).read_bytes()
    if data[:4] == b"Xcur":
        return read_xcursor(data)
    if data[:4] == b"RIFF":
        return for_linux(read_ani(data))
    if data[:4] == b"\x89PNG":
        width, height, pixels = read_png(data)
        side = max(width, height)
        image = Image(side, width, height, 0, 0, 0, pixels)
        left, top, _, _ = trim(image)
        out = []
        for nominal in SIZES:
            times = nominal * 4 / 3 / side
            wide, high = max(1, round(width * times)), max(1, round(height * times))
            out.append(Image(nominal, wide, high, int(left * times), int(top * times), 0, resize(image, wide, high)))
        return out
    return for_linux(read_cur(data))


def take_windows(folder, files, info, title=""):
    roles, named = windows_roles(folder, files)
    out = {}
    for role, file in roles.items():
        try:
            out[role] = write_xcursor(read_any(folder / file))
        except (ValueError, struct.error, IndexError, OSError):
            continue
    if "default" not in out:
        raise Problem("not_cursor")
    title = title or one_line(named) or folder.name
    return save_theme(out, complete(out), clean(title), title, info=info)


def take_single(path, info, title=""):
    try:
        data = write_xcursor(read_any(path))
    except (ValueError, struct.error, IndexError):
        raise Problem("unknown_file")
    title = title or path.stem
    return save_theme({"default": data}, {name: "default" for name in NAMES["default"].split()}, clean(title), title, "Adwaita", info)


def take(root, info, title="", within=""):
    root = Path(root)
    themes, packs = [], []
    for folder, names, files in inside(root):
        if folder.name == "cursors" and folder != root and shape_file(folder.parent, "default"):
            themes.append(folder.parent)
        elif any(file.lower().endswith((".cur", ".ani")) for file in files):
            packs.append((folder, files))
    if within:
        themes = [theme for theme in themes if str(theme.relative_to(root)).endswith(within)]
        packs = [pack for pack in packs if str(pack[0].relative_to(root)).endswith(within)]
    done, problem = [], Problem("not_cursor")
    several = len(themes) + (0 if themes else len(packs)) > 1
    for theme in themes:
        try:
            done.append(take_xcursor(theme, {**(info or {}), **({"part": str(theme.relative_to(root))} if several else {})}, "" if several else title))
        except (Problem, ValueError, struct.error, OSError) as error:
            problem = error if isinstance(error, Problem) else problem
    if not themes:
        for folder, files in packs:
            for up in (folder, folder.parent):
                if up != folder and up in (root.parent, root) and root == folder:
                    continue
                for file in sorted(up.iterdir()) if up != folder else []:
                    if file.suffix.lower() == ".inf" and file.name not in files and file.is_file():
                        shutil.copy(file, folder / file.name)
                        files.append(file.name)
            try:
                done.append(take_windows(folder, files, {**(info or {}), **({"part": str(folder.relative_to(root))} if several else {})}, "" if several else title))
            except (Problem, ValueError, struct.error, OSError) as error:
                problem = error if isinstance(error, Problem) else problem
    if not done:
        raise problem
    return done


def command_import(path, title="", info=None):
    path = Path(path).expanduser()
    if path.suffix.lower() == ".inf" or path.name == "index.theme":
        path = path.parent
    info = info or {"from": path.name}
    if path.is_dir():
        if path.name == "cursors" and shape_file(path.parent, "default"):
            path = path.parent
        with tempfile.TemporaryDirectory(prefix="cursors-") as work:
            copy = Path(work) / clean(path.name)
            size = 0
            for folder, _, files in inside(path):
                into = folder.relative_to(path)
                for file in files:
                    if not {"cursors", "hyprcursors"} & set(into.parts) and not file.lower().endswith((".cur", ".ani", ".inf", "index.theme", "manifest.hl")):
                        continue
                    size += os.lstat(folder / file).st_size
                    if size > MAX_UNPACKED:
                        raise Problem("too_big")
                    (copy / into).mkdir(parents=True, exist_ok=True)
                    shutil.copy2(folder / file, copy / into / file, follow_symlinks=False)
            return {"themes": take(Path(work), info, title)}
    if not path.is_file():
        raise Problem("gone")
    if path.suffix.lower() in (".cur", ".ani", ".ico", ".png"):
        return {"themes": [take_single(path, info, title)]}
    with tempfile.TemporaryDirectory(prefix="cursors-") as work:
        unpack(path, Path(work) / clean(re.sub(r"(?i)\.(tar\.\w+|\w+)$", "", path.name)))
        return {"themes": take(work, info, title)}


def fetch(url, path, limit=200 * 1024 * 1024):
    import http.client
    import urllib.parse
    import urllib.request
    if not url.startswith("https://"):
        raise Problem("failed", "only https")
    request = urllib.request.Request(urllib.parse.quote(url, safe="/:?&=%#+,;@~!$'()*"), headers={"User-Agent": "serpantinum-cursors"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer, open(path, "wb") as out:
            size = 0
            while part := answer.read(1 << 18):
                size += len(part)
                if size > limit:
                    raise Problem("too_big")
                out.write(part)
    except (OSError, http.client.HTTPException) as error:
        raise Problem("offline", str(error))


def tree_hash(theme):
    digest = hashlib.sha256()
    for entry in sorted((Path(theme) / "cursors").iterdir(), key=lambda entry: entry.name):
        digest.update(entry.name.encode() + b"\0")
        digest.update(b"L" + os.readlink(entry).encode() if entry.is_symlink() else b"F" + hashlib.sha256(entry.read_bytes()).digest())
    return digest.hexdigest()


def command_get(request):
    request = json.loads(request)
    with tempfile.TemporaryDirectory(prefix="cursors-") as work:
        name = Path(request.get("name") or "download.zip").name
        file = Path(work) / ("download" + Path(name).suffix)
        fetch(request["url"], file)
        if "file256" in request and hashlib.sha256(file.read_bytes()).hexdigest() != request["file256"]:
            raise Problem("changed")
        root = Path(work) / "out"
        if file.suffix.lower() in (".cur", ".ani", ".png") and "sha256" not in request:
            return {"themes": [take_single(file, request.get("info"), request.get("title", ""))]}
        unpack(file, root / clean(re.sub(r"(?i)\.(tar\.\w+|\w+)$", "", name)))
        within = request.get("within", "")
        if "sha256" in request:
            wanted = [folder.parent for folder, _, _ in inside(root) if folder.name == "cursors" and str(folder.parent).endswith(within)]
            if len(wanted) != 1 or tree_hash(wanted[0]) != request["sha256"]:
                raise Problem("changed")
            return {"themes": [take_xcursor(wanted[0], request.get("info"), request.get("title", ""))]}
        return {"themes": take(root, request.get("info"), request.get("title", ""), within)}


def command_remove(name):
    theme = ICONS / name
    if not name or "/" in name or name in (".", "..") or theme.is_symlink() or mark_of(theme) is None:
        raise Problem("not_mine")
    shutil.rmtree(theme)
    return {}


def run(*arguments, timeout=10):
    if shutil.which(arguments[0]) is None:
        return None
    try:
        return subprocess.run(arguments, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def config_of(compositor):
    if compositor == "niri":
        return Path(os.environ.get("NIRI_CONFIG") or CONFIG_HOME / "niri/config.kdl")
    if compositor == "sway":
        older = HOME / ".sway/config"
        return older if older.exists() else CONFIG_HOME / "sway/config"
    if compositor == "mango":
        toml = HOME / ".config/mango/config.toml"
        return toml if toml.exists() and not toml.with_suffix(".conf").exists() else toml.with_suffix(".conf")
    return None


def managed_of(compositor):
    config = config_of(compositor)
    return config.parent / ("serpantinum-cursor.kdl" if compositor == "niri" else "serpantinum-cursor.conf")


def include_of(compositor):
    managed = managed_of(compositor)
    path = f"./{managed.name}" if config_of(compositor).exists() else str(managed)
    if config_of(compositor).suffix == ".toml":
        return f'source = "{path}"'
    return {"niri": f'include "{path.removeprefix("./")}"', "sway": f"include {path}", "mango": f"source={path}"}[compositor]


def keep(compositor, theme, size, state):
    config, managed, line = config_of(compositor), managed_of(compositor), include_of(compositor)
    body = {
        "niri": f"cursor {{\n    xcursor-theme {quote(theme)}\n    xcursor-size {size}\n}}\n",
        "sway": f"seat * xcursor_theme {quote(theme)} {size}\n",
        "mango": f"cursor_size={size}\ncursor_theme={theme}\n",
    }[compositor]
    before = managed.read_text() if managed.exists() else None
    if before != body:
        write(managed, body)
    text = config.read_text()
    if line not in (one.strip() for one in text.splitlines()):
        if config.suffix == ".toml":
            raise OSError("toml")
        write(state.with_name(f"{compositor}.backup"), text)
        write(config, text.rstrip("\n") + f"\n\n{line}\n")
    if compositor == "niri":
        check = run("niri", "validate", "-c", str(config))
        if check is not None and check.returncode != 0:
            write(config, text)
            if before is None:
                managed.unlink(missing_ok=True)
            else:
                write(managed, before)
            raise Problem("niri_config", check.stderr[-400:])


def forget(compositor):
    managed, line = managed_of(compositor), include_of(compositor)
    if not managed.exists():
        return
    try:
        config = config_of(compositor)
        text = config.read_text()
        if line in text:
            write(config, re.sub(rf"(?m)\n?^[ \t]*{re.escape(line)}[ \t]*\n?", "", text))
        managed.unlink()
    except OSError:
        managed.write_text("")


def switch(compositor, theme, size):
    commands = {
        "hyprland": [("hyprctl", "setcursor", theme, str(size))],
        "sway": [("swaymsg", "--", f"seat * xcursor_theme {quote(theme)} {size}")],
        "umbriel": [("umbriel", "config", "set", "input.cursor.size", str(size)), ("umbriel", "config", "set", "input.cursor.theme", quote(theme))],
        "mango": [("mmsg", "dispatch", f"setoption,cursor_size,{size}"), ("mmsg", "dispatch", f"setoption,cursor_theme,{theme}")],
    }
    if compositor not in commands:
        raise Problem("compositor", compositor)
    for command in commands[compositor]:
        done = run(*command)
        if done is None or done.returncode != 0:
            raise Problem("compositor", (done.stderr or done.stdout)[-300:] if done else command[0])


def compositor_apply(compositor, theme, size, state):
    if compositor != "niri":
        switch(compositor, theme, size)
    if compositor in ("niri", "sway", "mango"):
        try:
            keep(compositor, theme, size, state)
        except OSError:
            if compositor == "niri":
                raise Problem("read_only", include_of("niri"))
            return include_of(compositor)
    return ""


def ini_set(path, values):
    try:
        text = path.read_text()
    except FileNotFoundError:
        text = ""
    lines = text.splitlines()
    head = next((at for at, line in enumerate(lines) if line.strip() == "[Settings]"), None)
    if head is None:
        if all(value is None for value in values.values()):
            return
        lines += ["[Settings]"]
        head = len(lines) - 1
    end = next((at for at in range(head + 1, len(lines)) if lines[at].strip().startswith("[")), len(lines))
    body = lines[head + 1:end]
    for key, value in values.items():
        at = next((at for at, line in enumerate(body) if line.partition("=")[0].strip() == key), None)
        if at is not None and value is None:
            del body[at]
        elif at is not None:
            body[at] = f"{key}={value}"
        elif value is not None:
            body.insert(next((at for at in range(len(body), 0, -1) if body[at - 1].strip()), 0), f"{key}={value}")
    new = "\n".join(lines[:head + 1] + body + lines[end:]) + "\n"
    if new != text:
        write(path, new)


def ini_get(path, key):
    try:
        for line in path.read_text().splitlines():
            if line.partition("=")[0].strip() == key:
                return line.partition("=")[2].strip()
    except OSError:
        pass
    return None


def default_files():
    files = [LEGACY / "default/index.theme"]
    if (DATA_HOME / "icons/default").exists():
        files.append(DATA_HOME / "icons/default/index.theme")
    return files


def gtk_files():
    return [CONFIG_HOME / f"gtk-{version}/settings.ini" for version in ("3.0", "4.0")]


def gsettings(key):
    done = run("gsettings", "get", "org.gnome.desktop.interface", key)
    return done.stdout.strip().strip("'") if done and done.returncode == 0 else None


def remember(state):
    if state.exists():
        return
    before = {
        "gsettings": {key: gsettings(key) for key in ("cursor-theme", "cursor-size")},
        "gtk": {str(path): {key: ini_get(path, key) for key in ("gtk-cursor-theme-name", "gtk-cursor-theme-size")} for path in gtk_files() if path.exists()},
        "default": {str(path): path.read_text() if path.exists() else None for path in default_files()},
        "env": {key: os.environ.get(key, "") for key in ("XCURSOR_THEME", "XCURSOR_SIZE", "HYPRCURSOR_THEME", "HYPRCURSOR_SIZE")},
    }
    write(state, json.dumps(before, indent=1))


def command_apply(compositor, theme, size, state):
    size = int(size)
    if not 8 <= size <= 512:
        raise Problem("failed", "size")
    if find_theme(theme) is None:
        raise Problem("gone")
    state = Path(state)
    remember(state)
    skipped = []
    line = compositor_apply(compositor, theme, size, state)
    for path in default_files():
        try:
            if path.parent.is_symlink():
                skipped.append(str(path))
            elif index_value(path.parent, "Inherits") != theme:
                write(path, f"[Icon Theme]\nName=Default\nInherits={theme}\n")
        except OSError:
            skipped.append(str(path))
    for path in gtk_files():
        try:
            if path.exists():
                ini_set(path, {"gtk-cursor-theme-name": theme, "gtk-cursor-theme-size": size})
        except OSError:
            skipped.append(str(path))
    run("gsettings", "set", "org.gnome.desktop.interface", "cursor-size", str(size))
    run("gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", theme)
    environment(theme, size)
    held = os.environ.get("XCURSOR_THEME", "")
    ours = held != json.loads(state.read_text())["env"]["XCURSOR_THEME"]
    return {"skipped": skipped, "line": line, "held": "" if ours or held in ("", "default", theme) else held}


def environment(theme, size):
    done = run("dbus-update-activation-environment", "--systemd", f"XCURSOR_THEME={theme}", f"XCURSOR_SIZE={size}")
    if done is None or done.returncode != 0:
        run("dbus-update-activation-environment", f"XCURSOR_THEME={theme}", f"XCURSOR_SIZE={size}")


def command_reset(compositor, state):
    state = Path(state)
    if not state.exists():
        return {}
    before = json.loads(state.read_text())
    for path, text in before["default"].items():
        path = Path(path)
        try:
            if path.parent.is_symlink():
                continue
            if text is not None:
                write(path, text)
            elif path.exists():
                path.unlink()
                path.parent.rmdir()
        except OSError:
            pass
    for path, values in before["gtk"].items():
        try:
            ini_set(Path(path), values)
        except OSError:
            pass
    for key, value in before["gsettings"].items():
        if value is not None:
            run("gsettings", "set", "org.gnome.desktop.interface", key, value)
    for name in ("niri", "sway", "mango"):
        forget(name)
    theme = before["env"]["XCURSOR_THEME"] or before["gsettings"]["cursor-theme"] or "default"
    size = before["env"]["XCURSOR_SIZE"] or before["gsettings"]["cursor-size"] or "24"
    size = int(size) if size.isdigit() and int(size) else 24
    if compositor == "hyprland" and before["env"].get("HYPRCURSOR_THEME"):
        own = before["env"]["HYPRCURSOR_SIZE"]
        switch(compositor, before["env"]["HYPRCURSOR_THEME"], int(own) if own.isdigit() and int(own) else size)
    elif compositor != "niri":
        switch(compositor, theme, size)
    environment(theme, size)
    state.unlink()
    command_tidy(theme)
    return {"theme": theme, "size": size}


def command_current():
    theme = os.environ.get("XCURSOR_THEME") or gsettings("cursor-theme") or ""
    size = os.environ.get("XCURSOR_SIZE") or gsettings("cursor-size") or ""
    if theme in ("", "default"):
        theme = next((name for name in (index_value(path.parent, "Inherits") for path in default_files()) if name), theme)
    return {"theme": theme, "size": int(size) if size.isdigit() and int(size) else 24}


COMMANDS = {
    "list": command_list, "shapes": command_shapes, "designs": command_designs, "preview": command_preview, "paint": command_paint, "tidy": command_tidy,
    "import": command_import, "get": command_get, "remove": command_remove, "apply": command_apply,
    "reset": command_reset, "current": command_current,
}


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    try:
        result = COMMANDS[sys.argv[1]](*sys.argv[2:])
    except Problem as problem:
        result = {"error": problem.code, "detail": str(problem)}
    except (KeyError, IndexError, TypeError, ValueError, OSError, struct.error) as problem:
        result = {"error": "failed", "detail": f"{type(problem).__name__}: {problem}"}
    print(json.dumps(result))
    return 1 if "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
