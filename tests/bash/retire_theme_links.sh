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
unset DISTROBOX_ENTER_PATH
export TEST_HYPRIDLE_STATE=inactive
current="${HOME}/.config/themes/current"
mkdir -p "${HOME}/.config/themes/aura" "${HOME}/.config/atuin/themes" \
	"${HOME}/.config/monstar/themes" "${HOME}/.config/herdr-app/themes"
ln -s "${HOME}/.config/themes/aura" "${current}"
ln -s "${current}/atuin.toml" "${HOME}/.config/atuin/themes/current.toml"
ln -s "${HOME}/.config/themes/custom/monstar.conf" "${HOME}/.config/monstar/themes/current"
ln -s noctalia.json "${HOME}/.config/herdr-app/themes/current.json"

hokum="${HOME}/.config/hokum/themes/current.kdl"
vicinae="${HOME}/.local/share/vicinae/themes/current.toml"
mkdir -p "${hokum%/*}" "${vicinae%/*}" "${tmpdir}/personal"
ln -s "${current}/hokum.kdl" "${hokum}"
ln -s "${current}/vicinae.toml" "${vicinae}"
ln -s "${tmpdir}/personal" "${HOME}/.config/helix"
mkdir "${tmpdir}/personal/themes"
ln -s "${current}/helix.toml" "${tmpdir}/personal/themes/current.toml"

if [[ $(uname -s) == Linux ]]; then
	TEST_HYPRIDLE_STATE=active bash "${repo_root}/home/.chezmoiscripts/run_after_65_retire_theme_links.sh"
	[[ -L ${current} ]]
fi
bash "${repo_root}/home/.chezmoiscripts/run_after_65_retire_theme_links.sh"
[[ ! -L ${hokum} && ! -L ${vicinae} ]]
[[ -L ${tmpdir}/personal/themes/current.toml ]]
[[ ! -e ${current} && ! -L ${current} ]]
[[ ! -L ${HOME}/.config/atuin/themes/current.toml ]]
[[ -L ${HOME}/.config/monstar/themes/current ]]
[[ $(readlink "${HOME}/.config/herdr-app/themes/current.json") == noctalia.json ]]

# A user-owned directory at the old pointer path must never be removed.
mkdir -p "${current}"
ln -s "${current}/custom.kdl" "${hokum}"
printf 'keep\n' >"${vicinae}"
printf 'keep\n' >"${current}/personal"
bash "${repo_root}/home/.chezmoiscripts/run_after_65_retire_theme_links.sh"
[[ $(cat "${current}/personal") == keep ]]
[[ -L ${hokum} && $(cat "${vicinae}") == keep ]]

gtk="${HOME}/.config/gtk-4.0"
legacy="${HOME}/.themes/Catppuccin-Mocha-Standard-Mauve-Dark/gtk-4.0"
cleanup="${repo_root}/home/.chezmoiscripts/run_once_before_55_retire_gtk4_links.sh"
mkdir -p "${gtk}" "${legacy}/assets"
printf 'keep\n' >"${legacy}/gtk.css"
for file in assets gtk.css gtk-dark.css; do
	ln -s "${legacy}/${file}" "${gtk}/${file}"
done
bash "${cleanup}"
[[ ! -L ${gtk}/assets && ! -L ${gtk}/gtk.css && ! -L ${gtk}/gtk-dark.css ]]
[[ -d ${legacy}/assets && $(cat "${legacy}/gtk.css") == keep ]]

ln -s "${HOME}/.themes/Catppuccin-Custom/gtk-4.0/assets" "${gtk}/assets"
ln -s "${legacy}/gtk-dark.css" "${gtk}/gtk.css"
printf 'keep\n' >"${gtk}/gtk-dark.css"
bash "${cleanup}"
[[ -L ${gtk}/assets && -L ${gtk}/gtk.css && $(cat "${gtk}/gtk-dark.css") == keep ]]
mv "${gtk}" "${tmpdir}/gtk"
ln -s "${tmpdir}/personal" "${gtk}"
ln -s "${legacy}/gtk.css" "${gtk}/gtk.css"
bash "${cleanup}"
[[ -L ${tmpdir}/personal/gtk.css ]]

printf 'PASS: only known legacy links retired\n'
