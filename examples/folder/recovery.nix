# One folder from one backup, opened with two of three shares.
# The address is an example and the access data opens a test backup only.
{lib, ...}: {
  name = lib.mkDefault "photo-recovery";
  title = lib.mkDefault "PHOTO RECOVERY";
  testData = true;
  shares = {
    threshold = 2;
    total = 3;
    label = "spare";
  };

  access = ./access;
  backups.photos = {
    title = "Photos";
    repository = lib.mkDefault "s3:https://backup.example.org/photos";
    passwordFile = "photos.age";
    environmentFile = "storage.age";
    host = "laptop";
    path = "/home/someone/photos";
  };

  guide = [
    {
      restore = {
        id = "photos";
        title = "Photos";
        backup = "photos";
      };
    }
  ];
}
