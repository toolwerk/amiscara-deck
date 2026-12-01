#!/usr/bin/env python3
"""App icons of the desktop app for Linux and Windows, from one source.

    app-icon.py            write the icons into apps/deck-desktop/src-tauri/icons
    app-icon.py --check    build them aside and compare with the files there

From 32 px on, every size is apps/deck-desktop/icon/app-icon.svg drawn
straight at that size, with the edges of every pane and tile moved to whole
pixels: at 32 px a tile edge at 272/1024 would fall on half a pixel and blur.
16 and 24 px show only the front pane with its four tiles, drawn here on
whole pixels, because the full motif turns to mud there. Nothing is sharpened
afterwards.

Writes 32x32.png, 128x128.png, 128x128@2x.png (256 px), icon.png (512 px),
icon.ico (16, 24, 32, 48, 64, 256) and icon.icns (the entries tauri icon wrote
before: is32, s8mk, il32, l8mk and the PNG types ic07 to ic14). tray.png and
tray-waiting.png stay as they are.

Needs rsvg-convert. Writes nothing when it is missing or a step fails: the
files are built in a temporary folder first. The PNG entries of icon.ico and
icon.icns are the same files as the PNGs.
`--check` exits with 1 and names the files that differ.
"""
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "apps/deck-desktop/icon/app-icon.svg"
ICONS = ROOT / "apps/deck-desktop/src-tauri/icons"

PNGS = {"32x32.png": 32, "128x128.png": 128, "128x128@2x.png": 256, "icon.png": 512}
ICO_SIZES = [16, 24, 32, 48, 64, 256]
# icns type, size in pixels, format: png, or rgb/mask for the old packed entries.
ICNS = [
    ("is32", 16, "rgb"),
    ("s8mk", 16, "mask"),
    ("ic11", 32, "png"),
    ("ic14", 512, "png"),
    ("ic12", 64, "png"),
    ("ic10", 1024, "png"),
    ("ic08", 256, "png"),
    ("ic09", 512, "png"),
    ("ic07", 128, "png"),
    ("il32", 32, "rgb"),
    ("l8mk", 32, "mask"),
    ("ic13", 256, "png"),
]

# Corner radius of the outline: 224 of 1024, as in app-icon.svg.
CORNER = 224 / 1024
BACKGROUND = ("#0B2A2E", "#04161A")
FRONT = "#129180"
TILE = "#F2FFFB"
AMBER = "#FF9F0A"
# Small sizes: front pane (x, y, width, height, radius), tile edge, gap and
# tile radius, all in pixels. Pane and tiles sit on whole pixels.
SMALL = {
    16: {"pane": (2, 3, 12, 10, 1.5), "tile": 3, "gap": 2, "tile_radius": 0.5},
    24: {"pane": (3, 5, 18, 14, 2.5), "tile": 4, "gap": 2, "tile_radius": 1},
}


def small_svg(size):
    """The 16 and 24 px drawing: outline, front pane, four tiles."""
    spec = SMALL[size]
    px, py, pw, ph, pr = spec["pane"]
    tile, gap, tr = spec["tile"], spec["gap"], spec["tile_radius"]
    block = 2 * tile + gap
    left, top = px + (pw - block) // 2, py + (ph - block) // 2
    if (pw - block) % 2 or (ph - block) % 2:
        raise ValueError(f"{size} px: the tiles do not sit in the middle on whole pixels")
    tiles = [
        (left, top, TILE),
        (left, top + tile + gap, TILE),
        (left + tile + gap, top + tile + gap, TILE),
        (left + tile + gap, top, AMBER),
    ]
    rects = "".join(
        f'<rect x="{x}" y="{y}" width="{tile}" height="{tile}" rx="{tr}" fill="{c}"/>'
        for x, y, c in tiles
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        f'width="{size}" height="{size}">'
        '<defs><linearGradient id="b" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BACKGROUND[0]}"/>'
        f'<stop offset="1" stop-color="{BACKGROUND[1]}"/></linearGradient></defs>'
        f'<rect width="{size}" height="{size}" rx="{size * CORNER}" fill="url(#b)"/>'
        f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="{pr}" fill="{FRONT}"/>'
        f"{rects}</svg>"
    )


def snapped_svg(size):
    """app-icon.svg at `size` pixels, every rectangle on whole pixels.

    Rectangles of the same size (the three panes, the four tiles) keep the
    same size and the same distance to each other: the first one along an
    axis is rounded, each next one sits the rounded step further on. The
    outline keeps the full canvas."""
    ns = "{http://www.w3.org/2000/svg}"
    root = ET.parse(SOURCE).getroot()
    scale = size / float(root.get("width"))
    stops = "".join(
        f'<stop offset="{s.get("offset")}" stop-color="{s.get("stop-color")}"/>'
        for s in root.iter(f"{ns}stop")
    )
    source = [
        {k: float(r.get(k, "0")) for k in ("x", "y", "width", "height", "rx")} | {"fill": r.get("fill")}
        for r in root.iter(f"{ns}rect")
    ]
    snapped = {}
    for axis in ("x", "y"):
        groups = {}
        for i, r in enumerate(source):
            groups.setdefault((r["width"], r["height"]), []).append(i)
        for members in groups.values():
            previous = None
            for i in sorted(members, key=lambda i: source[i][axis]):
                value = source[i][axis]
                if previous is None:
                    pos = round(value * scale)
                elif value == source[previous][axis]:
                    pos = snapped[previous, axis]
                else:
                    pos = snapped[previous, axis] + round((value - source[previous][axis]) * scale)
                snapped[i, axis] = pos
                previous = i
    rects = "".join(
        f'<rect x="{snapped[i, "x"]}" y="{snapped[i, "y"]}" width="{round(r["width"] * scale)}" '
        f'height="{round(r["height"] * scale)}" rx="{r["rx"] * scale:.3f}" fill="{r["fill"]}"/>'
        for i, r in enumerate(source)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        f'width="{size}" height="{size}">'
        f'<defs><linearGradient id="background" x1="0" y1="0" x2="0" y2="1">{stops}'
        f"</linearGradient></defs>{rects}</svg>"
    )


def run(*args):
    subprocess.run(args, check=True)


def render(size, work):
    """PNG file of one size."""
    out = work / f"{size}.png"
    if out.exists():
        return out
    svg = work / f"{size}.svg"
    svg.write_text(small_svg(size) if size in SMALL else snapped_svg(size), encoding="utf-8")
    run("rsvg-convert", "-w", str(size), "-h", str(size), "-o", str(out), str(svg))
    return out


def read_png(data):
    """Width, height and raw 8-bit RGBA bytes of an RGBA PNG without interlace,
    the form rsvg-convert writes. 16-bit images (ictool) keep the high byte."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, head = 8, b"", None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos : pos + 8])
        body = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    if head is None or head[2] not in (8, 16) or head[3:] != (6, 0, 0, 0):
        raise ValueError("only RGBA PNGs with 8 or 16 bits and without interlace")
    width, height = head[0], head[1]
    bpp = 4 * head[2] // 8
    raw, stride = zlib.decompress(idat), width * bpp
    out, prev = bytearray(), bytearray(stride)
    for row in range(height):
        start = row * (stride + 1)
        kind, line = raw[start], bytearray(raw[start + 1 : start + 1 + stride])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if kind == 1:
                line[i] = (line[i] + a) & 255
            elif kind == 2:
                line[i] = (line[i] + b) & 255
            elif kind == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            elif kind != 0:
                raise ValueError(f"unknown PNG filter {kind}")
        out += line
        prev = line
    if bpp == 8:
        out = out[0::2]
    return width, height, bytes(out)


def rgba(png, size):
    """Raw RGBA bytes of a PNG file of `size` pixels."""
    width, height, pixels = read_png(png.read_bytes())
    if (width, height) != (size, size):
        raise RuntimeError(f"{png} is {width}x{height}, not {size}x{size}")
    return pixels


def ico(work):
    """icon.ico with one PNG entry per size."""
    images = [render(s, work).read_bytes() for s in ICO_SIZES]
    head = struct.pack("<HHH", 0, 1, len(images))
    offset = len(head) + 16 * len(images)
    entries, bodies = b"", b""
    for size, body in zip(ICO_SIZES, images):
        side = size % 256
        entries += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(body), offset)
        bodies += body
        offset += len(body)
    return head + entries + bodies


def packbits(channel):
    """The run-length coding of the icns types is32 and il32."""
    out = bytearray()
    i, n = 0, len(channel)
    while i < n:
        run_len = 1
        while i + run_len < n and run_len < 130 and channel[i + run_len] == channel[i]:
            run_len += 1
        if run_len >= 3:
            out += bytes([0x80 + run_len - 3, channel[i]])
            i += run_len
            continue
        start = i
        while i < n and i - start < 128:
            if i + 2 < n and channel[i] == channel[i + 1] == channel[i + 2]:
                break
            i += 1
        out += bytes([i - start - 1]) + channel[start:i]
    return bytes(out)


def icns(work):
    chunks = b""
    for kind, size, form in ICNS:
        png = render(size, work)
        if form == "png":
            body = png.read_bytes()
        else:
            pixels = rgba(png, size)
            if form == "mask":
                body = pixels[3::4]
            else:
                body = b"".join(packbits(pixels[c::4]) for c in range(3))
        chunks += kind.encode() + struct.pack(">I", len(body) + 8) + body
    return b"icns" + struct.pack(">I", len(chunks) + 8) + chunks


def build(out):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name, size in PNGS.items():
            shutil.copyfile(render(size, work), out / name)
        (out / "icon.ico").write_bytes(ico(work))
        (out / "icon.icns").write_bytes(icns(work))


def outputs():
    return [*PNGS, "icon.ico", "icon.icns"]


def main(argv):
    check = argv[1:] == ["--check"]
    if argv[1:] and not check:
        print(__doc__, file=sys.stderr)
        return 2
    if shutil.which("rsvg-convert") is None:
        print("Needs rsvg-convert; nothing written.", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        built = Path(tmp)
        try:
            build(built)
        except (subprocess.CalledProcessError, RuntimeError, ValueError, OSError) as err:
            print(f"Building the icons failed: {err}; nothing written.", file=sys.stderr)
            return 1
        if check:
            differ = [
                n for n in outputs()
                if not (ICONS / n).exists() or (ICONS / n).read_bytes() != (built / n).read_bytes()
            ]
            for n in differ:
                print(f"differs: {ICONS.relative_to(ROOT) / n}")
            return 1 if differ else 0
        for n in outputs():
            shutil.copyfile(built / n, ICONS / n)
            print(ICONS.relative_to(ROOT) / n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
