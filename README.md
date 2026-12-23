# recovery

Brings data back from a backup when every device and every login is gone. What
is left are a few printed cards: a key was split into shares, and some of them,
for example three of six, rebuild it. No single card reveals anything.

```sh
nix --extra-experimental-features 'nix-command flakes' run github:OWNER/REPOSITORY/COMMIT
```

The program asks for the shares, rebuilds the key, decrypts the access data that
lies in the flake, and follows a guide you configured: restore folders with
restic, open a Vaultwarden vault on this computer, clone a git repository, show
a text, ask a question, or run a program of yours. It only reads the backups.

![The program with test data](docs/demo.gif)

The same texts also make a binder for the shelf: printed handbooks, and envelopes
for the people who open them.

| Envelope | Card |
|---|---|
| ![Outside of an envelope with a title, a reader and a rule](docs/binder-envelope.png) | ![A card with four numbered steps, commands and a warning](docs/binder-card.png) |

[docs/binder.pdf](docs/binder.pdf) shows a whole example.

`nix run .#demo` in this repository runs it on test backups. Where the program
asks for the shares, the demo offers test cards: Space selects one, Enter fills
the box with them. The demo is a program of its own. The one you build contains
neither its code nor its cards, and a build with a share in its configuration
fails.

## On the screen

The program looks and works like a text adventure. It opens with a start screen,
then lists the scenarios. A scenario leads through rooms. A room shows text, a
checklist or a choice, or it runs a step of the recovery.

- Arrow keys choose, Enter confirms, Space ticks off, Page Up and Page Down
  scroll. Escape goes back, `?` helps, `Q` quits after a question.
- `M` stops all motion and starts it again. `sprites.motion = false` never moves
  anything, `sprites.enable = false` shows no sprites.
- The page follows the size of the window and needs 80 by 24. In a smaller
  window the program says so and waits; `P` switches to plain lines.
- `--plain` prints lines from the start, with the same scenarios. A terminal
  without UTF-8, with `TERM=dumb` or with `NO_COLOR` gets them too, and the first
  line says why.

You type a share into a box with the same lines and groups as the printed card,
and compare line by line. Every line ends in two check characters. As soon as a
line is full and does not match them, the box names it, and you correct it in
place. The arrow keys, Home, End, Backspace and Delete work. Case and spaces do
not matter. When the shares give no key, each one opens again with what you
typed.

A whole share can be pasted as the card shows it, or as the bare line of ssss.
The bare line has no check characters, so nothing finds a mistake in it.

## Start in five minutes

This makes a practice backup and opens it again. You need Nix with flakes.

```sh
mkdir my-recovery && cd my-recovery && git init
nix flake init -t github:tophcodes/recovery
git add .
nix run .#split
```

`split` shows three cards. Write them down; for this exercise, copying them into
an editor will do. At the end it prints a recipient, `age1...`. The backup gets
a password, and the password gets encrypted to that recipient:

```sh
RECIPIENT=age1...
P=/tmp/recovery-practice
mkdir -p $P/documents && echo "it works" >$P/documents/hello.txt
echo practice-password >$P/password
nix run nixpkgs#restic -- init -r $P/backup -p $P/password
nix run nixpkgs#restic -- backup -r $P/backup -p $P/password --host practice $P/documents
nix run nixpkgs#age -- -r $RECIPIENT -o access/documents.age $P/password
git add access
nix run .
```

Type two of the three cards, and the folder is back. For real use, change
`recovery.nix`: the numbers of the shares, the address of your storage, and the
guide. Then make new cards.

## Configure

`recovery.nix` is a module. [docs/options.md](docs/options.md) lists all options.
A misspelled option or a step that names an unknown backup fails the build with a
message.

```nix
{
  language = "en"; # or "de"
  shares = { threshold = 3; total = 6; };

  access = ./access;
  backups.vault = {
    repository = "s3:https://backup.example.org/bucket/server";
    passwordFile = "vault.age";
    environmentFile = "storage.age";
    host = "server";
    path = "/var/lib/vaultwarden";
  };

  guide = [
    { restore = { id = "vault"; backup = "vault"; waiting = "Carrying boxes."; }; }
    { vaultwarden = { id = "open"; data = "vault"; }; }
    { text = { text = "Now change the password of your mailbox."; }; }
  ];

  texts.greeting = "Sit down first. Then one step after the other.";
}
```

That is enough for one scenario, the recovery. More of them are data too, see the
next section.

- The flake-parts module `flakeModules.default` takes this as
  `perSystem.recovery` and adds the packages `recovery` and `split`, and
  `binder` if there is something to print.
- `lib.mkRecovery pkgs ./recovery.nix` gives a set with the same packages.
  `lib.evaluate ./recovery.nix` gives the values alone, such as the identifiers.
- `examples/` holds three complete configurations that the tests run: a vault
  with a repository and a second scenario in German, a single folder in English,
  and a binder for that folder with its cards as TOML files.
- Programs that no step needs are not downloaded.

## Cards for screen and paper

A card is a room of the program and a page of a handbook. You write it once, as a
TOML file or in Nix:

```toml
# binder/cards/A-02.toml
title = "Fetch the photos from the backup"
shortTitle = "Fetch photos"
index = ["Backup"]
run = "photos"
needs = ["two share cards"]
helper = "someone who has restored a backup before"

[[steps]]
text = "Fetch the newest backup into an empty folder."
command = "restic -r @photos.repository@ restore latest --target photos"
warning = "restic overwrites files of the same name in the folder."

[[exits]]
label = "The folder has pictures in it"
card = "A-03"
```

```nix
{
  cardFiles = ./binder; # cards/, scenarios/, handbooks.toml, numbers.toml
  facts.photos.repository = "s3:https://backup.example.org/photos";
  handbooks.A.title = "Photos";

  # The same in Nix. Both ways add up.
  cards."A-03" = { title = "Look at them"; index = [ "Photos" ]; end = true; };
  numbers."A-03" = "used";
  scenarios.photos = {
    title = "Photos gone";
    first = "A-02";
    reader = "whoever holds a share card";
    openWhen = "the computer with the photos is gone.";
  };
}
```

- **Scenarios** lead through the cards, starting at `first`. The recovery itself
  has the cards `ready`, `shares`, `access`, the steps of the guide and `menu`.
  Scenarios of your own replace the built-in one, so name one that starts in
  `ready` or reaches a card with `run`.
- **`run`** lets the program do on the screen what the printed steps do by hand.
- **Handbooks** have one letter and print all cards whose number starts with it.
  A card with another kind of `id` only exists on the screen.
- **An envelope** belongs to a scenario with a `reader`. It has an outside, an
  information sheet (`pamphlet`) and a letter that names the first card.
- **Other kinds of cards**: `answer` explains something, `maintenance` returns
  every so many days and gets boxes to tick, `checklist` has boxes too.
- **Facts** such as `@photos.repository@` come from your configuration, so a card
  never shows an old address.

The build fails with a message when an exit leads nowhere, when a card is a dead
end or out of reach, when a sprite stands beside a warning, when a text names a
card that does not exist, or when a number is used again. `numbers` keeps the
numbers of removed cards, because old paper may still name them.

`nix run .#binder -- DIRECTORY` prints one PDF file per handbook and three per
envelope: outside, sheet and letter. The pages are black and white without any
grey. `texts.paper_*` holds all labels and file names, `binder.fonts` the fonts.

Every part carries an identifier of eight digits. It follows what the part says:
its cards, the facts on them, its title. Layout, fonts, labels, index terms and
tools do not change it. `binder.identifiers` lists the current ones, and a part on
paper with another one is outdated. `binder.extraParts` gives other sheets an
identifier too, for example one with encrypted files.

Try it with `just demo-binder` and `just print /tmp/binder`.

## The share cards

`split` makes a new age key, splits it with ssss, rebuilds it from the shares to
test them (every combination, up to 200), and shows each card once. Key and
shares only pass through memory. `split --print` puts one PDF file per card into
`/dev/shm`, in the look of the binder, waits until you have printed them, and
deletes them. The file goes through Typst, which gets the share by a pipe. It refuses on a
system without that directory, such as macOS.

A line on a card looks like this:

```text
breakglass-2-
fcb9 ef10 6a8e 753c f841 381e = af
```

The two characters after `=` are a CRC-8 (polynomial 0x2F) of the card number,
the line number and the digits. They find every single wrong digit, every swap
of two neighbouring digits, and a line typed in the wrong place or from another
card. Of lines with several mistakes, about one in 256 can pass.

They are not part of the share. The cards also work with ssss alone, without
this program: run `ssss-combine -t 3` with your threshold, and type each share
in one line, with its label and number, without spaces, without `=` and without
the check characters. Every card says so.

For cards made without check characters, set `shares.checkCharacters = false`.

`shares.groupLength` and `shares.groupsPerLine` set the layout of the cards and
of the box. Set them before you make cards: the box shows the layout of the
current configuration, so older cards may break their lines elsewhere.

Run it on a computer that only you use, with the network off. Whoever sees the
screen, a remote session or a screen recording sees the shares.

Distribute the cards so that no single place or person holds enough of them.
Afterwards, try the real cards once.

## Who can open what

- **Enough shares open everything.** Whoever brings together as many cards as
  the threshold can read all backups in the configuration, without asking you. A
  Vaultwarden vault still needs its master password.
- **Fewer shares open nothing.** One card below the threshold gives no hint
  about the key.
- **The flake may be public, its content then is too.** Everybody can see the
  addresses, host names, paths and texts, and can download the encrypted access
  data. Nobody can take back a published file: if the key leaks years later, old
  copies open with it. Then change the passwords and access keys at the storage,
  and make new cards.
- **Use an access key that can only read.** Then the opened access data cannot
  delete your backups.
- **Print the full commit hash, 40 characters.** It pins the program and through
  `flake.lock` every tool. Someone who takes over the account could otherwise
  put a program there that collects the shares. A shorter hash can also be the
  name of a branch.
- **The computer you type on sees everything.** Use one you trust.
- **Shares are visible while you type them.** Make sure that nobody is looking
  and that no screen is shared or recorded. Tab hides the content. Enter
  confirms a complete share, and only its number stays on the screen.
- **The box leaves nothing in the scrollback.** It lies on the second screen of
  the terminal, which the program wipes when it ends, also after Ctrl+C or an
  error. If the process is killed with SIGKILL, it cannot wipe anything: close
  the window.
- **`--plain` leaves the typed shares in the window.** Lines of text cannot be
  taken back on every terminal. Close the window when you are done.
- **Shares go into no file, process argument or error message.** They pass
  through memory and a pipe to `ssss-combine`. The rebuilt key lies in the
  working directory until you delete it at the end.

## What it does not do

- It makes no backups and does not check whether yours still run.
- It does not log you in anywhere. Accounts that ask for a second factor need
  their own recovery codes.
- It rebuilds no servers.
- It does not work without Nix, and the first start needs the internet.
- The tests run on x86_64 Linux. The packages for aarch64 Linux and macOS
  evaluate, and nobody has run them yet. Windows needs WSL, also untested.

## Work on it

`just` lists the recipes. `just check` runs everything, `just record` records the
demo again, `just options` writes the option reference. In
`packages/recovery/recovery/`, `core.py` does the work and `flow.py` leads through
the rooms with any display that has the methods of `plain.py`. All words lie in
`module/texts/`.

`packages/recovery/paper/` holds the Typst templates and the sprites for paper.
They never enter the closure of the recovery program. The sprites are drawn
twice, because one drawing consists of characters and moves, and the other of
curves in SVG. Both read their arms and expressions from `recovery/poses.json`,
and in both the `id` of the card decides the fur.

`just sample` prints the example in `docs/` again.

Planned: a page with the index and the table of the current identifiers, and a
log to sign after a check. The index terms are in the card format already.

## License

MIT, see `LICENSE`. Programs such as age, ssss, restic, git and Vaultwarden come
from nixpkgs, run as separate programs and keep their own licenses.
