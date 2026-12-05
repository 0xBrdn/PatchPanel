from dataclasses import fields, is_dataclass
from textwrap import wrap

import pygame

from patchpanel.packets.decode import message_summary
from patchpanel.packets.display import compile_filter, frame_summary
from patchpanel.packets.filter import protocol_layers
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload
from patchpanel.ui.linux_console import host_state
from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT, WARNING


def frame_details(frame: EthernetFrame) -> list[str]:
    header = bytes.fromhex((frame.destination_mac + frame.source_mac).replace(":", ""))
    if frame.vlan_id is not None:
        header += b"\x81\x00" + frame.vlan_id.to_bytes(2)
    header += frame.ethertype.to_bytes(2)
    lines = ["Ethernet header (hex)   " + header.hex(" ")]
    layer = frame
    while is_dataclass(layer):
        decoded = message_summary(layer)
        if decoded:
            lines.extend(wrap(decoded, 88))
            return lines
        values = []
        child = None
        for field in fields(layer):
            if not field.repr:
                continue
            value = getattr(layer, field.name)
            if field.name in ("payload", "data") and (is_dataclass(value) or isinstance(value, bytes)):
                child = value
            else:
                values.append(f"{field.name}={value}")
        lines.extend(wrap(f"{type(layer).__name__}   " + "   ".join(values), 88))
        layer = child
    if isinstance(layer, bytes):
        lines.extend(f"{i:04x}   {layer[i:i + 16].hex(' ')}" for i in range(0, len(layer), 16))
    return lines


type StreamKey = tuple[int | None, int, tuple[tuple[str, int], ...]]


def stream_key(frame: EthernetFrame) -> StreamKey | None:
    ip = frame.payload
    if not isinstance(ip, L3Payload) or not isinstance(ip.payload, L4Payload):
        return None
    ports = ip.payload
    ends = ((str(ip.source_ip), ports.source_port), (str(ip.destination_ip), ports.destination_port))
    return frame.vlan_id, ip.protocol, tuple(sorted(ends))


class PacketInspector:
    def __init__(self, layout: RoomMap):
        self.sources = []
        for device in layout.world.devices:
            if device.kind in ("workstation", "laptop", "server") or device.id in layout.linux_hosts:
                state = host_state(layout, device.id)
                self.sources.extend((f"{device.id}/{name}", buffer) for name, buffer in state.captures.items())
        for name, switch in layout.ios_devices.items():
            for number, session in sorted(switch.span.sessions.items()):
                if session.destination:
                    self.sources.append((f"{name}/{session.destination} (SPAN {number})", session.capture))
        self.stream: StreamKey | None = None
        self.source = 0
        self.expression = ""
        self.matches = compile_filter("")
        self.error = ""
        self.selected = None
        self.offset = 0

    def rows(self):
        if not self.sources:
            return []
        entries = self.sources[self.source][1].snapshot()
        if self.stream is not None:
            return [entry for entry in entries if stream_key(entry.frame) == self.stream]
        return [entry for entry in entries if self.matches(entry)]

    def index(self, rows):
        return next((i for i, row in enumerate(rows) if row is self.selected), len(rows) - 1)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_TAB and self.sources:
            self.stream = None
            self.source = (self.source + 1) % len(self.sources)
        elif event.key == pygame.K_F2:
            rows = self.rows()
            if self.stream is not None:
                self.stream = None
            elif rows and not self.error:
                self.stream = stream_key(rows[self.index(rows)].frame)
            self.offset = 0
            return
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            rows = self.rows()
            if rows:
                step = -1 if event.key == pygame.K_UP else 1
                self.selected = rows[max(0, min(len(rows) - 1, self.index(rows) + step))]
            self.offset = 0
            return
        elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.offset = max(0, self.offset + (5 if event.key == pygame.K_PAGEDOWN else -5))
            return
        elif event.key == pygame.K_END:
            pass
        elif event.key == pygame.K_BACKSPACE:
            self.expression = self.expression[:-1]
        elif getattr(event, "unicode", "").isprintable():
            self.expression += event.unicode
        else:
            return
        self.stream = None
        try:
            self.matches = compile_filter(self.expression)
            self.error = ""
        except (ValueError, IndexError) as error:
            self.error = "Incomplete filter" if isinstance(error, IndexError) else str(error)
        self.selected = None
        self.offset = 0

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        view = screen.subsurface(screen.get_rect().inflate(-48, -72))
        view.fill(BACKGROUND)
        line = font.get_linesize() + 4

        def write(row, text, color=TEXT, x=10):
            view.blit(font.render(text, True, color), (x, 8 + row * line))

        source = self.sources[self.source][0] if self.sources else "No capture interfaces"
        write(0, f"Mini-Wireshark    {source}     [Tab] Interface    [Esc] Close", ACCENT)
        write(1, "Following stream   [F2] Return to filter" if self.stream else "Filter: " + self.expression[-70:] + "|")
        write(2, self.error or "Filter by protocol, host, port, VLAN, contains or nat pre/post. [F2] Follow selected stream.", WARNING if self.error else TEXT)
        write(3, "No.", ACCENT)
        write(3, "Source MAC", ACCENT, 68)
        write(3, "Destination MAC", ACCENT, 255)
        write(3, "Protocol", ACCENT, 442)
        write(3, "Summary", ACCENT, 560)
        rows = [] if self.error else self.rows()
        if not rows:
            write(4, "No matching packets" if self.expression else "Waiting for packets")
            return
        index = self.index(rows)
        first = max(0, index - 6)
        for i in range(first, min(first + 7, len(rows))):
            y = 4 + i - first
            if i == index:
                view.fill(SURFACE, (0, 8 + y * line, view.get_width(), line))
            frame = rows[i].frame
            write(y, str(i + 1))
            write(y, frame.source_mac, x=68)
            write(y, frame.destination_mac, x=255)
            summary = frame_summary(rows[i])
            marked = "[cleartext credential:" in summary or "[NetNTLMv2 challenge-response]" in summary
            write(y, protocol_layers(frame)[-1].upper(), WARNING if marked else TEXT, x=442)
            write(y, summary, WARNING if marked else TEXT, x=560)
        write(11, "Frame details    [PgUp/PgDn] Scroll    [End] Follow latest", ACCENT)
        details = frame_details(rows[index].frame)
        count = max(1, (view.get_height() - 8) // line - 12)
        self.offset = min(self.offset, max(0, len(details) - count))
        for i, text in enumerate(details[self.offset:self.offset + count], 12):
            write(i, text)
