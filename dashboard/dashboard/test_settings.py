"""Configuration and palette checks for development/presentation views."""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pydantic import ValidationError

import settings
from settings import DashboardSettings, SettingsError, load_settings
from theme import BASE_THEME_NAMES, THEMES, contrast_ratio, get_theme
from theme_css import style_theme_widgets


def contrast(a: str, b: str) -> float:
    def luminance(value: str) -> float:
        channels = [int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [channel / 12.92 if channel <= .04045 else ((channel + .055) / 1.055) ** 2.4 for channel in channels]
        return sum(weight * channel for weight, channel in zip((.2126, .7152, .0722), linear))
    first, second = sorted((luminance(a), luminance(b)))
    return (second + .05) / (first + .05)


class DashboardSettingsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.environment = patch.dict(os.environ, {}, clear=False)
        self.environment.start()
        self.previous_path = os.environ.pop("DASHBOARD_CONFIG_PATH", None)
        self.previous_dev = os.environ.pop("DASHBOARD_DEV_MODE", None)

    def tearDown(self):
        self.environment.stop()
        self.temp.cleanup()

    def write_config(self, text: str) -> Path:
        path = self.root / "config.toml"
        path.write_text(text)
        return path

    def test_missing_default_uses_ru_and_existing_theme(self):
        with patch.object(settings, "DEFAULT_CONFIG_PATH", self.root / "missing.toml"):
            result = load_settings()
        self.assertEqual(result.default_language, "ru")
        self.assertEqual(result.default_theme, "T-Bank")
        self.assertTrue(result.dev_mode)
        self.assertTrue(result.show_technical_details)
        self.assertFalse(result.show_interactive_tables)
        self.assertEqual(result.color_mode, "light")
        self.assertEqual(result.max_width_px, 1680)
        self.assertEqual(result.horizontal_padding_rem, 2)

    def test_presentation_hides_development_details(self):
        result = load_settings(self.write_config('dev_mode = false\ndefault_theme = "T-Bank dark"\n'))
        self.assertFalse(result.dev_mode)
        self.assertFalse(result.show_scenario_controls)
        self.assertFalse(result.show_model_tab)
        self.assertFalse(result.show_technical_details)
        self.assertFalse(hasattr(result, "show_mock_banner"))
        self.assertFalse(hasattr(result, "scenario_response_multiplier"))
        self.assertTrue(result.show_customer_history)
        self.assertTrue(result.show_language_switcher)
        self.assertEqual(result.color_mode, "dark")
        self.assertTrue(get_theme(result.default_theme, result.color_mode)["is_dark"])

    def test_presentation_visibility_and_copy_are_configurable(self):
        path = self.write_config('dev_mode = false\ndefault_language = "en"\ntitle_en = "Quarter preview"\nscenario_budget_pct = 70.0\n[presentation]\nshow_scenario_controls = true\nshow_model_tab = true\nshow_customer_history = false\n')
        os.environ["DASHBOARD_CONFIG_PATH"] = str(path)
        result = load_settings()
        self.assertEqual(result.title_en, "Quarter preview")
        self.assertEqual(result.default_language, "en")
        self.assertEqual(result.scenario_budget_pct, 70)
        self.assertTrue(result.show_scenario_controls)
        self.assertTrue(result.show_model_tab)
        self.assertFalse(result.show_customer_history)
        # No cache: saving a changed presentation is visible on the next rerun.
        path.write_text('dev_mode = true\n')
        self.assertTrue(load_settings().dev_mode)

    def test_environment_override_is_explicit_and_validated(self):
        path = self.write_config('dev_mode = true\n')
        for value in ("false", "0", "FALSE"):
            os.environ["DASHBOARD_DEV_MODE"] = value
            self.assertFalse(load_settings(path).dev_mode)
        for value in ("true", "1", "TRUE"):
            os.environ["DASHBOARD_DEV_MODE"] = value
            self.assertTrue(load_settings(path).dev_mode)
        os.environ["DASHBOARD_DEV_MODE"] = "maybe"
        with self.assertRaises(SettingsError):
            load_settings(path)

    def test_invalid_file_or_schema_fails_without_echoing_values(self):
        with self.assertRaises(SettingsError):
            load_settings(self.root / "missing.toml")
        for text in ('[broken', 'default_theme = "not-a-theme"', 'dev_mode = "false"', 'unknown_secret = "do-not-expose"', 'scenario_budget_pct = 101.0', 'default_language = "fr"', 'color_mode = "auto"', 'max_width_px = 800', 'horizontal_padding_rem = 0.5'):
            with self.subTest(text=text), self.assertRaises(SettingsError) as error:
                load_settings(self.write_config(text))
            self.assertNotIn("do-not-expose", str(error.exception))

    def test_dark_palette_readability_and_light_palettes_preserved(self):
        dark = get_theme("T-Bank dark")
        self.assertTrue(dark["is_dark"])
        for background in (dark["bg"], dark["surface"]):
            self.assertGreaterEqual(contrast(dark["ink"], background), 7)
            self.assertGreaterEqual(contrast(dark["muted"], background), 4.5)
        self.assertEqual(len(dark["months"]), 3)
        self.assertEqual(len(dark["rates"]), 6)
        css = style_theme_widgets(dark)
        self.assertIn("color-scheme: dark", css)
        self.assertIn(dark["surface"], css)
        self.assertIn("stTable", css)
        for name in ("T-Bank", "Swiss red", "Green", "Indigo"):
            self.assertFalse(get_theme(name)["is_dark"])
            self.assertIn("color-scheme: light", style_theme_widgets(get_theme(name)))
            self.assertEqual(get_theme(name, "light")["primary"], THEMES[name]["primary"])
            self.assertEqual(get_theme(name, "light")["groups"], THEMES[name]["groups"])
        self.assertEqual(THEMES["T-Bank"]["accent"], "#FFDD2D")

    def test_color_mode_is_independent_of_brand_and_controls_remain_legible(self):
        accents = {"T-Bank": "#FFDD2D", "Swiss red": "#E60000", "Green": "#21A038", "Indigo": "#5B5BD6"}
        for name in BASE_THEME_NAMES:
            for mode in ("light", "dark"):
                with self.subTest(theme=name, mode=mode):
                    theme = get_theme(name, mode)
                    self.assertEqual(theme["brand"], name)
                    self.assertEqual(theme["color_mode"], mode)
                    self.assertEqual(theme["is_dark"], mode == "dark")
                    self.assertEqual(theme["interactive"], accents[name])
                    self.assertGreaterEqual(contrast_ratio(theme["interactive"], theme["on_interactive"]), 4.5)
                    self.assertGreaterEqual(contrast_ratio(theme["ink"], theme["surface"]), 4.5)
                    if mode == "dark":
                        self.assertGreaterEqual(contrast_ratio(theme["control_border"], theme["surface"]), 3)
                        self.assertGreaterEqual(contrast_ratio(theme["muted"], theme["surface"]), 4.5)
                        self.assertTrue(all(contrast_ratio(color, theme["surface"]) >= 3 for color in theme["groups"]))

    def test_explicit_color_mode_overrides_legacy_alias_and_layout_is_validated(self):
        result = load_settings(self.write_config('default_theme = "T-Bank dark"\ncolor_mode = "light"\nmax_width_px = 1800\nhorizontal_padding_rem = 1.5\n'))
        self.assertEqual(result.color_mode, "light")
        self.assertFalse(get_theme(result.default_theme, result.color_mode)["is_dark"])
        self.assertEqual(result.max_width_px, 1800)
        self.assertEqual(result.horizontal_padding_rem, 1.5)
        with self.assertRaises(ValueError):
            get_theme("Indigo", "auto")


if __name__ == "__main__":
    unittest.main()
