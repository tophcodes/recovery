# The folder example with every kind of step that neither example has.
{
  lib,
  pkgs,
}: {
  texts.greeting = "Replaced greeting.";
  sprites.frames = lib.genAttrs ["wave" "carry"] (_: [["(oo)" "/||\\"]]);
  backups.photos.maxAgeDays = 1;
  guide = lib.mkForce [
    {
      question = {
        id = "alone";
        text = "Are you alone?";
        otherwise = "Come back alone.";
      };
    }
    {
      text = {
        text = "Read this first.";
        greeting = "Hello from a step.";
      };
    }
    {
      restore = {
        backup = "photos";
        folder = "album";
        waiting = "Carrying albums.";
      };
    }
    {
      command = {
        id = "count";
        title = "Counting";
        program = pkgs.writeShellApplication {
          name = "count";
          text = ''
            echo "$1 $(cat "$RECOVERY_DATA/album/note.txt")"
            head -c 15 "$RECOVERY_KEY" | wc -c
          '';
        };
        arguments = ["found:"];
        passKey = true;
        showOutput = true;
      };
    }
    {
      command = {
        id = "broken";
        title = "Broken";
        program = "${pkgs.coreutils}/bin/false";
        optional = true;
        help = "Never mind that one.";
      };
    }
  ];
}
