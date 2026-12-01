#!/usr/bin/env python3
"""The look of the desktop app for Linux and Windows follows the Mac app.

  python3 scripts/theme.py check   exit 1 if a color of Views/Theme.swift or a
                                   step of Model/TextSize.swift differs from
                                   apps/deck-desktop (theme.css, textSize.svelte.ts),
                                   or a component sets a space in plain px

The Mac files are the source. Each color of `Theme` is a CSS variable with the
name in kebab case (`onTeal` is `--on-teal`): `Color.adaptive(light:, dark:)`
has its light value in `:root` and its dark value in the block
`@media (prefers-color-scheme: dark)`, `Color(hex:)` is the same in both and
has no dark value of its own.

Spaces (padding, margin, gap) of the components and style.css come only from
the variables of theme.css: a plain `12px` there is an error, `var(--space-5)`
and `calc(…)` are not.

Only the standard library, like i18n.py.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SWIFT_THEME = "apps/AmiscaraDeck/AmiscaraDeck/Views/Theme.swift"
SWIFT_TEXT_SIZE = "apps/AmiscaraDeck/AmiscaraDeck/Model/TextSize.swift"
CSS_THEME = "apps/deck-desktop/src/theme.css"
TS_TEXT_SIZE = "apps/deck-desktop/src/textSize.svelte.ts"
DESKTOP_SRC = "apps/deck-desktop/src"

ADAPTIVE = re.compile(
    r"static\s+let\s+(\w+)\s*=\s*Color\.adaptive\(\s*light:\s*0x([0-9A-Fa-f]{6})\s*,\s*dark:\s*0x([0-9A-Fa-f]{6})\s*\)"
)
FIXED = re.compile(r"static\s+let\s+(\w+)\s*=\s*Color\(\s*hex:\s*0x([0-9A-Fa-f]{6})\s*\)")
CSS_VAR = re.compile(r"(--[a-z0-9-]+)\s*:\s*([^;]+);")
DARK = re.compile(r"@media\s*\(\s*prefers-color-scheme:\s*dark\s*\)\s*\{")
SWIFT_SCALE = re.compile(r"case\s+\.(\w+)\s*:\s*([0-9.]+)")
TS_SCALE = re.compile(r"(\w+)\s*:\s*([0-9.]+)\s*,")


def kebab(name):
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"-\1", name).lower()


def swift_colors(text):
    """Name to (light, dark); dark is None for a fixed color."""
    out = {}
    for m in ADAPTIVE.finditer(text):
        out[m.group(1)] = (m.group(2).lower(), m.group(3).lower())
    for m in FIXED.finditer(text):
        out[m.group(1)] = (m.group(2).lower(), None)
    return out


def _block(text, start):
    """The text inside the braces that open at `start`."""
    depth, i = 1, start
    while i < len(text) and depth:
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
        i += 1
    return text[start : i - 1]


def css_colors(text):
    """(light, dark): name to value, from `:root` and the dark block."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    dark_text = ""
    m = DARK.search(text)
    if m:
        dark_text = _block(text, m.end())
        text = text[: m.start()] + text[m.end() + len(dark_text) + 1 :]
    light = {}
    for root in re.finditer(r":root\s*\{", text):
        light.update({k: v.strip().lower() for k, v in CSS_VAR.findall(_block(text, root.end()))})
    dark = {k: v.strip().lower() for k, v in CSS_VAR.findall(dark_text)}
    return light, dark


def swift_scales(text):
    m = re.search(r"var\s+scale\s*:\s*CGFloat\s*\{(.*?)\n\s*\}\n", text, re.S)
    return {k: float(v) for k, v in SWIFT_SCALE.findall(m.group(1))} if m else {}


def ts_scales(text):
    m = re.search(r"scales\s*:[^=]*=\s*\{(.*?)\}", text, re.S)
    return {k: float(v) for k, v in TS_SCALE.findall(m.group(1))} if m else {}


SPACING = re.compile(r"(?<![\w-])((?:padding|margin|gap|row-gap|column-gap)(?:-[a-z]+)?)\s*:\s*([^;{}]+);")
PLAIN_PX = re.compile(r"(?<![\w.-])\d*\.?\d+px\b")


def _without_calls(value):
    """The value without `var(…)` and `calc(…)`, nested ones included."""
    out, depth = [], 0
    i = 0
    while i < len(value):
        m = re.match(r"(var|calc)\(", value[i:])
        if m and depth == 0:
            depth, i = 1, i + len(m.group(0))
            continue
        c = value[i]
        if depth:
            depth += {"(": 1, ")": -1}.get(c, 0)
        else:
            out.append(c)
        i += 1
    return "".join(out)


def plain_spaces(text, rel):
    """One line per space in plain px, outside comments."""
    text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    out = []
    for m in SPACING.finditer(text):
        if PLAIN_PX.search(_without_calls(m.group(2))):
            line = text.count("\n", 0, m.start()) + 1
            out.append(f"{rel}:{line}: {m.group(1)}: {m.group(2).strip()} is not a variable of theme.css")
    return out


def problems(swift_theme, css, swift_size, ts_size):
    out = []
    colors = swift_colors(swift_theme)
    if not colors:
        out.append(f"{SWIFT_THEME}: no colors found")
    light, dark = css_colors(css)
    for name, (want_light, want_dark) in colors.items():
        var = "--" + kebab(name)
        have = light.get(var)
        if have is None:
            out.append(f"{CSS_THEME}: {var} is missing ({SWIFT_THEME}: {name})")
            continue
        if have != "#" + want_light:
            out.append(f"{CSS_THEME}: {var} is {have}, Theme.{name} light is #{want_light}")
        have_dark = dark.get(var)
        if want_dark is None:
            if have_dark is not None and have_dark != "#" + want_light:
                out.append(f"{CSS_THEME}: {var} is {have_dark} in dark, Theme.{name} is fixed #{want_light}")
        elif have_dark is None:
            out.append(f"{CSS_THEME}: {var} has no dark value, Theme.{name} dark is #{want_dark}")
        elif have_dark != "#" + want_dark:
            out.append(f"{CSS_THEME}: {var} is {have_dark} in dark, Theme.{name} dark is #{want_dark}")
    want = swift_scales(swift_size)
    if not want:
        out.append(f"{SWIFT_TEXT_SIZE}: no steps found")
    have = ts_scales(ts_size)
    for name, value in want.items():
        if name not in have:
            out.append(f"{TS_TEXT_SIZE}: step {name} is missing")
        elif abs(have[name] - value) > 1e-9:
            out.append(f"{TS_TEXT_SIZE}: step {name} is {have[name]}, TextSize.{name} is {value}")
    for name in have:
        if name not in want:
            out.append(f"{TS_TEXT_SIZE}: step {name} is not in {SWIFT_TEXT_SIZE}")
    return out


def check(root=ROOT):
    def read(rel):
        return (root / rel).read_text(encoding="utf-8")

    try:
        found = problems(read(SWIFT_THEME), read(CSS_THEME), read(SWIFT_TEXT_SIZE), read(TS_TEXT_SIZE))
        src = root / DESKTOP_SRC
        for path in sorted(list(src.glob("*.svelte")) + [src / "style.css"]):
            if path.exists():
                found += plain_spaces(path.read_text(encoding="utf-8"), path.relative_to(root).as_posix())
        return found
    except OSError as e:
        return [f"theme: {e}"]


def main(argv):
    if argv == ["check"]:
        found = check()
        for line in found:
            print(line, file=sys.stderr)
        return 1 if found else 0
    print("usage: theme.py check", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
