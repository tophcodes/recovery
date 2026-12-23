"""End-to-end tests in plain mode. Each one builds as its own check."""

import os
import re
import socket
import stat
import subprocess
import time
from pathlib import Path

import pytest
from driver import FOLDER, OTHER, SHARES, Reader, login


def start(which: str = "current", **options) -> Reader:
    return Reader(os.environ[which], "--plain", "--directory", str(work()), **options)


def work() -> Path:
    return Path(os.environ["TMPDIR"], "work")


def begin(which: str = "current") -> Reader:
    reader = start(which)
    reader.sees("Weiter mit Enter")
    reader.types("")
    return reader


def no_share_in(text: str) -> None:
    text = re.sub(r"\s", "", text)
    for share in SHARES + OTHER + FOLDER:
        digits = share.split("-")[2]
        for at in range(len(digits) - 12):
            assert digits[at : at + 12] not in text


def test_whole_way():
    reader = begin()
    reader.shares()
    reader.sees("Stand des Repositorys: 02.01.2026")
    reader.sees("öffnet die Geheimnisse darin.")
    address = reader.address()
    assert stat.S_IMODE(work().stat().st_mode) == 0o700
    assert login(address) == "second factor"
    reader.types("2")
    reader.sees("Entfernen?")
    reader.types("j")
    reader.sees("Erledigt.")
    assert login(address) == "Probe-Eintrag: geheim-1"
    reader.types("4")
    reader.sees("testdaten-lesezugang")
    reader.sees("Repository: Anzahl 1")
    reader.types("5")
    reader.sees("Gesichert in")
    saved = Path(os.environ["HOME"], "gerettet")
    assert (saved / "tresor" / "db.sqlite3").stat().st_size > 0
    assert (saved / "repository" / "secrets" / "probe.age").exists()
    assert sorted(path.name for path in saved.iterdir()) == ["repository", "tresor"]
    # The vault runs again after the copy was taken.
    assert login(address) == "Probe-Eintrag: geheim-1"
    reader.types("6")
    reader.sees("Alles davon löschen?")
    reader.types("j")
    reader.sees("Gelöscht.")
    assert reader.ends() == 0
    assert not work().exists()
    assert subprocess.run(["pgrep", "-x", "vaultwarden"], check=False).returncode == 1
    no_share_in(reader.output())


def test_mistyped_share():
    reader = begin()
    reader.sees("Karte 1 von 3:")
    reader.types("breakglass-1-12g4")
    reader.sees("3. Zeichen gibt es auf der Karte nicht")
    reader.types("irgendwas")
    reader.sees("beginnt mit breakglass")
    reader.types_share(SHARES[0])
    reader.sees("Karte 2 von 3:")
    reader.types(SHARES[0][:27])
    reader.sees("hast du schon eingegeben")
    # A line too long, then a card started over.
    reader.types(SHARES[1][:27])
    reader.sees("noch 134 Zeichen")
    reader.types("a" * 135)
    reader.sees("1 Zeichen zu viel")
    reader.types("neu")
    swapped = SHARES[1][:-1] + ("0" if SHARES[1][-1] != "0" else "1")
    reader.sees("Karte 2 von 3:")
    reader.types_share(swapped)
    reader.sees("Karte 3 von 3:")
    # Pasted in one piece, with spaces and capitals.
    reader.types(SHARES[2].upper().replace("A", "A "))
    reader.sees("ergeben keinen Schlüssel")
    reader.sees("Welche noch einmal?")
    reader.types("2")
    reader.sees("Karte 2 von 3:")
    reader.types_share(SHARES[1])
    reader.sees("Der Schlüssel ist da.")
    reader.address()
    no_share_in(reader.output())


def test_shares_of_another_set():
    reader = begin()
    reader.shares([*SHARES[:2], OTHER[2]])
    reader.sees("ergeben keinen Schlüssel")
    reader.types("")
    reader.shares(OTHER[:3])
    reader.sees("passt nicht zu diesem Programm")
    reader.sees("Andere Karten eingeben?")
    reader.types("j")
    reader.shares(SHARES[3:])
    reader.address()
    no_share_in(reader.output())


def test_pasted_at_once():
    """Three shares and a surplus one arrive together, between the questions."""
    reader = begin()
    reader.sees("Karte 1 von 3:")
    reader.child.send("\r".join(SHARES[:4]) + "\r")
    reader.address()
    no_share_in(reader.output())
    with pytest.raises(AssertionError):
        no_share_in(SHARES[3])


def test_unreachable_backup():
    reader = begin("unreachable")
    reader.shares()
    reader.sees("Der Backup-Speicher antwortet nicht.")
    reader.sees("Was jetzt?")
    assert reader.ends() == 1
    # The key is kept, so the second run asks for no share.
    reader = start("current")
    reader.sees("angefangener Versuch")
    reader.types("j")
    reader.address()


def test_wrong_backup_password():
    reader = begin("denied")
    reader.shares()
    reader.sees("lässt uns nicht an die Sicherung")
    assert reader.ends() == 1


def test_repository_missing():
    reader = begin("no_repository")
    reader.shares()
    reader.sees("Der Tresor geht trotzdem.")
    reader.types("")
    assert login(reader.address()) == "second factor"


def test_outdated_repository():
    reader = begin("outdated")
    reader.shares()
    reader.sees("ACHTUNG: Älter als 2 Tage.")
    reader.sees("Notiere das")
    reader.types("")
    reader.address()


def test_interrupted():
    reader = begin()
    reader.shares()
    reader.address()
    reader.child.send("\x03")
    reader.sees("Beim nächsten Start geht es hier weiter.")
    assert reader.ends() == 130
    assert subprocess.run(["pgrep", "-x", "vaultwarden"], check=False).returncode == 1
    reader = start()
    reader.sees("angefangener Versuch")
    reader.types("n")
    reader.sees("Karte 1 von 3")
    assert not (work() / "key.txt").exists()


def test_foreign_directory():
    os.symlink(os.environ["HOME"], work())
    reader = begin()
    reader.sees("gehört dir nicht")
    assert reader.ends() == 1


def test_terminal_without_utf8():
    reader = start(LC_ALL="C")
    reader.sees("und Master-Passwort des")
    reader.output().encode("ascii")


def test_over_s3():
    """The storage speaks S3, wants the access data and refuses to write."""
    storage = Path(os.environ["TMPDIR"], "storage")
    storage.mkdir()
    (storage / "backups").symlink_to(os.environ["backups"])
    command = "rclone serve s3 --read-only --copy-links --addr 127.0.0.1:9000"
    command += " --auth-key testdaten-lesezugang,testdaten"
    server = subprocess.Popen([*command.split(), storage])
    try:
        for _ in range(100):
            with socket.socket() as probe:
                if not probe.connect_ex(("127.0.0.1", 9000)):
                    break
            time.sleep(0.1)
        reader = begin("over_s3")
        reader.shares()
        assert login(reader.address()) == "second factor"
    finally:
        server.kill()
