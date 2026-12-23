"""The conversation: asks the reader and calls the core. Any display with the
methods of `Plain` can run it."""

from .core import Problem, Recovery, WrongKey, WrongShares, age
from .shares import Card
from .texts import Texts


def step_titles(config: dict, texts: Texts) -> list[str]:
    fixed = [texts("title_shares"), texts("title_access")]
    return fixed + [step["title"] for step in config["guide"]]


class Flow:
    def __init__(self, config: dict, texts: Texts, core: Recovery, ui):
        self.config = config
        self.shares = config["shares"]
        self.guide = config["guide"]
        self.texts = texts
        self.core = core
        self.ui = ui
        self.saved = False
        # What stays on the terminal after the end.
        self.farewell = ""

    def tell(self, key: str, **values) -> None:
        self.ui.say(self.texts(key, **values))

    def run(self) -> None:
        ui, core, texts = self.ui, self.core, self.texts
        ui.greet(texts("greeting"))
        self.tell("intro")
        self.tell("needs")
        if self.config["testData"]:
            self.tell("test_data")
        if core.started:
            self.tell("resume")
            if not ui.confirm(texts("resume_question")):
                core.delete_directory()
        else:
            ui.pause(texts("ready"))
        core.open_directory()
        self.open_access()
        for number, step in enumerate(self.guide, 3):
            ui.step(number)
            self.do(step)
        ui.clear()
        for step in self.guide:
            if step["kind"] == "vaultwarden" and core.server:
                self.show_address()
            elif step["kind"] == "restore" and step["menu"]:
                self.show_folder(step)
        while self.menu():
            pass

    # --- shares

    def enter_card(self, position: int, card: Card, others: list[Card]) -> None:
        """The reader types the card, or corrects what it already holds."""
        card.taken = {int(other.number) for other in others}
        self.ui.enter_card(card, self.texts("share_heading", position=position))
        self.tell("share_complete", number=int(card.number))

    def read_shares(self) -> None:
        ui, texts = self.ui, self.texts
        cards = []
        while len(cards) < self.shares["threshold"]:
            card = Card(self.shares, texts)
            self.enter_card(len(cards) + 1, card, cards)
            cards.append(card)
        while True:
            try:
                self.core.combine([str(card) for card in cards])
                break
            except WrongShares:
                ui.clear()
                self.tell("shares_wrong")
                self.tell("shares_wrong_help")
            numbers = [str(int(card.number)) for card in cards]
            answer = ui.ask(texts("shares_which", numbers=", ".join(numbers)))
            again = [numbers.index(answer)] if answer in numbers else range(len(cards))
            for at in again:
                self.enter_card(at + 1, cards[at], cards[:at] + cards[at + 1 :])
        ui.clear()
        self.tell("key_ready")

    def open_access(self) -> None:
        ui, texts = self.ui, self.texts
        while True:
            if not self.core.key.exists():
                ui.step(1)
                self.read_shares()
            ui.step(2)
            try:
                self.core.open_access()
            except WrongKey:
                self.tell("key_wrong")
                self.tell("key_wrong_help")
                if not ui.confirm(texts("key_wrong_question")):
                    raise self.core.problem(
                        "key_wrong_end", "key_wrong_advice"
                    ) from None
            else:
                self.tell("access_open")
                return

    # --- steps of the guide

    def do(self, step: dict) -> None:
        ui = self.ui
        if step["greeting"]:
            ui.greet(step["greeting"])
        if step["intro"]:
            ui.say(step["intro"])
        try:
            getattr(self, f"do_{step['kind']}")(step)
        except Problem as problem:
            if step["help"]:
                problem.advice = step["help"]
            if not step["optional"]:
                raise
            advice = step["help"] or self.texts("continue_anyway")
            ui.problem(str(problem), advice, problem.detail)
            ui.pause()

    def busy(self, step: dict, key: str, **values):
        return self.ui.busy(self.texts(key, **values), step["waiting"] or "")

    def do_restore(self, step: dict) -> None:
        core, title = self.core, step["title"]
        target = core.data / step["folder"]
        with self.busy(step, "restore_busy", title=title) as progress:
            core.fetch(step["backup"], target, progress)
            old = core.outdated(step["backup"])
        self.tell("restore_done", title=title)
        self.warn_outdated(step, old)

    def warn_outdated(self, step: dict, old) -> None:
        if old:
            days = self.config["backups"][step["backup"]]["maxAgeDays"]
            date = self.texts.date(old)
            self.ui.warn(self.texts("backup_outdated", days=days, date=date))
            self.ui.pause(self.texts("note_down"))

    def do_git(self, step: dict) -> None:
        ui, core, texts = self.ui, self.core, self.texts
        with self.busy(step, "git_busy") as progress:
            core.get_repository(step, progress)
            old = core.outdated(step["backup"])
        self.warn_outdated(step, old)
        date = core.repository_date(step)
        self.tell("git_date", date=texts.date(date))
        note = False
        if step["maxAgeDays"] and age(date) >= step["maxAgeDays"]:
            ui.warn(texts("git_outdated", days=step["maxAgeDays"]))
            note = True
        if step["probe"]:
            if core.key_opens(core.data / step["folder"] / step["probe"]):
                self.tell("git_probe_opens")
            else:
                ui.warn(texts("git_probe_fails"))
                note = True
        if note:
            ui.pause(texts("note_down"))

    def do_vaultwarden(self, step: dict) -> None:
        source = next(other for other in self.guide if other["id"] == step["data"])
        with self.busy(step, "vault_busy"):
            self.core.start_vault(step, self.core.data / source["folder"])

    def do_text(self, step: dict) -> None:
        self.ui.say(step["text"])
        self.ui.pause()

    def do_question(self, step: dict) -> None:
        if not self.ui.confirm(step["text"]):
            raise Problem(self.texts("question_stops"), step["otherwise"])

    def do_command(self, step: dict) -> None:
        with self.busy(step, "command_busy", title=step["title"]):
            output = self.core.run_command(step)
        self.tell("command_done", title=step["title"])
        if step["showOutput"] and output:
            self.ui.show(output)
            self.ui.pause()

    # --- menu

    def show_address(self) -> None:
        self.ui.announce(self.texts("vault_open", address=self.core.address))
        self.tell("vault_howto")

    def show_folder(self, step: dict) -> None:
        folder = self.core.data / step["folder"]
        if folder.exists():
            self.tell("restore_place", title=step["title"], folder=folder)
        else:
            self.do(step)

    def remove_second_factor(self) -> None:
        self.tell("factor_explain")
        if not self.ui.confirm(self.texts("factor_question")):
            return
        with self.ui.busy(self.texts("factor_busy")):
            self.core.remove_second_factor()
        self.tell("factor_done")

    def show_backups(self) -> None:
        core, texts = self.core, self.texts
        ids = {
            core.environment(name).get("AWS_ACCESS_KEY_ID")
            for name in self.config["backups"]
        } - {None}
        if ids:
            self.tell("backups_access", id=", ".join(sorted(ids)))
        for step in self.guide:
            if "backup" not in step:
                continue
            name = step["backup"]
            title = self.config["backups"][name]["title"]
            with self.ui.busy(texts("backups_busy", title=title)):
                times = core.snapshots(name)
            date = texts.date(times[0])
            self.tell("backups_count", title=title, count=len(times), date=date)

    def save(self) -> None:
        with self.ui.busy(self.texts("save_busy")):
            folder = self.core.save()
        self.saved = True
        self.ui.say(
            self.texts("save_done", folder=folder),
            self.texts("save_note"),
        )

    def finish(self) -> bool:
        """Whether the reader stays in the menu after all."""
        ui, core, texts = self.ui, self.core, self.texts
        if not self.saved:
            number = [action for _, action in self.entries()].index(self.save) + 1
            self.tell("finish_unsaved", number=number)
            if not ui.confirm(texts("finish_anyway")):
                return True
        core.stop_vault()
        self.tell("finish_leftovers")
        if ui.confirm(texts("finish_delete")):
            core.delete_directory()
            self.farewell = texts("finish_deleted")
        else:
            self.farewell = texts("finish_kept", folder=core.work)
        return False

    def entries(self) -> list:
        """The menu: text and action. An action returns False to end it."""
        entries = []
        # The vault comes first, because it is what the reader came for.
        order = sorted(self.guide, key=lambda step: step["kind"] != "vaultwarden")
        for step in order:
            menu = step.get("menu")
            if step["kind"] == "vaultwarden":
                if menu["address"]:
                    entries.append((menu["address"], lambda step=step: self.open(step)))
                if menu["secondFactor"]:
                    entries.append((menu["secondFactor"], self.remove_second_factor))
            elif menu and step["kind"] == "git":
                entries.append((menu, lambda step=step: self.do(step)))
            elif menu:
                text = menu.replace("{title}", step["title"])
                entries.append((text, lambda step=step: self.show_folder(step)))
        for key, action in (
            ("menu_backups", self.show_backups),
            ("menu_save", self.save),
            ("menu_finish", self.finish),
        ):
            entries.append((self.texts(key), action))
        return entries

    def open(self, step: dict) -> None:
        if not self.core.server:
            self.do_vaultwarden(step)
        self.show_address()

    def menu(self) -> bool:
        entries = self.entries()
        choice = self.ui.choose([text for text, _ in entries])
        self.ui.clear()
        try:
            stays = entries[choice - 1][1]()
        except Problem as problem:
            self.ui.problem(str(problem), problem.advice, problem.detail)
            return True
        return stays is not False
