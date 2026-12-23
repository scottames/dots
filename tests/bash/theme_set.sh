#!/usr/bin/env bash

set -euo pipefail

# Keep shell startup files from replacing the stub PATH in child Bash processes.
unset BASH_ENV ENV

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
script="${repo_root}/home/dot_local/bin/executable_theme-set"
tmpdir="$(mktemp -d)"
trap 'rm -rf "${tmpdir}"' EXIT

export HOME="${tmpdir}/home"
mkdir -p "${HOME}/.config/themes/aura" "${HOME}/.config/themes/catppuccin-mocha" "${tmpdir}/bin"
export PATH="${tmpdir}/bin:${PATH}"

# Never send signals or reload the real desktop from this test.
printf '#!/bin/sh\nexit 0\n' >"${tmpdir}/bin/pkill"
chmod +x "${tmpdir}/bin/pkill"

printf '# Aura\n' >"${HOME}/.config/themes/aura/atuin.toml"
printf '# Catppuccin Mocha\n' >"${HOME}/.config/themes/catppuccin-mocha/atuin.toml"
target="${HOME}/.config/atuin/themes/current.toml"
herdr_theme="${HOME}/.config/herdr-app/themes/current.json"
mkdir -p "$(dirname "${herdr_theme}")"
ln -s noctalia.json "${herdr_theme}"

[[ $(bash "${script}" --list) == $'aura\ncatppuccin-mocha' ]]
bash "${script}" >"${tmpdir}/help"
grep -F 'usage: theme-set' "${tmpdir}/help" >/dev/null
[[ ! -e ${HOME}/.config/themes/current ]]

bash "${script}" aura >/dev/null
[[ -L ${target} ]]
[[ $(readlink "${target}") == "${HOME}/.config/themes/current/atuin.toml" ]]
cmp "${target}" "${HOME}/.config/themes/aura/atuin.toml"

bash "${script}" catppuccin-mocha >/dev/null
cmp "${target}" "${HOME}/.config/themes/catppuccin-mocha/atuin.toml"
[[ $(readlink "${herdr_theme}") == "noctalia.json" ]]

# Preserve the existing missing-fragment behavior for older theme directories.
mkdir -p "${HOME}/.config/themes/without-app"
bash "${script}" without-app >/dev/null
[[ -L ${target} ]]

printf 'PASS: legacy palette switching, Noctalia link ownership, and missing fragment\n'
