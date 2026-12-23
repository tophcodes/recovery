# Turns a configuration into programs.
{lib}: let
  source = ../packages/recovery;
in rec {
  module = ./options.nix;

  evaluate = configuration: lib.evalModules {modules = [module configuration];};

  # The messages about a wrong configuration, for one of the programs. What the
  # program does not use may still be missing.
  failures = config: program:
    map (problem: problem.message) (lib.filter (problem: problem.wrong) (config.textProblems
      ++ {
        recovery = config.problems ++ config.cardProblems;
        split = lib.filter (problem: problem.shares or false) config.problems;
        binder = config.cardProblems;
      }.${
        program
      }));

  checked = config: program: result: let
    messages = failures config program;
  in
    if messages == []
    then result
    else throw "This recovery configuration cannot work:\n${lib.concatMapStrings (message: "- ${message}\n") messages}";

  python = pkgs: {
    PYTHONPATH = pkgs.lib.fileset.toSource {
      root = source;
      fileset = pkgs.lib.fileset.fileFilter (file: file.hasExt "py" || file.hasExt "json") (source + "/recovery");
    };
  };

  shares = config:
    config.shares
    // {
      digits =
        {
          x25519 = 148;
          post-quantum = 154;
        }
        .${
          config.shares.keyType
        };
    };

  # The configuration as a file. Whatever holds a share does not get built.
  configFile = pkgs: name: data:
    pkgs.runCommand "${name}.json" {
      json = builtins.toJSON data;
      passAsFile = ["json"];
    } ''
      # As ssss prints it, or as the lines of a card.
      if sed 's/\\n//g' $jsonPath | tr -d ' =' | grep -qE '[0-9]-?[0-9a-f]{100}'; then
        echo "${name}: the configuration contains a share. Remove it, everybody could read it." >&2
        exit 1
      fi
      cp $jsonPath $out
    '';

  recovery = pkgs: config: launcher pkgs config {};

  # The program that opens the backups. `entry` is the Python module to start.
  launcher = pkgs: config: {
    entry ? "recovery",
    environment ? python pkgs,
  }: let
    steps =
      map (entry: let
        kind = lib.head (lib.attrNames entry);
        step = entry.${kind};
      in
        step
        // {inherit kind;}
        // lib.optionalAttrs (kind == "command") {
          program =
            if lib.isDerivation step.program
            then lib.getExe step.program
            else "${step.program}";
        }
        // lib.optionalAttrs (kind == "vaultwarden") {
          webVault = "${pkgs.vaultwarden.webvault}/share/vaultwarden/vault";
        })
      config.guide;
    uses = kind: lib.any (step: step.kind == kind) steps;
    data = {
      inherit (config) name title texts testData sprites backups;
      shares = shares config;
      guide = steps;
      inherit (config.adventure) scenarios rooms;
    };
    # Fails at build time on a file that is no age file, for example one that
    # was added without being encrypted.
    access = pkgs.runCommand "${config.name}-access" {} ''
      mkdir $out
      cd ${config.access}
      for file in ${lib.escapeShellArgs (lib.unique (lib.concatLists (lib.mapAttrsToList (_: backup: [backup.passwordFile] ++ lib.optional (backup.environmentFile != null) backup.environmentFile) config.backups)))}; do
        [ "$(head -c 21 "$file" | tr -d '\0')" = age-encryption.org/v1 ] || grep -q '^-----BEGIN AGE ENCRYPTED FILE-----' "$file" || {
          echo "access/$file is not encrypted with age" >&2
          exit 1
        }
        install -D -m 444 "$file" "$out/$file"
      done
    '';
  in
    checked config "recovery" (pkgs.writeShellApplication {
      inherit (config) name;
      runtimeInputs =
        [pkgs.age pkgs.ssss]
        ++ lib.optional (config.backups != {}) pkgs.restic
        ++ lib.optional (uses "git") pkgs.git
        ++ lib.optionals (uses "vaultwarden") [pkgs.openssl pkgs.sqlite pkgs.vaultwarden];
      runtimeEnv =
        environment
        // {
          # A fresh system may have no certificates where restic looks.
          SSL_CERT_FILE = "${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt";
        };
      text = ''
        exec ${lib.getExe pkgs.python3} -B -m ${entry} \
          --config ${configFile pkgs config.name data} \
          --access ${access} "$@"
      '';
      meta = {
        description = "Opens the backups with ${toString config.shares.threshold} of ${toString config.shares.total} key shares";
        license = lib.licenses.mit;
      };
    });

  # Typst with the fonts of a configuration, and no others.
  typst = pkgs: config: let
    fonts =
      if config.binder.fonts.packages == null
      then [pkgs.courier-prime pkgs.departure-mono]
      else config.binder.fonts.packages;
  in
    ["${pkgs.typst}/bin/typst" "compile" "--ignore-system-fonts"] ++ lib.concatMap (font: ["--font-path" "${font}/share/fonts"]) fonts;

  # The page templates with the data of a configuration in `binder.json`.
  # Without `parts` they only know labels and fonts, which is what the share
  # cards need.
  pages = pkgs: config: {
    parts ? false,
  }:
    pkgs.runCommand "${config.name}-pages" {
      nativeBuildInputs = lib.optional parts pkgs.nodejs;
      data = configFile pkgs "${config.name}-binder" (config.look // lib.optionalAttrs parts config.paper);
      sprites = lib.fileset.toSource {
        root = source;
        fileset = lib.fileset.unions [(source + "/paper/sprites") (source + "/recovery/poses.json")];
      };
    } ''
      cp -r ${source + "/paper/theme"} $out
      chmod u+w $out
      cp $data $out/binder.json
      ${lib.optionalString parts "node $sprites/paper/sprites/print.mjs $data $out/sprites"}
    '';

  # The program that prints handbooks and envelopes. It runs outside of the
  # build, because the pages carry the day they were printed.
  binder = pkgs: config: let
    inherit (config.paper) handbooks scenarios;
    file = key: value: lib.replaceStrings ["{letter}" "{name}"] [value value] config.texts."paper_file_${key}";
    page = template: part: key: "page ${lib.escapeShellArgs [template part (file key part)]}";
  in
    checked config "binder" (pkgs.writeShellApplication {
      name = "${config.name}-binder";
      text = ''
        out=''${1:?usage: ${config.name}-binder DIRECTORY}
        mkdir -p "$out"
        today=$(date +${lib.escapeShellArg config.texts.paper_date})
        page() {
          ${lib.escapeShellArgs (typst pkgs config)} --root ${pages pkgs config {parts = true;}} \
            --input "part=$2" --input "date=$today" "${pages pkgs config {parts = true;}}/$1.typ" "$out/$3.pdf"
          echo "$out/$3.pdf"
        }
        ${lib.concatLines (
          map (letter: page "handbook" letter "handbook") (lib.attrNames handbooks)
          ++ lib.concatLists (lib.mapAttrsToList (name: scenario:
              [(page "envelope" name "envelope")]
              ++ lib.optional (scenario.pamphlet != null) (page "pamphlet" name "pamphlet")
              ++ [(page "letter" name "letter")])
            scenarios)
        )}'';
      meta = {
        description = "Prints the handbooks and envelopes as PDF files";
        license = lib.licenses.mit;
      };
    });

  # The program that makes the key and its shares.
  split = pkgs: config:
    checked config "split" (pkgs.writeShellApplication {
      name = "${config.name}-split";
      runtimeInputs = [pkgs.age pkgs.ssss];
      runtimeEnv = python pkgs;
      text = ''
        exec ${lib.getExe pkgs.python3} -B -m recovery.split \
          --config ${pkgs.writeText "${config.name}-split.json" (builtins.toJSON {
          inherit (config) name texts;
          shares = shares config;
          typst = typst pkgs config ++ ["--root" "${pages pkgs config {}}"];
        })} "$@"
      '';
      meta = {
        description = "Makes a new key and splits it into ${toString config.shares.total} shares";
        license = lib.licenses.mit;
      };
    });

  # The programs for a configuration outside of the flake-parts module. `split`
  # works before the access data exists, `binder` without any backup.
  mkRecovery = pkgs: configuration: let
    inherit (evaluate configuration) config;
  in {
    inherit config;
    recovery = recovery pkgs config;
    split = split pkgs config;
    binder = binder pkgs config;
  };
}
