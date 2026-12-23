"""The way back, one method per action. Nothing here talks to a person.

State lives in the files of the working directory: a finished step has its
file under the final name, so a second run skips it.
"""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

AGAIN = (
    "Starte das Programm noch einmal, es macht an dieser Stelle weiter. "
    "Hilft das nicht, nimm die gedruckten Karten für den Weg von Hand."
)
OLDER = (
    "Hol eine ältere Sicherung. Die gedruckte Karte zum Tresor aus der Sicherung "
    "zeigt den Befehl; statt latest steht dort die Kennung der älteren."
)


class Problem(Exception):
    """Something failed. `advice` says what the reader does next."""

    def __init__(self, message: str, advice: str = AGAIN, detail: str = ""):
        super().__init__(message)
        self.advice = advice
        self.detail = detail.strip()


class WrongShares(Problem):
    """The shares do not combine to a key."""


class WrongKey(Problem):
    """The key is valid and opens other data than this program's."""


def default_directory() -> Path:
    memory = Path("/dev/shm")
    if sys.platform == "linux" and os.access(memory, os.W_OK):
        return memory / f"recovery-{os.getuid()}"
    return Path.home() / ".recovery"


def last_lines(text: str, count: int = 2) -> str:
    return "\n".join(text.strip().splitlines()[-count:])


class Recovery:
    def __init__(self, config: dict, access: Path, web_vault: Path, work: Path):
        self.config = config
        self.access = access
        self.web_vault = web_vault
        self.work = work
        self.port = None
        self.server = None
        self.storage = {}

    # --- working directory

    @property
    def started(self) -> bool:
        """An earlier run left something of ours here."""
        return self._ours() and any(self.work.iterdir())

    def _ours(self) -> bool:
        return (
            not self.work.is_symlink()
            and self.work.is_dir()
            and self.work.stat().st_uid == os.getuid()
        )

    def open_directory(self) -> None:
        os.umask(0o077)
        try:
            self.work.mkdir(mode=0o700)
        except FileExistsError:
            pass
        # Another user could have created the directory to read along.
        if not self._ours():
            raise Problem(
                f"Der Arbeitsordner {self.work} gehört dir nicht.",
                "Starte den Computer neu und dann dieses Programm noch einmal.",
            )
        self.work.chmod(0o700)

    def delete_directory(self) -> None:
        self.stop_vault()
        if self._ours():
            self._writable(self.work)
            shutil.rmtree(self.work)

    @staticmethod
    def _writable(top: Path) -> None:
        """Restored directories can lack write permission."""
        top.chmod(0o700)
        for folder, names, _ in os.walk(top):
            for name in names:
                path = Path(folder, name)
                if not path.is_symlink():
                    path.chmod(0o700)

    def _run(self, *command, **options) -> subprocess.CompletedProcess:
        return subprocess.run(
            command, check=False, capture_output=True, text=True, **options
        )

    # --- key and access data

    @property
    def key(self) -> Path:
        return self.work / "key.txt"

    def combine(self, shares: list[str]) -> None:
        """Rebuilds the key. The shares go through a pipe and into no file."""
        done = subprocess.run(
            ["ssss-combine", "-t", str(len(shares)), "-q"],
            check=False,
            input="".join(share + "\n" for share in shares).encode(),
            capture_output=True,
        )
        lines = done.stdout.decode("ascii", "replace").strip().splitlines()
        if not lines or not re.fullmatch(r"AGE-SECRET-KEY-[0-9A-Z-]+", lines[-1]):
            raise WrongShares("Die drei Karten ergeben keinen Schlüssel.")
        self.key.write_text(lines[-1] + "\n")

    def open_access(self) -> None:
        for name in ("storage", "vault", "git"):
            target = self.work / f"{name}.access"
            done = self._run(
                "age", "-d", "-i", self.key, "-o", target, self.access / f"{name}.age"
            )
            if done.returncode:
                self.key.unlink()
                raise WrongKey("Der Schlüssel passt nicht zu diesem Programm.")
        for line in (self.work / "storage.access").read_text().splitlines():
            name, _, value = line.removeprefix("export ").partition("=")
            if name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
                self.storage[name] = value.strip().strip("\"'")

    # --- backups

    def _restic(self, name: str, *arguments) -> list:
        # The access may only read, so restic must not write a lock.
        return [
            "restic",
            "--no-lock",
            "--json",
            "--cache-dir",
            self.work / "cache",
            "-r",
            self.config[name]["repository"],
            "-p",
            self.work / f"{name}.access",
            *arguments,
        ]

    def _reachable(self, repository: str) -> bool:
        """restic itself tries for 15 minutes before it gives up."""
        url = urllib.parse.urlsplit(repository.removeprefix("s3:"))
        if not url.hostname:
            return True
        port = url.port or {"http": 80}.get(url.scheme, 443)
        try:
            socket.create_connection((url.hostname, port), timeout=15).close()
        except OSError:
            return False
        return True

    def snapshots(self, name: str) -> list[datetime]:
        """The dates of the backups, newest first."""
        place = self.config[name]
        if not self._reachable(place["repository"]):
            raise Problem(
                "Der Backup-Speicher antwortet nicht.",
                "Prüf, ob im Browser eine Webseite lädt. " + AGAIN,
            )
        listing = self._restic(name, "snapshots", "--host", place["host"])
        try:
            done = self._run(
                *listing,
                "--tag",
                self.config["snapshot_tag"],
                env=os.environ | self.storage,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            raise Problem("Der Backup-Speicher braucht zu lange.") from None
        if done.returncode:
            raise Problem(
                "Der Backup-Speicher lässt uns nicht an die Sicherung.",
                "Steht oben »denied« oder »InvalidAccessKeyId«, ist der Zugang gesperrt: "
                "Melde dich beim Anbieter an. Sonst: " + AGAIN,
                last_lines(done.stderr),
            )
        times = [
            datetime.fromisoformat(s["time"]) for s in json.loads(done.stdout) or []
        ]
        if not times:
            raise Problem(
                "Im Speicher liegt keine passende Sicherung.",
                "Schau mit den gedruckten Karten von Hand nach.",
            )
        return sorted(times, reverse=True)

    def fetch(self, name: str, target: Path, progress) -> None:
        """Restores the newest backup. `progress` gets a number from 0 to 1."""
        place = self.config[name]
        self.snapshots(name)
        part = target.with_name(target.name + ".part")
        command = self._restic(
            name,
            "restore",
            f"latest:{place['path']}",
            "--host",
            place["host"],
            "--tag",
            self.config["snapshot_tag"],
            "--target",
            part,
        )
        with open(self.work / "restic.log", "w+") as log:
            with subprocess.Popen(
                command,
                env=os.environ | self.storage,
                stdout=subprocess.PIPE,
                stderr=log,
                text=True,
            ) as run:
                for line in run.stdout:
                    try:
                        progress(json.loads(line).get("percent_done", 0))
                    except ValueError:
                        pass
            log.seek(0)
            if run.returncode:
                raise Problem(
                    "Der Download ist abgebrochen.",
                    f"Prüf das Internet und den freien Platz (df -h {self.work}). "
                    + AGAIN,
                    last_lines(log.read()),
                )
        self._writable(part)
        part.rename(target)

    # --- vault

    @property
    def vault(self) -> Path:
        return self.work / "tresor"

    def get_vault(self, progress) -> None:
        if not self.vault.exists():
            self.fetch("vault", self.vault, progress)
        database = self.vault / "db.sqlite3"
        if database.exists():
            return
        # The backup holds only the nightly copy of the database.
        copy = self.vault / "backup" / "db.sqlite3"
        if not copy.exists():
            raise Problem("In der Sicherung fehlt die Datenbank des Tresors.", OLDER)
        part = self.work / "db.part"
        shutil.copyfile(copy, part)
        check = self._run("sqlite3", part, "PRAGMA integrity_check;")
        if check.stdout.strip() != "ok":
            raise Problem("Die Datenbank des Tresors ist beschädigt.", OLDER)
        part.rename(database)

    @property
    def address(self) -> str:
        return f"https://localhost:{self.port}"

    def _free_port(self) -> int:
        for port in range(8222, 8232):
            with socket.socket() as probe:
                if probe.connect_ex(("127.0.0.1", port)):
                    return port
        raise Problem(
            "Alle vorgesehenen Anschlüsse sind belegt.",
            "Starte den Computer neu und dann dieses Programm noch einmal.",
        )

    def start_vault(self) -> None:
        certificate, private = self.work / "tls.crt", self.work / "tls.key"
        if not certificate.exists():
            made = self._run(
                *[
                    "openssl",
                    "req",
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-nodes",
                    "-days",
                    "30",
                    "-subj",
                    "/CN=localhost",
                ],
                *["-addext", "subjectAltName=DNS:localhost"],
                *["-keyout", private, "-out", certificate],
            )
            if made.returncode:
                raise Problem(
                    "Das Zertifikat ließ sich nicht ausstellen.",
                    detail=last_lines(made.stderr),
                )
        self.port = self.port or self._free_port()
        log = self.work / "tresor.log"
        # Without https the web page refuses to log in, on localhost too.
        with open(log, "w") as output:
            self.server = subprocess.Popen(
                ["vaultwarden"],
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=output,
                # Ctrl+C in the terminal must not reach it.
                start_new_session=True,
                env={
                    "PATH": os.environ["PATH"],
                    "DATA_FOLDER": str(self.vault),
                    "WEB_VAULT_FOLDER": str(self.web_vault),
                    "ROCKET_ADDRESS": "127.0.0.1",
                    "ROCKET_PORT": str(self.port),
                    "ROCKET_TLS": f'{{certs="{certificate}",key="{private}"}}',
                    "DOMAIN": self.address,
                    "SIGNUPS_ALLOWED": "false",
                    "DISABLE_ICON_DOWNLOAD": "true",
                },
            )
        for _ in range(120):
            if self.server.poll() is not None:
                break
            with socket.socket() as probe:
                if not probe.connect_ex(("127.0.0.1", self.port)):
                    return
            time.sleep(0.25)
        self.stop_vault()
        raise Problem("Der Tresor startet nicht.", detail=last_lines(log.read_text()))

    def stop_vault(self) -> None:
        if self.server:
            self.server.terminate()
            try:
                self.server.wait(10)
            except subprocess.TimeoutExpired:
                self.server.kill()
                self.server.wait()
            self.server = None

    def remove_second_factor(self) -> None:
        """Changes the working copy. The backup stays as it is."""
        self.stop_vault()
        done = self._run("sqlite3", self.vault / "db.sqlite3", "DELETE FROM twofactor;")
        if done.returncode:
            raise Problem("Die Kopie ließ sich nicht ändern.", detail=done.stderr)
        self.start_vault()

    # --- repository

    @property
    def repository(self) -> Path:
        return self.work / "infra"

    def get_repository(self, progress) -> None:
        bare = self.work / "infra.git"
        if not bare.exists():
            self.fetch("git", bare, progress)
        if not self.repository.exists():
            part = self.work / "infra.part"
            shutil.rmtree(part, ignore_errors=True)
            branch = self.config["git"]["branch"]
            done = self._run("git", "clone", "-q", "--branch", branch, bare, part)
            if done.returncode:
                raise Problem(
                    "Das Repository ist da, lässt sich aber nicht auspacken.",
                    f"Es liegt in {bare}. Notiere das für den Wiederaufbau.",
                    last_lines(done.stderr),
                )
            part.rename(self.repository)

    def repository_date(self) -> datetime:
        branch = f"origin/{self.config['git']['branch']}"
        done = self._run(
            "git", "-C", self.repository, "log", "-1", "--format=%ct", branch
        )
        return datetime.fromtimestamp(int(done.stdout)).astimezone()

    def repository_outdated(self) -> bool:
        age = datetime.now().astimezone() - self.repository_date()
        return age.days >= self.config["git"]["max_age_days"]

    def key_opens_repository(self) -> bool:
        probe = self.repository / self.config["git"]["probe"]
        return (
            self._run("age", "-d", "-i", self.key, "-o", "/dev/null", probe).returncode
            == 0
        )

    # --- end

    def save(self) -> Path:
        """Copies vault and repository to the home directory."""
        number, target = 1, Path.home() / "gerettet"
        while target.exists():
            number += 1
            target = Path.home() / f"gerettet-{number}"
        self.stop_vault()
        try:
            shutil.copytree(self.vault, target / "tresor", symlinks=True)
            if self.repository.exists():
                shutil.copytree(self.repository, target / "infra", symlinks=True)
        except OSError as error:
            raise Problem(
                "Das Sichern ist gescheitert.",
                f"Prüf den freien Platz (df -h {Path.home()}). Unvollständig ist: {target}",
                str(error)[:200],
            ) from None
        finally:
            self.start_vault()
        return target
