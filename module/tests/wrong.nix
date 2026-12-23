# Wrong configurations and the message each one has to give. Evaluates to the
# list of cases that went differently.
{
  lib,
  pkgs,
  recovery,
  folderExample,
}: let
  changed = change: {imports = [folderExample change];};
  messages = change: recovery.failures (recovery.evaluate (changed change)).config {};
  step = lib.head (import folderExample {inherit lib;}).guide;
  guide = steps: {guide = lib.mkForce steps;};

  # Two rooms that work, with some of it replaced.
  place = rooms: {
    scenarios = [
      {
        id = "all";
        title = "All";
        start = "ready";
      }
      {
        id = "short";
        title = "Short";
        start = "A-1";
      }
    ];
    rooms =
      lib.recursiveUpdate {
        "A-1" = {
          title = "First";
          exits = [
            {
              label = "On";
              to = "A-2";
            }
          ];
        };
        "A-2" = {
          title = "Last";
          end = true;
        };
      }
      rooms;
  };
  exit = to: [
    {
      label = "On";
      inherit to;
    }
  ];

  cases = {
    "nobody could rebuild the key" = {shares.threshold = lib.mkForce 4;};
    "7 groups of 4 digits do not fit into a line of 36 characters with its check characters" = {shares.groupsPerLine = 7;};
    "8 groups of 4 digits do not fit into a line of 36 characters." = {
      shares = {
        groupsPerLine = 8;
        checkCharacters = false;
      };
    };
    "the id `photos` appears more than once" = guide [step step];
    "more than one step restores into the folder `photos`" = guide [
      step
      {
        restore =
          step.restore
          // {
            id = "again";
            folder = "photos";
          };
      }
    ];
    "uses the backup `videos`, which `backups` does not declare. It declares: `photos`" = guide [step {restore.backup = "videos";}];
    "backups.photos: no step of the guide uses it" = guide [{text.text = "Hello";}];
    "backups.photos.passwordFile: the file `none.age` is not in the directory" = {backups.photos.passwordFile = lib.mkForce "none.age";};
    "no `restore` step before it has that id" = guide [{vaultwarden.data = "photos";} step];
    "only one `vaultwarden` step" = guide [
      step
      {vaultwarden.data = "photos";}
      {
        vaultwarden = {
          id = "other";
          data = "photos";
        };
      }
    ];
    "15 steps do not fit" = guide ([step]
      ++ lib.genList (n: {
        text = {
          id = "text-${toString n}";
          text = "Hello";
        };
      })
      14);
    "the menu would have 10 entries" = guide (lib.genList (n: {
        restore = {
          id = "photos-${toString n}";
          backup = "photos";
        };
      })
      7);
    "rooms.A-1: the exit `On` leads to `A-3`, which is no room" = place {
      "A-1".exits = exit "A-3";
      "A-2" = {
        end = true;
        exits = exit "A-1";
      };
    };
    "rooms.A-3: no scenario leads there" = place {
      "A-3" = {
        title = "Alone";
        end = true;
      };
    };
    "rooms.A-2: a dead end" = place {"A-2".end = false;};
    # A circle without a way out is a dead end too.
    "rooms.A-1: a dead end" = place {
      "A-2" = {
        end = false;
        exits = exit "A-1";
      };
    };
    "scenarios.short: it starts in `A-9`, which is no room" = lib.recursiveUpdate (place {}) {
      scenarios = [
        {
          id = "short";
          title = "Short";
          start = "A-9";
        }
      ];
    };
    "the id `short` appears more than once" = {
      scenarios =
        lib.genList (_: {
          id = "short";
          title = "Short";
          start = "ready";
        })
        2;
    };
    "rooms.shares: the recovery already has a room with this id" = place {
      "A-1".exits = exit "shares";
      shares = {
        title = "Mine";
        end = true;
      };
    };
    "rooms.A-1: it runs `videos`, which is no step of the guide" = place {"A-1".run = "videos";};
    "rooms.A-1: a room that runs a step has one exit, and no steps to read" = place {
      "A-1" = {
        run = "photos";
        steps = [{text = "Read";}];
      };
    };
    "scenarios: none leads to `photos` of the guide" = {
      scenarios = [
        {
          id = "short";
          title = "Short";
          start = "A-1";
        }
      ];
      rooms."A-1" = {
        title = "Only";
        end = true;
      };
    };
    "rooms.A-1: 7 exits do not fit, 6 do" = place {"A-1".exits = lib.genList (_: lib.head (exit "A-2")) 7;};
    "texts.needs: there is no value for `{shares}`" = {texts.needs = "You need {shares} cards.";};
    "the same number of lines" = {
      sprites.frames = {
        wave = [["a" "b"]];
        carry = [["a"]];
      };
    };
  };

  # The module system words these messages, so only the refusal counts.
  refused = {
    "a failing case" = cases."nobody could rebuild the key";
    "an unknown option" = {shares.minimum = 2;};
    "shares in the configuration" = {shares.values = ["spare-1-00"];};
    "a demo in the configuration" = {demo = true;};
    "an unknown pose" = place {"A-1".sprite.pose = "sleep";};
    "an unknown option of a room" = place {"A-1".exit = "A-2";};
    "an unknown text" = {texts.welcome = "Hello";};
    "an unknown kind of step" = guide [{download = {};}];
    "an unknown option of a step" = guide [{restore = step.restore // {directory = "x";};}];
    "a command outside of the store" = guide [step {command.program = "/bin/sh";}];
  };
  evaluates = package: (builtins.tryEval package.drvPath).success;
  accepts = change: evaluates (recovery.mkRecovery pkgs (changed change)).recovery;

  tables = lib.genAttrs ["de" "en"] (name: lib.importTOML (../texts + "/${name}.toml"));
  words = text: lib.naturalSort (lib.unique (lib.concatLists (lib.filter lib.isList (builtins.split "\\{([a-z_]+)}" text))));
in
  lib.concatLists (lib.mapAttrsToList (message: change:
      lib.optional (!lib.any (lib.hasInfix message) (messages change))
      "missing: ${message}; got: ${toString (messages change)}")
    cases)
  ++ lib.concatLists (lib.mapAttrsToList (name: change:
      lib.optional (accepts change) "accepted: ${name}")
    refused)
  ++ lib.optional (!accepts {}) "refused: the example itself"
  ++ lib.optional (!accepts (place {})) "refused: two rooms: ${toString (messages (place {}))}"
  # A room may lead into the recovery.
  ++ lib.optional (!accepts (place {
    "A-2" = {
      exits = exit "ready";
      end = false;
    };
  })) "refused: a way into the recovery"
  # A configuration with nothing but a guide gets one scenario with its steps.
  ++ (let
    data = (recovery.evaluate folderExample).config.adventure;
    line = lib.concatStringsSep " " (map (id: "${id}>${lib.concatMapStringsSep "," (e: e.to) data.rooms.${id}.exits}") ["ready" "shares" "access" "photos" "menu"]);
  in
    lib.optional (map (s: s.id) data.scenarios != ["recovery"] || line != "ready>shares shares>access access>photos photos>menu menu>") "the scenario of the guide: ${line}")
  # The shares come before the access data, which needs their recipient.
  ++ lib.optional (!evaluates (recovery.mkRecovery pkgs (changed {access = lib.mkForce ./.;})).split) "split needs the access data"
  # A new project from the template lacks nothing else.
  ++ (let
    found = recovery.failures (recovery.evaluate ../../templates/default/recovery.nix).config {};
  in
    lib.optional (lib.length found != 1 || !lib.hasPrefix "backups.documents.passwordFile" (lib.head found)) "the template: ${toString found}")
  ++ lib.optional (lib.attrNames tables.de != lib.attrNames tables.en) "the languages have different texts"
  ++ lib.concatMap (key:
    lib.optional (words tables.de.${key} != words tables.en.${key}) "different values in the text ${key}")
  (lib.attrNames tables.en)
