# Review Noctalia theming

- **Live wallpaper checkpoint**
  - [ ] After deploying the native theme layer, sign in with **Noctalia** (Umbriel), then repeat in **Niri**.
  - [ ] Record the current wallpaper and `noctalia msg color-scheme-get`. If needed, select **Wallpaper** under **Settings → Appearance → Theme**.
  - [ ] Choose two visually different wallpapers, or run `noctalia msg wallpaper-next` if the carousel has several images. Check the shell, compositor focus border, Luciole file chooser, and a newly opened GTK 3 and GTK 4 app. GTK apps may need to reopen to load new CSS.
  - [ ] Sign out and back in. Confirm Noctalia kept the wallpaper and palette choice. Restore the original choices if desired.

- **Pinned sources**
  - [ ] Review the [community commit](https://github.com/noctalia-dev/community-templates/tree/a86865816f37812fd2838dea73a7b859d2b34832) and the [official release commit](https://github.com/noctalia-dev/noctalia/tree/102ad37c506cfa11607b041bb1f32e9c1cac1b36) against the allowlist in `home/.chezmoiexternals/noctalia.toml.tmpl`.
  - [ ] On a pin update, review the selected files and all commands they run before merging. Community pin updates require manual review. Keep **Community Templates** off in Noctalia; check `noctalia msg config-get theme.templates.enable_community_templates` returns `false` after deployment.
  - [ ] Run `noctalia msg templates-apply` after deploying a hook-only change. Noctalia normally skips hooks when their rendered output is unchanged.
