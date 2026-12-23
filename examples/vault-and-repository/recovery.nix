# A password vault and a git repository, opened with three of six shares.
# The addresses are examples and the access data opens test backups only.
{lib, ...}: let
  storage = {
    environmentFile = "storage.age";
    tag = "host-paths";
  };
in {
  language = "de";
  testData = true;
  shares = {
    threshold = 3;
    total = 6;
  };

  access = ./access;
  backups = {
    vault =
      storage
      // {
        title = "Tresor";
        repository = lib.mkDefault "s3:https://backup.example.org/bucket/vault-host";
        passwordFile = "vault.age";
        host = "vault-host";
        path = "/var/lib/vaultwarden";
      };
    git =
      storage
      // {
        title = "Repository";
        repository = lib.mkDefault "s3:https://backup.example.org/bucket/git-host";
        passwordFile = "git.age";
        host = "git-host";
        path = "/var/lib/forgejo/git/repositories/owner/config.git";
      };
  };

  guide = [
    {
      restore = {
        id = "vault";
        title = "Tresor";
        backup = "vault";
        folder = "tresor";
        waiting = "Wir schleppen, du atmest.";
        # The address of the open vault says more than its folder.
        menu = null;
      };
    }
    {
      git = {
        id = "repository";
        backup = "git";
        probe = "secrets/probe.age";
        maxAgeDays = 2;
        waiting = "Der Bauplan! Nicht knicken.";
        help = "Der Tresor geht trotzdem. Punkt 3 im Menü versucht es noch einmal.";
      };
    }
    {
      vaultwarden = {
        id = "open";
        data = "vault";
        waiting = "Einmal kräftig pusten ...";
      };
    }
  ];

  # The recovery, and a small scenario that shows choices and a checklist. Its
  # cards also make a handbook.
  handbooks.P.title = "Strom";
  numbers = lib.genAttrs ["P-01" "P-02" "P-03" "P-04"] (_: "used");
  scenarios = {
    recovery = {
      order = 1;
      title = "Alles weg";
      text = "Kein Gerät und kein Zugang ist mehr da. Drei Share-Karten holen Tresor und Repository zurück.";
      greeting = {
        text = "Ups. Na gut, wir sind aus Ruß, wir kennen das. Kiste auf, weiter geht's!";
        sprite = {
          pose = "carry";
          expression = "joy";
        };
      };
      first = "ready";
    };
    power = {
      order = 2;
      title = "Strom weg";
      text = "Es ist dunkel, und nichts läuft mehr. Ein Beispiel mit wenigen Räumen.";
      greeting = {
        text = "Dunkel? Wir sehen da keinen Unterschied.";
        sprite = {
          pose = "search";
          expression = "wide";
        };
      };
      first = "P-01";
    };
  };
  cards = {
    "P-01" = {
      index = ["Strom"];
      title = "Umsehen";
      text = "Schau aus dem Fenster. Haben die Nachbarn Licht?";
      needs = ["eine Taschenlampe"];
      greeting = {
        text = "Kuckuck! Wir halten solange die Lampe. Falsch herum, aber wir halten sie.";
        sprite.pose = "search";
      };
      exits = [
        {
          label = "Nur bei mir ist es dunkel";
          card = "P-02";
        }
        {
          label = "Die ganze Straße ist dunkel";
          card = "P-03";
        }
      ];
    };
    "P-02" = {
      index = ["Sicherungskasten"];
      title = "Sicherungen";
      checklist = true;
      steps = [
        {text = "Zieh den Stecker des Geräts, das zuletzt anging.";}
        {text = "Öffne den Sicherungskasten und such den Schalter, der unten steht.";}
        {
          text = "Drück ihn einmal nach oben.";
          warning = "Fällt er sofort wieder, lass ihn unten und ruf eine Elektrikerin oder einen Elektriker.";
        }
      ];
      exits = [
        {
          label = "Das Licht ist wieder da";
          card = "P-04";
        }
        {
          label = "Es bleibt dunkel";
          card = "P-03";
        }
      ];
    };
    "P-03" = {
      index = ["Störung"];
      title = "Warten";
      text = "Sieh auf der Störungsseite deines Netzbetreibers nach, wie lange es dauert. Lass Kühlschrank und Gefriertruhe zu.";
      greeting = {
        text = "Wir können gut warten. Wir machen das beruflich.";
        sprite = {
          pose = "shrug";
          expression = "wink";
        };
      };
      exits = [
        {
          label = "Der Strom ist zurück";
          card = "P-04";
        }
      ];
    };
    "P-04" = {
      index = ["Geräte"];
      title = "Licht an";
      text = "Steck die Geräte nacheinander wieder ein.";
      greeting = {
        text = "Geschafft! Wir sind sehr stolz auf dich. Und ein bisschen staubig.";
        sprite = {
          pose = "cheer";
          expression = "joy";
        };
      };
      end = true;
    };
  };

  texts = {
    intro = "Dieses Programm holt den Passwort-Tresor und das Repository aus der Sicherung. Die Sicherung selbst ändert es nicht.";
    needs = "Du brauchst {threshold} Share-Karten, E-Mail-Adresse und Master-Passwort des Tresors.";
    test_data = "TESTDATEN: Öffnet nur einen Übungstresor.";
    menu_save = "Tresor und Repository auf die Platte sichern";
    save_note = "Der Tresor darin ist mit dem Master-Passwort verschlüsselt, die Geheimnisse im Repository mit dem Schlüssel aus den Karten.";
  };
}
