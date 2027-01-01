"""Conservative eligibility checks; Stax alone removes eligible checkouts."""

import argparse
import json
import os
import shutil
import subprocess  # nosec B404 - Local Git/Stax and read-only activity probes.
import sys
import tempfile
import time
from pathlib import Path

AGE = 2 * 86400
OPERATIONS = (
    "rebase-merge",
    "rebase-apply",
    "MERGE_HEAD",
    "CHERRY_PICK_HEAD",
    "REVERT_HEAD",
    "BISECT_LOG",
    "sequencer",
)
PROBE_ERRORS = (
    OSError,
    RuntimeError,
    ValueError,
    KeyError,
    TypeError,
    subprocess.TimeoutExpired,
)


def run(*args, env=None):
    return subprocess.run(  # nosec B603 - Explicit argv, never a shell.
        args,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
        env=env,
    )


def output(*args):
    result = run(*args)
    if result.returncode:
        raise RuntimeError(
            result.stderr.strip() or f"{args[0]} exited {result.returncode}"
        )
    return result.stdout


def inventory():
    entries = []
    for block in output("git", "worktree", "list", "--porcelain", "-z").split("\0\0"):
        if block:
            entries.append(
                dict(field.partition(" ")[::2] for field in block.split("\0") if field)
            )
    return entries


def process_paths():
    """Inspect current-user process CWDs, including idle terminal shells."""
    if sys.platform == "linux":
        paths = []
        for proc in Path("/proc").iterdir():
            if not proc.name.isdigit():
                continue
            try:
                if proc.stat().st_uid != os.getuid():
                    continue
                # Zombies have no cwd. Other inaccessible processes are unknown.
                state = (proc / "stat").read_text().rsplit(")", 1)[1].split()[0]
                if state == "Z":
                    continue
                paths.append(Path(os.readlink(proc / "cwd")))
            except FileNotFoundError as error:
                if proc.exists():
                    raise RuntimeError(f"cannot inspect process {proc.name}") from error
                continue  # Process exited during the snapshot.
        return paths
    if sys.platform == "darwin":
        result = run("lsof", "-a", "-u", str(os.getuid()), "-d", "cwd", "-Fn")
        if result.returncode or result.stderr:
            raise RuntimeError(
                "lsof could not inspect current-user process directories"
            )
        paths = [
            Path(line[1:])
            for line in result.stdout.splitlines()
            if line.startswith("n/")
        ]
        if not paths:
            raise RuntimeError("lsof returned no process directories")
        return paths
    raise RuntimeError("process activity check supports Linux and macOS only")


def herdr_paths():
    paths = []
    if os.environ.get("HC_TERMINAL_ID"):
        if not shutil.which("herdr-app"):
            raise RuntimeError("Herdr desktop CLI unavailable")
        spaces = json.loads(output("herdr-app", "ls"))["spaces"]
        for space in spaces:
            if space.get("machine") is not None:
                continue
            if space.get("folder"):
                paths.append(Path(space["folder"]))
            for tab in space["tabs"]:
                for terminal in tab["terminals"]:
                    live = json.loads(output("hc", "get", terminal["terminal"]))
                    cwd = (live.get("foreground") or {}).get("cwd") or live.get("cwd")
                    if not cwd:
                        raise RuntimeError("Herdr terminal has no readable cwd")
                    paths.append(Path(cwd))
    # Outside legacy Herdr, its live shells are covered by the process probe.
    if os.environ.get("HERDR_ENV") and not os.environ.get("HC_TERMINAL_ID"):
        panes = json.loads(output("herdr", "pane", "list"))["result"]["panes"]
        for pane in panes:
            if not pane.get("cwd"):
                raise RuntimeError("legacy Herdr pane has no readable cwd")
            paths.append(Path(pane["cwd"]))
    return paths


def activity_snapshot():
    try:
        resolved = []
        for active in herdr_paths() + process_paths():
            if not active.is_absolute():
                raise RuntimeError("activity probe returned a relative directory")
            resolved.append(active.resolve())
        return resolved, None
    except PROBE_ERRORS as error:
        return None, f"activity unknown: {error}"


def activity_reason(path, snapshot=None):
    resolved, error = activity_snapshot() if snapshot is None else snapshot
    if error:
        return error
    for active in resolved:
        if active.is_relative_to(path):
            return "open in Herdr or used by a running process"
    return None


def parents():
    oids = output(
        "git", "for-each-ref", "--format=%(objectname)", "refs/branch-metadata/"
    ).splitlines()
    if not oids:
        return set()
    proc = subprocess.run(  # nosec B603 - Explicit argv, never a shell.
        ("git", "cat-file", "--batch"),
        input=("\n".join(oids) + "\n").encode(),
        capture_output=True,
        timeout=30,
        check=False,
    )
    if proc.returncode:
        raise RuntimeError(
            proc.stderr.decode(errors="replace").strip()
            or f"git exited {proc.returncode}"
        )
    result = set()
    data = proc.stdout
    pos = 0
    for _ in oids:
        nl = data.index(b"\n", pos)
        header = data[pos:nl].decode()
        if header.endswith(" missing"):
            raise RuntimeError(f"missing metadata object: {header}")
        size = int(header.rsplit(" ", 1)[1])
        body = data[nl + 1 : nl + 1 + size]
        pos = nl + 1 + size + 1
        metadata = json.loads(body)
        result.add(metadata["parentBranchName"])
    return result


def integration_reason(head, trunk, common):
    trunk_ref = f"refs/heads/{trunk}"
    integrated = run("git", "merge-base", "--is-ancestor", head, trunk_ref)
    if integrated.returncode == 0:
        return None
    if integrated.returncode != 1:
        return "integration unknown"
    base = run("git", "merge-base", trunk_ref, head)
    if base.returncode == 1:
        return "not integrated into trunk"
    if base.returncode:
        return "integration unknown"
    merge_base = base.stdout.strip()
    tree = run("git", "rev-parse", f"{head}^{{tree}}")
    if tree.returncode:
        return "integration unknown"
    alt_dirs = [str(common / "objects")]
    for var in ("GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
        existing = os.environ.get(var)
        if existing:
            alt_dirs.append(existing)
    # Write the synthetic squash commit to a temporary object directory so
    # preview and eligibility checks never mutate the repository's object store.
    with tempfile.TemporaryDirectory(prefix="git-prune-obj-") as objdir:
        env = {
            **os.environ,
            "GIT_OBJECT_DIRECTORY": objdir,
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": os.pathsep.join(alt_dirs),
        }
        synthetic = run(
            "git",
            "commit-tree",
            tree.stdout.strip(),
            "-p",
            merge_base,
            "-m",
            "_",
            env=env,
        )
        if synthetic.returncode:
            return "integration unknown"
        cherry = run(
            "git",
            "cherry",
            trunk_ref,
            synthetic.stdout.strip(),
            env=env,
        )
    if cherry.returncode:
        return "integration unknown"
    if cherry.stdout.strip().startswith("-"):
        return None
    return "not integrated into trunk (unmerged changes or conflict-resolved squash)"


def reason(
    entry,
    primary,
    current,
    trunk,
    *,
    parent_branches=None,
    common=None,
    get_activity=None,
):
    path = Path(entry["worktree"]).resolve()
    if "bare" in entry or path == primary:
        return "primary checkout"
    if path == current:
        return "current checkout"
    if "locked" in entry:
        return "locked"
    if not path.is_dir() or "prunable" in entry:
        return "missing checkout (handled by bookkeeping prune)"
    branch = entry.get("branch", "").removeprefix("refs/heads/")
    if not branch or branch == trunk:
        return "detached or trunk checkout"
    try:
        admin = Path(
            output("git", "-C", str(path), "rev-parse", "--absolute-git-dir").strip()
        )
        if any((admin / marker).exists() for marker in OPERATIONS):
            return "Git operation in progress"
        if output(
            "git", "-C", str(path), "status", "--porcelain", "--untracked-files=all"
        ):
            return "uncommitted changes"
        tracked_parents = parents() if parent_branches is None else parent_branches
        if branch in tracked_parents:
            return "has tracked children"
        # Conservative age proxy: creation/admin pointers and most recent checkout
        # or branch reflog writes. No new tracking database or hooks are needed.
        stamps = [path / ".git", admin / "gitdir"]
        if common is None:
            common = Path(
                output(
                    "git", "rev-parse", "--path-format=absolute", "--git-common-dir"
                ).strip()
            )
        stamps += [
            p
            for p in (admin / "logs/HEAD", common / "logs/refs/heads" / branch)
            if p.exists()
        ]
        if time.time() - max(p.stat().st_mtime for p in stamps) < AGE:
            return "younger than two days or recently used by Git"
        not_integrated = integration_reason(entry["HEAD"], trunk, common)
        if not_integrated:
            return not_integrated
        snapshot = get_activity() if get_activity is not None else None
        return activity_reason(path, snapshot=snapshot)
    except PROBE_ERRORS as error:
        return f"state unknown: {error}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary", required=True, type=Path)
    parser.add_argument("--trunk", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    primary = args.primary.resolve()
    current = Path(output("git", "rev-parse", "--show-toplevel").strip()).resolve()
    common = Path(
        output("git", "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    )
    try:
        parent_branches = parents()
    except PROBE_ERRORS:
        parent_branches = None
    cached_activity = []

    def preview_activity():
        if not cached_activity:
            cached_activity.append(activity_snapshot())
        return cached_activity[0]

    candidates = []
    kept = []
    for entry in inventory():
        why = reason(
            entry,
            primary,
            current,
            args.trunk,
            parent_branches=parent_branches,
            common=common,
            get_activity=preview_activity,
        )
        label = entry.get("branch", entry["worktree"]).removeprefix("refs/heads/")
        if why:
            kept.append(f"  - {label}: {why}")
        else:
            candidates.append(entry)
    if kept:
        print("\nKeeping\n" + "\n".join(kept))
    if candidates:
        print("\n" + ("Removing" if args.apply else "Would remove"))
        for entry in candidates:
            label = entry.get("branch", entry["worktree"]).removeprefix("refs/heads/")
            print(
                f"  - {label}: merged into {args.trunk}; passes age and activity checks"
            )
        if not args.apply:
            print("\nSave any needed ignored files before removing these checkouts.")
    else:
        print("\nNo checkouts eligible for removal.")
    if not args.apply:
        return
    for candidate in candidates:
        fresh = next(
            (e for e in inventory() if e["worktree"] == candidate["worktree"]), None
        )
        if (
            not fresh
            or fresh.get("HEAD") != candidate.get("HEAD")
            or fresh.get("branch") != candidate.get("branch")
        ):
            print(f"Keeping {candidate['worktree']}: checkout changed since preview")
            continue
        why = reason(fresh, primary, current, args.trunk, common=common)
        if why:
            print(f"Keeping {fresh['worktree']}: {why}")
            continue
        # Non-interactive stdin ensures a newly dirty checkout cannot be confirmed.
        result = run(
            "stax", "worktree", "remove", str(Path(fresh["worktree"]).resolve())
        )
        print(result.stdout, end="")
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or "Stax removal failed")


if __name__ == "__main__":
    try:
        main()
    except PROBE_ERRORS as error:
        print(f"git_prune: {error}", file=sys.stderr)
        sys.exit(1)
