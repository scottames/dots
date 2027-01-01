{ homebrew-bundle
, homebrew-core
, homebrew-cask
, lib
, manageHomebrew
, nix-homebrew
, username
, ...
}:
{
  imports = [
    nix-homebrew.darwinModules.nix-homebrew
  ];

  nix-homebrew = lib.mkIf manageHomebrew {
    autoMigrate = true;
    enable = true;
    enableRosetta = true;
    user = username;
    mutableTaps = true;
    taps = {
      "homebrew/homebrew-core" = homebrew-core;
      "homebrew/homebrew-cask" = homebrew-cask;
      "homebrew/homebrew-bundle" = homebrew-bundle;
    };
  };

  homebrew = {
    enable = true;
    greedyCasks = true;
    global.autoUpdate = true;
    onActivation = {
      cleanup = if manageHomebrew then "zap" else "none";
      autoUpdate = manageHomebrew;
      upgrade = manageHomebrew;
    };

    taps = lib.optionals manageHomebrew [
      "homebrew/cask"
      "homebrew/core"
      "homebrew/bundle"
    ];

    brews = [
      "colima"
      "container"
      "docker"
      "docker-buildx"
      "docker-compose"
      "docker-credential-helper"
      "eza"
      "lima"
      "openssh"
      "try-rs"
    ];

    casks = [
      "1password-cli"
      "akiflow"
      "firefox"
      "ghostty"
      "gcloud-cli"
      "granola"
      "anomalyco/tap/hex"
      "herdr-app"
      "iterm2"
      "karabiner-elements"
      "navigator"
      "notion"
      "obsidian"
      "omniwm"
      "raycast"
      "tailscale-app"
      "vlc"
      "zen" # zen browser
      "zennotes/tap/zennotes" # zennotes
      "zoom"
    ] ++ lib.optionals manageHomebrew [
      # Leave these apps to the company when Homebrew is externally managed.
      "1password"
      "google-chrome"
      "slack"
      "visual-studio-code"
    ];
  };
}
