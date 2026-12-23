# A binder for the folder example: two handbooks and an envelope. The same
# cards lead through the program.
{config, ...}: {
  imports = [../folder/recovery.nix];

  name = "photo-binder";
  title = "PHOTO BINDER";
  cardFiles = ./binder;

  # What the cards print as @photos.repository@ and so on.
  facts.photos = {inherit (config.backups.photos) repository path;};

  binder = {
    title = "Example binder";
    revision = "example";
    # The access data lies in the binder as a sheet of its own.
    extraParts.access-sheet.files = {
      photos = ../folder/access/photos.age;
      storage = ../folder/access/storage.age;
    };
  };
}
