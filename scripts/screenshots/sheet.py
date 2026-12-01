#!/usr/bin/env python3
"""Sheets of icon images for the review of a pull request, standard library only.

    sheet.py icons <out dir> <name>=<dir or file>...
        For every group a row of its PNGs, sorted by size, on #202020 and on
        #EEEEEE, once 1:1 and once four times with whole pixels:
        sheet-202020-1x.png, sheet-202020-4x.png, sheet-EEEEEE-1x.png,
        sheet-EEEEEE-4x.png. sheet.txt names the rows and the files in order.
        A file that is no readable PNG is listed there and left out.

    sheet.py pair <out file> <left png> <right png> [<text file>]
        Both images side by side on grey. With a text file, writes there
        whether they are equal and how many pixels differ.

Reads 8-bit RGBA PNGs (what rsvg-convert, Tauri and the packages carry) and
icon files with PNG entries.
"""
import importlib.util
import struct
import sys
import zlib
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "app_icon", Path(__file__).resolve().parent.parent / "app-icon.py"
)
_ai = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ai)
read_png = _ai.read_png

GAP = 16


class Image:
    def __init__(self, width, height, pixels=None, colour=(0, 0, 0, 0)):
        self.width, self.height = width, height
        self.pixels = bytearray(pixels) if pixels is not None else bytearray(bytes(colour) * width * height)

    @classmethod
    def from_png(cls, data):
        w, h, px = read_png(data)
        return cls(w, h, px)

    def scaled(self, factor):
        out = bytearray()
        for y in range(self.height):
            row = bytearray()
            for x in range(self.width):
                i = (y * self.width + x) * 4
                row += self.pixels[i : i + 4] * factor
            out += row * factor
        return Image(self.width * factor, self.height * factor, out)

    def paste(self, other, left, top):
        """Draws `other` over this image, with its alpha."""
        for y in range(other.height):
            for x in range(other.width):
                j = (y * other.width + x) * 4
                r, g, b, a = other.pixels[j : j + 4]
                if a == 0:
                    continue
                i = ((top + y) * self.width + left + x) * 4
                if a == 255:
                    self.pixels[i : i + 4] = bytes((r, g, b, 255))
                    continue
                dr, dg, db, da = self.pixels[i : i + 4]
                out_a = a + da * (255 - a) // 255
                mix = lambda s, d: (s * a + d * da * (255 - a) // 255) // max(out_a, 1)  # noqa: E731
                self.pixels[i : i + 4] = bytes((mix(r, dr), mix(g, dg), mix(b, db), out_a))

    def png(self):
        raw = b"".join(
            b"\0" + bytes(self.pixels[y * self.width * 4 : (y + 1) * self.width * 4])
            for y in range(self.height)
        )

        def chunk(kind, body):
            return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

        head = struct.pack(">IIBBBBB", self.width, self.height, 8, 6, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def images_in(path):
    """(name, image) for every PNG and every PNG entry of an icon file."""
    files = sorted(path.rglob("*")) if path.is_dir() else [path]
    found, skipped = [], []
    for f in files:
        if not f.is_file():
            continue
        data = f.read_bytes()
        if data[:4] == b"\0\0\1\0":
            count = struct.unpack("<H", data[4:6])[0]
            for i in range(count):
                size, offset = struct.unpack("<II", data[14 + 16 * i : 22 + 16 * i])
                try:
                    found.append((f"{f.name}[{i}]", Image.from_png(data[offset : offset + size])))
                except ValueError:
                    skipped.append(f"{f.name}[{i}]")
            continue
        try:
            found.append((str(f.relative_to(path)) if path.is_dir() else f.name, Image.from_png(data)))
        except (ValueError, zlib.error, struct.error):
            skipped.append(f.name)
    found.sort(key=lambda item: (item[1].width, item[0]))
    return found, skipped


def icons(out, groups):
    out.mkdir(parents=True, exist_ok=True)
    rows, lines = [], []
    for spec in groups:
        name, _, where = spec.partition("=")
        found, skipped = images_in(Path(where))
        rows.append(found)
        lines.append(f"row {len(rows)}: {name}")
        lines += [f"  {n} ({img.width}x{img.height})" for n, img in found]
        lines += [f"  not readable, left out: {n}" for n in skipped]
    (out / "sheet.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for colour in ("202020", "EEEEEE"):
        rgb = tuple(int(colour[i : i + 2], 16) for i in (0, 2, 4)) + (255,)
        for factor in (1, 4):
            scaled = [[img.scaled(factor) for _, img in row] for row in rows]
            width = max((sum(i.width + GAP for i in row) for row in scaled), default=0) + GAP
            height = sum(max((i.height for i in row), default=0) + GAP for row in scaled) + GAP
            sheet = Image(max(width, 1), max(height, 1), colour=rgb)
            top = GAP
            for row in scaled:
                left = GAP
                tallest = max((i.height for i in row), default=0)
                for img in row:
                    sheet.paste(img, left, top + tallest - img.height)
                    left += img.width + GAP
                top += tallest + GAP
            (out / f"sheet-{colour}-{factor}x.png").write_bytes(sheet.png())


def pair(out, left, right, text=None):
    a, b = Image.from_png(left.read_bytes()), Image.from_png(right.read_bytes())
    sheet = Image(a.width + b.width + 3 * GAP, max(a.height, b.height) + 2 * GAP, colour=(128, 128, 128, 255))
    sheet.paste(a, GAP, GAP)
    sheet.paste(b, a.width + 2 * GAP, GAP)
    out.write_bytes(sheet.png())
    if text is not None:
        if (a.width, a.height) != (b.width, b.height):
            verdict = f"different sizes: {a.width}x{a.height} and {b.width}x{b.height}"
        else:
            differ = sum(a.pixels[i : i + 4] != b.pixels[i : i + 4] for i in range(0, len(a.pixels), 4))
            verdict = "equal, 0 pixels differ" if differ == 0 else f"{differ} pixels differ"
        with text.open("a", encoding="utf-8") as f:
            f.write(f"{out.name}: {left.name} | {right.name}: {verdict}\n")


def main(argv):
    if len(argv) >= 4 and argv[1] == "icons":
        icons(Path(argv[2]), argv[3:])
        return 0
    if len(argv) in (5, 6) and argv[1] == "pair":
        pair(Path(argv[2]), Path(argv[3]), Path(argv[4]), Path(argv[5]) if len(argv) == 6 else None)
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
