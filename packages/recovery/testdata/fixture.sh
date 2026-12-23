# shellcheck shell=bash
# Builds the backups the tests restore: a vault with one entry and a second
# factor, a repository and a folder. Decrypts the passwords with
# the test shares, so the access data and the backups belong together.
: "${out:?}" "${testdata:?}" "${vaultAccess:?}" "${folderAccess:?}"
mkdir -p "$out" src/{vault,git,photos} work
head -n 3 "$testdata/shares.txt" | ssss-combine -t 3 -q >key
head -n 2 "$testdata/folder-shares.txt" | ssss-combine -t 2 -q >folder-key

vault=src/vault/var/lib/vaultwarden
mkdir -p "$vault/backup"
DATA_FOLDER=$vault WEB_VAULT_ENABLED=false ROCKET_ADDRESS=127.0.0.1 ROCKET_PORT=8222 \
  DOMAIN=http://localhost:8222 I_REALLY_WANT_VOLATILE_STORAGE=true vaultwarden >vault.log 2>&1 &
until curl -sf http://127.0.0.1:8222/alive >/dev/null; do
  kill -0 $! || { cat vault.log; exit 1; }
  sleep 0.1
done
node "$testdata/register.mjs" http://127.0.0.1:8222
kill $!
wait || true
sqlite3 "$vault/db.sqlite3" \
  "insert into twofactor select 'test', uuid, 0, 1, 'JBSWY3DPEHPK3PXP', 0 from users; vacuum into '$vault/backup/db.sqlite3'"
rm "$vault"/db.sqlite3*

git=src/git/var/lib/forgejo/git/repositories/owner/config.git
export GIT_AUTHOR_NAME=Test GIT_COMMITTER_NAME=Test
export GIT_AUTHOR_EMAIL=test@example.com GIT_COMMITTER_EMAIL=test@example.com
export GIT_AUTHOR_DATE=2026-01-02T12:00:00Z GIT_COMMITTER_DATE=2026-01-02T12:00:00Z
git init -q -b main work
mkdir work/secrets
echo probe | age -r "$(age-keygen -y key)" >work/secrets/probe.age
git -C work add .
git -C work commit -q -m "Test"
mkdir -p "$(dirname "$git")"
git clone -q --bare work "$git"

export RESTIC_CACHE_DIR=$PWD/cache
backup() { # NAME KEY ACCESS HOST TAG
  age -d -i "$2" "$3/$1.age" >password
  restic init -q -r "$out/$1" -p password
  (cd "src/$1" && restic backup -q -r "$out/$1" -p "$OLDPWD/password" --host "$4" --tag "$5" --time "2026-01-02 12:00:00" ./*)
}
backup vault key "$vaultAccess" vault-host host-paths
backup git key "$vaultAccess" git-host host-paths

mkdir -p src/photos/home/someone/photos/2025
echo "a note" >src/photos/home/someone/photos/note.txt
echo "a picture" >src/photos/home/someone/photos/2025/one.jpg
backup photos folder-key "$folderAccess" laptop any
