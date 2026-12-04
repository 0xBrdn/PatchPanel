from collections.abc import Callable
from dataclasses import fields

from patchpanel.ad.events import SecurityEvent
from patchpanel.core.detection.tool_noise import ToolObserved
from patchpanel.core.events import BadgeScanned, CameraDetected, CameraHeartbeatLost, EventBus
from patchpanel.core.gadgets.workstation import USBInserted
from patchpanel.network.firewall import FirewallAlert
from patchpanel.packets.syslog import SyslogMessage
from patchpanel.siem.edr import EndpointEvent
from patchpanel.siem.store import EventStore, Record, Scalar


type Telemetry = SyslogMessage | SecurityEvent | FirewallAlert | CameraDetected | CameraHeartbeatLost | BadgeScanned | ToolObserved | USBInserted | EndpointEvent


class Collectors:
    def __init__(self, store: EventStore, clock: Callable[[], float], *, events: EventBus | None = None) -> None:
        self.store = store
        self.clock = clock
        if events is not None:
            for event_type in (CameraDetected, CameraHeartbeatLost, BadgeScanned, ToolObserved, USBInserted, EndpointEvent):
                events.subscribe(event_type, self.collect)

    def collect(self, event: Telemetry, *, host: str = "") -> Record:
        """Index all sources on the same collection clock; preserve source times as fields."""
        attributes: dict[str, Scalar] = {}
        for field in fields(event):
            value = getattr(event, field.name)
            if value is not None and field.name != "profile":
                name = "source_timestamp" if field.name == "timestamp" else field.name
                attributes[name] = value if isinstance(value, (str, int, float)) else str(value)
        match event:
            case SyslogMessage():
                source, host, kind = "syslog", event.hostname, "message"
                for prefix, code in (("Port security violation on ", "port_security_violation"),
                                     ("DHCP snooping drop on ", "dhcp_snooping_drop"),
                                     ("ARP inspection drop on ", "arp_inspection_drop")):
                    if event.message.startswith(prefix):
                        attributes["code"] = code
                        break
            case SecurityEvent():
                source, host, kind = "ad", event.domain, event.event_id.name.lower()
                attributes["tags"] = " ".join(event.detection_tags)
            case FirewallAlert():
                if not host:
                    raise ValueError("Firewall telemetry requires the reporting host")
                source, kind = "firewall", "alert"
            case CameraDetected() | CameraHeartbeatLost():
                source, host = "camera", event.camera_id
                kind = "detection" if isinstance(event, CameraDetected) else "heartbeat_lost"
            case BadgeScanned():
                source, host, kind = "badge", event.door_id, "scan"
                attributes["credential_mismatch"] = event.credential_id is not None and event.badge_id != event.credential_id
            case EndpointEvent():
                source, host, kind = "edr", event.host, event.action
            case USBInserted():
                source, host, kind = "edr", event.workstation_id, "usb_inserted"
            case ToolObserved():
                source, host, kind = "edr", event.host, "tool_observed"
                attributes.update(network=event.profile.network, log_artifacts=event.profile.log_artifacts,
                                  edr=event.profile.edr)
            case _:
                raise ValueError("Unsupported telemetry source")
        record = Record(self.clock(), source, host, kind, attributes)
        self.store.add(record)
        return record
