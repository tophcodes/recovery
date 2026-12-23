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

  texts = {
    intro = "Dieses Programm holt den Passwort-Tresor und das Repository aus der Sicherung. Die Sicherung selbst ändert es nicht.";
    needs = "Du brauchst {threshold} Share-Karten, E-Mail-Adresse und Master-Passwort des Tresors.";
    test_data = "TESTDATEN: Öffnet nur einen Übungstresor.";
    menu_save = "Tresor und Repository auf die Platte sichern";
    save_note = "Der Tresor darin ist mit dem Master-Passwort verschlüsselt, die Geheimnisse im Repository mit dem Schlüssel aus den Karten.";
  };
}
