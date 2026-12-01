#!/usr/bin/env python3
"""Tests for theme.py: python3 scripts/theme_test.py"""
import tempfile
import unittest
from pathlib import Path

import theme

SWIFT = """
enum Theme {
    static let background = Color.adaptive(light: 0xF4F6F6, dark: 0x15191A)
    static let teal = Color.adaptive(light: 0x16B58F, dark: 0x2FD1A5)
    static let onTeal = Color(hex: 0x15191A)
}
"""

CSS = """/* --teal: #000000; in a comment counts nothing */
:root {
  --background: #f4f6f6;
  --teal: #16b58f;
  --on-teal: #15191a;
  --scale: 1;
}
@media (prefers-color-scheme: dark) {
  :root {
    --background: #15191a;
    --teal: #2fd1a5;
  }
}
"""

SIZE_SWIFT = """
enum TextSize: String {
    case small
    case normal

    var scale: CGFloat {
        switch self {
        case .small: 0.9
        case .normal: 1.0
        }
    }

    var title: String {
        switch self {
        case .small: L10n.t("Small")
        case .normal: L10n.t("Normal")
        }
    }
}
"""

SIZE_TS = """
export const scales: Record<TextSize, number> = {
  small: 0.9,
  normal: 1.0,
};
"""


class ThemeTest(unittest.TestCase):
    def test_matching_files_pass(self):
        self.assertEqual(theme.problems(SWIFT, CSS, SIZE_SWIFT, SIZE_TS), [])

    def test_names_are_kebab_case(self):
        self.assertEqual(theme.kebab("onTeal"), "on-teal")
        self.assertEqual(theme.kebab("background"), "background")

    def test_a_different_color_is_named(self):
        css = CSS.replace("--teal: #2fd1a5;", "--teal: #2fd1a6;")
        found = theme.problems(SWIFT, css, SIZE_SWIFT, SIZE_TS)
        self.assertEqual(len(found), 1)
        self.assertIn("--teal is #2fd1a6 in dark", found[0])

    def test_a_missing_color_and_a_missing_dark_value_are_named(self):
        css = CSS.replace("  --on-teal: #15191a;\n", "").replace("    --background: #15191a;\n", "")
        found = theme.problems(SWIFT, css, SIZE_SWIFT, SIZE_TS)
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any("--on-teal is missing" in f for f in found))
        self.assertTrue(any("--background has no dark value" in f for f in found))

    def test_a_fixed_color_must_not_change_in_dark(self):
        css = CSS.replace("--teal: #2fd1a5;", "--teal: #2fd1a5;\n    --on-teal: #ffffff;")
        found = theme.problems(SWIFT, css, SIZE_SWIFT, SIZE_TS)
        self.assertEqual(len(found), 1)
        self.assertIn("fixed", found[0])

    def test_text_sizes_must_match(self):
        found = theme.problems(SWIFT, CSS, SIZE_SWIFT, SIZE_TS.replace("0.9", "0.8"))
        self.assertEqual(len(found), 1)
        self.assertIn("step small is 0.8", found[0])
        found = theme.problems(SWIFT, CSS, SIZE_SWIFT, SIZE_TS.replace("  normal: 1.0,\n", ""))
        self.assertEqual(found, [f"{theme.TS_TEXT_SIZE}: step normal is missing"])
        found = theme.problems(SWIFT, CSS, SIZE_SWIFT, SIZE_TS.replace("};", "  huge: 2,\n};"))
        self.assertEqual(len(found), 1)
        self.assertIn("huge", found[0])

    def test_nothing_found_is_a_problem(self):
        found = theme.problems("", CSS, "", SIZE_TS)
        self.assertIn(f"{theme.SWIFT_THEME}: no colors found", found)
        self.assertIn(f"{theme.SWIFT_TEXT_SIZE}: no steps found", found)

    def test_check_reads_the_files_and_exits(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rel, text in [
                (theme.SWIFT_THEME, SWIFT),
                (theme.CSS_THEME, CSS),
                (theme.SWIFT_TEXT_SIZE, SIZE_SWIFT),
                (theme.TS_TEXT_SIZE, SIZE_TS),
            ]:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text, encoding="utf-8")
            self.assertEqual(theme.check(root), [])
            (root / theme.CSS_THEME).write_text(CSS.replace("#16b58f", "#16b58e"), encoding="utf-8")
            self.assertEqual(len(theme.check(root)), 1)
            (root / theme.CSS_THEME).unlink()
            self.assertTrue(theme.check(root)[0].startswith("theme:"))

    def test_spaces_must_be_variables(self):
        text = """<style>
  /* padding: 9px; in a comment counts nothing */
  .a { padding: var(--space-1) var(--space-2); gap: calc(4px * var(--scale)); }
  .b { margin: 0; border: 1px solid; width: 12px; }
  .c {
    padding: 3px 9px;
  }
  .d { gap: var(--space-1) 2px; }
</style>"""
        found = theme.plain_spaces(text, "x.svelte")
        self.assertEqual(len(found), 2, found)
        self.assertTrue(found[0].startswith("x.svelte:6: padding: 3px 9px"))
        self.assertTrue(found[1].startswith("x.svelte:8: gap:"))

    def test_the_repository_passes(self):
        self.assertEqual(theme.check(), [])


if __name__ == "__main__":
    unittest.main()
