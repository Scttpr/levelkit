{
  description = "levelkit: pinned nixpkgs and dev tools (KiCad, Freerouting, Pico toolchain, reuse, gh)";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f (import nixpkgs { inherit system; }));
    in
    {
      # Individual tools, so the scripts can resolve them from the pinned flake:
      #   nix build .#kicad .#freerouting .#reuse .#gh .#pico-sdk ...
      packages = forAllSystems (pkgs: {
        kicad = pkgs.kicad;
        freerouting = pkgs.freerouting;
        reuse = pkgs.reuse;
        gh = pkgs.gh;
        python3 = pkgs.python3;
        cmake = pkgs.cmake;
        ninja = pkgs.ninja;
        gcc-arm-embedded = pkgs.gcc-arm-embedded;
        picotool = pkgs.picotool;
        pioasm = pkgs.pioasm;
        gcc = pkgs.gcc;
        git = pkgs.git;
        # pico-sdk with its submodules (TinyUSB etc.), as firmware/build.sh needs
        pico-sdk = pkgs.pico-sdk.override { withSubmodules = true; };
      });

      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = with pkgs; [
            kicad freerouting reuse gh python3
            cmake ninja gcc-arm-embedded picotool pioasm gcc git
          ];
        };
      });
    };
}
