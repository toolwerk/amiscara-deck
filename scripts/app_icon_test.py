#!/usr/bin/env python3
"""Tests for app-icon.py and the icons it wrote: python3 scripts/app_icon_test.py"""
import importlib.util
import os
import re
import shutil
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("app_icon", Path(__file__).with_name("app-icon.py"))
ai = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ai)

RECT = re.compile(r'<rect x="([^"]+)" y="([^"]+)" width="([^"]+)" height="([^"]+)" rx="[^"]+" fill="([^"]+)"/>')


def png(name):
    return ai.read_png((ai.ICONS / name).read_bytes())


def pixel(image, x, y):
    width, _, data = image
    i = (y * width + x) * 4
    return tuple(data[i : i + 4])


def hex_rgb(colour):
    return tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5)) + (255,)


def ico_entries():
    data = (ai.ICONS / "icon.ico").read_bytes()
    _, kind, count = struct.unpack("<HHH", data[:6])
    out = {}
    for i in range(count):
        w, _, _, _, _, _, size, offset = struct.unpack("<BBBBHHII", data[6 + 16 * i : 22 + 16 * i])
        out[w or 256] = data[offset : offset + size]
    return kind, out


def icns_entries():
    data = (ai.ICONS / "icon.icns").read_bytes()
    out, pos = [], 8
    while pos < len(data):
        kind, length = struct.unpack(">4sI", data[pos : pos + 8])
        out.append((kind.decode(), data[pos + 8 : pos + length]))
        pos += length
    return data[:4], out


class Files(unittest.TestCase):
    def test_png_sizes(self):
        for name, size in ai.PNGS.items():
            width, height, _ = png(name)
            self.assertEqual((width, height), (size, size), name)

    def test_ico_has_png_entries_in_all_sizes(self):
        kind, entries = ico_entries()
        self.assertEqual(kind, 1)
        self.assertEqual(sorted(entries), ai.ICO_SIZES)
        for size, body in entries.items():
            width, height, _ = ai.read_png(body)
            self.assertEqual((width, height), (size, size))

    def test_icns_keeps_the_old_entries(self):
        magic, entries = icns_entries()
        self.assertEqual(magic, b"icns")
        self.assertEqual(
            [k for k, _ in entries],
            ["is32", "s8mk", "ic11", "ic14", "ic12", "ic10", "ic08", "ic09", "ic07", "il32", "l8mk", "ic13"],
        )
        sizes = {k: s for k, s, _ in ai.ICNS}
        for kind, body in entries:
            if kind in ("s8mk", "l8mk"):
                self.assertEqual(len(body), sizes[kind] ** 2, kind)
            elif kind.startswith("ic"):
                self.assertEqual(ai.read_png(body)[:2], (sizes[kind],) * 2, kind)

    def test_outline_reaches_the_edge_with_the_old_rounding(self):
        # Old icon: rounded square to the edge, radius 112 of 512 px.
        image = png("icon.png")
        size, radius = 512, 112
        self.assertEqual(pixel(image, 0, 0)[3], 0)
        self.assertEqual(pixel(image, size // 2, 0)[3], 255)
        self.assertEqual(pixel(image, 0, size // 2)[3], 255)
        steps = 4
        for y in range(radius):
            for x in range(radius):
                inside = 0
                for sy in range(steps):
                    for sx in range(steps):
                        dx = radius - (x + (sx + 0.5) / steps)
                        dy = radius - (y + (sy + 0.5) / steps)
                        inside += dx <= 0 or dy <= 0 or dx * dx + dy * dy <= radius * radius
                expected = inside / steps / steps
                for px, py in ((x, y), (size - 1 - x, y), (x, size - 1 - y), (size - 1 - x, size - 1 - y)):
                    alpha = pixel(image, px, py)[3] / 255
                    self.assertLess(abs(alpha - expected), 0.15, (px, py))

    def test_tray_images_untouched(self):
        self.assertNotIn("tray.png", ai.outputs())
        self.assertNotIn("tray-waiting.png", ai.outputs())


class Grid(unittest.TestCase):
    def rects(self, size):
        svg = ai.small_svg(size) if size in ai.SMALL else ai.snapped_svg(size)
        return [(float(x), float(y), float(w), float(h), c) for x, y, w, h, c in RECT.findall(svg)]

    def test_every_rectangle_on_whole_pixels(self):
        for size in sorted({*ai.PNGS.values(), *ai.ICO_SIZES, *(s for _, s, _ in ai.ICNS)}):
            for x, y, w, h, _ in self.rects(size):
                for v in (x, y, w, h):
                    self.assertEqual(v, int(v), f"{size} px: {v}")

    def test_tiles_equal_and_small_sizes_without_back_panes(self):
        for size in ai.ICO_SIZES:
            rects = self.rects(size)
            tiles = [r for r in rects if r[4] in (ai.TILE, ai.AMBER)]
            self.assertEqual(len(tiles), 4)
            self.assertEqual(len({(r[2], r[3]) for r in tiles}), 1, size)
            xs, ys = sorted({r[0] for r in tiles}), sorted({r[1] for r in tiles})
            self.assertEqual(xs[1] - xs[0], ys[1] - ys[0], f"{size} px: gaps differ")
            if size in ai.SMALL:
                # The outline has no x and y; what is left is the front pane and four tiles.
                self.assertEqual([r[4] for r in rects if r[4] not in (ai.TILE, ai.AMBER)], [ai.FRONT], size)

    def test_tile_edges_are_sharp(self):
        """No half pixels: the first and last pixel of every tile edge carry
        the full tile colour, the pixel outside the full pane colour."""
        _, entries = ico_entries()
        images = {s: ai.read_png(entries[s]) for s in (16, 24, 32, 48)}
        for size, image in images.items():
            rects = self.rects(size)
            pane = next(r for r in rects if r[4] == ai.FRONT)
            for x, y, w, h, colour in (r for r in rects if r[4] in (ai.TILE, ai.AMBER)):
                x, y, w, h = int(x), int(y), int(w), int(h)
                mid_x, mid_y = x + w // 2, y + h // 2
                for inner, outer in (
                    ((x, mid_y), (x - 1, mid_y)),
                    ((x + w - 1, mid_y), (x + w, mid_y)),
                    ((mid_x, y), (mid_x, y - 1)),
                    ((mid_x, y + h - 1), (mid_x, y + h)),
                ):
                    self.assertEqual(pixel(image, *inner), hex_rgb(colour), f"{size} px {inner}")
                    self.assertEqual(pixel(image, *outer), hex_rgb(pane[4]), f"{size} px {outer}")


# Byte for byte only with the librsvg and cairo the files were made with, so
# not in CI: run it here after changing the source or the script.
@unittest.skipUnless(shutil.which("rsvg-convert"), "needs rsvg-convert")
@unittest.skipIf(os.environ.get("CI"), "CI renders with another librsvg")
class Build(unittest.TestCase):
    def test_checked_in_files_match_the_source(self):
        self.assertEqual(ai.main(["app-icon.py", "--check"]), 0)


if __name__ == "__main__":
    unittest.main()
