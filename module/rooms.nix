# The adventure around the guide: scenarios to choose from, each a graph of
# rooms. Everything is plain data, so rooms can be generated.
{
  lib,
  config,
  ...
}: let
  inherit (lib) mkOption types;
  id = types.strMatching "[A-Za-z0-9][A-Za-z0-9._-]*";
  sentence = description:
    mkOption {
      type = types.nullOr types.str;
      default = null;
      inherit description;
    };
  words = description:
    mkOption {
      type = types.str;
      default = "";
      inherit description;
    };
  sprite = {
    pose = mkOption {
      type = types.enum ["rest" "wave" "cheer" "point" "carry" "shrug" "hide" "search"];
      default = "wave";
      description = "What the sprite does.";
    };
    expression = mkOption {
      type = types.enum ["joy" "wide" "wink" "curious" "startled" "calm"];
      default = "wide";
      description = "How the sprite looks.";
    };
  };

  scenario = types.submodule {
    options = {
      id = mkOption {
        type = id;
        description = "Name of the scenario. Printed instructions can refer to it.";
      };
      title = mkOption {
        type = types.str;
        description = "Title in the list.";
      };
      text = words "What the scenario is for, shown beside the list.";
      greeting = sentence "What the sprite says beside the list.";
      inherit sprite;
      start = mkOption {
        type = types.str;
        description = "The `id` of the first room. The recovery itself starts in `ready`.";
      };
    };
  };

  room = types.submodule {
    options = {
      title = mkOption {
        type = types.str;
        description = "Title of the room. The progress line shows its first 15 characters.";
      };
      text = words "Text at the top of the room.";
      warning = sentence "Something that can go wrong here. A room with a warning shows no sprite.";
      steps = mkOption {
        default = [];
        description = "What to do in this room, in order.";
        type = types.listOf (types.submodule {
          options = {
            text = mkOption {
              type = types.str;
              description = "One thing to do.";
            };
            command = sentence "A command to type, shown on a line of its own.";
            warning = sentence "Something that can go wrong at this step.";
          };
        });
      };
      checklist = mkOption {
        type = types.bool;
        default = false;
        description = "Whether the reader ticks off the steps.";
      };
      needs = mkOption {
        type = types.listOf types.str;
        default = [];
        description = "What the reader needs here.";
      };
      greeting = sentence "What the sprite says. Not shown beside a warning.";
      inherit sprite;
      help = sentence "What the help key shows first in this room.";
      run = mkOption {
        type = types.nullOr types.str;
        default = null;
        example = "photos";
        description = ''
          The `id` of a step of the guide that runs here, or `shares`, `access`
          or `menu`. After a success the program goes on through the exit. If
          the backups are still closed, it asks for the shares first.
        '';
      };
      exits = mkOption {
        default = [];
        description = "The ways out, at most 6. The progress line follows the first one.";
        type = types.listOf (types.submodule {
          options = {
            label = mkOption {
              type = types.str;
              description = "What the reader chooses.";
            };
            to = mkOption {
              type = types.str;
              description = "The `id` of the next room.";
            };
          };
        });
      };
      end = mkOption {
        type = types.bool;
        default = false;
        description = "Whether the way may end here. Every room needs a way to such a room.";
      };
    };
  };

  numbered = lib.replaceStrings ["{threshold}" "{total}"] (map toString [config.shares.threshold config.shares.total]);

  # The recovery as rooms: preparing, shares, access data, the guide, the menu.
  steps = map (entry: lib.head (lib.attrValues entry)) config.guide;
  line =
    [
      {
        id = "ready";
        room = {
          title = config.texts.title_ready;
          text = "${config.texts.intro}\n${numbered config.texts.needs}";
          greeting = config.texts.greeting;
          sprite.expression = "joy";
          exits = [{label = config.texts.ready;}];
        };
      }
      {
        id = "shares";
        room = {
          title = config.texts.title_shares;
          help = config.texts.help_shares;
          run = "shares";
        };
      }
      {
        id = "access";
        room = {
          title = config.texts.title_access;
          run = "access";
        };
      }
    ]
    ++ map (step: {
      inherit (step) id;
      room = {
        inherit (step) title help;
        run = step.id;
      };
    })
    steps
    ++ [
      {
        id = "menu";
        room = {
          title = config.texts.title_menu;
          run = "menu";
          end = true;
        };
      }
    ];
  recoveryRooms = lib.listToAttrs (lib.zipListsWith (here: next:
      lib.nameValuePair here.id (here.room
        // lib.optionalAttrs (next != null) {
          exits = [
            {
              inherit ((lib.head (here.room.exits or [{label = config.texts.do_continue;}]))) label;
              to = next.id;
            }
          ];
        }))
    line (lib.tail line ++ [null]));
in {
  options = {
    scenarios = mkOption {
      type = types.nonEmptyListOf scenario;
      default = [
        {
          id = "recovery";
          title = config.texts.scenario_title;
          text = config.texts.intro;
          greeting = config.texts.scenario_greeting;
          sprite = {
            pose = "carry";
            expression = "joy";
          };
          start = "ready";
        }
      ];
      defaultText = lib.literalMD "one scenario that runs the guide";
      example = lib.literalExpression ''
        [
          { id = "recovery"; title = "Everything is gone"; start = "ready"; }
          { id = "power"; title = "No power"; start = "P-01"; }
        ]
      '';
      description = "What the reader can choose after the start screen. A list of your own replaces the default, so name the recovery in it.";
    };
    rooms = mkOption {
      type = types.attrsOf room;
      default = {};
      example = lib.literalExpression ''
        {
          "P-01" = {
            title = "Look around";
            exits = [ { label = "The street is dark"; to = "P-02"; } ];
          };
          "P-02" = { title = "Wait"; end = true; };
        }
      '';
      description = ''
        The rooms of your scenarios by `id`. The recovery has the rooms `ready`,
        `shares`, `access`, one for each step of the guide under the step's
        `id`, and `menu`. Exits may lead there.
      '';
    };
    recoveryRooms = mkOption {
      internal = true;
      readOnly = true;
      type = types.attrsOf room;
      description = "The rooms of the recovery itself.";
    };
    adventure = mkOption {
      internal = true;
      readOnly = true;
      type = types.raw;
      description = "What the program gets: all scenarios and rooms.";
    };
  };

  config = {
    inherit recoveryRooms;
    adventure = {
      inherit (config) scenarios;
      rooms =
        lib.mapAttrs (_: room: room // {number = false;}) config.recoveryRooms
        // lib.mapAttrs (_: room: room // {number = true;}) config.rooms;
    };

    problems = let
      inherit (config.adventure) rooms scenarios;
      own = lib.attrNames config.rooms;
      known = to: rooms ? ${to};
      # All rooms that can be reached from some.
      from = starts:
        map (entry: entry.key) (lib.genericClosure {
          startSet = map (key: {inherit key;}) (lib.filter known starts);
          operator = entry: map (exit: {key = exit.to;}) (lib.filter (exit: known exit.to) rooms.${entry.key}.exits);
        });
      reached = from (map (scenario: scenario.start) scenarios);
      ids = map (scenario: scenario.id) scenarios;
      repeated = lib.unique (lib.filter (id: lib.count (other: other == id) ids > 1) ids);
      # Steps that a reader can get to, in their own room or in one of yours.
      used = reached ++ map (id: rooms.${id}.run) reached;
      forgotten = lib.filter (id: !lib.elem id used) (map (step: step.id) steps);
      runnable = ["shares" "access" "menu"] ++ map (step: step.id) steps;
    in
      [
        {
          wrong = repeated != [];
          message = "scenarios: the id ${lib.concatMapStringsSep ", " (x: "`${x}`") repeated} appears more than once.";
        }
        {
          wrong = lib.any (step: lib.elem step.id ["ready" "shares" "access" "menu"]) steps;
          message = "guide: `ready`, `shares`, `access` and `menu` are taken as ids. Set another `id` on the step.";
        }
      ]
      ++ [
        {
          wrong = forgotten != [];
          message = "scenarios: none leads to ${lib.concatMapStringsSep ", " (x: "`${x}`") forgotten} of the guide. A scenario that starts in `ready` runs all of it.";
        }
      ]
      ++ map (scenario: {
        wrong = !known scenario.start;
        message = "scenarios.${scenario.id}: it starts in `${scenario.start}`, which is no room.";
      })
      scenarios
      ++ lib.concatMap (id: let
        room = config.rooms.${id};
        at = "rooms.${id}:";
      in
        [
          {
            wrong = config.recoveryRooms ? ${id};
            message = "${at} the recovery already has a room with this id.";
          }
          {
            wrong = !lib.elem id reached;
            message = "${at} no scenario leads there.";
          }
          {
            wrong = !lib.any (id: rooms.${id}.end) (from [id]);
            message = "${at} a dead end. Give it an exit that leads to a room with `end = true`, or set that here.";
          }
          {
            wrong = lib.length room.exits > 6;
            message = "${at} ${toString (lib.length room.exits)} exits do not fit, 6 do.";
          }
          {
            wrong = room.run != null && !lib.elem room.run runnable;
            message = "${at} it runs `${toString room.run}`, which is no step of the guide. There are: ${lib.concatMapStringsSep ", " (x: "`${x}`") runnable}.";
          }
          {
            wrong = room.run != null && (room.steps != [] || lib.length room.exits > 1);
            message = "${at} a room that runs a step has one exit, and no steps to read.";
          }
        ]
        ++ map (exit: {
          wrong = !known exit.to;
          message = "${at} the exit `${exit.label}` leads to `${exit.to}`, which is no room.";
        })
        room.exits)
      own;
  };
}
