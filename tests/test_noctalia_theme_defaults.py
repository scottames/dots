"""Check that app defaults do not depend on the retired palette generator."""

import json
import shutil
import subprocess  # nosec B404 - Local chezmoi rendering only.
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHEZMOI = shutil.which("chezmoi")


@unittest.skipUnless(CHEZMOI, "requires chezmoi")
class ThemeDefaultsTests(unittest.TestCase):
    def render(self, relative, platform):
        with tempfile.TemporaryDirectory(prefix="theme-defaults-") as directory:
            config = Path(directory) / "chezmoi.json"
            config.write_text(json.dumps({"data": {"host": {"os_variant": platform}}}))
            template = (ROOT / "home" / relative).read_text()
            rendered_os = f'{{{{- $_ := set .chezmoi "os" "{platform}" -}}}}\n'
            result = (
                subprocess.run(  # nosec B603 - Explicit executable and local input.
                    [
                        CHEZMOI,
                        "--config",
                        str(config),
                        "--source",
                        str(ROOT / "home"),
                        "execute-template",
                    ],
                    input=rendered_os + template,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=30,
                )
            )
            return result.stdout

    def test_macos_has_complete_static_starship_and_herdr_themes(self):
        starship = tomllib.loads(
            self.render("private_dot_config/starship.toml.tmpl", "darwin")
        )
        self.assertEqual(starship["palette"], "aura")
        self.assertEqual(starship["palettes"]["aura"]["fg"], "#edecee")
        herdr = tomllib.loads(
            self.render("private_dot_config/herdr/config.toml.tmpl", "darwin")
        )
        self.assertEqual(herdr["theme"]["custom"]["accent"], "#a277ff")
        self.assertEqual(herdr["theme"]["custom"]["blue"], "#82e2ff")
        self.assertEqual(len(herdr["theme"]["custom"]), 19)

    def test_linux_uses_terminal_colors_before_first_render(self):
        starship = tomllib.loads(
            self.render("private_dot_config/starship.toml.tmpl", "linux")
        )
        self.assertNotIn("palette", starship)
        herdr = tomllib.loads(
            self.render("private_dot_config/herdr/config.toml.tmpl", "linux")
        )
        self.assertEqual(herdr["theme"]["name"], "terminal")
        self.assertEqual(herdr["theme"]["custom"]["panel_bg"], "reset")


if __name__ == "__main__":
    unittest.main()
