# Mise locks

- Commit `mise.lock` and `.mise/locks/` together. The lockfile includes
  digests of the generated files. Let mise write them and skip formatting.
- Use `mise lock --global` from the symlinked home configuration so mise
  writes the dependency files beside the repository lockfile.
- To refresh transitive dependencies without changing a tool's pin, run
  `mise lock --bump <tool>` and review the changes.
- If `~/.config/mise/.mise` is a symlink, check it with `readlink`. Remove
  only the link if it points to this repository's `mise/.mise` directory.
  Keep the `config.toml` and `mise.lock` symlinks.
