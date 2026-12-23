# Options

Generated from `module/` by `just options`. An option without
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

## `binder.extraParts`

Printed parts from elsewhere that also need an identifier.

- Type: attribute set of (submodule)
- Default: `{ }`
- Example: `{ credential-sheet = { files.vault = ./access/vault.age; values.recipients = [ "age1..." ]; }; }`

## `binder.extraParts.<name>.files`

Files whose content counts, for example encrypted ones.

- Type: attribute set of absolute path
- Default: `{ }`

## `binder.extraParts.<name>.values`

Other data that counts, for example recipients. It may contain no store path, which would change with every commit.

- Type: attribute set of raw value
- Default: `{ }`

## `binder.fonts.display`

Font of numbers, labels and headings in boxes.

- Type: string
- Default: `"Departure Mono"`

## `binder.fonts.packages`

Packages with the fonts. No font of the computer is used.

- Type: null or (list of package)
- Default: the packages of the two default fonts

## `binder.fonts.text`

Font of the texts. The layout needs one with characters of equal width.

- Type: string
- Default: `"Courier Prime"`

## `binder.identifiers`

Eight digits for every printed part: `handbook-P`, `envelope-power`
and the names in `extraParts`. An identifier changes only with what
the part says. Layout, tools, index terms and what only the screen
shows leave it alone, so it tells an outdated copy from a current one.

- Type: attribute set of string
- Default: computed

## `binder.revision`

Version of the texts, printed on every part. A short commit hash fits.

- Type: null or string
- Default: `null`

## `binder.title`

Name of the binder, printed at the foot of every page.

- Type: null or string
- Default: `null`

## `cardFiles`

Directory with cards and scenarios as TOML: `cards/<id>.toml`,
`scenarios/<id>.toml`, and `handbooks.toml`, `numbers.toml` and
`cross-references.toml`. The files have the fields of the options
`cards`, `scenarios`, `handbooks`, `numbers` and `crossReferences`, and
add to them.

- Type: null or absolute path
- Default: `null`
- Example: `./binder`

## `cards`

The cards by `id`. A scenario leads through them on the screen. An `id`
such as `P-01` is a number, and the handbook `P` prints it. The recovery
has the cards `ready`, `shares`, `access`, one for each step of the guide
under the step's `id`, and `menu`. On the screen, exits may lead there.

- Type: attribute set of (submodule)
- Default: `{ }`
- Example:

  ```nix
  {
    "P-01" = {
      title = "Look around";
      exits = [ { label = "The street is dark"; card = "P-02"; } ];
    };
    "P-02" = { title = "Wait"; end = true; };
  }
  ```

## `cards.<name>.answer`

Makes this an explanation: the title asks, the answer explains. Such a card has no steps.

- Type: null or (submodule)
- Default: `null`

## `cards.<name>.answer.sprite`

The sprite that gives the answer on paper.

- Type: null or (submodule)
- Default: `null`

## `cards.<name>.answer.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `cards.<name>.answer.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `cards.<name>.answer.text`

The answer.

- Type: string

## `cards.<name>.checklist`

Whether the reader ticks off the steps.

- Type: boolean
- Default: true for a card with `maintenance`

## `cards.<name>.end`

Whether the way may end here. Every card needs a way to such a card, or to one with a `helper`.

- Type: boolean
- Default: true for a card with an `answer`, and for one with a `helper` and no exits

## `cards.<name>.exits`

The ways out. The progress line on the screen follows the first one. The screen fits 6.

- Type: list of (submodule)
- Default: `[ ]`

## `cards.<name>.exits.*.card`

The `id` of the card to go on with.

- Type: string

## `cards.<name>.exits.*.label`

What the reader finds, or chooses.

- Type: string

## `cards.<name>.greeting`

What a sprite says at the top. The screen leaves it out beside warnings.

- Type: null or (submodule)
- Default: `null`

## `cards.<name>.greeting.sprite`

The sprite that says it. Without one, paper shows only the bubble and the screen a waving sprite.

- Type: null or (submodule)
- Default: `null`

## `cards.<name>.greeting.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `cards.<name>.greeting.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `cards.<name>.greeting.text`

What the sprite says.

- Type: string

## `cards.<name>.help`

What the help key shows first.

- Type: null or string
- Default: `null`

## `cards.<name>.helper`

Whom to ask when nothing on the card fits. Name a role, such as someone with a share card.

- Type: null or string
- Default: `null`

## `cards.<name>.index`

Terms under which an index lists the card. Cards of a handbook need one.

- Type: list of string
- Default: `[ ]`

## `cards.<name>.maintenance`

Makes this a recurring duty. Its steps get boxes to tick.

- Type: null or (submodule)
- Default: `null`

## `cards.<name>.maintenance.dueEarly`

Events that make it due earlier. An empty list says that there are none.

- Type: list of string
- Default: `[ ]`

## `cards.<name>.maintenance.intervalDays`

Days after which it is due again.

- Type: positive integer, meaning >0

## `cards.<name>.needs`

What the reader needs in hand.

- Type: list of string
- Default: `[ ]`

## `cards.<name>.run`

On the screen, the `id` of a step of the guide that runs here, or
`shares`, `access` or `menu`. After a success the program goes on
through the first exit. If the backups are still closed, it asks for
the shares first. Steps and further exits are for paper then, so they
need a card of a handbook.

- Type: null or string
- Default: `null`
- Example: `"photos"`

## `cards.<name>.shortTitle`

Title in the progress line on the screen, which shows 15 characters.

- Type: string
- Default: the `title`

## `cards.<name>.steps`

What to do, in order.

- Type: list of (submodule)
- Default: `[ ]`

## `cards.<name>.steps.*.command`

What to type, one command per line.

- Type: null or string
- Default: `null`

## `cards.<name>.steps.*.sprite`

A sprite beside the step, on paper only. Not possible beside a warning.

- Type: null or (submodule)
- Default: `null`

## `cards.<name>.steps.*.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `cards.<name>.steps.*.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `cards.<name>.steps.*.text`

One thing to do.

- Type: string

## `cards.<name>.steps.*.warning`

Something that can go wrong at this step.

- Type: null or string
- Default: `null`

## `cards.<name>.text`

Text at the top. An empty line begins a new paragraph.

- Type: string
- Default: `""`

## `cards.<name>.title`

Title of the card.

- Type: string

## `cards.<name>.warning`

Something that can go wrong with this card as a whole.

- Type: null or string
- Default: `null`

## `crossReferences`

Further words for an index, each with the index term of a card.

- Type: attribute set of string
- Default: `{ }`
- Example: `{ Fuse = "Power"; }`

## `facts`

Values that cards take from your configuration: `@server.path@` in any text of a card stands for this one. A list gives one line per item.

- Type: attribute set of attribute set of (string or list of string)
- Default: `{ }`
- Example: `{ server.path = "/var/lib/photos"; }`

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

## `handbooks`

The printed handbooks by letter. A handbook prints the cards whose number starts with its letter.

- Type: attribute set of (submodule)
- Default: `{ }`
- Example: `{ P.title = "Power"; }`

## `handbooks.<name>.title`

Title of the handbook.

- Type: string

## `language`

Language of the built-in texts.

- Type: one of "de", "en"
- Default: `"en"`

## `name`

Name of the command and of its working directory.

- Type: string matching the pattern [a-z0-9][a-z0-9-]*
- Default: `"recovery"`

## `numbers`

Every card number that a handbook ever had. When a card goes, its number stays here as `removed`, because old paper may still name it.

- Type: attribute set of (one of "used", "removed")
- Default: `{ }`
- Example: `{ "P-01" = "used"; "P-09" = "removed"; }`

## `recoveryCards.<name>.answer`

Makes this an explanation: the title asks, the answer explains. Such a card has no steps.

- Type: null or (submodule)
- Default: `null`

## `recoveryCards.<name>.answer.sprite`

The sprite that gives the answer on paper.

- Type: null or (submodule)
- Default: `null`

## `recoveryCards.<name>.answer.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `recoveryCards.<name>.answer.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `recoveryCards.<name>.answer.text`

The answer.

- Type: string

## `recoveryCards.<name>.checklist`

Whether the reader ticks off the steps.

- Type: boolean
- Default: true for a card with `maintenance`

## `recoveryCards.<name>.end`

Whether the way may end here. Every card needs a way to such a card, or to one with a `helper`.

- Type: boolean
- Default: true for a card with an `answer`, and for one with a `helper` and no exits

## `recoveryCards.<name>.exits`

The ways out. The progress line on the screen follows the first one. The screen fits 6.

- Type: list of (submodule)
- Default: `[ ]`

## `recoveryCards.<name>.exits.*.card`

The `id` of the card to go on with.

- Type: string

## `recoveryCards.<name>.exits.*.label`

What the reader finds, or chooses.

- Type: string

## `recoveryCards.<name>.greeting`

What a sprite says at the top. The screen leaves it out beside warnings.

- Type: null or (submodule)
- Default: `null`

## `recoveryCards.<name>.greeting.sprite`

The sprite that says it. Without one, paper shows only the bubble and the screen a waving sprite.

- Type: null or (submodule)
- Default: `null`

## `recoveryCards.<name>.greeting.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `recoveryCards.<name>.greeting.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `recoveryCards.<name>.greeting.text`

What the sprite says.

- Type: string

## `recoveryCards.<name>.help`

What the help key shows first.

- Type: null or string
- Default: `null`

## `recoveryCards.<name>.helper`

Whom to ask when nothing on the card fits. Name a role, such as someone with a share card.

- Type: null or string
- Default: `null`

## `recoveryCards.<name>.index`

Terms under which an index lists the card. Cards of a handbook need one.

- Type: list of string
- Default: `[ ]`

## `recoveryCards.<name>.maintenance`

Makes this a recurring duty. Its steps get boxes to tick.

- Type: null or (submodule)
- Default: `null`

## `recoveryCards.<name>.maintenance.dueEarly`

Events that make it due earlier. An empty list says that there are none.

- Type: list of string
- Default: `[ ]`

## `recoveryCards.<name>.maintenance.intervalDays`

Days after which it is due again.

- Type: positive integer, meaning >0

## `recoveryCards.<name>.needs`

What the reader needs in hand.

- Type: list of string
- Default: `[ ]`

## `recoveryCards.<name>.run`

On the screen, the `id` of a step of the guide that runs here, or
`shares`, `access` or `menu`. After a success the program goes on
through the first exit. If the backups are still closed, it asks for
the shares first. Steps and further exits are for paper then, so they
need a card of a handbook.

- Type: null or string
- Default: `null`
- Example: `"photos"`

## `recoveryCards.<name>.shortTitle`

Title in the progress line on the screen, which shows 15 characters.

- Type: string
- Default: the `title`

## `recoveryCards.<name>.steps`

What to do, in order.

- Type: list of (submodule)
- Default: `[ ]`

## `recoveryCards.<name>.steps.*.command`

What to type, one command per line.

- Type: null or string
- Default: `null`

## `recoveryCards.<name>.steps.*.sprite`

A sprite beside the step, on paper only. Not possible beside a warning.

- Type: null or (submodule)
- Default: `null`

## `recoveryCards.<name>.steps.*.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `recoveryCards.<name>.steps.*.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `recoveryCards.<name>.steps.*.text`

One thing to do.

- Type: string

## `recoveryCards.<name>.steps.*.warning`

Something that can go wrong at this step.

- Type: null or string
- Default: `null`

## `recoveryCards.<name>.text`

Text at the top. An empty line begins a new paragraph.

- Type: string
- Default: `""`

## `recoveryCards.<name>.title`

Title of the card.

- Type: string

## `recoveryCards.<name>.warning`

Something that can go wrong with this card as a whole.

- Type: null or string
- Default: `null`

## `scenarios`

What the reader can choose after the start screen, and what envelopes are for. Scenarios of your own replace the default, so name the recovery among them.

- Type: attribute set of (submodule)
- Default: one scenario `recovery` that runs the guide
- Example:

  ```nix
  {
    recovery = { title = "Everything is gone"; order = 1; first = "ready"; };
    power = { title = "No power"; first = "P-01"; };
  }
  ```

## `scenarios.<name>.first`

The `id` of the first card. The recovery itself starts in `ready`.

- Type: string

## `scenarios.<name>.goals`

Cards that the reader has to be able to reach from `first`.

- Type: list of string
- Default: `[ ]`

## `scenarios.<name>.greeting`

What a sprite says beside the list.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.greeting.sprite`

The sprite that says it. Without one, paper shows only the bubble and the screen a waving sprite.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.greeting.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `scenarios.<name>.greeting.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `scenarios.<name>.greeting.text`

What the sprite says.

- Type: string

## `scenarios.<name>.letter`

The outside of the letter in the envelope. The letter itself prints `needs`, `steps` and the first card.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.letter.greeting`

What a sprite says at the top of the letter.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.letter.greeting.sprite`

The sprite that says it. Without one, paper shows only the bubble and the screen a waving sprite.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.letter.greeting.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `scenarios.<name>.letter.greeting.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `scenarios.<name>.letter.greeting.text`

What the sprite says.

- Type: string

## `scenarios.<name>.letter.openWhen`

When to open the letter, printed on its outside.

- Type: string

## `scenarios.<name>.needs`

What the reader needs in hand, for the letter.

- Type: list of string
- Default: `[ ]`

## `scenarios.<name>.openWhen`

When to open the envelope, printed on its outside.

- Type: null or string
- Default: `null`

## `scenarios.<name>.order`

Place in the list on the screen, the lowest first. Equal ones follow by name.

- Type: signed integer
- Default: `100`

## `scenarios.<name>.pamphlet`

The sheet that lies on top in the envelope.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.pamphlet.proceed`

When to go on.

- Type: string

## `scenarios.<name>.pamphlet.sprite`

The sprite on the sheet.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.pamphlet.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `scenarios.<name>.pamphlet.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `scenarios.<name>.pamphlet.stop`

When to stop and put everything back.

- Type: string

## `scenarios.<name>.pamphlet.text`

What lies in the envelope and how to use it.

- Type: string

## `scenarios.<name>.reader`

For whom the envelope is. A scenario without a reader gets no envelope.

- Type: null or string
- Default: `null`

## `scenarios.<name>.start`

Where the scenario starts on the screen, if not in the first printed card.

- Type: string
- Default: the same as `first`

## `scenarios.<name>.steps`

What to do before the first card, for the letter.

- Type: list of (submodule)
- Default: `[ ]`

## `scenarios.<name>.steps.*.command`

What to type, one command per line.

- Type: null or string
- Default: `null`

## `scenarios.<name>.steps.*.sprite`

A sprite beside the step, on paper only. Not possible beside a warning.

- Type: null or (submodule)
- Default: `null`

## `scenarios.<name>.steps.*.sprite.expression`

How the sprite looks.

- Type: one of "joy", "wide", "wink", "curious", "startled", "calm"
- Default: `"wide"`

## `scenarios.<name>.steps.*.sprite.pose`

What the sprite does.

- Type: one of "carry", "cheer", "hide", "point", "rest", "search", "shrug", "wave"
- Default: `"wave"`

## `scenarios.<name>.steps.*.text`

One thing to do.

- Type: string

## `scenarios.<name>.steps.*.warning`

Something that can go wrong at this step.

- Type: null or string
- Default: `null`

## `scenarios.<name>.text`

What the scenario is for, shown beside the list.

- Type: string
- Default: `""`

## `scenarios.<name>.title`

Title in the list and on the envelope.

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
