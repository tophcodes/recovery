# What other flakes use: a function, a flake-parts module and a template.
{lib, ...}: {
  flake = {
    lib = {inherit (import ../module {inherit lib;}) mkRecovery;};

    flakeModules.default = {
      lib,
      flake-parts-lib,
      ...
    }: let
      recovery = import ../module {inherit lib;};
    in {
      options.perSystem = flake-parts-lib.mkPerSystemOption ({
        config,
        pkgs,
        ...
      }: {
        options.recovery = lib.mkOption {
          type = lib.types.submodule recovery.module;
          description = "The recovery program and its shares, see docs/options.md of the recovery flake.";
        };
        config.packages = {
          recovery = recovery.recovery pkgs config.recovery;
          split = recovery.split pkgs config.recovery;
        };
      });
    };

    templates.default = {
      path = ../templates/default;
      description = "A recovery program for one backup, with two of three shares";
    };
  };
}
