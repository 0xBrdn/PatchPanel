import pygame

from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT


class SecurityPanel:
    tabs = ("Directory", "AD events", "Firewall alerts")

    def __init__(self, layout: RoomMap):
        self.layout = layout
        self.tab = 0
        self.offset = 0

    def rows(self) -> list[str]:
        if self.tab == 2:
            alerts = [(alert.timestamp, name, alert) for name, firewall in self.layout.firewalls.items()
                      for alert in firewall.alerts]
            rows = []
            for timestamp, name, alert in sorted(alerts, key=lambda entry: entry[0], reverse=True):
                source = str(alert.source_ip)
                destination = str(alert.destination_ip)
                if alert.source_port is not None:
                    source += f":{alert.source_port}"
                if alert.destination_port is not None:
                    destination += f":{alert.destination_port}"
                rows.extend((
                    f"{name}   {timestamp:.2f} s   {alert.reason}",
                    f"    {source} → {destination}   IP protocol {alert.protocol}",
                    f"    {alert.ingress} ({alert.source_zone or 'unassigned'}) → "
                    f"{alert.egress} ({alert.destination_zone or 'unassigned'})",
                ))
            return rows

        domains = dict.fromkeys(self.layout.domains)
        for host in self.layout.linux_hosts.values():
            if host.directory is not None:
                domains[host.directory.domain] = None
        if self.tab == 1:
            events = sorted((event for domain in domains for event in domain.security_events),
                            key=lambda event: event.timestamp, reverse=True)
            rows = []
            for event in events:
                rows.append(f"{event.timestamp:%Y-%m-%d %H:%M:%S %Z}   {event.event_id.value}   "
                            f"{event.event_id.name.replace('_', ' ').title()}")
                rows.append("    " + "   ".join(filter(None, (event.domain, event.account, event.method,
                                                               event.reason, event.group))))
            return rows

        rows = []
        for domain in domains:
            rows.append(domain.name)
            rows.extend(f"    OU   {ou.name}" for ou in domain.organizational_units)
            for user in domain.users.values():
                rows.append(f"    User   {user.name}   {'Locked' if user.locked else 'Enabled'}")
            for group in domain.groups.values():
                kind = "Privileged group" if group.privileged else "Group"
                rows.append(f"    {kind}   {group.name}")
                rows.extend(f"        Member   {member}" for member in sorted(group.members))
        return rows

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_TAB, pygame.K_RIGHT, pygame.K_LEFT):
            step = -1 if event.key == pygame.K_LEFT else 1
            self.tab = (self.tab + step) % len(self.tabs)
            self.offset = 0
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            self.offset = max(0, self.offset + (1 if event.key == pygame.K_DOWN else -1))

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        view = screen.subsurface(screen.get_rect().inflate(-48, -72))
        view.fill(BACKGROUND)
        header = "Blue Team triage    [Tab] Change view    [Up/Down] Scroll    [Esc] Close"
        view.blit(font.render(header, True, TEXT), (12, 10))
        line = font.get_linesize() + 5
        for index, title in enumerate(self.tabs):
            text = font.render(title, True, ACCENT if index == self.tab else TEXT, SURFACE)
            view.blit(text, (12 + index * 160, 10 + line))
        rows = self.rows()
        if not rows:
            rows = [("No directory connected", "No directory events", "No firewall alerts")[self.tab]]
        count = max(1, (view.get_height() - 12) // line - 2)
        self.offset = min(self.offset, max(0, len(rows) - count))
        for index, row in enumerate(rows[self.offset:self.offset + count], 2):
            view.blit(font.render(row, True, TEXT), (12, 10 + index * line))
