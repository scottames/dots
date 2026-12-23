# Noctalia themes

- **Linux**
  - Noctalia owns the active wallpaper, palette, and generated app colors in
    Umbriel and Niri. Chezmoi installs template inputs and a selectable
    `Aura` palette; it does not change the active theme or saved GUI choices.
  - Select Aura in Noctalia Settings → Appearance → Theme → Custom when wanted.
    Wallpaper-generated colors remain the managed default on new installs.
  - Keep Community Templates disabled for the pinned local template setup.
    Review any previously applied community undo hooks before disabling them
    on an existing install.
  - After changing a pinned template input or hook without changing the
    wallpaper, run `noctalia msg templates-apply` to refresh outputs.
  - If a saved `builtin_ids` setting masks the managed desktop integrations,
    stop Noctalia and remove only that setting key. Do not reset wallpaper or
    palette settings.
- **Other hosts**
  - macOS uses static application defaults without Noctalia assets.
  - Linux apps start with native defaults or terminal colors before Noctalia
    writes the first palette.
- **Legacy cleanup**
  - The old renderer and `theme-set` are retired. Cleanup removes only their
    named outputs and known symlinks; custom files in `~/.config/themes/`,
    installed GTK theme directories, and Noctalia state remain untouched.
