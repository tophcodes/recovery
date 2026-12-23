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

from .shares import combine
from .texts import Texts


class Problem(Exception):
    """Something failed. `advice` says what the reader does next."""

    def __init__(self, message: str, advice: str, detail: str = ""):
        super().__init__(message)
        self.advice = advice
        self.detail = detail.strip()


class WrongShares(Exception):
    """The shares do not combine to a key."""


class WrongKey(Exception):
    """The key is valid and opens other data than this program's."""


def default_directory(name: str) -> Path:
    memory = Path("/dev/shm")
    if sys.platform == "linux" and os.access(memory, os.W_OK):
        return memory / f"{name}-{os.getuid()}"
    return Path.home() / f".{name}"


def last_lines(text: str, count: int = 2) -> str:
    return "\n".join(text.strip().splitlines()[-count:])


def age(moment: datetime) -> int:
    """In full days."""
    return (datetime.now().astimezone() - moment).days


class Recovery:
    def __init__(self, config: dict, texts: Texts, access: Path, work: Path):
        self.backups = config["backups"]
        self.texts = texts
        self.access = access
        self.work = work
        self.port = None
        self.server = None
        # The step whose vault runs, for a restart.
        self.vault_step = None

    def problem(self, key: str, advice: str = "again", detail: str = "", **values):
        """A failure in the words of the configuration."""
        texts = self.texts
        values = {"again": texts("again")} | values
        return Problem(texts(key, **values), texts(advice, **values), detail)

    # --- working directory

    @property
    def started(self) -> bool:
        """An earlier run left something of ours here."""
        restored = self.data.is_dir() and any(self.data.iterdir())
        return self._ours() and (self.key.exists() or restored)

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
            raise self.problem(
                "directory_foreign", "restart_computer", folder=self.work
            )
        self.work.chmod(0o700)
        self.data.mkdir(exist_ok=True)

    @property
    def data(self) -> Path:
        """Holds one folder per restored backup and nothing else."""
        return self.work / "data"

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
        key = combine(shares)
        if not key:
            raise WrongShares
        self.key.write_text(key + "\n")

    def _opened(self, file: str) -> Path:
        return self.work / "access" / file

    def open_access(self) -> None:
        for backup in self.backups.values():
            for file in (backup["passwordFile"], backup["environmentFile"]):
                if not file:
                    continue
                target = self._opened(file)
                target.parent.mkdir(parents=True, exist_ok=True)
                source = self.access / file
                done = self._run("age", "-d", "-i", self.key, "-o", target, source)
                if done.returncode:
                    self.key.unlink()
                    raise WrongKey

    def environment(self, name: str) -> dict[str, str]:
        """What restic gets to log in at the storage."""
        file = self.backups[name]["environmentFile"]
        values = {}
        for line in self._opened(file).read_text().splitlines() if file else []:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            found = re.fullmatch(r"(?:export )?([A-Z][A-Z0-9_]*)=(.*)", line)
            if not found:
                raise self.problem("access_unreadable", "key_wrong_advice", file=file)
            values[found[1]] = found[2].strip().strip("\"'")
        return values

    # --- backups

    def _restic(self, name: str, *arguments) -> list:
        backup = self.backups[name]
        tag = ["--tag", backup["tag"]] if backup["tag"] else []
        # The access may only read, so restic must not write a lock.
        return [
            "restic",
            "--no-lock",
            "--json",
            "--cache-dir",
            self.work / "cache",
            "-r",
            backup["repository"],
            "-p",
            self._opened(backup["passwordFile"]),
            *arguments,
            "--host",
            backup["host"],
            *tag,
        ]

    def _reachable(self, repository: str) -> bool:
        """restic itself tries for 15 minutes before it gives up."""
        url = urllib.parse.urlsplit(re.sub("^(s3|rest):", "", repository))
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
        if not self._reachable(self.backups[name]["repository"]):
            raise self.problem("storage_silent", "storage_silent_advice")
        try:
            done = self._run(
                *self._restic(name, "snapshots"),
                env=os.environ | self.environment(name),
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            raise self.problem("storage_slow") from None
        if done.returncode:
            raise self.problem(
                "storage_refused", "storage_refused_advice", last_lines(done.stderr)
            )
        times = [
            datetime.fromisoformat(s["time"]) for s in json.loads(done.stdout) or []
        ]
        if not times:
            raise self.problem("storage_empty", "storage_empty_advice")
        return sorted(times, reverse=True)

    def fetch(self, name: str, target: Path, progress) -> None:
        """Restores the newest backup. `progress` gets a number from 0 to 1."""
        if target.exists():
            return
        self.snapshots(name)
        target.parent.mkdir(exist_ok=True)
        part = self.work / "part" / name
        command = self._restic(
            name,
            "restore",
            f"latest:{self.backups[name]['path']}",
            "--target",
            part,
        )
        with open(self.work / "restic.log", "w+") as log:
            with subprocess.Popen(
                command,
                env=os.environ | self.environment(name),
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
                raise self.problem(
                    "download_failed",
                    "download_failed_advice",
                    last_lines(log.read()),
                    folder=self.work,
                )
        self._writable(part)
        part.rename(target)

    def outdated(self, name: str) -> datetime | None:
        """The date of the newest backup if it is older than allowed."""
        limit = self.backups[name]["maxAgeDays"]
        if not limit:
            return None
        newest = self.snapshots(name)[0]
        return newest if age(newest) >= limit else None

    # --- vault

    def _prepare_database(self, folder: Path, copy: str | None) -> None:
        database = folder / "db.sqlite3"
        if database.exists():
            return
        # The backup may hold only a copy that Vaultwarden did not write to.
        if not copy or not (folder / copy).exists():
            raise self.problem("vault_no_database", "older_backup")
        part = self.work / "db.part"
        shutil.copyfile(folder / copy, part)
        check = self._run("sqlite3", part, "PRAGMA integrity_check;")
        if check.stdout.strip() != "ok":
            raise self.problem("vault_broken_database", "older_backup")
        part.rename(database)

    @property
    def address(self) -> str:
        return f"https://localhost:{self.port}"

    def _free_port(self, first: int) -> int:
        for port in range(first, first + 10):
            with socket.socket() as probe:
                if probe.connect_ex(("127.0.0.1", port)):
                    return port
        raise self.problem("vault_ports_taken", "restart_computer")

    def start_vault(self, step: dict, folder: Path) -> None:
        self._prepare_database(folder, step["database"])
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
                raise self.problem(
                    "vault_no_certificate", detail=last_lines(made.stderr)
                )
        self.port = self.port or self._free_port(step["port"])
        self.vault_step = step, folder
        log = self.work / "vault.log"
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
                    "DATA_FOLDER": str(folder),
                    "WEB_VAULT_FOLDER": step["webVault"],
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
        raise self.problem("vault_not_starting", detail=last_lines(log.read_text()))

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
        step, folder = self.vault_step
        self.stop_vault()
        done = self._run("sqlite3", folder / "db.sqlite3", "DELETE FROM twofactor;")
        if done.returncode:
            raise self.problem("factor_failed", detail=done.stderr)
        self.start_vault(step, folder)

    # --- repository

    def get_repository(self, step: dict, progress) -> None:
        bare = self.work / "git" / step["id"]
        self.fetch(step["backup"], bare, progress)
        target = self.data / step["folder"]
        if target.exists():
            return
        part = self.work / "clone"
        shutil.rmtree(part, ignore_errors=True)
        done = self._run("git", "clone", "-q", "-b", step["branch"], bare, part)
        if done.returncode:
            raise self.problem(
                "git_unpack_failed",
                "git_unpack_advice",
                last_lines(done.stderr),
                folder=bare,
            )
        part.rename(target)

    def repository_date(self, step: dict) -> datetime:
        folder, branch = self.data / step["folder"], f"origin/{step['branch']}"
        done = self._run("git", "-C", folder, "log", "-1", "--format=%ct", branch)
        return datetime.fromtimestamp(int(done.stdout)).astimezone()

    def key_opens(self, file: Path) -> bool:
        done = self._run("age", "-d", "-i", self.key, "-o", "/dev/null", file)
        return done.returncode == 0

    # --- programs of the configuration

    def run_command(self, step: dict) -> str:
        """Runs it unless an earlier start already did. Returns its last lines."""
        log = self.work / f"{step['id']}.log"
        done = self.work / f"{step['id']}.done"
        if not done.exists():
            environment = os.environ | {"RECOVERY_DATA": str(self.data)}
            if step["passKey"]:
                environment["RECOVERY_KEY"] = str(self.key)
            with open(log, "w") as output:
                run = subprocess.run(
                    [step["program"], *step["arguments"]],
                    check=False,
                    cwd=self.data,
                    env=environment,
                    stdin=subprocess.DEVNULL,
                    stdout=output,
                    stderr=output,
                )
            if run.returncode:
                raise self.problem(
                    "command_failed",
                    detail=last_lines(log.read_text(errors="replace")),
                    title=step["title"],
                )
            done.touch()
        return last_lines(log.read_text(errors="replace"), 10)

    # --- end

    def save(self) -> Path:
        """Copies the restored folders to the home directory."""
        name = self.texts("save_folder")
        number, target = 1, Path.home() / name
        while target.exists():
            number += 1
            target = Path.home() / f"{name}-{number}"
        running = self.server
        self.stop_vault()
        try:
            shutil.copytree(self.data, target, symlinks=True)
        except OSError as error:
            raise self.problem(
                "save_failed",
                "save_failed_advice",
                str(error)[:200],
                home=Path.home(),
                folder=target,
            ) from None
        finally:
            if running:
                self.start_vault(*self.vault_step)
        return target
