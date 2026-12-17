#!/usr/bin/env bash
# Sync nix/mise.nix to the mise version pinned for lock generation.
#
# Usage: scripts/sync-mise-nix.sh [VERSION]
#   With no VERSION, read the Renovate-managed pin from pr_mise_lock.yaml.
#   With VERSION, also write it to that pin so local and CI mise stay aligned.

set -euo pipefail

red='\033[0;31m'
magenta='\033[0;35m'
clear='\033[0m'
info() { printf "${magenta}%s${clear}\n" "${@}"; }
err() {
	printf "${red}%s${clear}\n" "${@}" >&2
	exit 1
}

root="$(git -C "$(dirname "${0}")" rev-parse --show-toplevel)"
workflow="${root}/.github/workflows/pr_mise_lock.yaml"
nix_file="${root}/nix/mise.nix"

if [[ $# -gt 0 ]]; then
	version="${1#v}"
else
	version="$(grep -A1 'depName=jdx/mise' "${workflow}" | sed -n 's/^ *version: *//p')"
fi
[[ ${version} =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || err "invalid mise version: '${version}'"

asset="mise-v${version}-macos-arm64.tar.gz"
sha256="$(curl -fsSL "https://github.com/jdx/mise/releases/download/v${version}/SHASUMS256.txt" |
	awk -v a="./${asset}" '$2 == a { print $1 }')"
[[ ${sha256} =~ ^[0-9a-f]{64}$ ]] || err "no sha256 for ${asset} in release v${version}"

V="${version}" perl -0pi -e 's/(depName=jdx\/mise\n\s*version: )\S+/${1}$ENV{V}/' "${workflow}"

V="${version}" S="${sha256}" perl -pi -e '
  s/^(\s*version = ")[^"]+/${1}$ENV{V}/;
  s/^(\s*sha256 = ")[^"]+/${1}$ENV{S}/;
' "${nix_file}"
info "nix/mise.nix -> ${version} (${sha256})"
