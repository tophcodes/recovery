# What other flakes use: a function, a flake-parts module and a template.
{lib, ...}: {
  flake = {
    lib = {inherit (import ../module {inherit lib;}) evaluate mkRecovery;};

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
        config.packages = let
          made = config.recovery;
          prints = made.handbooks != {} || made.paper.scenarios != {};
        in
          # Without a guide there may be a binder alone.
          lib.optionalAttrs (made.hasGuide || !prints) {
            recovery = recovery.recovery pkgs made;
            split = recovery.split pkgs made;
          }
          // lib.optionalAttrs prints {binder = recovery.binder pkgs made;};
      });
    };

    templates.default = {
      path = ../templates/default;
      description = "A recovery program for one backup, with two of three shares";
    };
  };
}
