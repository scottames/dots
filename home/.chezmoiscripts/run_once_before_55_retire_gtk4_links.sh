#!/usr/bin/env bash

set -eufo pipefail

# Detach legacy set-gtk-4.0-theme.sh links before Noctalia can write through them.
gtk="${HOME}/.config/gtk-4.0"
[[ -d ${gtk} && ! -L ${HOME}/.config && ! -L ${gtk} ]] || exit 0

for file in assets gtk.css gtk-dark.css; do
	path="${gtk}/${file}"
	[[ -L ${path} ]] || continue
	target="$(readlink "${path}")"
	for variant in Frappe Macchiato Mocha Latte; do
		mode=Dark
		if [[ ${variant} == Latte ]]; then
			mode=Light
		fi
		for accent in Blue Flamingo Green Lavender Maroon Mauve Peach Pink Red Rosewater Sapphire Sky Teal Yellow; do
			theme="Catppuccin-${variant}-Standard-${accent}-${mode}"
			if [[ ${target} == "${HOME}/.themes/${theme}/gtk-4.0/${file}" ]]; then
				rm "${path}"
				break 2
			fi
		done
	done
done
