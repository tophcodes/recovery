{inputs, ...}: {
  imports = [inputs.devkit.flakeModules.default];

  systems = ["x86_64-linux" "aarch64-linux" "aarch64-darwin"];

  perSystem = {pkgs, ...}: {
    devkit.packages = [pkgs.python3 pkgs.ruff];
    # Pictures and PDF files are no text, but their bytes can look like some.
    devkit.fixtures = ["**/testdata/**" ".prose-check/**" "docs/*.gif" "docs/*.pdf" "docs/*.png"];
    treefmt.programs = {
      ruff-format.enable = true;
      ruff-check.enable = true;
    };
  };
}
