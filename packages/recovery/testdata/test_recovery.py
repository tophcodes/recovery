"""End-to-end tests in plain mode. Each one builds as its own check."""

import os
import re
import socket
import stat
import subprocess
import time
from pathlib import Path

from driver import FOLDER, OTHER, SHARES, Reader, login, printed_lines, raw_lines


def start(which: str = "current", **options) -> Reader:
    return Reader(os.environ[which], "--plain", "--directory", str(work()), **options)


def work() -> Path:
    return Path(os.environ["TMPDIR"], "work")


def begin(which: str = "current") -> Reader:
    reader = start(which)
    enter(reader)
    return reader


def enter(reader: Reader, question: str = "Möchtest du anfangen?") -> None:
    """The start, the first scenario, and out of its first room."""
    reader.sees(f"{question} [j/n]")
    reader.types("j")
    reader.sees("beenden:")
    reader.types("1")
    reader.sees("1 Leg die Karten bereit.")
    reader.sees("beenden:")
    reader.types("1")


def gives_up(reader: Reader) -> None:
    """Out of the question that follows a failure."""
    reader.sees("3 Beenden")
    reader.sees("beenden:")
    reader.types("3")
    assert reader.ends() == 1


def no_share_in(text: str) -> None:
    text = re.sub(r"\s", "", text)
    for share in SHARES + OTHER + FOLDER:
        digits = share.split("-")[2]
        for at in range(len(digits) - 12):
            assert digits[at : at + 12] not in text


def in_files(shares: list[str]) -> list[Path]:
    """Files that hold a part of a share, apart from the test data."""
    parts = [line for share in shares for line in raw_lines(share)[1:-1]]
    parts += [part.replace(" ", "") for part in parts]
    found = []
    for top in (os.environ["TMPDIR"], os.environ["HOME"], "/dev/shm"):
        for path in Path(top).rglob("*"):
            if path.is_file() and path.parent != Path.cwd():
                text = path.read_text("latin1")
                found += [path for part in parts if part in text]
    return found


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
    assert not in_files(SHARES)
    reader.types("j")
    reader.sees("Gelöscht.")
    assert reader.ends() == 0
    assert not work().exists()
    assert subprocess.run(["pgrep", "-x", "vaultwarden"], check=False).returncode == 1
    assert not in_files(SHARES)
    # The shares show while they are typed, and nothing repeats them later.
    no_share_in(reader.output().split("Der Schlüssel ist da.")[1])
    assert "AGE-SECRET" not in reader.output()


def test_mistyped_share():
    """A single line can be corrected, at once and after a failed combine."""
    reader = begin()
    reader.sees("Karte 1 von 3")
    first = printed_lines(SHARES[0])
    reader.types("9")
    reader.sees("Diese Nummer gibt es nicht.")
    reader.types(first[0])
    reader.sees("Zeile 1 von 7:")
    reader.types(first[1][:-1])
    reader.sees("Zeile 1 hat 25 Zeichen, auf der Karte sind es 26.")
    reader.types("g" + first[1][1:])
    reader.sees("Zeile 1, Zeichen 1 gibt es auf keiner Karte.")
    for line in first[1:3]:
        reader.types(line.upper())
    # A character that cards have, in the wrong place.
    reader.sees("Zeile 3 von 7:")
    reader.types(("6" if first[3][0] != "6" else "b") + first[3][1:])
    reader.sees("^^")
    reader.sees("Zeile 3 passt nicht zu ihren Prüfzeichen")
    reader.sees("Mit Enter tippst du Zeile 3 neu.")
    reader.types("")
    reader.sees("Zeile 3 von 7:")
    for line in first[3:]:
        reader.types(line)
    reader.sees("Stimmt alles?")
    # Another line gets typed again without the rest.
    reader.types("5")
    reader.sees("Zeile 5 von 7:")
    reader.types(first[5])
    reader.sees("Stimmt alles?")
    reader.types("")
    reader.sees("Karte 2 von 3")
    reader.types("1")
    reader.sees("Karte Nummer 1 hast du schon eingegeben.")
    # The line of ssss itself has no check characters to find the mistake.
    lines = raw_lines(SHARES[1])
    wrong = ("0" if lines[3][0] != "0" else "1") + lines[3][1:]
    reader.types("".join([*lines[:3], wrong, *lines[4:]]))
    reader.sees("Stimmt alles?")
    reader.types("")
    reader.shares_from(3, [SHARES[2]])
    reader.sees("ergeben keinen Schlüssel")
    reader.sees("Welche Karte ansehen? 1, 2, 3 oder Enter für alle:")
    reader.types("2")
    # The card comes back with its content.
    reader.sees(f"3 {wrong}")
    reader.sees("Stimmt alles?")
    reader.types("3")
    reader.sees("Zeile 3 von 7:")
    reader.types(lines[3])
    reader.sees("Stimmt alles?")
    reader.types("")
    reader.sees("Der Schlüssel ist da.")
    reader.address()
    text = " ".join(reader.output().split())
    assert text.count("Diese schlichte Anzeige löscht nicht, was du tippst.") == 1
    assert text.count("Schaut niemand zu") == 1
    assert "AGE-SECRET" not in reader.output()


def test_wrong_card_number():
    """The first line shows it, and the number can be changed alone."""
    reader = begin()
    reader.sees("Nummer der Karte")
    reader.types("2")
    reader.types(printed_lines(SHARES[0])[1])
    reader.sees("und oben die Nummer 2.")
    reader.sees("Mit Enter tippst du Zeile 1 neu.")
    reader.types("0")
    reader.sees("Nummer der Karte")
    reader.types("1")
    for line in printed_lines(SHARES[0])[2:]:
        reader.types(line)
    reader.sees("Stimmt alles?")


def test_start_a_card_over():
    reader = begin()
    reader.sees("Karte 1 von 3")
    # Pasted in one piece, with spaces and capitals.
    reader.types(SHARES[3].upper().replace("A", "A "))
    reader.sees("Stimmt alles?")
    reader.types("neu")
    reader.sees("Nummer der Karte")
    reader.types(SHARES[0])
    reader.sees("Stimmt alles?")
    reader.types("")
    reader.shares_from(2, SHARES[1:3])
    reader.address()


def test_shares_of_another_set():
    reader = begin()
    reader.shares([*SHARES[:2], OTHER[2]])
    reader.sees("ergeben keinen Schlüssel")
    # All of them open again, and two become cards of the other set.
    reader.types("")
    for position, share in enumerate(OTHER[:2], 1):
        reader.sees(reader.card.format(position))
        reader.sees("Stimmt alles?")
        reader.types("neu")
        reader.types_share(share)
    reader.sees(reader.card.format(3))
    reader.sees("Stimmt alles?")
    reader.types("")
    reader.sees("passt nicht zu diesem Programm")
    reader.sees("Andere Karten eingeben?")
    reader.types("j")
    reader.shares(SHARES[3:])
    reader.address()


def test_unreachable_backup():
    reader = begin("unreachable")
    reader.shares()
    reader.sees("Der Backup-Speicher antwortet nicht.")
    reader.sees("Was jetzt?")
    gives_up(reader)
    # The key is kept, so the second run asks for no share.
    reader = begin("current")
    reader.sees("angefangener Versuch")
    reader.types("j")
    reader.address()


def test_wrong_backup_password():
    reader = begin("denied")
    reader.shares()
    reader.sees("lässt uns nicht an die Sicherung")
    gives_up(reader)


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
    reader = begin()
    reader.sees("angefangener Versuch")
    reader.types("n")
    reader.sees("Karte 1 von 3")
    assert not (work() / "key.txt").exists()


def test_foreign_directory():
    os.symlink(os.environ["HOME"], work())
    reader = begin()
    reader.sees("gehört dir nicht")
    gives_up(reader)


def test_terminal_without_utf8():
    reader = start(LC_ALL="C")
    reader.sees("--plain ist angegeben")
    enter(reader, "Moechtest du anfangen?")
    reader.sees("Nummer der Karte")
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
