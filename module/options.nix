# What a recovery program can be told. `lib.mkRecovery` and the flake-parts
# module evaluate this module; docs/options.md is generated from it.
{
  lib,
  config,
  ...
}: let
  inherit (lib) mkOption types;
  tables = lib.genAttrs ["de" "en"] (name: lib.importTOML ./texts/${name}.toml);
  name = types.strMatching "[A-Za-z0-9][A-Za-z0-9._-]*";
  sentence = description:
    mkOption {
      type = types.nullOr types.str;
      default = null;
      inherit description;
    };
  text = key: description:
    mkOption {
      type = types.str;
      default = config.texts.${key};
      defaultText = lib.literalMD "the text `${key}`";
      inherit description;
    };
  entry = key: description:
    mkOption {
      type = types.nullOr types.str;
      default = config.texts.${key};
      defaultText = lib.literalMD "the text `${key}`";
      description = "${description} `null` leaves the entry out.";
    };

  # One kind of guide step: what all kinds share, and its own options.
  step = kind: {
    description,
    optional ? false,
    options,
  }:
    mkOption {
      inherit description;
      type = types.submodule ({config, ...}: {
        options =
          {
            id = mkOption {
              type = name;
              default = kind;
              description = "Name of this step, unique in the guide. Printed instructions can refer to it.";
            };
            title = text "title_${kind}" "Title in the list of steps. The styled page shows its first 15 characters.";
            intro = sentence "Text shown when the step begins.";
            greeting = sentence "What the sprite says when the step begins.";
            waiting = sentence "What the sprite says while the step works.";
            help = sentence "What the reader should do when the step fails. Replaces the general advice.";
            optional = mkOption {
              type = types.bool;
              default = optional;
              description = "Whether the program goes on when this step fails.";
            };
          }
          // options config;
      });
    };
  folder = step:
    mkOption {
      type = name;
      default = step.id;
      defaultText = lib.literalMD "the `id` of the step";
      description = "Name of the folder with the restored data.";
    };
  backup = mkOption {
    type = types.str;
    description = "Name of the backup in `backups`.";
  };
in {
  imports = [./cards.nix];

  options = {
    name = mkOption {
      type = types.strMatching "[a-z0-9][a-z0-9-]*";
      default = "recovery";
      description = "Name of the command and of its working directory.";
    };
    title = mkOption {
      type = types.str;
      default = "RECOVERY SYSTEM";
      description = "Heading of the styled page.";
    };
    language = mkOption {
      type = types.enum (lib.attrNames tables);
      default = "en";
      description = "Language of the built-in texts.";
    };
    texts = mkOption {
      default = {};
      type = types.submodule {
        options =
          lib.mapAttrs (key: _:
            mkOption {
              type = types.str;
              default = tables.${config.language}.${key};
              visible = false;
            })
          tables.en;
      };
      example = {greeting = "Do not panic.";};
      description = ''
        Replaces single texts. `module/texts/en.toml` lists all keys. A text may
        use the values in braces that the English one uses.
      '';
    };
    testData = mkOption {
      type = types.bool;
      default = false;
      description = "Says on the first page that this program only opens test data.";
    };

    sprites = {
      enable = mkOption {
        type = types.bool;
        default = true;
        description = "Whether a sprite talks on the styled page. It never appears beside shares, warnings or errors.";
      };
      frames = mkOption {
        type = types.nullOr (types.submodule {
          options = lib.genAttrs ["wave" "carry"] (pose:
            mkOption {
              type = types.nonEmptyListOf (types.nonEmptyListOf types.str);
              description = "Pictures for the pose `${pose}`, shown in turn. Each is a list of lines.";
            });
        });
        default = null;
        description = "Pictures that replace the built-in soot sprite. All have the same number of lines, at most 9.";
      };
      motion = mkOption {
        type = types.bool;
        default = true;
        description = "Whether anything moves. The key M stops and starts it while the program runs.";
      };
    };

    shares = {
      threshold = mkOption {
        type = types.ints.between 2 99;
        description = "How many shares rebuild the key.";
        example = 3;
      };
      total = mkOption {
        type = types.ints.between 2 99;
        description = "How many shares exist.";
        example = 6;
      };
      keyType = mkOption {
        type = types.enum ["x25519" "post-quantum"];
        default = "x25519";
        description = ''
          Kind of the age key. It decides the length of a share: 148 digits for
          `x25519`, 154 for `post-quantum`. age refuses to encrypt one file to a
          post-quantum key and to a classic key or YubiKey.
        '';
      };
      label = mkOption {
        type = types.strMatching "[a-z][a-z0-9]*";
        default = "breakglass";
        description = "First word on every share.";
      };
      groupLength = mkOption {
        type = types.ints.between 2 8;
        default = 4;
        description = "Digits in a group. The cards and the box for typing them in have the same groups and lines.";
      };
      groupsPerLine = mkOption {
        type = types.ints.between 1 12;
        default = 6;
        description = "Groups in a line. A line may have at most 36 characters, with its spaces and check characters.";
      };
      checkCharacters = mkOption {
        type = types.bool;
        default = true;
        description = ''
          Whether every line on a card ends in two check characters, a CRC-8 of
          its digits, its number and the number of the card. The program names a
          line with a mistake. Set it to false for cards made without them. ssss
          does not know them: with ssss alone, leave them out.
        '';
      };
      cardText = mkOption {
        type = types.listOf types.str;
        default = [];
        example = ["To use: nix run github:OWNER/REPOSITORY/COMMIT"];
        description = "Lines that `split` adds below every share. Whoever finds a card can read them.";
      };
    };

    access = mkOption {
      type = types.path;
      example = lib.literalExpression "./access";
      description = "Directory with the access data, each file encrypted with age to the key of the shares.";
    };

    backups = mkOption {
      default = {};
      description = "The restic repositories, by a name of your choice.";
      type = types.attrsOf (types.submodule ({name, ...}: {
        options = {
          title = mkOption {
            type = types.str;
            default = name;
            defaultText = lib.literalMD "the name of the backup";
            description = "Name shown to the reader.";
          };
          repository = mkOption {
            type = types.str;
            example = "s3:https://backup.example.org/bucket/host";
            description = "Address of the repository as restic takes it.";
          };
          passwordFile = mkOption {
            type = types.str;
            example = "vault.age";
            description = "File in `access` with the restic password.";
          };
          environmentFile = mkOption {
            type = types.nullOr types.str;
            default = null;
            example = "storage.age";
            description = "File in `access` with lines `NAME=value` that restic gets as environment variables, for example `AWS_ACCESS_KEY_ID`. Use a key that can only read.";
          };
          host = mkOption {
            type = types.str;
            description = "Host name the snapshots carry.";
          };
          tag = mkOption {
            type = types.nullOr types.str;
            default = null;
            description = "Only snapshots with this tag count.";
          };
          path = mkOption {
            type = types.strMatching "/.*";
            description = "Directory in the snapshot that gets restored.";
          };
          maxAgeDays = mkOption {
            type = types.nullOr types.ints.positive;
            default = null;
            description = "Warns when the newest snapshot is this old or older.";
          };
        };
      }));
    };

    guide = mkOption {
      description = ''
        The steps after the shares and the access data, in order. Each entry
        names one kind of step and its options.
      '';
      example = lib.literalExpression ''[{ restore = { id = "photos"; backup = "photos"; }; }]'';
      type = types.nonEmptyListOf (types.attrTag {
        restore = step "restore" {
          description = "Restores a backup into a folder.";
          options = step: {
            inherit backup;
            folder = folder step;
            menu = entry "menu_restore" "Menu entry that shows where the folder lies.";
          };
        };
        git = step "git" {
          description = "Restores a backup that holds a bare git repository, and clones it.";
          optional = true;
          options = step: {
            inherit backup;
            folder = folder step;
            branch = mkOption {
              type = types.str;
              default = "main";
              description = "Branch to check out.";
            };
            probe = mkOption {
              type = types.nullOr types.str;
              default = null;
              example = "secrets/probe.age";
              description = "Encrypted file in the repository that the key has to open.";
            };
            maxAgeDays = mkOption {
              type = types.nullOr types.ints.positive;
              default = null;
              description = "Warns when the last commit is this old or older.";
            };
            menu = entry "menu_git" "Menu entry that shows the date or fetches the repository again.";
          };
        };
        vaultwarden = step "vaultwarden" {
          description = "Starts Vaultwarden on this computer with restored data.";
          options = _: {
            data = mkOption {
              type = types.str;
              description = "The `id` of the `restore` step that brought the data directory.";
            };
            database = mkOption {
              type = types.nullOr types.str;
              default = "backup/db.sqlite3";
              description = "Copy of the database inside the data directory, used when `db.sqlite3` itself is not in the backup.";
            };
            port = mkOption {
              type = types.ints.between 1024 65526;
              default = 8222;
              description = "First port to try. The program tries ten.";
            };
            menu = {
              address = entry "menu_address" "Menu entry that shows the address.";
              secondFactor = entry "menu_factor" "Menu entry that removes the second factors from the copy.";
            };
          };
        };
        text = step "text" {
          description = "Shows a text and waits for Enter.";
          options = _: {
            text = mkOption {
              type = types.str;
              description = "The text.";
            };
          };
        };
        question = step "question" {
          description = "Asks a question and ends the program unless the answer is yes. The next start asks again.";
          options = _: {
            text = mkOption {
              type = types.str;
              description = "The question, answered with yes or no.";
            };
            otherwise = mkOption {
              type = types.str;
              description = "What the reader should do after a no.";
            };
          };
        };
        command = step "command" {
          description = ''
            Runs a program of yours. It finds the restored folders in the
            directory `$RECOVERY_DATA`. The program runs once: a later start
            skips it after a success.
          '';
          options = _: {
            program = mkOption {
              type = types.either types.package types.pathInStore;
              description = "A package with a main program, or the path of a program in the Nix store.";
            };
            arguments = mkOption {
              type = types.listOf types.str;
              default = [];
              description = "Arguments of the program.";
            };
            passKey = mkOption {
              type = types.bool;
              default = false;
              description = "Whether the program gets the path of the key file in `$RECOVERY_KEY`.";
            };
            showOutput = mkOption {
              type = types.bool;
              default = false;
              description = "Whether the last ten lines of its output appear afterwards.";
            };
          };
        };
      });
    };

    textProblems = mkOption {
      internal = true;
      readOnly = true;
      type = types.listOf types.raw;
      description = "What is wrong with the texts.";
    };
    # Assertions: `wrong`, `message`, and `shares` on those that `split` needs.
    problems = mkOption {
      internal = true;
      type = types.listOf types.raw;
      description = "What is wrong with the configuration.";
    };
  };

  config.textProblems = let
    words = text: lib.unique (lib.concatLists (lib.filter lib.isList (builtins.split "\\{([a-z_]+)}" text)));
  in
    lib.mapAttrsToList (key: value: let
      unknown = lib.subtractLists (words tables.en.${key}) (words value);
    in {
      wrong = unknown != [];
      message = "texts.${key}: there is no value for ${lib.concatMapStringsSep ", " (word: "`{${word}}`") unknown} in this text.";
    })
    config.texts;

  config.problems = let
    cfg = config;
    steps = map (entry: let kind = lib.head (lib.attrNames entry); in entry.${kind} // {inherit kind;}) cfg.guide;
    ids = map (step: step.id) steps;
    twice = list: lib.unique (lib.filter (x: lib.count (y: y == x) list > 1) list);
    withBackup = lib.filter (step: step ? backup) steps;
    vaults = lib.filter (step: step.kind == "vaultwarden") steps;
    entries =
      3
      + lib.length (lib.filter (step: step.menu or null != null && step.kind != "vaultwarden") steps)
      + lib.length (lib.concatMap (step: lib.filter (x: x != null) (lib.attrValues step.menu)) vaults);
    quoted = list: lib.concatMapStringsSep ", " (x: "`${x}`") list;
    files = lib.concatLists (lib.mapAttrsToList (name: backup:
        lib.concatMap (option:
          lib.optional (backup.${option} != null) {
            option = "backups.${name}.${option}";
            file = backup.${option};
          }) ["passwordFile" "environmentFile"])
      cfg.backups);
    frames = lib.optionals (cfg.sprites.frames != null) (cfg.sprites.frames.wave ++ cfg.sprites.frames.carry);
  in
    [
      {
        shares = true;
        wrong = cfg.shares.threshold > cfg.shares.total;
        message = "shares.threshold is ${toString cfg.shares.threshold}, but shares.total is only ${toString cfg.shares.total}: nobody could rebuild the key.";
      }
      {
        wrong = twice ids != [];
        message = "guide: the id ${quoted (twice ids)} appears more than once. Set a different `id` on each step.";
      }
      {
        wrong = twice (map (step: step.folder) withBackup) != [];
        message = "guide: more than one step restores into the folder ${quoted (twice (map (step: step.folder) withBackup))}.";
      }
      {
        wrong = lib.length vaults > 1;
        message = "guide: only one `vaultwarden` step is possible.";
      }
      {
        wrong = lib.length steps > 14;
        message = "guide: ${toString (lib.length steps)} steps do not fit the page, 14 do.";
      }
      {
        wrong = entries > 9;
        message = "guide: the menu would have ${toString entries} entries, 9 fit. Set `menu` to null on some steps.";
      }
      {
        wrong = frames != [] && (lib.length (lib.unique (map lib.length frames)) > 1 || lib.length (lib.head frames) > 9);
        message = "sprites.frames: all pictures need the same number of lines, at most 9.";
      }
    ]
    ++ [
      {
        shares = true;
        wrong =
          cfg.shares.groupsPerLine
          * (cfg.shares.groupLength + 1)
          - 1
          + (
            if cfg.shares.checkCharacters
            then 5
            else 0
          )
          > 36;
        message = "shares: ${toString cfg.shares.groupsPerLine} groups of ${toString cfg.shares.groupLength} digits do not fit into a line of 36 characters${lib.optionalString cfg.shares.checkCharacters " with its check characters"}.";
      }
    ]
    ++ map (step: {
      wrong = !cfg.backups ? ${step.backup};
      message = "guide: the step `${step.id}` uses the backup `${step.backup}`, which `backups` does not declare. It declares: ${quoted (lib.attrNames cfg.backups)}.";
    })
    withBackup
    ++ map (name: {
      wrong = !lib.any (step: step.backup == name) withBackup;
      message = "backups.${name}: no step of the guide uses it.";
    }) (lib.attrNames cfg.backups)
    ++ map ({
      option,
      file,
    }: {
      wrong = !builtins.pathExists (cfg.access + "/${file}");
      message = "${option}: the file `${file}` is not in the directory `access`. Encrypt it to the recipient that `split` printed, and add it to git.";
    })
    files
    ++ map (vault: {
      wrong = !lib.any (step: step.kind == "restore" && step.id == vault.data) (lib.take (lib.lists.findFirstIndex (step: step.kind == "vaultwarden") 0 steps) steps);
      message = "guide: the step `${vault.id}` opens the data of `${vault.data}`, but no `restore` step before it has that id.";
    })
    vaults;
}
