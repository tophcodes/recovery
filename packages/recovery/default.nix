{
  config,
  lib,
  ...
}: let
  inherit (config.flake.lib) mkRecovery;
  defaults = lib.importTOML ./config.toml;
in {
  # The program for other data: config has the shape of config.toml, access is
  # a directory like ./access.
  flake.lib.mkRecovery = pkgs: {
    config ? defaults,
    access ? ./access,
  }:
    pkgs.writeShellApplication {
      name = "recovery";
      runtimeInputs = with pkgs; [age git openssl restic sqlite ssss vaultwarden];
      runtimeEnv = {
        PYTHONPATH = pkgs.lib.fileset.toSource {
          root = ./.;
          fileset = pkgs.lib.fileset.fileFilter (file: file.hasExt "py") ./recovery;
        };
        # A fresh system may have no certificates where restic looks.
        SSL_CERT_FILE = "${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt";
      };
      text = ''
        exec ${lib.getExe pkgs.python3} -B -m recovery \
          --config ${pkgs.writeText "recovery.json" (builtins.toJSON config)} \
          --access ${access} \
          --web-vault ${pkgs.vaultwarden.webvault}/share/vaultwarden/vault "$@"
      '';
      meta.description = "Opens the password vault and the repository from the backup";
    };

  perSystem = {pkgs, ...}: let
    recovery = mkRecovery pkgs {};

    backups =
      pkgs.runCommand "recovery-test-backups" {
        nativeBuildInputs = with pkgs; [age curl git nodejs restic sqlite ssss vaultwarden];
        testdata = ./testdata;
        access = ./access;
      } ''
        export HOME=$TMPDIR
        set -o pipefail
        source $testdata/fixture.sh
      '';

    # The program on the test backups, with some values replaced.
    withBackups = changes:
      mkRecovery pkgs {
        config = lib.recursiveUpdate defaults (lib.recursiveUpdate {
            vault.repository = "${backups}/vault";
            git = {
              repository = "${backups}/git";
              # The test repository keeps its date.
              max_age_days = 100000;
            };
          }
          changes);
      };

    programs = lib.mapAttrs (_: changes: lib.getExe (withBackups changes)) {
      current = {};
      outdated.git.max_age_days = 2;
      unreachable.vault.repository = "s3:https://127.0.0.1:1/bucket/vault-host";
      denied.vault.repository = "${backups}/git";
      over_s3 = {
        vault.repository = "s3:http://127.0.0.1:9000/backups/vault";
        git.repository = "s3:http://127.0.0.1:9000/backups/git";
      };
      no_repository.git.repository = "${backups}/none";
    };

    testsIn = file:
      map (line: lib.head (builtins.match "def (test_[a-z0-9_]+).*" line))
      (lib.filter (lib.hasPrefix "def test_") (lib.splitString "\n" (builtins.readFile file)));
    tests = testsIn ./testdata/test_recovery.py ++ testsIn ./testdata/test_styled.py;
    runTest = name:
      pkgs.runCommand "recovery-${name}" (programs
        // {
          inherit backups;
          nativeBuildInputs = [(pkgs.python3.withPackages (ps: [ps.pexpect ps.pyte ps.pytest])) pkgs.nodejs pkgs.procps pkgs.rclone];
        }) ''
        export HOME=$TMPDIR/home
        mkdir $HOME
        cp -r ${./testdata} testdata
        cd testdata
        python -m pytest -q -p no:cacheprovider -k '${name}'
        touch $out
      '';
    checks = lib.listToAttrs (map (name: lib.nameValuePair name (runTest name)) tests);
  in {
    packages =
      {
        inherit recovery;
        default = recovery;
      }
      // lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux {
        recovery-tests = pkgs.linkFarm "recovery-tests" checks;
        # The program with the test backups and the shares to type.
        demo = pkgs.writeShellApplication {
          name = "recovery-demo";
          text = ''
            echo "Drei Karten für die Übung (Konto test@example.com, Master-Passwort nur-ein-test):"
            head -n 3 ${./testdata/shares.txt}
            exec ${programs.current} --directory "''${XDG_RUNTIME_DIR:-/tmp}/recovery-demo" "$@"
          '';
        };
      };
    checks = lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux checks;
  };
}
