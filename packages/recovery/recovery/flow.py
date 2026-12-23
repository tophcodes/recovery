"""The conversation: asks the reader and calls the core. Any display with the
methods of `Plain` can run it."""

from .core import Problem, Recovery, WrongKey, WrongShares
from .shares import Share, ShareError

STEPS = ["Share-Karten", "Zugang", "Tresor", "Repository", "Öffnen"]
MENU = [
    "Adresse des Tresors noch einmal zeigen",
    "Er will Code oder YubiKey: zweiten Faktor entfernen",
    "Repository: Stand zeigen oder noch einmal holen",
    "Sicherungen und Kennung des Lese-Zugangs zeigen",
    "Tresor und Repository auf die Platte sichern",
    "Beenden und aufräumen",
]


def date(moment) -> str:
    return f"{moment.astimezone():%d.%m.%Y, %H:%M} Uhr"


class Flow:
    def __init__(self, core: Recovery, ui):
        self.core = core
        self.ui = ui
        self.saved = None
        # What stays on the terminal after the end.
        self.farewell = ""

    def run(self) -> None:
        ui, core = self.ui, self.core
        ui.greet("Alles weg? Quatsch. Es liegt nur gerade woanders. Wir holen das!")
        ui.say(
            "Dieses Programm holt den Passwort-Tresor und das Repository aus der",
            "Sicherung. Die Sicherung selbst ändert es nicht.",
        )
        ui.say(
            "Du brauchst drei Share-Karten, E-Mail-Adresse und Master-Passwort des",
            "Tresors.",
        )
        if core.config["test_data"]:
            ui.warn("TESTDATEN. Diese Fassung öffnet nur einen Übungstresor.")
        if core.started:
            ui.say("Hier liegt noch ein angefangener Versuch.")
            if not ui.confirm("Dort weitermachen? Bei n wird er gelöscht."):
                core.delete_directory()
        else:
            ui.pause("Leg die Karten bereit.")
        core.open_directory()
        self.open_access()
        ui.step(3)
        with ui.busy(
            "Der Tresor kommt aus der Sicherung", "Wir schleppen, du atmest."
        ) as progress:
            core.get_vault(progress)
        ui.say("Der Tresor ist da.")
        ui.step(4)
        self.get_repository()
        ui.step(5)
        with ui.busy("Der Tresor startet", "Einmal kräftig pusten ..."):
            core.start_vault()
        ui.clear()
        self.show_address()
        while self.menu():
            pass

    # --- shares

    def read_share(self, position: int, others: list[Share]) -> Share:
        ui = self.ui
        share = Share(self.core.config["share_digits"])
        while not share.complete:
            prompt = f"Karte {position} von 3"
            if share.number is not None:
                prompt += f", noch {share.missing} Zeichen"
            line = ui.secret(f"{prompt}:")
            if line.strip().lower() == "neu":
                share = Share(share.expected)
                ui.say("Gut, diese Karte noch einmal von der ersten Zeile an.")
                continue
            try:
                share.add(line)
            except ShareError as error:
                ui.say(f"{error} Tippe diese Zeile noch einmal.")
                continue
            if any(share.number == other.number for other in others):
                ui.say(
                    f"Karte Nummer {share.number} hast du schon eingegeben.",
                    "Nimm eine andere.",
                )
                share = Share(share.expected)
        ui.say(f"Karte Nummer {share.number}: Länge und Zeichen stimmen.")
        return share

    def read_shares(self) -> None:
        ui = self.ui
        ui.say(
            "Tippe jede gedruckte Zeile ab und drück danach Enter. Du siehst dabei",
            "nichts. Leerzeichen stören nicht. Mit neu fängst du die Karte von vorn an.",
        )
        shares = []
        while len(shares) < 3:
            shares.append(self.read_share(len(shares) + 1, shares))
        while True:
            try:
                self.core.combine([str(share) for share in shares])
                break
            except WrongShares as problem:
                ui.clear()
                ui.say(str(problem))
                ui.say(
                    "Meist ist ein Zeichen vertippt. Oder eine Karte gehört zu einem",
                    "alten Satz: Die id oben muss auf allen drei Karten gleich sein.",
                )
            places = {str(share.number): at for at, share in enumerate(shares)}
            answer = ui.ask(
                f"Welche noch einmal? {', '.join(places)} oder Enter für alle:"
            )
            again = [places[answer]] if answer in places else [0, 1, 2]
            others = [share for at, share in enumerate(shares) if at not in again]
            for at in again:
                shares[at] = self.read_share(at + 1, others)
                others.append(shares[at])
        ui.clear()
        ui.say("Der Schlüssel ist da. Behalte die Karten, bis alles wieder läuft.")

    def open_access(self) -> None:
        ui = self.ui
        while True:
            if not self.core.key.exists():
                ui.step(1)
                self.read_shares()
            ui.step(2)
            try:
                self.core.open_access()
            except WrongKey as problem:
                ui.say(str(problem))
                ui.say(
                    "Die Karten sind älter oder neuer als das Programm. Suche Karten mit",
                    "einer anderen id oder nimm das gedruckte Zugangsblatt.",
                )
                if not ui.confirm("Andere Karten eingeben?"):
                    raise Problem(
                        "Kein passender Schlüssel.",
                        "Nimm die gedruckten Karten für den Weg von Hand.",
                    ) from None
            else:
                ui.say("Der Zugang zur Sicherung ist offen.")
                return

    # --- repository

    def get_repository(self) -> None:
        """The vault matters more, so a failure here ends nothing."""
        ui, core = self.ui, self.core
        try:
            with ui.busy(
                "Das Repository kommt aus der Sicherung", "Der Bauplan! Nicht knicken."
            ) as progress:
                core.get_repository(progress)
        except Problem as problem:
            ui.problem(
                str(problem),
                "Der Tresor geht trotzdem. Punkt 3 im Menü versucht es noch einmal.",
            )
            ui.pause()
            return
        ui.say(f"Stand des Repositorys: {date(core.repository_date())}")
        outdated, opens = core.repository_outdated(), core.key_opens_repository()
        if outdated:
            days = core.config["git"]["max_age_days"]
            ui.warn(f"Älter als {days} Tage. Hol den neueren Stand beim Git-Anbieter.")
        if opens:
            ui.say("Dein Schlüssel öffnet die Geheimnisse darin.")
        else:
            ui.warn("Dein Schlüssel öffnet die Geheimnisse darin nicht.")
        if outdated or not opens:
            ui.pause("Notiere das für den Wiederaufbau.")

    # --- menu

    def show_address(self) -> None:
        self.ui.say(f"DER TRESOR IST OFFEN: {self.core.address}")
        self.ui.say(
            "Öffne die Adresse im Browser auf diesem Computer. Er warnt vor dem",
            "Zertifikat, weil es gerade erst entstanden ist. Geh nur hier über",
            "»Erweitert« weiter. Lass dieses Fenster offen.",
        )

    def remove_second_factor(self) -> None:
        ui = self.ui
        ui.say(
            "Das entfernt die zweiten Faktoren aller Konten in dieser Kopie.",
            "Die Sicherung bleibt, wie sie ist.",
        )
        if not ui.confirm("Entfernen?"):
            return
        with ui.busy("Der Tresor startet neu"):
            self.core.remove_second_factor()
        ui.say("Erledigt. Lade die Seite im Browser neu und melde dich noch einmal an.")

    def show_backups(self) -> None:
        ui, core = self.ui, self.core
        access = core.storage.get("AWS_ACCESS_KEY_ID", "unbekannt")
        ui.say(
            f"Kennung deines Lese-Zugangs: {access}. Lösch ihn beim Anbieter nicht,",
            "sonst kommst du nicht mehr an die Sicherungen.",
        )
        for name, title in (("vault", "Tresor"), ("git", "Repository")):
            with ui.busy(f"Sicherungen auflisten: {title}"):
                times = core.snapshots(name)
            ui.say(f"{title}: Anzahl {len(times)}, neueste vom {date(times[0])}")

    def save(self) -> None:
        with self.ui.busy("Tresor und Repository gehen auf die Platte"):
            self.saved = self.core.save()
        self.ui.say(
            f"Gesichert in {self.saved}. Kopier den Ordner auf einen zweiten",
            "Datenträger. Der Tresor darin ist mit dem Master-Passwort verschlüsselt,",
            "die Geheimnisse im Repository mit dem Schlüssel aus den Karten.",
        )

    def finish(self) -> bool:
        """Whether the reader stays in the menu after all."""
        ui, core = self.ui, self.core
        if not self.saved:
            ui.say("Du hast noch nichts auf die Platte gesichert (Punkt 5).")
            if not ui.confirm("Trotzdem beenden?"):
                return True
        core.stop_vault()
        ui.say(
            "Im Arbeitsordner liegen noch Schlüssel, Zugänge und Kopien. Nach dem",
            "Löschen brauchst du die drei Share-Karten noch einmal.",
        )
        if ui.confirm("Alles davon löschen?"):
            core.delete_directory()
            self.farewell = "Gelöscht."
        else:
            self.farewell = (
                f"Es liegt weiter in {core.work}. Der nächste Start macht dort weiter."
            )
        return False

    def menu(self) -> bool:
        choice = self.ui.choose(MENU)
        self.ui.clear()
        actions = [
            self.show_address,
            self.remove_second_factor,
            self.get_repository,
            self.show_backups,
            self.save,
            self.finish,
        ]
        try:
            stays = actions[choice - 1]()
        except Problem as problem:
            self.ui.problem(str(problem), problem.advice, problem.detail)
            return True
        return choice != len(MENU) or stays
