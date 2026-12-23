{inputs, ...}: {
  imports = [inputs.devkit.flakeModules.default];

  systems = ["x86_64-linux" "aarch64-linux" "aarch64-darwin"];

  perSystem = {pkgs, ...}: {
    devkit.packages = [pkgs.python3 pkgs.ruff];
    treefmt.programs = {
      ruff-format.enable = true;
      ruff-check.enable = true;
    };
  };
}
