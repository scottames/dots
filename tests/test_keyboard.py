"""High-signal cross-file invariants for keyboard and WM configs."""

import ast
import json
import os
import re
import shutil
import subprocess  # nosec B404 - Local chezmoi with isolated temporary fixtures.
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
KARABINER = "private_dot_config/private_karabiner/private_karabiner.json"
OMNIWM = "private_dot_config/omniwm/private_settings.luau"
XREMAP = "private_dot_config/xremap/keyboard.json"
NIRI_BINDS = "private_dot_config/niri/binds.kdl"
CHEZMOI = shutil.which("chezmoi")

_MOD_MAP = {
    "left_control": "Control",
    "right_control": "Control",
    "control": "Control",
    "left_option": "Option",
    "right_option": "Option",
    "option": "Option",
    "left_shift": "Shift",
    "right_shift": "Shift",
    "shift": "Shift",
    "left_command": "Command",
    "right_command": "Command",
    "command": "Command",
}
_MOD_ORDER = ["Control", "Option", "Shift", "Command"]
_LUAU_TOKEN_RE = re.compile(
    r"""
    (?P<ws>\s+)
    | (?P<bcomment>--\[\[[\s\S]*?\]\])
    | (?P<lcomment>--[^\n]*)
    | (?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
    | (?P<number>-?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)
    | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
    | (?P<punct>[{}\[\]=,:;])
    """,
    re.VERBOSE,
)


def parse_luau_settings(source: str) -> dict[str, Any]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(source):
        match = _LUAU_TOKEN_RE.match(source, pos)
        if match is None or match.lastgroup is None:
            raise ValueError(
                f"Unexpected Luau syntax at offset {pos}: {source[pos : pos + 20]!r}"
            )
        if match.lastgroup not in {"ws", "bcomment", "lcomment"}:
            tokens.append((match.lastgroup, match.group(0)))
        pos = match.end()

    idx = 0

    def peek(offset: int = 0) -> tuple[str, str] | None:
        return tokens[idx + offset] if idx + offset < len(tokens) else None

    def take(kind: str | None = None, val: str | None = None) -> tuple[str, str]:
        nonlocal idx
        tok = peek()
        if tok is None:
            raise ValueError("Unexpected end of Luau input")
        if (kind is not None and tok[0] != kind) or (val is not None and tok[1] != val):
            raise ValueError(f"Expected {(kind, val)!r}, got {tok!r}")
        idx += 1
        return tok

    def parse_value() -> Any:
        tok = peek()
        if tok is None:
            raise ValueError("Unexpected end of Luau value")
        kind, val = tok
        if tok == ("punct", "{"):
            return parse_table()
        if kind == "string":
            take("string")
            return ast.literal_eval(val)
        if kind == "number":
            take("number")
            return float(val) if ("." in val or "e" in val.lower()) else int(val)
        if tok == ("ident", "true"):
            take("ident")
            return True
        if tok == ("ident", "false"):
            take("ident")
            return False
        raise ValueError(f"Unsupported Luau literal value: {tok!r}")

    def parse_table() -> dict[str, Any] | list[Any]:
        take("punct", "{")
        items_list: list[Any] = []
        items_dict: dict[str, Any] = {}
        mode: str | None = None
        while peek() != ("punct", "}"):
            if peek() == ("punct", "["):
                entry_mode = "dict"
                take("punct", "[")
                key = parse_value()
                take("punct", "]")
                take("punct", "=")
                val = parse_value()
            elif (
                (nxt := peek()) is not None
                and nxt[0] == "ident"
                and peek(1) == ("punct", "=")
            ):
                entry_mode = "dict"
                _, key = take("ident")
                take("punct", "=")
                val = parse_value()
            else:
                entry_mode = "list"
                key = None
                val = parse_value()
            if mode is None:
                mode = entry_mode
            elif mode != entry_mode:
                raise ValueError("Mixed list and record entries in Luau table")
            if mode == "dict":
                if not isinstance(key, str):
                    raise ValueError(f"Expected string table key, got {key!r}")
                if key in items_dict:
                    raise ValueError(f"Duplicate key {key!r} in Luau table")
                items_dict[key] = val
            else:
                items_list.append(val)
            if peek() in {("punct", ","), ("punct", ";")}:
                take()
        take("punct", "}")
        return items_list if mode == "list" else items_dict

    if peek() == ("ident", "local"):
        take("ident", "local")
        _, name = take("ident")
        if peek() == ("punct", ":"):
            take("punct", ":")
            take("ident")
        take("punct", "=")
        result = parse_table()
        take("ident", "return")
        _, returned = take("ident")
        if returned != name:
            raise ValueError(f"Expected return {name}, got return {returned}")
    else:
        take("ident", "return")
        result = parse_table()

    if peek() is not None or not isinstance(result, dict):
        raise ValueError("settings.luau must return a single top-level table")
    return result


class KeyboardConfigTests(unittest.TestCase):
    def setUp(self):
        self.karabiner = json.loads((ROOT / "home" / KARABINER).read_text())
        self.omniwm = parse_luau_settings((ROOT / "home" / OMNIWM).read_text())

    def test_omniwm_settings_valid_and_unique(self):
        hotkeys = self.omniwm["hotkeys"]
        ids = [entry["id"] for entry in hotkeys]
        self.assertEqual(
            len(ids), len(set(ids)), "Duplicate OmniWM hotkey IDs reject settings.luau"
        )
        assigned = [
            entry["binding"]
            for entry in hotkeys
            if entry["binding"] not in {"Unassigned", "Default"}
        ]
        self.assertEqual(
            len(assigned),
            len(set(assigned)),
            "Duplicate OmniWM hotkey chords shadow each other",
        )
        workspaces = self.omniwm.get("workspaces", [])
        self.assertEqual(len(workspaces), len({ws["id"] for ws in workspaces}))
        self.assertEqual(len(workspaces), len({ws["name"] for ws in workspaces}))

    def test_karabiner_valid_safe_and_no_duplicate_inputs(self):
        selected = [p for p in self.karabiner["profiles"] if p.get("selected")]
        self.assertEqual(len(selected), 1)

        def check_safe(node: Any) -> None:
            if isinstance(node, dict):
                self.assertFalse(
                    {"eval_js", "shell_command", "send_user_command"} & node.keys()
                )
                for child in node.values():
                    check_safe(child)
            elif isinstance(node, list):
                for child in node:
                    check_safe(child)

        check_safe(self.karabiner)

        seen: set[tuple[str, str | None, tuple[str, ...]]] = set()
        for rule in selected[0]["complex_modifications"]["rules"]:
            for manipulator in rule["manipulators"]:
                identity = (
                    json.dumps(manipulator.get("conditions", []), sort_keys=True),
                    manipulator["from"].get("key_code")
                    or manipulator["from"].get("pointing_button"),
                    tuple(
                        sorted(
                            manipulator["from"]
                            .get("modifiers", {})
                            .get("mandatory", [])
                        )
                    ),
                )
                self.assertNotIn(
                    identity,
                    seen,
                    f"Duplicate Karabiner input in rule {rule['description']!r}",
                )
                seen.add(identity)

    def test_karabiner_private_fkeys_match_omniwm_hotkeys(self):
        selected = next(p for p in self.karabiner["profiles"] if p.get("selected"))
        karabiner_fkeys: set[str] = set()
        for rule in selected["complex_modifications"]["rules"]:
            for manipulator in rule["manipulators"]:
                for action in manipulator.get("to", []):
                    key_code = action.get("key_code", "")
                    if re.fullmatch(r"f(1[3-9]|20)", key_code):
                        mods = sorted(
                            {_MOD_MAP[m] for m in action.get("modifiers", [])},
                            key=_MOD_ORDER.index,
                        )
                        prefix = "Hyper" if mods == _MOD_ORDER else "+".join(mods)
                        karabiner_fkeys.add(f"{prefix}+{key_code.upper()}")

        omniwm_fkeys = {
            entry["binding"]
            for entry in self.omniwm["hotkeys"]
            if re.search(r"\+F(1[3-9]|20)$", entry["binding"])
        }
        self.assertEqual(karabiner_fkeys, omniwm_fkeys)

    def test_linux_xremap_outputs_exist_in_niri(self):
        xremap = json.loads((ROOT / "home" / XREMAP).read_text())
        niri_binds = set(
            re.findall(
                r"^\s*(\S+) \{ [^{}]+; \}",
                (ROOT / "home" / NIRI_BINDS).read_text(),
                re.M,
            )
        )
        for keymap in xremap["keymap"]:
            for dst in keymap["remap"].values():
                parts = dst.split("-")
                mods = set(parts[:-1]) - {"Super"}
                prefix = "Mod" + "".join(
                    f"+{m}" for m in ("Shift", "Ctrl") if m in mods
                )
                key = "Period" if parts[-1] == "Dot" else parts[-1]
                self.assertIn(f"{prefix}+{key}", niri_binds)

    @unittest.skipUnless(CHEZMOI, "requires chezmoi")
    def test_chezmoi_platform_scope_and_permissions(self):
        for platform in ("darwin", "linux"):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory(
                prefix="keyboard-"
            ) as tmp:
                directory = Path(tmp)
                source = directory / "source"
                home = directory / "home"
                bin_dir = directory / "bin"
                home.mkdir()
                bin_dir.mkdir()
                for command in ("niri", "noctalia"):
                    (bin_dir / command).symlink_to("/bin/true")
                for relative in (
                    KARABINER,
                    OMNIWM,
                    XREMAP,
                    ".chezmoitemplates/host-has-command",
                ):
                    target = source / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / "home" / relative, target)
                ignore = (ROOT / "home/.chezmoiignore").read_text()
                (source / ".chezmoiignore").write_text(
                    '{{- $_ := set .chezmoi "os" "' + platform + '" -}}\n' + ignore
                )
                cfg = directory / "chezmoi.json"
                cfg.write_text(
                    json.dumps(
                        {
                            "data": {
                                "desktop": {"session": "niri"},
                                "host": {"os_variant": platform},
                            }
                        }
                    )
                )
                out = subprocess.run(  # nosec B603 - Local chezmoi with temporary fixtures.
                    [
                        CHEZMOI,
                        "--config",
                        str(cfg),
                        "--source",
                        str(source),
                        "--destination",
                        str(home),
                        "--cache",
                        str(directory / "cache"),
                        "--persistent-state",
                        str(directory / "state"),
                        "--no-pager",
                        "dump",
                        "--format=json",
                    ],
                    env={
                        **os.environ,
                        "DISTROBOX_ENTER_PATH": "",
                        "PATH": str(bin_dir),
                    },
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=30,
                ).stdout
                state = json.loads(out)
                if platform == "darwin":
                    self.assertEqual(state[".config/karabiner"]["perm"], 0o700)
                    self.assertEqual(
                        state[".config/karabiner/karabiner.json"]["perm"], 0o600
                    )
                    self.assertEqual(
                        state[".config/omniwm/settings.luau"]["perm"], 0o600
                    )
                    self.assertNotIn(".config/xremap/keyboard.json", state)
                else:
                    self.assertIn(".config/xremap/keyboard.json", state)
                    self.assertFalse(
                        any(
                            p.startswith((".config/karabiner", ".config/omniwm"))
                            for p in state
                        )
                    )


if __name__ == "__main__":
    unittest.main()
