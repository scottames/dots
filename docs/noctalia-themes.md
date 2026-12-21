# Review Noctalia theming

- **Before upgrading an existing Noctalia setup**
  - [ ] Inspect `[theme_templates].applied_community_ids` in `~/.local/state/noctalia/state.toml` (or the corresponding location under `$NOCTALIA_STATE_HOME` or `$XDG_STATE_HOME`). If the list is nonempty, review the cached manifests and undo hooks before deploying the new defaults or turning **Community Templates** off. Noctalia 5.8 can run those hooks when it disables the catalog.
  - [ ] Leave the **Niri** and **Umbriel** built-ins off. The pinned local templates render `noctalia-colors.*`; chezmoi owns the optional includes. The built-ins can still edit your compositor configs if you turn them on.
  - [ ] If earlier GUI changes left a partial or empty list, back up `settings.toml` next to `state.toml`. With Noctalia stopped, remove only `builtin_ids` under `[theme.templates]`. Leave the wallpaper, palette, mode, and other settings intact. After restart, `noctalia msg config-get theme.templates.builtin_ids` should list `gtk3`, `gtk4`, and `luciole`.

- **Live wallpaper checkpoint**
  - [ ] After deploying the native theme layer, sign in with **Noctalia** (Umbriel), then repeat in **Niri**.
  - [ ] Record the current wallpaper and `noctalia msg color-scheme-get`. If needed, select **Wallpaper** under **Settings → Appearance → Theme**.
  - [ ] Choose two visually different wallpapers, or run `noctalia msg wallpaper-next` if the carousel has several images. Check the shell, compositor focus border, Luciole file chooser, and a newly opened GTK 3 and GTK 4 app. GTK apps may need to reopen to load new CSS.
  - [ ] Sign out and back in. Confirm Noctalia kept the wallpaper and palette choice. Restore the original choices if desired.

- **Pinned sources**
  - [ ] Review the [community commit](https://github.com/noctalia-dev/community-templates/tree/a86865816f37812fd2838dea73a7b859d2b34832) and the [official release commit](https://github.com/noctalia-dev/noctalia/tree/102ad37c506cfa11607b041bb1f32e9c1cac1b36) against `home/.chezmoiexternals/noctalia.toml.tmpl` and `home/.chezmoiexternals/noctalia-official.toml.tmpl`. Community pin updates require review; the official pin is updated manually.
  - [ ] Keep **Community Templates** off for the pinned setup. Check `noctalia msg config-get theme.templates.enable_community_templates` returns `false`. Manually enabling it opts into a separate, unpinned catalog whose hooks can run and whose outputs can conflict with the pinned local templates. It does not change the pins or replace the managed inputs.
  - [ ] After deploying an updated template input or hook pin, run `noctalia msg templates-apply`. A file changed at the same path may not trigger a render with the same wallpaper, and normal renders skip hooks for unchanged outputs.
