#!/usr/bin/env bash

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
hooks="${repo_root}/home/private_dot_config/git/hooks"
tmpdir="$(mktemp -d)"
trap 'rm -rf "${tmpdir}"' EXIT
export HOME="${tmpdir}" GIT_CONFIG_GLOBAL=/dev/null

git init -q -b main "${tmpdir}/main"
cd "${tmpdir}/main"
git config user.name 'Test User'
git config user.email test@example.com
git commit -q --allow-empty -m init
git worktree add -q -b feature "${tmpdir}/feature"

# Both checkouts must run the shared hooks and propagate their exit status.
cat >.git/hooks/pre-commit <<'EOF'
#!/usr/bin/env bash
exit 42
EOF
cat >.git/hooks/commit-msg <<'EOF'
#!/usr/bin/env bash
[[ $# == 1 && $(cat "$1") == "test message" ]] || exit 1
exit 43
EOF
chmod +x .git/hooks/pre-commit .git/hooks/commit-msg

for checkout in main feature; do
	cd "${tmpdir}/${checkout}"
	echo change >change.txt
	git add change.txt
	echo "test message" >message
	status=0
	bash "${hooks}/executable_pre-commit" || status=$?
	[[ ${status} == 42 ]]
	bash "${hooks}/executable_commit-msg" "${PWD}/message" || status=$?
	[[ ${status} == 43 ]]
done
