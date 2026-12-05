import pygame

from patchpanel.ad.domain import Domain
from patchpanel.siem.collectors import Collectors
from patchpanel.siem.correlation import Incident, correlate
from patchpanel.siem.response import ResponseActions
from patchpanel.siem.rules import Detection, RuleEngine
from patchpanel.siem.store import EventStore, Record, compile_query
from patchpanel.siem.triage import IncidentTriage
from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.theme import ACCENT, BACKGROUND, TEXT, WARNING


class SiemConsole:
    tabs = ("Alerts", "Timeline", "Incidents")

    def __init__(self, layout: RoomMap, triage: IncidentTriage) -> None:
        self.layout = layout
        self.triage = triage
        self.store = EventStore()
        clock = layout.world.clock
        self.collectors = Collectors(self.store, lambda: clock.sim_time, events=layout.world.cabling.events)
        self.responses = ResponseActions(clock=lambda: clock.sim_time)
        self.rules = layout.siem_rules or RuleEngine.baseline()
        self.seen: dict[object, int] = {}
        self.last_log: dict[str, object] = {}
        self.alerts: list[Detection] = []
        self.incidents: list[Incident] = []
        self.records: list[Record] = []
        self.version = -1
        self.tab = self.index = self.detail_offset = 0
        self.query = self.draft = self.message = ""
        self.editing = False

    def close(self) -> None:
        self.layout.world.cabling.events.unsubscribe(self.collectors.collect)

    def update(self) -> None:
        domains = set(self.layout.domains)
        domains.update(h.directory.domain for h in self.layout.linux_hosts.values() if h.directory)
        for domain in sorted(domains, key=lambda d: d.name):
            events = domain.security_events
            for event in events[self.seen.get(domain, 0):]:
                self.collectors.collect(event)
            self.seen[domain] = len(events)
        for name, firewall in self.layout.firewalls.items():
            alerts = firewall.alerts
            for alert in alerts[self.seen.get(firewall, 0):]:
                self.collectors.collect(alert, host=name)
            self.seen[firewall] = len(alerts)
        for name, device in (self.layout.ios_devices | self.layout.firewalls).items():
            logs = device.management.logs
            if logs and logs[-1] is not self.last_log.get(name):
                pending = []
                for entry in reversed(logs):
                    if entry is self.last_log.get(name):
                        break
                    pending.append(entry)
                for entry in reversed(pending):
                    self.collectors.collect(entry)
                self.last_log[name] = logs[-1]
        if self.version != len(self.store):
            self.alerts = self.rules.evaluate(self.store)
            self.incidents = correlate(self.alerts)
            for incident in self.incidents:
                self.triage.observe(incident)
            self.records = self.store.query(self.query)
            self.version = len(self.store)
            self.index = min(self.index, max(0, len((self.alerts, self.records, self.incidents)[self.tab]) - 1))

    def rows(self) -> list[str]:
        if self.tab == 0:
            return [f"{a.trigger.timestamp:.1f}s   {a.rule_id}   {a.trigger.host}" for a in self.alerts]
        if self.tab == 1:
            return [f"{r.timestamp:.1f}s   {r.host}   {r.source}   {r.kind}" for r in self.records]
        return [f"{i.severity.value.upper()}   {i.entity}   {len(i.timeline)} alerts" for i in self.incidents]

    def _record(self) -> Record | None:
        if self.tab == 0 and self.alerts:
            return self.alerts[self.index].trigger
        if self.tab == 1 and self.records:
            return self.records[self.index]
        if self.tab == 2 and self.incidents:
            return self.incidents[self.index].timeline[-1].trigger
        return None

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        key = event.key
        if self.editing:
            if key == pygame.K_RETURN:
                try:
                    if self.draft.strip():
                        compile_query(self.draft)
                except ValueError as error:
                    self.message = str(error)
                    return
                self.query = self.draft
                self.records = self.store.query(self.query)
                self.index = self.detail_offset = 0
                self.editing = False
                self.message = ""
            elif key == pygame.K_BACKSPACE:
                self.draft = self.draft[:-1]
            elif text := getattr(event, "unicode", ""):
                if text.isprintable():
                    self.draft += text
            return
        self.message = ""
        if key == pygame.K_TAB:
            self.tab = (self.tab + 1) % len(self.tabs)
            self.index = self.detail_offset = 0
        elif key == pygame.K_SLASH:
            self.tab, self.index, self.detail_offset = 1, 0, 0
            self.editing, self.draft = True, self.query
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.index = max(0, min(len(self.rows()) - 1, self.index + (1 if key == pygame.K_DOWN else -1)))
            self.detail_offset = 0
        elif key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.detail_offset = max(0, self.detail_offset + (5 if key == pygame.K_PAGEDOWN else -5))
        elif self.tab == 2 and self.incidents and key == pygame.K_x:
            self.triage.close(self.incidents[self.index])
            self.message = "Incident closed"
        elif self.tab == 2 and self.incidents and key in (pygame.K_f, pygame.K_c):
            self.triage.classify(self.incidents[self.index], false_positive=key == pygame.K_f)
            self.message = "Marked false positive" if key == pygame.K_f else "Incident confirmed"
        elif key == pygame.K_u:
            try:
                entry = self.responses.undo("player")
                self.message = f"Undone: {', '.join(entry.targets)}"
            except ValueError as error:
                self.message = str(error)
        elif key == pygame.K_r and (record := self._record()):
            door = next((d for d in self.layout.world.doors if d.id == record.host), None)
            account = str(record.fields.get("account", "")).casefold()
            domain = next((d for d in self.seen if isinstance(d, Domain) and d.name == record.host
                           and account in d.users), None)
            if record.source == "badge" and door:
                self.responses.lock_doors("player", [door])
                self.message = f"Locked door {door.id}"
            elif record.source == "ad" and domain:
                self.responses.disable_account("player", domain, account)
                self.message = f"Disabled account {account}"
            elif record.source == "edr" and record.host in self.layout.linux_hosts:
                self.layout.linux_hosts[record.host].edr.isolate_host()
                self.message = f"Isolated host {record.host}"
            else:
                self.message = "No response available for this event"

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        screen.fill(BACKGROUND)
        line = font.get_linesize() + 3
        def label(value: str, row: int, color: tuple[int, int, int] = TEXT) -> None:
            screen.blit(font.render(value, True, color), (12, 8 + row * line))

        label("SIEM   [Tab] View   [Up/Down] Select   [/] Query   [R] Respond   [U] Undo", 0)
        label(f"{self.tabs[self.tab]}   |   Query: {self.draft + '_' if self.editing else self.query}", 1, ACCENT)
        rows = self.rows()
        capacity = max(1, screen.get_height() // line // 2 - 3)
        first = max(0, self.index - capacity + 1)
        for i, row in enumerate(rows[first:first + capacity], first):
            label(row, 3 + i - first, ACCENT if i == self.index else TEXT)
        if not rows:
            label("No matching entries", 3)
        record = self._record()
        if record:
            details = [f"{k}: {v}" for k, v in record.fields.items()]
            if self.tab == 2:
                incident = self.incidents[self.index]
                details = ["[F] False positive   [C] Confirm   [X] Close incident", ", ".join(sorted(incident.tags)),
                           *(f"{a.trigger.timestamp:.1f}s   {a.rule_id}   {a.trigger.host}" for a in incident.timeline),
                           *details]
            start = capacity + 4
            label("Detail   [PgUp/PgDn] Scroll", start, ACCENT)
            count = max(1, screen.get_height() // line - start - 3)
            self.detail_offset = min(self.detail_offset, max(0, len(details) - count))
            for i, row in enumerate(details[self.detail_offset:self.detail_offset + count]):
                label(row, start + i + 1)
        label(self.message, screen.get_height() // line - 2, WARNING)
