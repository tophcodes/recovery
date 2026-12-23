# Cards, for the screen and for paper. On the screen a card is a room, on paper
# a page of a handbook. Scenarios lead through them, and an envelope on paper
# belongs to a scenario. Everything is plain data.
{
  lib,
  config,
  options,
  ...
}: let
  inherit (lib) mkOption types;
  number = "[A-Z]-[0-9]{2}";
  id = types.strMatching "[A-Za-z0-9][A-Za-z0-9._-]*";
  figures = lib.importJSON ../packages/recovery/recovery/poses.json;
  quoted = list: lib.concatMapStringsSep ", " (x: "`${x}`") list;

  text = description:
    mkOption {
      type = types.str;
      inherit description;
    };
  words = description: text description // {default = "";};
  sentence = description:
    mkOption {
      type = types.nullOr types.str;
      default = null;
      inherit description;
    };
  listOf = type: description:
    mkOption {
      type = types.listOf type;
      default = [];
      inherit description;
    };
  record = options: types.submodule {inherit options;};
  maybe = options: description:
    mkOption {
      type = types.nullOr (record options);
      default = null;
      inherit description;
    };

  sprite = description:
    maybe {
      pose = mkOption {
        type = types.enum (lib.attrNames figures.arms);
        default = "wave";
        description = "What the sprite does.";
      };
      expression = mkOption {
        type = types.enum figures.expressions;
        default = "wide";
        description = "How the sprite looks.";
      };
    }
    description;
  greeting = maybe {
    text = text "What the sprite says.";
    sprite = sprite "The sprite that says it. Without one, paper shows only the bubble and the screen a waving sprite.";
  };

  steps = listOf (record {
    text = text "One thing to do.";
    command = sentence "What to type, one command per line.";
    warning = sentence "Something that can go wrong at this step.";
    sprite = sprite "A sprite beside the step, on paper only. Not possible beside a warning.";
  });

  card = types.submodule ({config, ...}: {
    options = {
      title = text "Title of the card.";
      shortTitle = mkOption {
        type = types.str;
        default = config.title;
        defaultText = lib.literalMD "the `title`";
        description = "Title in the progress line on the screen, which shows 15 characters.";
      };
      text = words "Text at the top. An empty line begins a new paragraph.";
      warning = sentence "Something that can go wrong with this card as a whole.";
      greeting = greeting "What a sprite says at the top. The screen leaves it out beside warnings.";
      answer =
        maybe {
          text = text "The answer.";
          sprite = sprite "The sprite that gives the answer on paper.";
        }
        "Makes this an explanation: the title asks, the answer explains. Such a card has no steps.";
      maintenance =
        maybe {
          intervalDays = mkOption {
            type = types.ints.positive;
            description = "Days after which it is due again.";
          };
          dueEarly = mkOption {
            type = types.listOf types.str;
            description = "Events that make it due earlier. An empty list says that there are none.";
          };
        }
        "Makes this a recurring duty. Its steps get boxes to tick.";
      needs = listOf types.str "What the reader needs in hand.";
      steps = steps "What to do, in order.";
      checklist = mkOption {
        type = types.bool;
        default = config.maintenance != null;
        defaultText = lib.literalMD "true for a card with `maintenance`";
        description = "Whether the reader ticks off the steps.";
      };
      exits =
        listOf (record {
          label = text "What the reader finds, or chooses.";
          card = text "The `id` of the card to go on with.";
        })
        "The ways out. The progress line on the screen follows the first one. The screen fits 6.";
      helper = sentence "Whom to ask when nothing on the card fits. Name a role, such as someone with a share card.";
      end = mkOption {
        type = types.bool;
        default = config.answer != null || (config.exits == [] && config.helper != null);
        defaultText = lib.literalMD "true for a card with an `answer`, and for one with a `helper` and no exits";
        description = "Whether the way may end here. Every card needs a way to such a card, or to one with a `helper`.";
      };
      index = listOf types.str "Terms under which an index lists the card. Cards of a handbook need one.";
      help = sentence "What the help key shows first.";
      run = mkOption {
        type = types.nullOr types.str;
        default = null;
        example = "photos";
        description = ''
          On the screen, the `id` of a step of the guide that runs here, or
          `shares`, `access` or `menu`. After a success the program goes on
          through the first exit. If the backups are still closed, it asks for
          the shares first. Steps and further exits are for paper then, so they
          need a card of a handbook.
        '';
      };
    };
  });

  scenario = types.submodule ({config, ...}: {
    options = {
      title = text "Title in the list and on the envelope.";
      order = mkOption {
        type = types.int;
        default = 100;
        description = "Place in the list on the screen, the lowest first. Equal ones follow by name.";
      };
      text = words "What the scenario is for, shown beside the list.";
      greeting = greeting "What a sprite says beside the list.";
      first = text "The `id` of the first card. The recovery itself starts in `ready`.";
      start = mkOption {
        type = types.str;
        default = config.first;
        defaultText = lib.literalMD "the same as `first`";
        description = "Where the scenario starts on the screen, if not in the first printed card.";
      };
      goals = listOf types.str "Cards that the reader has to be able to reach from `first`.";
      reader = sentence "For whom the envelope is. A scenario without a reader gets no envelope.";
      openWhen = sentence "When to open the envelope, printed on its outside.";
      pamphlet =
        maybe {
          text = text "What lies in the envelope and how to use it.";
          proceed = text "When to go on.";
          stop = text "When to stop and put everything back.";
          sprite = sprite "The sprite on the sheet.";
        }
        "The sheet that lies on top in the envelope.";
      letter =
        maybe {
          openWhen = text "When to open the letter, printed on its outside.";
          greeting = greeting "What a sprite says at the top of the letter.";
        }
        "The outside of the letter in the envelope. The letter itself prints `needs`, `steps` and the first card.";
      needs = listOf types.str "What the reader needs in hand, for the letter.";
      steps = steps "What to do before the first card, for the letter.";
    };
  });

  # --- card files

  tomlFiles = directory:
    lib.optionalAttrs (builtins.pathExists directory)
    (lib.mapAttrs' (name: _: lib.nameValuePair (lib.removeSuffix ".toml" name) (directory + "/${name}"))
      (lib.filterAttrs (name: _: lib.hasSuffix ".toml" name) (builtins.readDir directory)));
  # A module, so that an error in it names the file.
  read = file: _: {
    _file = file;
    config = lib.importTOML file;
  };
  fromFile = name: let
    file = config.cardFiles + "/${name}.toml";
  in
    lib.mkIf (config.cardFiles != null && builtins.pathExists file) (lib.importTOML file);
  fromDirectory = name: let
    files = tomlFiles (config.cardFiles + "/${name}");
  in
    lib.mkIf (config.cardFiles != null && files != {}) (lib.mapAttrs (_: read) files);

  # --- strings, facts and numbers

  strings = value:
    if lib.isString value
    then [value]
    else if lib.isList value
    then lib.concatMap strings value
    else if lib.isAttrs value
    then lib.concatMap strings (lib.attrValues value)
    else [];
  mapStrings = f: value:
    if lib.isString value
    then f value
    else if lib.isList value
    then map (mapStrings f) value
    else if lib.isAttrs value
    then lib.mapAttrs (_: mapStrings f) value
    else value;
  matches = pattern: string: map lib.last (lib.filter lib.isList (builtins.split pattern string));

  factPattern = "@([A-Za-z0-9-]+\\.[A-Za-z0-9]+)@";
  factsIn = value: lib.unique (lib.concatMap (matches factPattern) (strings value));
  lookup = name: lib.attrByPath (lib.splitString "." name) null config.facts;
  fill = mapStrings (string:
    lib.concatMapStrings (part:
      if lib.isList part
      then lib.concatStringsSep "\n" (lib.toList (lookup (lib.head part)))
      else part) (builtins.split factPattern string));

  isNumber = id: builtins.match number id != null;
  letterOf = lib.substring 0 1;
  # Whether a handbook prints the card.
  printed = id: isNumber id && config.handbooks ? ${letterOf id};
  # Mentions such as "take card A-02". Other letters may mean anything.
  mentioned = value: lib.unique (lib.filter printed (lib.concatMap (matches "(^|[^A-Za-z0-9])(${number})") (strings value)));

  # --- identifiers

  # Without what is empty, so a new option changes no identifier.
  filled = value:
    if lib.isAttrs value
    then lib.filterAttrs (_: v: !lib.elem v [null [] {} "" false]) (lib.mapAttrs (_: filled) value)
    else if lib.isList value
    then map filled value
    else value;
  onPaper = card: filled (removeAttrs card ["index" "shortTitle" "checklist" "help" "run" "end"] // {checklist = card.checklist && card.maintenance == null;});
  inEnvelope = scenario: filled (removeAttrs scenario ["order" "text" "greeting" "start" "goals"]);
  identifier = {
    files ? {},
    values ? {},
  }:
    lib.substring 0 8 (builtins.hashString "sha256" (builtins.toJSON {
      files = lib.mapAttrs (_: builtins.hashFile "sha256") files;
      inherit values;
    }));
  handbookCards = letter: lib.filterAttrs (id: _: printed id && letterOf id == letter) config.cards;
  envelopes = lib.filterAttrs (_: scenario: scenario.reader != null) config.scenarios;

  # --- the recovery as cards: preparing, shares, access data, guide, menu

  hasGuide = options.guide.isDefined;
  numbered = lib.replaceStrings ["{threshold}" "{total}"] (map toString [config.shares.threshold config.shares.total]);
  guide = lib.optionals hasGuide (map (entry: lib.head (lib.attrValues entry)) config.guide);
  line =
    [
      {
        id = "ready";
        card = {
          title = config.texts.title_ready;
          text = "${config.texts.intro}\n${numbered config.texts.needs}";
          greeting = {
            text = config.texts.greeting;
            sprite.expression = "joy";
          };
        };
        label = config.texts.ready;
      }
      {
        id = "shares";
        card = {
          title = config.texts.title_shares;
          help = config.texts.help_shares;
          run = "shares";
        };
      }
      {
        id = "access";
        card = {
          title = config.texts.title_access;
          run = "access";
        };
      }
    ]
    ++ map (step: {
      inherit (step) id;
      card = {
        inherit (step) title help;
        run = step.id;
      };
    })
    guide
    ++ [
      {
        id = "menu";
        card = {
          title = config.texts.title_menu;
          run = "menu";
          end = true;
        };
      }
    ];
  recoveryCards = lib.listToAttrs (lib.zipListsWith (here: next:
      lib.nameValuePair here.id (here.card
        // lib.optionalAttrs (next != null) {
          exits = [
            {
              label = here.label or config.texts.do_continue;
              card = next.id;
            }
          ];
        }))
    line (lib.tail line ++ [null]));

  # --- the graph

  all = config.recoveryCards // config.cards;
  known = id: all ? ${id};
  # All cards that can be reached from some.
  from = starts:
    map (entry: entry.key) (lib.genericClosure {
      startSet = map (key: {inherit key;}) (lib.filter known starts);
      operator = entry: map (exit: {key = exit.card;}) (lib.filter (exit: known exit.card) all.${entry.key}.exits);
    });
  reached = from (map (scenario: scenario.start) (lib.attrValues config.scenarios));

  # A card as the screen takes it.
  room = id: raw: let
    card = fill raw;
    duty = lib.optionals (card.maintenance != null) ([
        (lib.replaceStrings ["{days}"] [(toString card.maintenance.intervalDays)] config.texts.card_duty)
      ]
      ++ lib.optional (card.maintenance.dueEarly != []) config.texts.card_due_early
      ++ map (event: "- ${event}") card.maintenance.dueEarly);
  in {
    inherit (card) title shortTitle warning needs checklist helper help run end;
    text = lib.concatStringsSep "\n" (lib.filter (part: part != "") ([card.text] ++ lib.optional (card.answer != null) card.answer.text ++ duty));
    steps = map (step: {inherit (step) text command warning;}) card.steps;
    greeting = card.greeting.text or null;
    sprite = look card.greeting;
    exits =
      map (exit: {
        inherit (exit) label;
        to = exit.card;
      })
      card.exits;
    number = config.cards ? ${id};
  };
  look = greeting:
    if greeting.sprite or null != null
    then greeting.sprite
    else {
      pose = "wave";
      expression = "wide";
    };
in {
  options = {
    cardFiles = mkOption {
      type = types.nullOr types.path;
      default = null;
      example = lib.literalExpression "./binder";
      description = ''
        Directory with cards and scenarios as TOML: `cards/<id>.toml`,
        `scenarios/<id>.toml`, and `handbooks.toml`, `numbers.toml` and
        `cross-references.toml`. The files have the fields of the options
        `cards`, `scenarios`, `handbooks`, `numbers` and `crossReferences`, and
        add to them.
      '';
    };
    cards = mkOption {
      type = types.attrsOf card;
      default = {};
      example = lib.literalExpression ''
        {
          "P-01" = {
            title = "Look around";
            exits = [ { label = "The street is dark"; card = "P-02"; } ];
          };
          "P-02" = { title = "Wait"; end = true; };
        }
      '';
      description = ''
        The cards by `id`. A scenario leads through them on the screen. An `id`
        such as `P-01` is a number, and the handbook `P` prints it. The recovery
        has the cards `ready`, `shares`, `access`, one for each step of the guide
        under the step's `id`, and `menu`. On the screen, exits may lead there.
      '';
    };
    scenarios = mkOption {
      type = types.attrsOf scenario;
      default = lib.optionalAttrs hasGuide {
        recovery = {
          title = config.texts.scenario_title;
          text = config.texts.intro;
          greeting = {
            text = config.texts.scenario_greeting;
            sprite = {
              pose = "carry";
              expression = "joy";
            };
          };
          first = "ready";
        };
      };
      defaultText = lib.literalMD "one scenario `recovery` that runs the guide";
      example = lib.literalExpression ''
        {
          recovery = { title = "Everything is gone"; order = 1; first = "ready"; };
          power = { title = "No power"; first = "P-01"; };
        }
      '';
      description = "What the reader can choose after the start screen, and what envelopes are for. Scenarios of your own replace the default, so name the recovery among them.";
    };
    handbooks = mkOption {
      type = types.attrsOf (record {title = text "Title of the handbook.";});
      default = {};
      example = lib.literalExpression ''{ P.title = "Power"; }'';
      description = "The printed handbooks by letter. A handbook prints the cards whose number starts with its letter.";
    };
    numbers = mkOption {
      type = types.attrsOf (types.enum ["used" "removed"]);
      default = {};
      example = lib.literalExpression ''{ "P-01" = "used"; "P-09" = "removed"; }'';
      description = "Every card number that a handbook ever had. When a card goes, its number stays here as `removed`, because old paper may still name it.";
    };
    crossReferences = mkOption {
      type = types.attrsOf types.str;
      default = {};
      example = lib.literalExpression ''{ Fuse = "Power"; }'';
      description = "Further words for an index, each with the index term of a card.";
    };
    facts = mkOption {
      type = types.attrsOf (types.attrsOf (types.either types.str (types.listOf types.str)));
      default = {};
      example = lib.literalExpression ''{ server.path = "/var/lib/photos"; }'';
      description = "Values that cards take from your configuration: `@server.path@` in any text of a card stands for this one. A list gives one line per item.";
    };
    binder = {
      title = sentence "Name of the binder, printed at the foot of every page.";
      revision = sentence "Version of the texts, printed on every part. A short commit hash fits.";
      fonts = {
        text = mkOption {
          type = types.str;
          default = "Courier Prime";
          description = "Font of the texts. The layout needs one with characters of equal width.";
        };
        display = mkOption {
          type = types.str;
          default = "Departure Mono";
          description = "Font of numbers, labels and headings in boxes.";
        };
        packages = mkOption {
          type = types.nullOr (types.listOf types.package);
          default = null;
          defaultText = lib.literalMD "the packages of the two default fonts";
          description = "Packages with the fonts. No font of the computer is used.";
        };
      };
      extraParts = mkOption {
        type = types.attrsOf (record {
          files = mkOption {
            type = types.attrsOf types.path;
            default = {};
            description = "Files whose content counts, for example encrypted ones.";
          };
          values = mkOption {
            type = types.attrsOf types.raw;
            default = {};
            description = "Other data that counts, for example recipients. It may contain no store path, which would change with every commit.";
          };
        });
        default = {};
        example = lib.literalExpression ''{ credential-sheet = { files.vault = ./access/vault.age; values.recipients = [ "age1..." ]; }; }'';
        description = "Printed parts from elsewhere that also need an identifier.";
      };
      identifiers = mkOption {
        type = types.attrsOf types.str;
        readOnly = true;
        defaultText = lib.literalMD "computed";
        description = ''
          Eight digits for every printed part: `handbook-P`, `envelope-power`
          and the names in `extraParts`. An identifier changes only with what
          the part says. Layout, tools, index terms and what only the screen
          shows leave it alone, so it tells an outdated copy from a current one.
        '';
      };
    };

    recoveryCards = mkOption {
      internal = true;
      readOnly = true;
      type = types.attrsOf card;
      description = "The cards of the recovery itself.";
    };
    adventure = mkOption {
      internal = true;
      readOnly = true;
      type = types.raw;
      description = "What the program gets: all scenarios and the rooms they reach.";
    };
    hasGuide = mkOption {
      internal = true;
      readOnly = true;
      type = types.bool;
      description = "Whether there is a recovery to run. A configuration may consist of a binder alone.";
    };
    look = mkOption {
      internal = true;
      readOnly = true;
      type = types.raw;
      description = "What every page template gets: labels and fonts.";
    };
    paper = mkOption {
      internal = true;
      readOnly = true;
      type = types.raw;
      description = "What handbooks and envelopes print.";
    };
    cardProblems = mkOption {
      internal = true;
      readOnly = true;
      type = types.listOf types.raw;
      description = "What is wrong with cards and scenarios.";
    };
  };

  config = {
    cards = fromDirectory "cards";
    scenarios = fromDirectory "scenarios";
    handbooks = fromFile "handbooks";
    numbers = fromFile "numbers";
    crossReferences = fromFile "cross-references";

    recoveryCards = lib.optionalAttrs hasGuide recoveryCards;

    adventure = {
      scenarios =
        lib.sort (a: b: a.order < b.order || (a.order == b.order && a.id < b.id))
        (lib.mapAttrsToList (id: scenario: {
            inherit id;
            inherit (scenario) title order text start;
            greeting = scenario.greeting.text or null;
            sprite = look scenario.greeting;
          })
          config.scenarios);
      rooms = lib.mapAttrs room (lib.filterAttrs (id: _: lib.elem id reached) all);
    };

    inherit hasGuide;
    look = {
      inherit (config) language;
      inherit (config.binder) title revision;
      fonts = {inherit (config.binder.fonts) text display;};
      texts = lib.filterAttrs (key: _: lib.hasPrefix "paper_" key) config.texts;
    };
    paper = {
      inherit (config.binder) identifiers;
      inherit (config) handbooks;
      sprites = config.sprites.enable;
      cards = lib.mapAttrs (_: fill) (lib.filterAttrs (id: _: printed id) config.cards);
      scenarios = envelopes;
    };

    binder.identifiers =
      lib.mapAttrs' (letter: handbook: let
        cards = handbookCards letter;
      in
        lib.nameValuePair "handbook-${letter}" (identifier {
          values = {
            inherit (handbook) title;
            cards = lib.mapAttrs (_: onPaper) cards;
            facts = lib.genAttrs (factsIn (lib.attrValues cards)) lookup;
          };
        }))
      config.handbooks
      // lib.mapAttrs' (name: scenario:
        lib.nameValuePair "envelope-${name}" (identifier {values = inEnvelope scenario;}))
      envelopes
      // lib.mapAttrs (_: identifier) config.binder.extraParts;

    cardProblems = let
      problem = at: wrong: message: {
        inherit wrong;
        message = "${at}: ${message}";
      };
      besideWarning = at: steps:
        lib.imap1 (n: step: problem at (step.warning != null && step.sprite != null) "step ${toString n} has a sprite beside its warning. Remove one of them.")
        steps;
      # Cards named in a text have to exist.
      unknownNumbers = at: value:
        map (id: problem at (!config.cards ? ${id}) "it mentions the card `${id}`, which does not exist.") (mentioned value);
      runnable = ["shares" "access" "menu"] ++ map (step: step.id) guide;
      # Steps that a reader can get to, in their own card or in one of yours.
      used = reached ++ map (id: all.${id}.run) reached;
      forgotten = lib.filter (id: !lib.elem id used) (map (step: step.id) guide);
      terms = lib.concatMap (card: card.index) (lib.attrValues config.cards);

      ofCard = id: card: let
        at = "cards.${id}";
      in
        [
          (problem at (config.recoveryCards ? ${id}) "the recovery already has a card with this id.")
          (problem at (isNumber id && config.handbooks != {} && !printed id) "there is no handbook `${letterOf id}`. There are: ${quoted (lib.attrNames config.handbooks)}.")
          (problem at (!printed id && !lib.elem id reached) "no scenario leads there, and no handbook prints it. A handbook prints numbers such as A-01.")
          (problem at (!lib.any (id: all.${id}.end || all.${id}.helper != null) (from [id])) "a dead end. Give it an exit that leads to a card where the way ends, a `helper`, or `end = true`.")
          (problem at (lib.elem id reached && lib.length card.exits > 6) "${toString (lib.length card.exits)} exits do not fit on the screen, 6 do.")
          (problem at (hasGuide && card.run != null && !lib.elem card.run runnable) "it runs `${toString card.run}`, which is no step of the guide. There are: ${quoted runnable}.")
          (problem at (card.run != null && !printed id && (card.steps != [] || lib.length card.exits > 1)) "it runs a step, so its own steps and further exits would never show. Only a card of a handbook can have them, for paper.")
          (problem at (card.answer != null && (card.steps != [] || card.maintenance != null)) "it has an answer and also steps or an interval. Make two cards of it.")
          (problem at (card.warning != null && card.greeting.sprite or null != null) "it has a sprite beside its warning. Remove one of them.")
          (problem at (printed id && card.index == []) "it has no index term.")
          (problem at (printed id && !config.numbers ? ${id}) "its number is missing in `numbers`. Add it as \"used\".")
          (problem at (config.numbers.${id} or null == "removed") "it reuses the number of a removed card. Take a new one.")
        ]
        ++ map (exit: problem at (!known exit.card) "the exit `${exit.label}` leads to `${exit.card}`, which is no card.") card.exits
        ++ map (exit: problem at (known exit.card && printed id && !printed exit.card) "a handbook prints it, but its exit `${exit.label}` leads to `${exit.card}`, which is on no page.") card.exits
        ++ besideWarning at card.steps
        ++ unknownNumbers at (removeAttrs card ["exits"])
        ++ map (fact: problem at (lookup fact == null) "it uses `@${fact}@`, which `facts` does not have.") (factsIn card);

      ofScenario = id: scenario: let
        at = "scenarios.${id}";
      in
        [
          (problem at (!known scenario.first) "it starts in `${scenario.first}`, which is no card.")
          (problem at (known scenario.first && !known scenario.start) "it starts in `${scenario.start}`, which is no card.")
          (problem at (scenario.reader != null && known scenario.first && !printed scenario.first) "its envelope would start with `${scenario.first}`, which no handbook prints. Set `first` to a printed card, and `start` for the screen.")
        ]
        ++ map (goal: problem at (!lib.elem goal (from [scenario.first])) "no way leads from `${scenario.first}` to its goal `${goal}`.") scenario.goals
        ++ besideWarning at scenario.steps
        ++ unknownNumbers at (removeAttrs scenario ["first" "start" "goals"])
        # The envelope's identifier does not follow facts.
        ++ map (fact: problem at true "it uses the fact `@${fact}@`. Facts belong on a card.") (factsIn scenario);
    in
      lib.concatLists (lib.mapAttrsToList ofCard config.cards ++ lib.mapAttrsToList ofScenario config.scenarios)
      ++ [
        (problem "guide" (lib.any (step: lib.elem step.id ["ready" "shares" "access" "menu"]) guide) "`ready`, `shares`, `access` and `menu` are taken as ids. Set another `id` on the step.")
        (problem "scenarios" (forgotten != []) "none leads to ${quoted forgotten} of the guide. A scenario that starts in `ready` runs all of it.")
      ]
      ++ map (letter: problem "handbooks.${letter}" (builtins.match "[A-Z]" letter == null) "a handbook is named by one letter from A to Z.") (lib.attrNames config.handbooks)
      ++ map (id: problem "numbers.${id}" (config.numbers.${id} == "used" && !config.cards ? ${id}) "there is no such card. If it is gone for good, write \"removed\".") (lib.attrNames config.numbers)
      ++ lib.mapAttrsToList (word: term: problem "crossReferences.${word}" (!lib.elem term terms) "it leads to `${term}`, which no card has as an index term.") config.crossReferences
      ++ lib.mapAttrsToList (name: part: problem "binder.extraParts.${name}" (builtins.hasContext (builtins.toJSON part.values)) "its `values` contain a store path, so the identifier would change with every commit.") config.binder.extraParts;
  };
}
