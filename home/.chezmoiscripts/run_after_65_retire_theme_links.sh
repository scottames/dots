#!/usr/bin/env bash

set -eufo pipefail

# Only unlink pointers made by theme-set. Other links and real files belong to
# the user, even if they have the same name.
themes="${HOME}/.config/themes"
current="${themes}/current"

unlink_if_legacy() {
	local path="$1" target="$2"
	local parent="${path%/*}"
	while [[ ${parent} != "${HOME}" ]]; do
		[[ -d ${parent} && ! -L ${parent} ]] || return 0
		parent="${parent%/*}"
	done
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
unlink_if_legacy "${HOME}/.config/hokum/themes/current.kdl" "${current}/hokum.kdl"
unlink_if_legacy "${HOME}/.local/share/vicinae/themes/current.toml" "${current}/vicinae.toml"
unlink_if_legacy "${HOME}/.pi/agent/themes/current.json" "${current}/pi.json"
unlink_if_legacy "${HOME}/.config/k9s/skins/current.yaml" "${current}/k9s.yaml"

[[ ! -L ${HOME}/.config && ! -L ${themes} && -L ${current} ]] || exit 0
target="$(readlink "${current}")"
case "${target}" in
"${themes}/aura" | "${themes}/catppuccin-mocha") ;;
*) exit 0 ;;
esac

# Hyprlock still includes themes/current/hyprlock.conf on upgrades where the
# old idle daemon is running. Retry while the legacy pointer remains.
retire_lock=true
if [[ $(uname -s) == Linux ]]; then
	if [[ -n ${DISTROBOX_ENTER_PATH:-} ]]; then
		idle_status="$(distrobox-host-exec sh -c 'systemctl --user is-active hypridle.service 2>/dev/null || true')"
	else
		idle_status="$(systemctl --user is-active hypridle.service 2>/dev/null || true)"
	fi
	case "${idle_status}" in
	inactive | failed | unknown) ;;
	*) retire_lock=false ;;
	esac
fi
if [[ ${retire_lock} == true ]]; then
	unlink_if_legacy "${current}" "${target}"
fi

# vi: ft=bash
