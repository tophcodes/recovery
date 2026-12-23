# Cards, scenarios and identifiers: what passes, what fails with which
# message, and what an identifier follows. Evaluates to the list of cases that
# went differently.
{
  lib,
  recovery,
}: let
  exit = card: {
    label = "On";
    inherit card;
  };
  # A binder alone, without shares, backups or a guide.
  good = {
    cards = {
      A-01 = {
        title = "First";
        index = ["entry"];
        exits = [(exit "A-02")];
      };
      A-02 = {
        title = "Second";
        index = ["entry"];
        helper = "someone";
      };
      B-01 = {
        title = "Question";
        index = ["entry"];
        answer.text = "Answer";
      };
    };
    scenarios.case = {
      title = "Case";
      reader = "reader";
      first = "A-01";
      goals = ["A-02"];
    };
    numbers = {
      A-01 = "used";
      A-02 = "used";
      A-09 = "removed";
      B-01 = "used";
    };
    crossReferences.word = "entry";
    handbooks = {
      A.title = "Handbook";
      B.title = "Other";
    };
    facts.host.repository = "s3:somewhere";
  };
  configOf = change: (recovery.evaluate (lib.recursiveUpdate good change)).config;
  failuresOf = change: recovery.failures (configOf change) "binder";
  step = step: {cards.A-01.steps = [({text = "text";} // step)];};
  another = card: {
    cards.A-03 = {index = ["entry"];} // card;
    numbers.A-03 = "used";
  };
  sprite = {
    pose = "wave";
    expression = "joy";
  };
  maintenance = {
    intervalDays = 365;
    dueEarly = [];
  };

  # Each change gives exactly this one message.
  fails = {
    "cards.A-02: the exit `On` leads to `A-04`, which is no card." = {
      cards.A-02 = {
        exits = [(exit "A-04")];
        end = true;
      };
    };
    "scenarios.case: no way leads from `A-01` to its goal `A-04`." = {scenarios.case.goals = ["A-04"];};
    "scenarios.case: no way leads from `A-01` to its goal `B-01`." = {scenarios.case.goals = ["B-01"];};
    "cards.A-03: a dead end. Give it an exit that leads to a card where the way ends, a `helper`, or `end = true`." = another {title = "Third";};
    "cards.A-03: a dead end. Give it an exit that leads to a card where the way ends, a `helper`, or `end = true`. " = another {
      title = "A duty";
      inherit maintenance;
    };
    "cards.A-01: it reuses the number of a removed card. Take a new one." = {numbers.A-01 = "removed";};
    "cards.A-01: it uses `@host.nothing@`, which `facts` does not have." = step {command = "restic -r @host.nothing@";};
    "cards.B-01: it uses `@host.nothing@`, which `facts` does not have." = {cards.B-01.answer.text = "@host.nothing@";};
    "cards.A-01: step 1 has a sprite beside its warning. Remove one of them." = step {
      warning = "warning";
      inherit sprite;
    };
    "scenarios.case: step 1 has a sprite beside its warning. Remove one of them." = {
      scenarios.case.steps = [
        {
          text = "text";
          warning = "warning";
          inherit sprite;
        }
      ];
    };
    "cards.A-01: it has a sprite beside its warning. Remove one of them." = {
      cards.A-01 = {
        warning = "warning";
        greeting = {
          text = "Hello";
          inherit sprite;
        };
      };
    };
    "cards.A-01: it mentions the card `A-04`, which does not exist." = step {text = "take A-04";};
    "scenarios.case: it mentions the card `A-04`, which does not exist." = {
      scenarios.case.pamphlet = {
        text = "text";
        proceed = "go on with A-01";
        stop = "take A-04";
      };
    };
    "scenarios.case: it uses the fact `@host.repository@`. Facts belong on a card." = {scenarios.case.needs = ["@host.repository@"];};
    "cards.A-03: its number is missing in `numbers`. Add it as \"used\"." = {
      cards.A-03 = {
        title = "Third";
        index = ["entry"];
        end = true;
      };
    };
    "numbers.A-03: there is no such card. If it is gone for good, write \"removed\"." = {numbers.A-03 = "used";};
    "handbooks.long: a handbook is named by one letter from A to Z." = {handbooks.long.title = "Long";};
    "cards.A-01: it has no index term." = {cards.A-01.index = [];};
    "crossReferences.word: it leads to `nothing`, which no card has as an index term." = {crossReferences.word = "nothing";};
    "cards.B-01: it has an answer and also steps or an interval. Make two cards of it." = {cards.B-01.steps = [{text = "text";}];};
    "cards.B-01: it has an answer and also steps or an interval. Make two cards of it. " = {cards.B-01 = {inherit maintenance;};};
    "binder.extraParts.sheet: its `values` contain a store path, so the identifier would change with every commit." = {
      binder.extraParts.sheet.values.file = "${builtins.toFile "file" "text"}";
    };
    "texts.paper_see: there is no value for `{number}` in this text." = {texts.paper_see = "SEE {number}";};
  };
  # Changes that come with a second message: the first of them.
  failsAmongOthers = {
    "cards.X-01: there is no handbook `X`. There are: `A`, `B`." = {
      cards.X-01 = {
        title = "Third";
        end = true;
      };
    };
    "cards.A1: no scenario leads there, and no handbook prints it. A handbook prints numbers such as A-01." = {
      cards.A1 = {
        title = "Third";
        end = true;
      };
    };
    "cards.A-02: a handbook prints it, but its exit `On` leads to `somewhere`, which is on no page." = {
      cards.A-02.exits = [(exit "somewhere")];
      cards.somewhere = {
        title = "Third";
        end = true;
      };
    };
    "scenarios.case: its envelope would start with `inside`, which no handbook prints. Set `first` to a printed card, and `start` for the screen." = {
      scenarios.case = {
        first = "inside";
        goals = [];
      };
      cards.inside = {
        title = "Third";
        exits = [(exit "A-01")];
      };
    };
  };
  passes = {
    "the binder itself" = {};
    "a known fact" = step {command = "restic -r @host.repository@";};
    "an explanation, which needs neither exit nor helper" = another {
      title = "Why?";
      answer.text = "So.";
    };
    "a duty with a helper" = another {
      title = "A duty";
      helper = "someone";
      inherit maintenance;
    };
    "an address with an @, which is no fact" = step {command = "ssh someone@host";};
    "a number of another kind" = step {text = "Take a USB-32 cable.";};
  };

  identifiers = change: (configOf change).binder.identifiers;
  # The parts whose identifier a change touches.
  touched = change: let
    before = identifiers {};
    after = identifiers change;
  in
    lib.filter (part: before.${part} or null != after.${part}) (lib.attrNames after);
  follows = {
    "a changed answer changes its handbook" = {
      change = {cards.B-01.answer.text = "changed";};
      parts = ["handbook-B"];
    };
    "a fact changes the handbook that prints it" = {
      change = {
        cards.B-01.answer.text = "@host.repository@";
        facts.host.repository = "s3:elsewhere";
      };
      parts = ["handbook-B"];
    };
    "a fact on no card changes nothing" = {
      change = {facts.host.repository = "s3:elsewhere";};
      parts = [];
    };
    "a new card changes its handbook" = {
      change = another {
        title = "Third";
        end = true;
      };
      parts = ["handbook-A"];
    };
    "a changed title changes its handbook" = {
      change = {handbooks.A.title = "renamed";};
      parts = ["handbook-A"];
    };
    "a changed rule changes the envelope" = {
      change = {scenarios.case.openWhen = "now";};
      parts = ["envelope-case"];
    };
    "index terms, looks, labels and what only the screen shows change nothing" = {
      change = {
        cards.A-01 = {
          index = ["entry" "other"];
          shortTitle = "1st";
          help = "Help";
        };
        scenarios.case = {
          text = "text";
          order = 5;
        };
        binder = {
          title = "Binder";
          revision = "1234567";
          fonts.text = "Other";
        };
        texts.paper_see = "GO TO {card}";
        sprites.enable = false;
      };
      parts = [];
    };
  };
  file = builtins.toFile "file";
  sheet = files: values:
    (identifiers {
      binder.extraParts.sheet = {inherit files values;};
    }).sheet;
  base = sheet {secret = file "ciphertext";} {recipients = ["age1first"];};
  room =
    (configOf {
      cards.A-01.steps = [{text = "from @host.repository@";}];
    }).adventure.rooms.A-01;
in
  lib.concatLists (lib.mapAttrsToList (message: change:
      lib.optional (failuresOf change != [(lib.trim message)])
      "expected only: ${message}; got: ${toString (failuresOf change)}")
    fails)
  ++ lib.concatLists (lib.mapAttrsToList (message: change:
      lib.optional (!lib.elem message (failuresOf change))
      "missing: ${message}; got: ${toString (failuresOf change)}")
    failsAmongOthers)
  ++ lib.concatLists (lib.mapAttrsToList (name: change:
      lib.optional (failuresOf change != []) "refused: ${name}: ${toString (failuresOf change)}")
    passes)
  ++ lib.concatLists (lib.mapAttrsToList (name: case:
      lib.optional (touched case.change != case.parts) "not so: ${name}; changed: ${toString (touched case.change)}")
    follows)
  ++ lib.optional (builtins.match "[0-9a-f]{8}" base == null) "the identifier has no eight digits: ${base}"
  ++ lib.optional (base != sheet {secret = file "ciphertext";} {recipients = ["age1first"];}) "the same content gives another identifier"
  ++ lib.optional (base == sheet {secret = file "other";} {recipients = ["age1first"];}) "a changed file keeps the identifier"
  ++ lib.optional (base == sheet {secret = file "ciphertext";} {recipients = ["age1second"];}) "a changed recipient keeps the identifier"
  ++ lib.optional (builtins.hasContext base) "the identifier names a store path"
  ++ lib.optional ((lib.head room.steps).text != "from s3:somewhere") "the screen shows no facts"
