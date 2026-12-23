"""The way through the rooms: asks the reader and calls the core. Any display
with the methods of `Plain` can run it."""

from contextlib import suppress

from .core import Problem, Recovery, WrongKey, WrongShares, age
from .leaving import Leave
from .shares import Card
from .texts import Texts


class Finished(Exception):
    """The reader has answered the last question."""


class Flow:
    """Leads through the rooms. Its state survives a change of the display."""

    def __init__(self, config: dict, texts: Texts, core: Recovery, ui):
        self.config = config
        self.shares = config["shares"]
        self.guide = config["guide"]
        self.steps = {step["id"]: step for step in self.guide}
        self.scenarios = config["scenarios"]
        self.rooms = {id: room | {"id": id} for id, room in config["rooms"].items()}
        self.texts = texts
        self.core = core
        self.ui = ui
        self.saved = False
        # What stays on the terminal after the end.
        self.farewell = ""
        # Where the reader is, and the rooms to go back to.
        self.begun, self.scenario, self.here = False, 0, None
        self.behind = []
        self.at = 0
        self.ticks = {}
        # What is done: the working directory, the access data, the shares.
        self.prepared = self.opened = self.welcomed = False
        self.cards, self.card = [], None

    def tell(self, key: str, **values) -> None:
        self.ui.say(self.texts(key, **values))

    # --- the rooms

    def way(self) -> list[str]:
        """The rooms from the start along the first exits."""
        way, id = [], self.scenarios[self.scenario]["start"]
        while id not in way:
            way.append(id)
            exits = self.rooms[id]["exits"]
            if self.rooms[id]["end"] or not exits:
                break
            id = exits[0]["to"]
        return way

    def run(self) -> None:
        with suppress(Finished):
            self.wander()

    def wander(self) -> None:
        while True:
            try:
                if self.here:
                    self.visit(self.rooms[self.here])
                elif not self.begun:
                    notes = [self.texts("test_data")] * self.config["testData"]
                    self.begun = self.ui.start(notes)
                    if not self.begun:
                        raise Leave(quits=True)
                else:
                    self.scenario = self.ui.pick(self.scenarios, self.scenario)
                    self.behind, self.at = [], 0
                    self.here = self.scenarios[self.scenario]["start"]
            except Leave as leave:
                if leave.quits:
                    if self.leaves():
                        return
                elif self.here:
                    self.here = self.behind.pop() if self.behind else None
                else:
                    self.begun = False

    def leaves(self) -> bool:
        """Asks before the end. False when the reader stays."""
        try:
            if self.core.started:
                self.ui.clear()
                return not self.finish()
        except Leave:
            return False
        if self.ui.leave():
            if self.prepared:
                self.core.delete_directory()
            self.farewell = self.texts("left")
            return True
        return False

    def visit(self, room: dict) -> None:
        way = self.way()
        # Beside the way, the progress stays where it was.
        if room["id"] in way:
            self.at = way.index(room["id"])
        titles = [self.rooms[id]["shortTitle"] for id in way]
        self.ui.place(titles, self.at, room["help"])
        if room["run"]:
            self.work(room)
            return
        exits = [
            (exit["label"], exit["to"] if self.rooms[exit["to"]]["number"] else "")
            for exit in room["exits"]
        ]
        if room["number"]:
            exits.append((self.texts("failed_overview"), ""))
        ticks = self.ticks.setdefault(room["id"], set())
        choice = self.ui.room(room, exits, ticks)
        if choice >= len(room["exits"]):
            self.here = None
            return
        self.behind.append(room["id"])
        self.here = room["exits"][choice]["to"]

    def work(self, room: dict) -> None:
        """Runs what the room is for, and goes on by itself."""
        ui, texts, what = self.ui, self.texts, room["run"]
        try:
            self.prepare()
            if what == "shares":
                if not self.core.key.exists():
                    self.read_shares()
            elif not self.opened:
                self.open_access()
            if what == "menu":
                self.stay_in_menu()
            if what in self.steps:
                self.do(self.steps[what])
        except Problem as problem:
            ui.problem(str(problem), problem.advice, problem.detail)
            options = ("failed_again", "failed_overview", "failed_leave")
            choice = ui.choose([texts(option) for option in options])
            ui.clear()
            if choice == 3:
                raise
            if choice == 2:
                self.here = None
            return
        self.here = room["exits"][0]["to"] if room["exits"] else None

    def prepare(self) -> None:
        if self.prepared:
            return
        if self.core.started:
            self.tell("resume")
            if not self.ui.confirm(self.texts("resume_question")):
                self.core.delete_directory()
            self.ui.clear()
        self.core.open_directory()
        self.prepared = True

    # --- shares

    def new_card(self) -> Card:
        return Card(self.shares, self.texts)

    def enter_card(self, position: int, card: Card, others: list[Card]) -> None:
        """The reader types the card, or corrects what it already holds."""
        card.taken = {int(other.number) for other in others}
        self.ui.enter_card(card, self.texts("share_heading", position=position))
        self.tell("share_complete", number=int(card.number))

    def read_shares(self) -> None:
        """What is typed stays when the reader leaves in between."""
        ui, texts, cards = self.ui, self.texts, self.cards
        while len(cards) < self.shares["threshold"]:
            self.card = self.card or self.new_card()
            self.enter_card(len(cards) + 1, self.card, cards)
            cards.append(self.card)
            self.card = None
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
        self.cards = []
        ui.clear()
        self.tell("key_ready")

    def open_access(self) -> None:
        texts = self.texts
        while True:
            if not self.core.key.exists():
                self.read_shares()
            try:
                self.core.open_access()
            except WrongKey:
                self.tell("key_wrong")
                self.tell("key_wrong_help")
                if not self.ui.confirm(texts("key_wrong_question")):
                    raise self.core.problem(
                        "key_wrong_end", "key_wrong_advice"
                    ) from None
            else:
                self.opened = True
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
        source = self.steps[step["data"]]
        if not (self.core.data / source["folder"]).exists():
            self.do_restore(source)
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
        copies = any(
            (core.data / step["folder"]).exists()
            for step in self.guide
            if "folder" in step
        )
        if copies and not self.saved:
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

    def stay_in_menu(self) -> None:
        """Until the reader ends the program. Then nothing is left to ask."""
        ui = self.ui
        if not self.welcomed:
            self.welcomed = True
            ui.clear()
            for step in self.guide:
                if step["kind"] == "vaultwarden" and self.core.server:
                    self.show_address()
                elif step["kind"] == "restore" and step["menu"]:
                    self.show_folder(step)
        while self.menu():
            pass
        raise Finished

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
        except Leave as leave:
            # Out of a question in the menu, back into the menu.
            if leave.quits:
                raise
            return True
        return stays is not False
