#!/usr/bin/env fish

set -l root (path resolve (path dirname (status filename))/../..)
source "$root/home/private_dot_config/fish/custom_functions.d/git_clone_for_worktrees.fish"
or exit 1

set -l tmpdir (mktemp -d)
or exit 1
function cleanup --on-event fish_exit --inherit-variable tmpdir
    rm -rf "$tmpdir"
end
set -gx HOME "$tmpdir"
function printf_err
    return 0
end
function printf_warn
    return 0
end
function printf_info
    return 0
end
function mise
    touch "$HOME/trusted"
end

git init -q "$tmpdir/normal/main"; or exit 1
git -C "$tmpdir/normal/main" remote add origin "$tmpdir/source"; or exit 1
touch "$tmpdir/normal/main/mise.toml"
git init -q --bare "$tmpdir/bare/.bare"; or exit 1
git -C "$tmpdir/bare/.bare" remote add origin "$tmpdir/source"; or exit 1

# A conflicting clone must never trust local tools or replace Git metadata.
git_clone_for_worktrees "$tmpdir/other" "$tmpdir/normal"; and exit 1
git_clone_for_worktrees --bare "$tmpdir/other" "$tmpdir/bare"; and exit 1
git_clone_for_worktrees --bare "$tmpdir/source" "$tmpdir/normal"; and exit 1
git_clone_for_worktrees "$tmpdir/source" "$tmpdir/bare"; and exit 1
test ! -e "$tmpdir/trusted"; or exit 1
test ! -e "$tmpdir/bare/.git"; or exit 1
git_clone_for_worktrees "$tmpdir/source" "$tmpdir/normal"; or exit 1
test -f "$tmpdir/trusted"
