#!/usr/bin/env zsh

set -e
source "${0:A:h:h:h}/home/private_dot_zsh/private_functions.zsh"

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT
export HOME="$tmpdir"
print_err() { :; }
print_warn() { :; }
print_info() { :; }
mise() { touch "$HOME/trusted"; }

git init -q "$tmpdir/normal/main"
git -C "$tmpdir/normal/main" remote add origin "$tmpdir/source"
touch "$tmpdir/normal/main/mise.toml"
git init -q --bare "$tmpdir/bare/.bare"
git -C "$tmpdir/bare/.bare" remote add origin "$tmpdir/source"

# A conflicting clone must never trust local tools or replace Git metadata.
git_clone_for_worktrees "$tmpdir/other" "$tmpdir/normal" && exit 1
git_clone_for_worktrees --bare "$tmpdir/other" "$tmpdir/bare" && exit 1
git_clone_for_worktrees --bare "$tmpdir/source" "$tmpdir/normal" && exit 1
git_clone_for_worktrees "$tmpdir/source" "$tmpdir/bare" && exit 1
[[ ! -e "$tmpdir/trusted" && ! -e "$tmpdir/bare/.git" ]]
git_clone_for_worktrees "$tmpdir/source" "$tmpdir/normal"
[[ -f "$tmpdir/trusted" ]]
