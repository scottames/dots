#!/usr/bin/env bash

set -euo pipefail
unset BASH_ENV ENV

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
tmpdir="$(mktemp -d)"
trap 'rm -rf "${tmpdir}"' EXIT
export HOME="${tmpdir}/home"
mkdir -p "${tmpdir}/bin"
cat >"${tmpdir}/bin/systemctl" <<'EOF'
#!/bin/sh
printf '%s\n' "$TEST_HYPRIDLE_STATE"
EOF
chmod +x "${tmpdir}/bin/systemctl"
export PATH="${tmpdir}/bin:${PATH}"
export TEST_HYPRIDLE_STATE=inactive
current="${HOME}/.config/themes/current"
mkdir -p "${HOME}/.config/themes/aura" "${HOME}/.config/atuin/themes" \
	"${HOME}/.config/monstar/themes" "${HOME}/.config/herdr-app/themes"
ln -s "${HOME}/.config/themes/aura" "${current}"
ln -s "${current}/atuin.toml" "${HOME}/.config/atuin/themes/current.toml"
ln -s "${HOME}/.config/themes/custom/monstar.conf" "${HOME}/.config/monstar/themes/current"
ln -s noctalia.json "${HOME}/.config/herdr-app/themes/current.json"

bash "${repo_root}/home/.chezmoiscripts/run_always_after_65_retire_theme_links.sh"
[[ ! -e ${current} && ! -L ${current} ]]
[[ ! -e ${HOME}/.config/atuin/themes/current.toml ]]
[[ -L ${HOME}/.config/monstar/themes/current ]]
[[ $(readlink "${HOME}/.config/herdr-app/themes/current.json") == noctalia.json ]]

# A user-owned directory at the old pointer path must never be removed.
mkdir -p "${current}"
printf 'keep\n' >"${current}/personal"
bash "${repo_root}/home/.chezmoiscripts/run_always_after_65_retire_theme_links.sh"
[[ $(cat "${current}/personal") == keep ]]

printf 'PASS: only known legacy links retired\n'
