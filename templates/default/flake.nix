{
  description = "Opens my backups with two of three shares";

  inputs = {
    recovery.url = "github:tophcodes/recovery";
    nixpkgs.follows = "recovery/nixpkgs";
    flake-parts.follows = "recovery/flake-parts";
  };

  outputs = inputs:
    inputs.flake-parts.lib.mkFlake {inherit inputs;} {
      imports = [inputs.recovery.flakeModules.default];
      systems = ["x86_64-linux" "aarch64-linux" "aarch64-darwin"];
      perSystem = {config, ...}: {
        recovery = ./recovery.nix;
        packages.default = config.packages.recovery;
      };
    };
}
