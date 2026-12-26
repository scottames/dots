{ lib, stdenvNoCC, fetchurl, installShellFiles }:

# Use the upstream binary until nixpkgs catches up with lockfile v2.
# scripts/sync-mise-nix.sh keeps this aligned with the lock generator in
# pr_mise_lock.yaml; CI runs it, and passing a version bumps both locally.
stdenvNoCC.mkDerivation rec {
  pname = "mise";
  version = "2026.12.15";

  src = fetchurl {
    url = "https://github.com/jdx/mise/releases/download/v${version}/mise-v${version}-macos-arm64.tar.gz";
    sha256 = "faabf95980a7394b976e059c09f95d33cc25ea2f7f896950e3d80103bc8520e4";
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
