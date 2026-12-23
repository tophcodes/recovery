# Options

Generated from `module/options.nix` by `just options`. An option without
a default has to be set. `id`, `title`, `intro`, `greeting`, `waiting`,
`help` and `optional` exist for every kind of step and are described at
`restore`; `optional` defaults to true for `git`.

## `access`

Directory with the access data, each file encrypted with age to the key of the shares.

- Type: absolute path
- Example: `./access`

## `backups`

The restic repositories, by a name of your choice.

- Type: attribute set of (submodule)
- Default: `{ }`

## `backups.<name>.environmentFile`

File in `access` with lines `NAME=value` that restic gets as environment variables, for example `AWS_ACCESS_KEY_ID`. Use a key that can only read.

- Type: null or string
- Default: `null`
- Example: `"storage.age"`

## `backups.<name>.host`

Host name the snapshots carry.

- Type: string

## `backups.<name>.maxAgeDays`

Warns when the newest snapshot is this old or older.

- Type: null or (positive integer, meaning >0)
- Default: `null`

## `backups.<name>.passwordFile`

File in `access` with the restic password.

- Type: string
- Example: `"vault.age"`

## `backups.<name>.path`

Directory in the snapshot that gets restored.

- Type: string matching the pattern /.*

## `backups.<name>.repository`

Address of the repository as restic takes it.

- Type: string
- Example: `"s3:https://backup.example.org/bucket/host"`

## `backups.<name>.tag`

Only snapshots with this tag count.

- Type: null or string
- Default: `null`

## `backups.<name>.title`

Name shown to the reader.

- Type: string
- Default: the name of the backup

## `guide`

The steps after the shares and the access data, in order. Each entry
names one kind of step and its options.

- Type: non-empty (list of attribute-tagged union with choices: command, git, question, restore, text, vaultwarden)
- Example: `[{ restore = { id = "photos"; backup = "photos"; }; }]`

## `guide.*.command`

Runs a program of yours. It finds the restored folders in the
directory `$RECOVERY_DATA`. The program runs once: a later start
skips it after a success.

- Type: submodule

## `guide.*.command.arguments`

Arguments of the program.

- Type: list of string
- Default: `[ ]`

## `guide.*.command.passKey`

Whether the program gets the path of the key file in `$RECOVERY_KEY`.

- Type: boolean
- Default: `false`

## `guide.*.command.program`

A package with a main program, or the path of a program in the Nix store.

- Type: package or path in the Nix store

## `guide.*.command.showOutput`

Whether the last ten lines of its output appear afterwards.

- Type: boolean
- Default: `false`

## `guide.*.git`

Restores a backup that holds a bare git repository, and clones it.

- Type: submodule

## `guide.*.git.backup`

Name of the backup in `backups`.

- Type: string

## `guide.*.git.branch`

Branch to check out.

- Type: string
- Default: `"main"`

## `guide.*.git.folder`

Name of the folder with the restored data.

- Type: string matching the pattern [A-Za-z0-9][A-Za-z0-9._-]*
- Default: the `id` of the step

## `guide.*.git.maxAgeDays`

Warns when the last commit is this old or older.

- Type: null or (positive integer, meaning >0)
- Default: `null`

## `guide.*.git.menu`

Menu entry that shows the date or fetches the repository again. `null` leaves the entry out.

- Type: null or string
- Default: the text `menu_git`

## `guide.*.git.probe`

Encrypted file in the repository that the key has to open.

- Type: null or string
- Default: `null`
- Example: `"secrets/probe.age"`

## `guide.*.question`

Asks a question and ends the program unless the answer is yes. The next start asks again.

- Type: submodule

## `guide.*.question.otherwise`

What the reader should do after a no.

- Type: string

## `guide.*.question.text`

The question, answered with yes or no.

- Type: string

## `guide.*.restore`

Restores a backup into a folder.

- Type: submodule

## `guide.*.restore.backup`

Name of the backup in `backups`.

- Type: string

## `guide.*.restore.folder`

Name of the folder with the restored data.

- Type: string matching the pattern [A-Za-z0-9][A-Za-z0-9._-]*
- Default: the `id` of the step

## `guide.*.restore.greeting`

What the sprite says when the step begins.

- Type: null or string
- Default: `null`

## `guide.*.restore.help`

What the reader should do when the step fails. Replaces the general advice.

- Type: null or string
- Default: `null`

## `guide.*.restore.id`

Name of this step, unique in the guide. Printed instructions can refer to it.

- Type: string matching the pattern [A-Za-z0-9][A-Za-z0-9._-]*
- Default: `"restore"`

## `guide.*.restore.intro`

Text shown when the step begins.

- Type: null or string
- Default: `null`

## `guide.*.restore.menu`

Menu entry that shows where the folder lies. `null` leaves the entry out.

- Type: null or string
- Default: the text `menu_restore`

## `guide.*.restore.optional`

Whether the program goes on when this step fails.

- Type: boolean
- Default: `false`

## `guide.*.restore.title`

Title in the list of steps. The styled page shows its first 15 characters.

- Type: string
- Default: the text `title_restore`

## `guide.*.restore.waiting`

What the sprite says while the step works.

- Type: null or string
- Default: `null`

## `guide.*.text`

Shows a text and waits for Enter.

- Type: submodule

## `guide.*.text.text`

The text.

- Type: string

## `guide.*.vaultwarden`

Starts Vaultwarden on this computer with restored data.

- Type: submodule

## `guide.*.vaultwarden.data`

The `id` of the `restore` step that brought the data directory.

- Type: string

## `guide.*.vaultwarden.database`

Copy of the database inside the data directory, used when `db.sqlite3` itself is not in the backup.

- Type: null or string
- Default: `"backup/db.sqlite3"`

## `guide.*.vaultwarden.menu.address`

Menu entry that shows the address. `null` leaves the entry out.

- Type: null or string
- Default: the text `menu_address`

## `guide.*.vaultwarden.menu.secondFactor`

Menu entry that removes the second factors from the copy. `null` leaves the entry out.

- Type: null or string
- Default: the text `menu_factor`

## `guide.*.vaultwarden.port`

First port to try. The program tries ten.

- Type: integer between 1024 and 65526 (both inclusive)
- Default: `8222`

## `language`

Language of the built-in texts.

- Type: one of "de", "en"
- Default: `"en"`

## `name`

Name of the command and of its working directory.

- Type: string matching the pattern [a-z0-9][a-z0-9-]*
- Default: `"recovery"`

## `recoveryRooms.<name>.checklist`

Whether the reader ticks off the steps.

- Type: boolean
- Default: `false`

## `recoveryRooms.<name>.end`

Whether the way may end here. Every room needs a way to such a room.

- Type: boolean
- Default: `false`

## `recoveryRooms.<name>.exits`

The ways out, at most 6. The progress line follows the first one.

- Type: list of (submodule)
- Default: `[ ]`

## `recoveryRooms.<name>.exits.*.label`

What the reader chooses.

- Type: string

## `recoveryRooms.<name>.exits.*.to`

The `id` of the next room.

- Type: string

## `recoveryRooms.<name>.greeting`

What the sprite says. Not shown beside a warning.

- Type: null or string
- Default: `null`

## `recoveryRooms.<name>.help`

What the help key shows first in this room.

- Type: null or string
- Default: `null`

## `recoveryRooms.<name>.needs`

What the reader needs here.

- Type: list of string
- Default: `[ ]`

## `recoveryRooms.<name>.run`

The `id` of a step of the guide that runs here, or `shares`, `access`
or `menu`. After a success the program goes on through the exit. If
the backups are still closed, it asks for the shares first.

- Type: null or string
- Default: `null`
- Example: `"photos"`

## `recoveryRooms.<name>.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `recoveryRooms.<name>.sprite.pose`

What the sprite does.

- Type: one of "rest", "wave", "cheer", "point", "carry", "shrug", "hide", "search"
- Default: `"wave"`

## `recoveryRooms.<name>.steps`

What to do in this room, in order.

- Type: list of (submodule)
- Default: `[ ]`

## `recoveryRooms.<name>.steps.*.command`

A command to type, shown on a line of its own.

- Type: null or string
- Default: `null`

## `recoveryRooms.<name>.steps.*.text`

One thing to do.

- Type: string

## `recoveryRooms.<name>.steps.*.warning`

Something that can go wrong at this step.

- Type: null or string
- Default: `null`

## `recoveryRooms.<name>.text`

Text at the top of the room.

- Type: string
- Default: `""`

## `recoveryRooms.<name>.title`

Title of the room. The progress line shows its first 15 characters.

- Type: string

## `recoveryRooms.<name>.warning`

Something that can go wrong here. A room with a warning shows no sprite.

- Type: null or string
- Default: `null`

## `rooms`

The rooms of your scenarios by `id`. The recovery has the rooms `ready`,
`shares`, `access`, one for each step of the guide under the step's
`id`, and `menu`. Exits may lead there.

- Type: attribute set of (submodule)
- Default: `{ }`
- Example:

  ```nix
  {
    "P-01" = {
      title = "Look around";
      exits = [ { label = "The street is dark"; to = "P-02"; } ];
    };
    "P-02" = { title = "Wait"; end = true; };
  }
  ```

## `rooms.<name>.checklist`

Whether the reader ticks off the steps.

- Type: boolean
- Default: `false`

## `rooms.<name>.end`

Whether the way may end here. Every room needs a way to such a room.

- Type: boolean
- Default: `false`

## `rooms.<name>.exits`

The ways out, at most 6. The progress line follows the first one.

- Type: list of (submodule)
- Default: `[ ]`

## `rooms.<name>.exits.*.label`

What the reader chooses.

- Type: string

## `rooms.<name>.exits.*.to`

The `id` of the next room.

- Type: string

## `rooms.<name>.greeting`

What the sprite says. Not shown beside a warning.

- Type: null or string
- Default: `null`

## `rooms.<name>.help`

What the help key shows first in this room.

- Type: null or string
- Default: `null`

## `rooms.<name>.needs`

What the reader needs here.

- Type: list of string
- Default: `[ ]`

## `rooms.<name>.run`

The `id` of a step of the guide that runs here, or `shares`, `access`
or `menu`. After a success the program goes on through the exit. If
the backups are still closed, it asks for the shares first.

- Type: null or string
- Default: `null`
- Example: `"photos"`

## `rooms.<name>.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `rooms.<name>.sprite.pose`

What the sprite does.

- Type: one of "rest", "wave", "cheer", "point", "carry", "shrug", "hide", "search"
- Default: `"wave"`

## `rooms.<name>.steps`

What to do in this room, in order.

- Type: list of (submodule)
- Default: `[ ]`

## `rooms.<name>.steps.*.command`

A command to type, shown on a line of its own.

- Type: null or string
- Default: `null`

## `rooms.<name>.steps.*.text`

One thing to do.

- Type: string

## `rooms.<name>.steps.*.warning`

Something that can go wrong at this step.

- Type: null or string
- Default: `null`

## `rooms.<name>.text`

Text at the top of the room.

- Type: string
- Default: `""`

## `rooms.<name>.title`

Title of the room. The progress line shows its first 15 characters.

- Type: string

## `rooms.<name>.warning`

Something that can go wrong here. A room with a warning shows no sprite.

- Type: null or string
- Default: `null`

## `scenarios`

What the reader can choose after the start screen. A list of your own replaces the default, so name the recovery in it.

- Type: non-empty (list of (submodule))
- Default: one scenario that runs the guide
- Example:

  ```nix
  [
    { id = "recovery"; title = "Everything is gone"; start = "ready"; }
    { id = "power"; title = "No power"; start = "P-01"; }
  ]
  ```

## `scenarios.*.greeting`

What the sprite says beside the list.

- Type: null or string
- Default: `null`

## `scenarios.*.id`

Name of the scenario. Printed instructions can refer to it.

- Type: string matching the pattern [A-Za-z0-9][A-Za-z0-9._-]*

## `scenarios.*.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `scenarios.*.sprite.pose`

What the sprite does.

- Type: one of "rest", "wave", "cheer", "point", "carry", "shrug", "hide", "search"
- Default: `"wave"`

## `scenarios.*.start`

The `id` of the first room. The recovery itself starts in `ready`.

- Type: string

## `scenarios.*.text`

What the scenario is for, shown beside the list.

- Type: string
- Default: `""`

## `scenarios.*.title`

Title in the list.

- Type: string

## `shares.cardText`

Lines that `split` adds below every share. Whoever finds a card can read them.

- Type: list of string
- Default: `[ ]`
- Example:

  ```nix
  [
    "To use: nix run github:OWNER/REPOSITORY/COMMIT"
  ]
  ```

## `shares.checkCharacters`

Whether every line on a card ends in two check characters, a CRC-8 of
its digits, its number and the number of the card. The program names a
line with a mistake. Set it to false for cards made without them. ssss
does not know them: with ssss alone, leave them out.

- Type: boolean
- Default: `true`

## `shares.groupLength`

Digits in a group. The cards and the box for typing them in have the same groups and lines.

- Type: integer between 2 and 8 (both inclusive)
- Default: `4`

## `shares.groupsPerLine`

Groups in a line. A line may have at most 36 characters, with its spaces and check characters.

- Type: integer between 1 and 12 (both inclusive)
- Default: `6`

## `shares.keyType`

Kind of the age key. It decides the length of a share: 148 digits for
`x25519`, 154 for `post-quantum`. age refuses to encrypt one file to a
post-quantum key and to a classic key or YubiKey.

- Type: one of "x25519", "post-quantum"
- Default: `"x25519"`

## `shares.label`

First word on every share.

- Type: string matching the pattern [a-z][a-z0-9]*
- Default: `"breakglass"`

## `shares.threshold`

How many shares rebuild the key.

- Type: integer between 2 and 99 (both inclusive)
- Example: `3`

## `shares.total`

How many shares exist.

- Type: integer between 2 and 99 (both inclusive)
- Example: `6`

## `sprites.enable`

Whether a sprite talks on the styled page. It never appears beside shares, warnings or errors.

- Type: boolean
- Default: `true`

## `sprites.frames`

Pictures that replace the built-in soot sprite. All have the same number of lines, at most 9.

- Type: null or (submodule)
- Default: `null`

## `sprites.frames.carry`

Pictures for the pose `carry`, shown in turn. Each is a list of lines.

- Type: non-empty (list of non-empty (list of string))

## `sprites.frames.wave`

Pictures for the pose `wave`, shown in turn. Each is a list of lines.

- Type: non-empty (list of non-empty (list of string))

## `sprites.motion`

Whether anything moves. The key M stops and starts it while the program runs.

- Type: boolean
- Default: `true`

## `testData`

Says on the first page that this program only opens test data.

- Type: boolean
- Default: `false`

## `texts`

Replaces single texts. `module/texts/en.toml` lists all keys. A text may
use the values in braces that the English one uses.

- Type: submodule
- Default: `{ }`
- Example:

  ```nix
  {
    greeting = "Do not panic.";
  }
  ```

## `title`

Heading of the styled page.

- Type: string
- Default: `"RECOVERY SYSTEM"`
