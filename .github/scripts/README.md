# GitHub Workflow Scripts

## Renovate release notes

The [workflow](../workflows/pr_renovate_release_notes.yaml) splits release
notes across comments to avoid GitHub's PR description limit. Rerun it to
repair a partial update.

- Run only base-branch code for same-repository Renovate PRs.
- Use `GITHUB_TOKEN` for release reads and the repository-scoped App token
  for writes. Only edit or delete marked comments from managed bot accounts.

Run the tests from the repository root:

```bash
bun test ./.github/scripts/renovate-release-notes-*.test.js
```
