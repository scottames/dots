"""Render desktop profiles and upgrade removals without applying them."""

import hashlib
import json
import os
import shutil
import subprocess  # nosec B404 - Local chezmoi rendering temporary fixtures.
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHEZMOI = shutil.which("chezmoi")
UNIT_DIR = ".config/systemd/user"
NIRI_SHELL = f"{UNIT_DIR}/niri.service.wants/noctalia-niri.service"
NOTIFICATIONS = ".local/share/dbus-1/services/org.freedesktop.Notifications.service"
AURA_PALETTE = ".config/noctalia/palettes/Aura.json"
MANIFEST = ".chezmoitemplates/retired-themes.sha256"
AURA_LOCK = """$base = rgb(15141b)
$surface0 = rgb(21202e)
$text = rgb(edecee)
$accent = rgb(a277ff)
$red = rgb(ff6767)
$yellow = rgb(ffca85)

"""


@unittest.skipUnless(CHEZMOI, "requires chezmoi")
class DesktopProfilesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="desktop-profiles-")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.source = self.directory / "source"
        self.home = self.directory / "home"
        self.bin = self.directory / "bin"
        self.home.mkdir()
        self.bin.mkdir()
        for relative in (
            ".chezmoiignore",
            ".chezmoiremove.tmpl",
            MANIFEST,
            ".chezmoitemplates/host-has-command",
            "private_dot_config/niri/config.kdl",
            "private_dot_config/noctalia/config.toml",
            "private_dot_config/noctalia/palettes/Aura.json",
            "private_dot_config/noctalia/templates.toml.tmpl",
            "private_dot_config/umbriel/config.toml",
            "private_dot_config/umbriel/keybinds.toml.tmpl",
            "private_dot_config/systemd/user/noctalia-niri.service",
            "private_dot_config/systemd/user/niri.service.wants/symlink_noctalia-niri.service",
            "private_dot_config/systemd/user/symlink_hokum.service.tmpl",
            "private_dot_config/systemd/user/symlink_mako.service.tmpl",
        ):
            target = self.source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "home" / relative, target)
        self.config = self.directory / "chezmoi.json"
        self.config.write_text(
            json.dumps({"data": {"desktop": {}, "host": {"os_variant": "silverblue"}}})
        )
        self.ignore = (self.source / ".chezmoiignore").read_text()
        self.removals = (self.source / ".chezmoiremove.tmpl").read_text()

    def chezmoi(
        self, *args, session="", platform="linux", host_bin=None, hypridle="inactive"
    ):
        override = '{{- $_ := set .chezmoi "os" "' + platform + '" -}}\n'
        (self.source / ".chezmoiignore").write_text(override + self.ignore)
        (self.source / ".chezmoiremove.tmpl").write_text(override + self.removals)
        result = subprocess.run(  # nosec B603 - Explicit tool and temporary paths.
            [
                CHEZMOI,
                "--config",
                str(self.config),
                "--source",
                str(self.source),
                "--destination",
                str(self.home),
                "--cache",
                str(self.directory / "cache"),
                "--persistent-state",
                str(self.directory / "state"),
                "--no-pager",
                *args,
            ],
            env={
                **os.environ,
                "HOME": str(self.home),
                "PATH": str(self.bin),
                "DISTROBOX_ENTER_PATH": "distrobox" if host_bin else "",
                "TEST_HOST_PATH": str(host_bin or ""),
                "TEST_HYPRIDLE_STATE": hypridle,
                "XDG_CURRENT_DESKTOP": session,
            },
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        return result.stdout

    def install_commands(self, *commands, directory=None):
        for command in commands:
            (directory or self.bin).joinpath(command).symlink_to("/bin/true")

    def state(self, **options):
        return json.loads(self.chezmoi("dump", "--format=json", **options))

    def check_compositor_templates(self, state, *ids):
        contents = state[".config/noctalia/templates.toml"]["contents"]
        templates = tomllib.loads(contents)["theme"]["templates"]
        self.assertEqual(templates["builtin_ids"], ["gtk3", "gtk4", "luciole"])
        self.assertCountEqual(templates["user"], ids)
        packaged_templates = Path("/usr/share/noctalia/assets/templates")
        inputs = {"dots_niri": "niri/niri.kdl", "dots_umbriel": "umbriel/umbriel.toml"}
        for template_id, entry in templates["user"].items():
            self.assertEqual(
                entry["input_path"], str(packaged_templates / inputs[template_id])
            )
            self.assertNotIn("post_hook", entry)

    def test_both_compositors_are_provisioned_from_any_session(self):
        self.install_commands(
            "niri", "noctalia", "start-noctalia", "gnome-shell", "monstar"
        )
        for session in ("umbriel", "niri", "GNOME", ""):
            with self.subTest(session=session):
                state = self.state(session=session)
                self.assertIn(".config/umbriel/config.toml", state)
                self.assertIn(
                    '"Mod+Return" = { action = "spawn monstar"',
                    state[".config/umbriel/keybinds.toml"]["contents"],
                )
                self.assertIn(".config/noctalia/config.toml", state)
                self.check_compositor_templates(state, "dots_niri", "dots_umbriel")
                self.assertIn(".config/niri/config.kdl", state)
                self.assertEqual(
                    state[NIRI_SHELL]["linkname"], "../noctalia-niri.service"
                )
                self.assertNotIn(NOTIFICATIONS, state)

    def test_slim_profile_detects_host_tools_from_distrobox(self):
        host_bin = self.directory / "host-bin"
        host_bin.mkdir()
        (host_bin / "sh").symlink_to("/bin/sh")
        self.install_commands("noctalia", "start-noctalia", directory=host_bin)
        distrobox = self.bin / "distrobox-host-exec"
        distrobox.write_text('#!/bin/sh\nPATH="$TEST_HOST_PATH" exec "$@"\n')
        distrobox.chmod(0o755)
        self.install_commands("niri")  # A container-only binary is not a host session.

        state = self.state(host_bin=host_bin)
        self.assertIn(".config/umbriel/config.toml", state)
        self.assertNotIn(
            "Mod+Return", state[".config/umbriel/keybinds.toml"]["contents"]
        )
        self.assertIn(".config/noctalia/config.toml", state)
        self.check_compositor_templates(state, "dots_umbriel")
        self.assertNotIn(".config/niri/config.kdl", state)
        self.assertNotIn(NIRI_SHELL, state)

    def test_macos_excludes_the_linux_sessions(self):
        self.install_commands("niri", "noctalia", "start-noctalia")
        state = self.state(platform="darwin")
        self.assertTrue(all(entry["type"] == "dir" for entry in state.values()))

    def test_aura_palette_requires_a_supported_noctalia_profile(self):
        self.install_commands("noctalia")
        self.assertNotIn(AURA_PALETTE, self.state())
        for command in ("niri", "start-noctalia"):
            with self.subTest(command=command):
                self.install_commands(command)
                state = self.state()
                self.assertEqual(
                    json.loads(state[AURA_PALETTE]["contents"])["version"], 2
                )
                self.bin.joinpath(command).unlink()

    def test_aura_palette_does_not_select_a_theme(self):
        self.install_commands("noctalia", "start-noctalia")
        saved_settings = ".local/state/noctalia/settings.toml"
        settings = self.home / saved_settings
        settings.parent.mkdir(parents=True)
        settings.write_text(
            '[theme]\nsource = "custom"\ncustom_palette = "MyPalette"\n'
            '\n[wallpaper.default]\npath = "color:#1a1a2e"\n'
        )

        state = self.state()
        config = tomllib.loads(state[".config/noctalia/config.toml"]["contents"])
        self.assertEqual(config["theme"]["source"], "wallpaper")
        self.assertNotIn("custom_palette", config["theme"])
        diff = self.chezmoi("diff")
        self.assertIn(f"+++ b/{AURA_PALETTE}", diff)
        self.assertNotIn(saved_settings, diff)

    def test_niri_requires_noctalia_before_retiring_legacy_activation(self):
        self.install_commands("niri")
        relative = f"{UNIT_DIR}/niri.service.wants/hypridle.service"
        link = self.home / relative
        link.parent.mkdir(parents=True)
        link.symlink_to("/usr/lib/systemd/user/hypridle.service")

        with self.assertRaises(subprocess.CalledProcessError) as failure:
            self.chezmoi("diff", session="niri")
        self.assertIn("Install Noctalia on the host", failure.exception.stderr)

    def test_upgrade_replaces_both_legacy_notification_selections(self):
        self.install_commands("niri", "noctalia", "start-noctalia", "hokum", "mako")
        for daemon in ("mako", "hokum"):
            with self.subTest(daemon=daemon):
                old_links = {
                    NOTIFICATIONS: f"/usr/share/dbus-1/services/{daemon}.service",
                    f"{UNIT_DIR}/niri.service.wants/{daemon}.service": (
                        f"/usr/lib/systemd/user/{daemon}.service"
                    ),
                    f"{UNIT_DIR}/graphical-session.target.wants/vicinae.service": (
                        "/usr/lib/systemd/user/vicinae.service"
                    ),
                    f"{UNIT_DIR}/niri.service.wants/awww-wallpaper.service": (
                        "../awww-wallpaper.service"
                    ),
                }
                for relative, link in old_links.items():
                    target = self.home / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.symlink_to(link)
                diff = self.chezmoi("diff", session="umbriel")
                for relative in old_links:
                    (self.home / relative).unlink()
                for relative in old_links:
                    self.assertIn(f"--- a/{relative}\n+++ /dev/null", diff)
                state = self.state()
                for legacy in ("hokum", "mako"):
                    self.assertEqual(
                        state[f"{UNIT_DIR}/{legacy}.service"]["linkname"], "/dev/null"
                    )

    def test_retirement_keeps_local_settings_and_unlisted_extensions(self):
        self.install_commands("noctalia", "start-noctalia")
        extension = ".local/share/vicinae/extensions/store.vicinae.niri"
        removed = (
            f"{UNIT_DIR}/awww-wallpaper.env",
            ".themes/.catppuccin_gtk_version",
        )
        kept = (
            ".config/themes/aura/colors.css",
            ".config/themes/catppuccin-mocha/atuin.toml",
            ".config/hokum/config.kdl",
            ".config/themes/my-theme/colors.css",
            ".config/themes/my-theme/pi.json",
            ".config/themes/my-theme/gh-dash.yml",
            ".themes/custom/style.css",
            ".local/share/vicinae/extensions/my-extension/entry",
            ".local/state/noctalia/settings.toml",
        )
        for relative in (*removed, f"{extension}/entry", *kept):
            target = self.home / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("existing user state\n")
        (self.home / ".themes/.catppuccin_gtk_version").write_text("v1.0.3")
        diff = self.chezmoi("diff")
        for relative in (*removed, extension):
            self.assertIn(f"--- a/{relative}\n+++ /dev/null", diff)
        for relative in kept:
            self.assertNotIn(relative, diff)

    def test_legacy_files_require_matching_paths_and_bytes(self):
        self.install_commands("noctalia", "start-noctalia")
        manifest = self.source / MANIFEST
        entries = [
            line.split("  ")[1]
            for line in manifest.read_text().splitlines()
            if not line.startswith("#")
        ]
        self.assertEqual(sum(p.startswith(".pi/") for p in entries), 56)
        self.assertEqual(sum(p.startswith(".config/atuin/") for p in entries), 56)
        self.assertEqual(sum(p.startswith(".config/yazi/") for p in entries), 6)
        # Exercise the production paths without vendoring the old archives.
        files = set(entries)
        self.assertTrue(
            {
                ".config/nwg-look/config",
                ".local/share/nwg-look/gsettings",
                ".config/vicinae/settings.json",
                ".local/bin/awww-random-wallpaper",
                ".config/yazi/flavors/catppuccin-mocha.yazi/preview.png",
            }
            <= files
        )
        for palette in ("aura", "catppuccin-mocha"):
            for name in (
                "colors.css",
                "fuzzel.ini",
                "hokum.kdl",
                "hyprlock.conf",
                "mako.ini",
                "vicinae.toml",
            ):
                self.assertIn(f".config/themes/{palette}/{name}", files)
        digest = hashlib.sha256(b"original\n").hexdigest()
        manifest.write_text("".join(f"{digest}  {p}\n" for p in sorted(files)))
        for relative in files:
            path = self.home / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("original\n")
        fuzzel = self.home / ".config/fuzzel/fuzzel.ini"
        fuzzel.parent.mkdir()
        fuzzel.write_text(f"include={self.home}/.config/themes/current/fuzzel.ini\n")
        personal = self.home / ".pi/agent/themes/catppuccin-custom.json"
        personal.write_text("original\n")
        for platform in ("darwin", "linux"):
            diff = self.chezmoi("diff", platform=platform)
            for relative in files:
                if platform == "linux" and relative.endswith("/hyprlock.conf"):
                    continue
                self.assertIn(f"--- a/{relative}\n+++ /dev/null", diff)
            self.assertIn("--- a/.config/fuzzel/fuzzel.ini\n+++ /dev/null", diff)
            self.assertNotIn(personal.name, diff)

        for relative in files:
            (self.home / relative).write_text("edited\n")
        fuzzel.write_text("edited\n")
        diff = self.chezmoi("diff", platform="darwin")
        for relative in files | {".config/fuzzel/fuzzel.ini"}:
            self.assertNotIn(f"--- a/{relative}\n+++ /dev/null", diff)

    def test_cleanup_script_order(self):
        self.install_commands("noctalia", "start-noctalia")
        scripts = self.source / ".chezmoiscripts"
        scripts.mkdir()
        for script in (ROOT / "home/.chezmoiscripts").glob("run_*retire*links.sh"):
            shutil.copy(script, scripts)
        diff = self.chezmoi("diff")
        before = diff.index("a/.chezmoiscripts/55_retire_gtk4_links.sh")
        config = diff.index("b/.config/noctalia/templates.toml")
        after = diff.index("a/.chezmoiscripts/65_retire_theme_links.sh")
        self.assertLess(before, config)
        self.assertLess(config, after)

    def test_redirected_palette_paths_and_directories_are_not_removed(self):
        self.install_commands("noctalia", "start-noctalia")
        root = self.home / ".config/themes"
        personal = self.directory / "personal"
        personal.mkdir()
        personal_palette = personal / "aura"
        personal_palette.mkdir()
        for file in ("env", "pi.json", "colors.css", "hyprlock.conf", "k9s.yaml"):
            (personal_palette / file).write_text("keep\n")
        digest = hashlib.sha256(b"keep\n").hexdigest()
        (self.source / MANIFEST).write_text(
            "".join(
                f"{digest}  .config/themes/{palette}/{file.name}\n"
                for palette in ("aura", "catppuccin-mocha")
                for file in personal_palette.iterdir()
            )
        )

        root.parent.mkdir(parents=True)
        root.symlink_to(personal, target_is_directory=True)
        diff = self.chezmoi("diff")
        for file in ("env", "pi.json", "colors.css", "hyprlock.conf", "k9s.yaml"):
            self.assertNotIn(f".config/themes/aura/{file}", diff)

        root.unlink()
        root.mkdir()
        (root / "aura").symlink_to(personal_palette, target_is_directory=True)
        real_palette = root / "catppuccin-mocha"
        real_palette.mkdir()
        (real_palette / "env").mkdir()
        (real_palette / "pi.json").write_text("keep\n")
        (real_palette / "colors.css").symlink_to(personal_palette / "colors.css")
        diff = self.chezmoi("diff")
        for file in ("env", "pi.json", "colors.css", "hyprlock.conf", "k9s.yaml"):
            self.assertNotIn(f".config/themes/aura/{file}", diff)
        self.assertNotIn(".config/themes/catppuccin-mocha/env", diff)
        self.assertNotIn(".config/themes/catppuccin-mocha/colors.css", diff)
        self.assertIn(
            "--- a/.config/themes/catppuccin-mocha/pi.json\n+++ /dev/null", diff
        )
        self.assertEqual((personal_palette / "env").read_text(), "keep\n")
        self.assertTrue((real_palette / "env").is_dir())

    def test_lock_files_survive_until_hypridle_has_exited(self):
        self.install_commands("niri", "noctalia", "hypridle")
        systemctl = self.bin / "systemctl"
        systemctl.write_text('#!/bin/sh\nprintf "%s\\n" "$TEST_HYPRIDLE_STATE"\n')
        systemctl.chmod(0o755)
        lock_files = (
            ".config/hypr/hypridle.conf",
            ".config/hypr/hyprlock.conf",
            ".config/hypr/scripts/lock.sh",
            ".config/themes/aura/hyprlock.conf",
        )
        for relative in lock_files:
            target = self.home / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("existing lock config\n")
        (self.home / lock_files[-1]).write_text(AURA_LOCK)

        current = self.home / ".config/themes/current"
        (self.home / ".config/hypr/hyprlock.conf").write_text(
            "source = ~/.config/themes/current/hyprlock.conf\n"
        )
        current.symlink_to(self.home / ".config/themes/aura")
        script = ROOT / "home/.chezmoiscripts/run_after_65_retire_theme_links.sh"

        def retire_links(hypridle):
            subprocess.run(  # nosec B603 - Local cleanup in temporary HOME.
                ["/bin/bash", str(script)],
                env={
                    **os.environ,
                    "HOME": str(self.home),
                    "PATH": f"{self.bin}:/usr/bin:/bin",
                    "DISTROBOX_ENTER_PATH": "",
                    "TEST_HYPRIDLE_STATE": hypridle,
                },
                check=True,
                timeout=30,
            )

        active = self.chezmoi("diff", session="niri", hypridle="active")
        for relative in lock_files:
            self.assertNotIn(relative, active)
        retire_links("active")
        self.assertTrue(current.is_symlink())
        self.assertTrue((current / "hyprlock.conf").is_file())
        self.assertIn(
            "themes/current/hyprlock.conf",
            (self.home / ".config/hypr/hyprlock.conf").read_text(),
        )

        inactive = self.chezmoi("diff", session="umbriel")
        for relative in lock_files:
            self.assertIn(f"--- a/{relative}\n+++ /dev/null", inactive)
        retire_links("inactive")
        self.assertFalse(current.is_symlink())


if __name__ == "__main__":
    unittest.main()
