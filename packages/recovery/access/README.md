# Access data

Three files, each encrypted with age to the recipients of the break-glass key:

- `storage.age`: `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` of a key that can only read
- `vault.age`: the restic password of the backup with the vault
- `git.age`: the restic password of the backup with the repository

The files here are test data. Their key consists of the shares in
`testdata/shares.txt`, which open nothing else.
