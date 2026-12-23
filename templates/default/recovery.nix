# All options: https://github.com/tophcodes/recovery/blob/main/docs/options.md
{
  language = "en";
  shares = {
    threshold = 2;
    total = 3;
  };

  # The files in here are encrypted. Whoever sees this flake sees them.
  access = ./access;
  backups.documents = {
    title = "Documents";
    # Whoever sees this flake sees this address too.
    repository = "/tmp/recovery-practice/backup";
    passwordFile = "documents.age";
    host = "practice";
    path = "/tmp/recovery-practice/documents";
  };

  guide = [
    {
      restore = {
        id = "documents";
        title = "Documents";
        backup = "documents";
      };
    }
  ];

  # Own instructions, for the screen and for a printed binder. Fill the folder as
  # in https://github.com/tophcodes/recovery/tree/main/examples/binder/binder
  # and `nix run .#binder -- printed` makes the PDF files.
  # cardFiles = ./binder;
}
