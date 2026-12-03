from dataclasses import dataclass

from patchpanel.core.events import PortRef
from patchpanel.packets.capture import CaptureBuffer
from patchpanel.packets.frame import EthernetFrame, L2Payload


@dataclass(frozen=True)
class LanTap:
    id: str
    monitor_port: PortRef
    capture: CaptureBuffer

    def mirror(self, frame: EthernetFrame) -> None:
        """Record Ethernet header metadata on the simulation's monitor interface."""
        header = EthernetFrame(frame.source_mac, frame.destination_mac, frame.ethertype, L2Payload(), frame.vlan_id)
        self.capture.record(self.monitor_port, header)
