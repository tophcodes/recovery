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
