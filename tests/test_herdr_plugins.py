"""Check Herdr pin updates offline."""

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check-herdr-plugins.py"
SPEC = importlib.util.spec_from_file_location("herdr_plugins", SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
SHA = "a" * 40
PIN = '{{ $herdrAnnotateRef := "' + SHA + '" -}}'
MISE = """[tools]
"github:plannotator/herdr-annotate" = { version = "rust-lite-v0.1.0", prerelease = true }
"github:plannotator/plannotator-tui" = { version = "v0.8.0", bin = "plannotator-tui" }
"""


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.repo = Path(self.enterContext(tempfile.TemporaryDirectory()))
        source = self.repo / checker.EXTERNAL
        source.parent.mkdir(parents=True)
        source.write_text(PIN)
        self.config = self.repo / checker.MISE
        self.config.parent.mkdir()
        self.config.write_text(MISE)

    def test_sync_updates_only_versions(self):
        with patch.object(checker, "fetch_metadata", side_effect=["0.2.4", "0.10.0"]):
            checker.check(self.repo, sync=True)
        expected = MISE.replace("0.1.0", "0.2.4").replace("0.8.0", "0.10.0")
        self.assertEqual(self.config.read_text(), expected)

    def test_invalid_second_version_leaves_both_pins_unchanged(self):
        with patch.object(checker, "fetch_metadata", side_effect=["0.2.4", "invalid"]):
            with self.assertRaises(ValueError):
                checker.check(self.repo, sync=True)
        self.assertEqual(self.config.read_text(), MISE)


class InputTests(unittest.TestCase):
    def test_rejects_ambiguous_or_unpinned_sources(self):
        for source in (PIN + "\n" + PIN, PIN.replace(SHA, "main")):
            with self.assertRaises(ValueError):
                checker.read_pin(source)

    def test_rejects_unexpected_paths_before_fetching(self):
        with patch.object(checker.urllib.request.OpenerDirector, "open") as request:
            for sha, filename in (
                ("../main", "herdr-annotate.version"),
                (SHA, "../install.sh"),
            ):
                with self.assertRaises(ValueError):
                    checker.fetch_metadata(sha, filename)
            request.assert_not_called()

    def test_redirect_is_not_followed(self):
        with patch.object(checker.urllib.request.HTTPSHandler, "https_open") as request:
            response = request.return_value
            response.code = 302
            response.msg = "Found"
            response.info.return_value = {
                "Location": "https://example.invalid/metadata"
            }
            with self.assertRaises(ValueError):
                checker.fetch_metadata(SHA, "herdr-annotate.version")
            request.assert_called_once()
