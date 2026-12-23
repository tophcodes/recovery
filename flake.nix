{
  description = "Brings a password vault and a repository back from a backup with three shares";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-parts.url = "github:hercules-ci/flake-parts";
    import-tree.url = "github:vic/import-tree";
    devkit = {
      url = "github:tophcodes/devkit";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.flake-parts.follows = "flake-parts";
    };
  };

  # Every .nix file under nix/, tools/ and packages/ is a flake-parts module.
  outputs = inputs:
    inputs.flake-parts.lib.mkFlake {inherit inputs;}
    (inputs.import-tree (builtins.filter builtins.pathExists [./nix ./tools ./packages]));
}
