# recovery

Opens a password vault and a repository from their backup, with three of six
shares of a break-glass key, on any computer with Nix and internet access:

```sh
nix --extra-experimental-features 'nix-command flakes' run github:OWNER/recovery/COMMIT
```

`COMMIT` is the full hash with 40 characters. It pins the program and, through
`flake.lock`, every tool. A shorter hash can also be the name of a branch, which
whoever controls the account may point at another program.

The program asks for the shares, rebuilds the key, decrypts the access data in
`packages/recovery/access/`, restores vault and repository with restic and
starts Vaultwarden on this computer. It only reads the backups. Everything it
writes lies in one directory, which it deletes at the end if the reader agrees.

![The program with test data](docs/demo.gif)

## Try it

`nix run .#demo` prints three test shares and runs the program on test backups.
On a terminal of at least 80 by 24 it draws a fixed page. `--plain` prints lines
instead, and so does every terminal without UTF-8, with `NO_COLOR` or too small.

`just record` plays `testdata/demo.py` in the build sandbox and writes the
recording `docs/demo.cast` and the picture `docs/demo.gif`.

## What is public here

`packages/recovery/config.toml` names the addresses, hosts and paths of the
backups. `packages/recovery/access/` holds the access data, encrypted. Three
shares open them, and nobody can take back a published file: change the values
at the storage provider when a share or the key gets lost. Both hold test data
until the first real release.

## Use from another flake

- `packages.<system>.recovery` is the program.
- `lib.mkRecovery pkgs { config, access }` builds it for other data, for example
  for a test.

In `packages/recovery/recovery/`, `core.py` does the work and `flow.py` leads the
conversation. `flow.py` runs with any display that has the methods of
`plain.py`.

## License

MIT, see `LICENSE`. Programs such as age, ssss, restic, git and Vaultwarden come
from nixpkgs, run as separate programs and keep their own licenses.
