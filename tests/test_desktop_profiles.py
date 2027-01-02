"""Preview desktop cleanup in an isolated home."""

import hashlib
import shutil
import subprocess  # nosec B404 - Local chezmoi with temporary fixtures.
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHEZMOI = shutil.which("chezmoi")


@unittest.skipUnless(CHEZMOI, "requires chezmoi")
class DesktopCleanupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.home = root / "home"
        self.home.mkdir()
        self.source = root / "source"
        self.manifest = self.source / ".chezmoitemplates/retired-themes.sha256"
        self.manifest.parent.mkdir(parents=True)
        self.bin = root / "bin"
        self.bin.mkdir()
        systemctl = self.bin / "systemctl"
        systemctl.write_text('#!/bin/sh\necho "$TEST_HYPRIDLE_STATE"\n')
        systemctl.chmod(0o755)

    def diff(self, hypridle="inactive"):
        removals = (ROOT / "home/.chezmoiremove.tmpl").read_text()
        (self.source / ".chezmoiremove.tmpl").write_text(
            '{{- $_ := set .chezmoi "os" "linux" -}}\n' + removals
        )
        return subprocess.check_output(  # nosec B603 - Temporary HOME and source.
            [
                CHEZMOI,
                "--config",
                "/dev/null",
                "--config-format",
                "toml",
                "--source",
                str(self.source),
                "--destination",
                str(self.home),
                "--no-pager",
                "diff",
            ],
            env={
                "HOME": str(self.home),
                "PATH": str(self.bin),
                "TEST_HYPRIDLE_STATE": hypridle,
            },
            text=True,
        )

    def test_only_unmodified_listed_files_are_removed(self):
        themes = self.home / ".config/themes"
        themes.mkdir(parents=True)
        digest = hashlib.sha256(b"original").hexdigest()
        self.manifest.write_text(
            f"{digest}  .config/themes/managed\n"
            f"{digest}  .config/themes/edited\n"
            f"{digest}  .config/themes/link\n"
            f"{digest}  .config/themes/redirect/file\n"
            f"{digest}  .config/themes/directory\n"
        )
        (themes / "managed").write_text("original")
        (themes / "edited").write_text("personal")
        (themes / "unlisted").write_text("original")
        (themes / "directory").mkdir()
        (themes / "link").symlink_to(themes / "unlisted")
        personal = self.home / "personal"
        personal.mkdir()
        (personal / "file").write_text("original")
        (themes / "redirect").symlink_to(personal)

        diff = self.diff()
        self.assertIn("--- a/.config/themes/managed\n+++ /dev/null", diff)
        for name in ("edited", "unlisted", "link", "redirect", "directory"):
            self.assertNotIn(f".config/themes/{name}", diff)

    def test_lock_files_survive_until_hypridle_exits(self):
        files = (".config/hypr/hyprlock.conf", ".config/themes/aura/hyprlock.conf")
        for relative in files:
            path = self.home / relative
            path.parent.mkdir(parents=True)
            path.write_text("lock config")
        digest = hashlib.sha256(b"lock config").hexdigest()
        self.manifest.write_text(f"{digest}  {files[1]}\n")
        active = self.diff("active")
        inactive = self.diff("inactive")
        for relative in files:
            self.assertNotIn(relative, active)
            self.assertIn(f"--- a/{relative}\n+++ /dev/null", inactive)
