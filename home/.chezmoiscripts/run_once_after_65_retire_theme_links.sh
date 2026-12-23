#!/usr/bin/env bash

set -eufo pipefail

# Only unlink pointers made by theme-set. Other links and real files belong to
# the user, even if they have the same name.
themes="${HOME}/.config/themes"
current="${themes}/current"

unlink_if_legacy() {
	local path="$1" target="$2"
	if [[ -L ${path} && $(readlink "${path}") == "${target}" ]]; then
		rm "${path}"
	fi
}

unlink_if_legacy "${HOME}/.config/atuin/themes/current.toml" "${current}/atuin.toml"
unlink_if_legacy "${HOME}/.config/monstar/themes/current" "${current}/monstar.conf"
unlink_if_legacy "${HOME}/.config/television/themes/current.toml" "${current}/television.toml"
unlink_if_legacy "${HOME}/.config/tuicr/themes/current.toml" "${current}/tuicr.toml"
unlink_if_legacy "${HOME}/.config/helix/themes/current.toml" "${current}/helix.toml"
unlink_if_legacy "${HOME}/.config/yazi/flavors/current.yazi/flavor.toml" "${current}/yazi.toml"
unlink_if_legacy "${HOME}/.config/zellij/themes/current.kdl" "${current}/zellij.kdl"
unlink_if_legacy "${current}" "${themes}/aura"
unlink_if_legacy "${current}" "${themes}/catppuccin-mocha"

# vi: ft=bash
