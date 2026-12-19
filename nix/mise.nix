{ lib, stdenvNoCC, fetchurl, installShellFiles }:

# Use the upstream binary until nixpkgs catches up with lockfile v2.
# scripts/sync-mise-nix.sh keeps this aligned with the lock generator in
# pr_mise_lock.yaml; CI runs it, and passing a version bumps both locally.
stdenvNoCC.mkDerivation rec {
  pname = "mise";
  version = "2026.12.7";

  src = fetchurl {
    url = "https://github.com/jdx/mise/releases/download/v${version}/mise-v${version}-macos-arm64.tar.gz";
    sha256 = "7cbd0558282ef21460144b5e0f12a4b2fdcf2bc86b958dd81f7f2a21e6db6a8c";
  };

  nativeBuildInputs = [ installShellFiles ];
  dontBuild = true;
  installPhase = ''
    runHook preInstall
    install -Dm755 bin/mise "$out/bin/mise"
    installManPage man/man1/mise.1
    installShellCompletion --cmd mise \
      --bash <(bin/mise completion bash) \
      --fish <(bin/mise completion fish) \
      --zsh <(bin/mise completion zsh)
    mkdir -p "$out/lib/mise"
    touch "$out/lib/mise/.disable-self-update"
    runHook postInstall
  '';

  meta = {
    description = "Development tools, environment variables, and tasks";
    homepage = "https://mise.jdx.dev";
    license = lib.licenses.mit;
    mainProgram = "mise";
    platforms = [ "aarch64-darwin" ];
  };
}
