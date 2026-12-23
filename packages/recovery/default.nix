# The programs of both examples, their tests and the demo.
{lib, ...}: let
  recovery = import ../../module {inherit lib;};
  vaultExample = ../../examples/vault-and-repository/recovery.nix;
  folderExample = ../../examples/folder/recovery.nix;
  binderExample = ../../examples/binder/recovery.nix;
in {
  perSystem = {pkgs, ...}: let
    mkRecovery = recovery.mkRecovery pkgs;
    vault = mkRecovery vaultExample;
    folder = mkRecovery folderExample;
    binder = mkRecovery binderExample;

    # Backups that the access data of the examples open.
    backups =
      pkgs.runCommand "recovery-test-backups" {
        nativeBuildInputs = with pkgs; [age curl git nodejs restic sqlite ssss vaultwarden];
        testdata = lib.fileset.toSource {
          root = ./testdata;
          fileset = lib.fileset.unions [
            ./testdata/account.mjs
            ./testdata/fixture.sh
            ./testdata/folder-shares.txt
            ./testdata/register.mjs
            ./testdata/shares.txt
          ];
        };
        vaultAccess = ../../examples/vault-and-repository/access;
        folderAccess = ../../examples/folder/access;
      } ''
        export HOME=$TMPDIR
        set -o pipefail
        source $testdata/fixture.sh
      '';

    # The examples on the test backups, with some values changed.
    withVault = change:
      mkRecovery {
        imports = [vaultExample change];
        backups.vault.repository = lib.mkOverride 900 "${backups}/vault";
        backups.git.repository = lib.mkOverride 900 "${backups}/git";
      };
    withFolder = change:
      mkRecovery {
        imports = [folderExample change];
        backups.photos.repository = lib.mkOverride 900 "${backups}/photos";
      };
    withBinder = mkRecovery {
      imports = [binderExample];
      backups.photos.repository = lib.mkOverride 900 "${backups}/photos";
    };
    # The commit in the test repository keeps its date.
    anyAge.guide = lib.mkForce (map (step:
        lib.recursiveUpdate step (lib.optionalAttrs (step ? git) {git.maxAgeDays = null;}))
      (import vaultExample {inherit lib;}).guide);

    # A longer key, and numbers with two digits.
    manyShares.shares = {
      keyType = "post-quantum";
      threshold = lib.mkForce 11;
      total = lib.mkForce 12;
    };

    splits = lib.mapAttrs (_: made: lib.getExe made.split) {
      split = vault;
      split_folder = folder;
      split_post_quantum = withFolder manyShares;
    };
    # The program with the test cards to choose from. Only this one knows them.
    demoTexts = lib.importTOML ./demo/texts.toml;
    demoOf = made: cards:
      recovery.launcher pkgs made.config {
        entry = "recovery_demo";
        environment = {
          PYTHONPATH = "${(recovery.python pkgs).PYTHONPATH}:${lib.fileset.toSource {
            root = ./demo;
            fileset = ./demo/recovery_demo.py;
          }}";
          RECOVERY_DEMO = pkgs.writeText "recovery-demo.json" (builtins.toJSON {
            cards = lib.filter (line: line != "") (lib.splitString "\n" (builtins.readFile cards));
            texts =
              demoTexts.${made.config.language}
              // {
                login = lib.replaceStrings ["{email}" "{password}"] ["test@example.com" "nur-ein-test"] demoTexts.${made.config.language}.login;
              };
          });
        };
      };
    demo = demoOf (withVault anyAge) ./testdata/shares.txt;
    binderDemo = demoOf withBinder ./testdata/folder-shares.txt;
    # Nothing of the exercise lands in the real home directory.
    playable = name: program:
      pkgs.writeShellApplication {
        inherit name;
        meta.license = lib.licenses.mit;
        text = ''
          export HOME=''${XDG_RUNTIME_DIR:-/tmp}/${name}-home
          mkdir -p "$HOME"
          exec ${lib.getExe program} --directory "''${XDG_RUNTIME_DIR:-/tmp}/${name}" "$@"
        '';
      };
    # The printed example for docs/: all parts in one file, and two pages.
    binderSample = pkgs.runCommand "recovery-binder-sample" {nativeBuildInputs = [pkgs.poppler-utils pkgs.imagemagick];} ''
      mkdir $out
      pdfunite ${printed.binder}/*.pdf $out/binder.pdf
      picture() {
        pdftoppm -r 80 -png -singlefile -f "$1" -l "$1" $out/binder.pdf page
        magick page.png -bordercolor '#888' -border 1 -strip "$out/$2.png"
      }
      picture 1 binder-envelope
      picture 6 binder-card
    '';

    programs = lib.mapAttrs (_: made: lib.getExe made.recovery) {
      current = withVault anyAge;
      outdated = withVault {};
      unchecked = withVault {
        imports = [anyAge];
        shares.checkCharacters = false;
      };
      unreachable = withVault {
        imports = [anyAge];
        backups.vault.repository = "s3:https://127.0.0.1:1/bucket/vault-host";
      };
      denied = withVault {backups.vault.repository = "${backups}/git";};
      over_s3 = withVault {
        imports = [anyAge];
        backups.vault.repository = "s3:http://127.0.0.1:9000/backups/vault";
        backups.git.repository = "s3:http://127.0.0.1:9000/backups/git";
      };
      no_repository = withVault {backups.git.repository = "${backups}/none";};
      photos = withFolder {};
      binder = withBinder;
      post_quantum = withFolder manyShares;
      # A line for every group, so the box has to scroll.
      narrow = withFolder {
        imports = [manyShares];
        shares.groupsPerLine = 1;
      };
      steps = withFolder (import ../../module/tests/steps.nix {inherit lib pkgs;});
    };

    # The printed parts of both examples with cards. `binder` has them as TOML
    # and in English, `vault` as Nix and in German.
    printed =
      lib.mapAttrs (name: made: pkgs.runCommand "recovery-printed-${name}" {} "${lib.getExe made.binder} $out")
      {inherit binder vault;};

    testsIn = file:
      map (line: lib.head (builtins.match "def (test_[a-z0-9_]+).*" line))
      (lib.filter (lib.hasPrefix "def test_") (lib.splitString "\n" (builtins.readFile file)));
    tests = lib.concatMap testsIn [
      ./testdata/test_adventure.py
      ./testdata/test_binder.py
      ./testdata/test_folder.py
      ./testdata/test_recovery.py
      ./testdata/test_shares.py
      ./testdata/test_split.py
      ./testdata/test_styled.py
    ];
    runTest = name:
      pkgs.runCommand "recovery-${name}" (programs
        // splits
        // {
          demo = lib.getExe demo;
          inherit backups;
          printed_binder = printed.binder;
          printed_vault = printed.vault;
          nativeBuildInputs = [
            (pkgs.python3.withPackages (ps: [ps.pexpect ps.pyte ps.pytest]))
            pkgs.age
            pkgs.nodejs
            pkgs.poppler-utils
            pkgs.procps
            pkgs.rclone
            pkgs.ssss
            pkgs.tmux
          ];
          PYTHONPATH = lib.fileset.toSource {
            root = ./.;
            fileset = ./recovery;
          };
        }) ''
        export HOME=$TMPDIR/home
        mkdir $HOME
        cp -r ${./testdata} testdata
        cd testdata
        python -m pytest -q -p no:cacheprovider -k '${name}'
        touch $out
      '';

    # docs/options.md
    optionsDoc = let
      inherit (pkgs.nixosOptionsDoc {options = removeAttrs (recovery.evaluate {}).options ["_module"];}) optionsNix;
      value = option: name:
        lib.optionalString (option ? ${name}) (let
          text = lib.trim option.${name}.text;
          title = lib.toSentenceCase name;
        in
          if option.${name}._type == "literalMD"
          then "- ${title}: ${text}\n"
          else if lib.hasInfix "\n" text
          then "- ${title}:\n\n  ```nix\n  ${lib.replaceStrings ["\n"] ["\n  "] text}\n  ```\n"
          else "- ${title}: `${text}`\n");
      # The options that every kind of step has appear once.
      repeated = name: let
        parts = lib.splitString "." name;
      in
        lib.hasPrefix "guide." name
        && lib.length parts == 4
        && lib.elemAt parts 2 != "restore"
        && lib.elem (lib.last parts) ["id" "title" "intro" "greeting" "waiting" "help" "optional"];
      section = name: option: ''
        ## `${name}`

        ${lib.trim option.description}

        - Type: ${option.type}
        ${value option "default"}${value option "example"}
      '';
    in
      pkgs.writeText "options.md" (lib.trim ''
        # Options

        Generated from `module/` by `just options`. An option without
        a default has to be set. `id`, `title`, `intro`, `greeting`, `waiting`,
        `help` and `optional` exist for every kind of step and are described at
        `restore`; `optional` defaults to true for `git`.

        ${lib.concatStrings (lib.mapAttrsToList section (lib.filterAttrs (name: _: !repeated name) optionsNix))}''
      + "\n");

    wrong =
      import ../../module/tests/wrong.nix {inherit lib pkgs recovery folderExample;}
      ++ import ../../module/tests/cards.nix {inherit lib recovery;};
    configurationChecks = {
      options-documented = pkgs.runCommand "recovery-options-documented" {} ''
        diff -u ${../../docs/options.md} ${optionsDoc} || {
          echo "docs/options.md is outdated, run: just options" >&2
          exit 1
        }
        touch $out
      '';
      # Who has no vault and no repository downloads no tools for them.
      small-closure = pkgs.runCommand "recovery-small-closure" {} ''
        ! grep -E -- '-(vaultwarden|git-[0-9]|sqlite-[0-9.]+-bin)' ${pkgs.closureInfo {rootPaths = [folder.recovery];}}/store-paths
        grep -qE -- '-vaultwarden' ${pkgs.closureInfo {rootPaths = [vault.recovery];}}/store-paths
        touch $out
      '';
      # What prints stays with the programs that print.
      recovery-prints-nothing = pkgs.runCommand "recovery-prints-nothing" {} ''
        ! grep -E -- '-(typst|nodejs|courier-prime|departure-mono|.*-pages)' ${pkgs.closureInfo {rootPaths = [binder.recovery];}}/store-paths
        grep -qE -- '-typst' ${pkgs.closureInfo {rootPaths = [binder.binder];}}/store-paths
        ! grep -E -- '-nodejs' ${pkgs.closureInfo {rootPaths = [binder.binder binder.split];}}/store-paths
        touch $out
      '';
      # Equal input gives equal sprites, and seed, pose and expression each
      # change them.
      sprites-on-paper = pkgs.runCommand "recovery-sprites-on-paper" {nativeBuildInputs = [pkgs.nodejs];} ''
        cp -r ${lib.fileset.toSource {
          root = ./.;
          fileset = lib.fileset.unions [./paper/sprites ./recovery/poses.json];
        }} source
        node source/paper/sprites/test.mjs
        node source/paper/sprites/print.mjs ${recovery.pages pkgs binder.config {parts = true;}}/binder.json again
        diff -r ${recovery.pages pkgs binder.config {parts = true;}}/sprites again
        touch $out
      '';
      # Texts and cards are free text, so the build itself refuses shares.
      no-shares = let
        share = lib.head (lib.splitString "\n" (builtins.readFile ./testdata/shares.txt));
        digits = lib.last (lib.splitString "-" share);
        # As the card shows it, a line for every 24 digits.
        card = lib.concatStringsSep "\n" (["breakglass-1-"] ++ lib.genList (n: "${lib.concatMapStringsSep " " (at: lib.substring (24 * n + 4 * at) 4 digits) (lib.range 0 5)} = ef") 7);
        refuses = text:
          pkgs.testers.testBuildFailure (recovery.configFile pkgs "with-share"
            (recovery.evaluate {
              imports = [vaultExample];
              cards."P-01".text = lib.mkForce text;
            }).config.adventure);
      in
        pkgs.runCommand "recovery-no-shares" {} ''
          grep -q "contains a share" ${refuses share}/testBuildFailure.log
          grep -q "contains a share" ${refuses "Look: ${card}"}/testBuildFailure.log
          touch $out
        '';
      wrong-configurations = pkgs.runCommand "recovery-wrong-configurations" {} (
        if wrong == []
        then "touch $out"
        else "printf '%s\\n' ${lib.escapeShellArgs wrong} >&2; exit 1"
      );
    };
    demoTools = [
      (pkgs.python3.withPackages (ps: [ps.pexpect ps.pyte]))
      pkgs.asciinema
      pkgs.asciinema-agg
    ];
    # The build has no home, user or network of a real computer, so none can
    # end up in the recording.
    playDemo = arguments: ''
      export HOME=/tmp/demo DEMO_DIRECTORY=/tmp/recovery SHELL=/bin/sh
      mkdir -p $HOME
      demo="python3 ${./testdata}/demo.py ${lib.getExe demo} ${arguments}"
    '';
    recording =
      pkgs.runCommand "recovery-demo-recording" {nativeBuildInputs = demoTools;} ''
        ${playDemo ""}
        mkdir $out
        asciinema rec --headless --return --quiet --window-size 80x24 \
          --idle-time-limit 2 --title "Recovery with test data" --command "$demo" $out/demo.cast
        agg --quiet --font-dir ${pkgs.dejavu_fonts}/share/fonts --font-family "DejaVu Sans Mono" \
          --theme asciinema --font-size 14 --line-height 1.2 --fps-cap 8 --idle-time-limit 2 $out/demo.cast $out/demo.gif
      '';

    demoChecks = {
      demo-runs = pkgs.runCommand "recovery-demo-runs" {nativeBuildInputs = demoTools;} ''
        ${playDemo "--fast"}
        $demo >/dev/null
        touch $out
      '';
      demo-private = pkgs.runCommand "recovery-demo-private" {nativeBuildInputs = demoTools;} ''
        python3 ${./testdata}/check_recording.py ${../../docs}/demo.cast ${../../docs}/demo.gif
        touch $out
      '';
    };
    checks = demoChecks // configurationChecks // lib.listToAttrs (map (name: lib.nameValuePair name (runTest name)) tests);
  in {
    packages =
      {
        inherit (vault) recovery split;
        inherit (binder) binder;
        default = vault.recovery;
        options-doc = optionsDoc;
      }
      // lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux {
        demo-recording = recording;
        recovery-tests = pkgs.linkFarm "recovery-tests" checks;
        # The programs with test backups and test cards to choose from.
        demo = playable "recovery-demo" demo;
        demo-binder = playable "recovery-demo-binder" binderDemo;
        binder-sample = binderSample;
      };
    checks = lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux checks;
  };
}
