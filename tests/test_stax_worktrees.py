"""Protect existing worktrees and local files during Stax setup."""

import json
import tomllib
import unittest
from pathlib import Path

from test_git_prune import CONFIG, ROOT, TOOLS, GitFixture, tool

FUNCTIONS = ROOT / "home/private_dot_config/fish/custom_functions.d"
WT = tool("wt")


class StaxWorktrees(GitFixture):
    def create(self, name):
        return self.run_command(
            TOOLS["fish"],
            "--no-config",
            "-c",
            'set -p fish_function_path "$argv[1]"; _stax_worktree_path --create "$argv[2]"',
            "--",
            str(FUNCTIONS),
            name,
            check=False,
        )

    def configure_setup(self):
        hook = tomllib.loads(CONFIG.read_text())["worktree"]["hooks"]["post_create"]
        with (self.config / "config.toml").open("a") as config:
            config.write("[worktree.hooks]\npost_create=" + json.dumps(hook) + "\n")
        fake = self.bin / "thts"
        fake.write_text("#!/bin/sh\ntouch thts-ran\n")
        fake.chmod(0o755)

    def test_existing_checkout_and_metadata_unchanged(self):
        self.stax_init()
        old = self.worktree("old")
        self.metadata("old", "main", frozen=True, prInfo={"number": 9})
        before = self.git("show-ref")
        result = self.create("old")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(result.stdout.strip()).resolve(), old)
        self.assertEqual(self.git("show-ref"), before)

    def test_copy_failure_stops_setup_and_keeps_checkout(self):
        self.configure_setup()
        copier = self.bin / "wt"
        copier.write_text("#!/bin/sh\nexit 23\n")
        copier.chmod(0o755)
        result = self.create("copy-fails")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        destination = self.directory / "demo/copy-fails"
        self.assertTrue(destination.exists())
        self.assertFalse((destination / "thts-ran").exists())

    @unittest.skipUnless(WT, "requires Worktrunk")
    def test_copy_respects_worktreeinclude_and_existing_files(self):
        self.configure_setup()
        (self.bin / "wt").symlink_to(WT)
        self.env["WORKTRUNK_CONFIG_PATH"] = str(
            ROOT / "home/private_dot_config/worktrunk/config.toml"
        )
        (self.main / "ignored").mkdir()
        (self.main / "ignored/config").write_text("source config")
        (self.main / "ignored/link").symlink_to("config")
        (self.main / "not-included").mkdir()
        (self.main / "not-included/config").write_text("do not copy")
        with (self.main / ".gitignore").open("a") as file:
            file.write("not-included/\n")
        (self.main / ".worktreeinclude").write_text("ignored/\n")
        self.git("add", ".gitignore", ".worktreeinclude")
        self.git("commit", "-m", "limit ignored copies")
        result = self.create("included")
        self.assertEqual(result.returncode, 0, result.stderr)
        destination = Path(result.stdout.strip()).resolve()
        self.assertEqual((destination / "ignored/config").read_text(), "source config")
        self.assertEqual((destination / "ignored/link").readlink(), Path("config"))
        self.assertFalse((destination / "not-included").exists())
        (destination / "ignored/config").write_text("destination config")
        self.run_command(WT, "step", "copy-ignored", cwd=destination)
        self.assertEqual(
            (destination / "ignored/config").read_text(), "destination config"
        )
