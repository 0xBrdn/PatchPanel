from dataclasses import dataclass
from enum import StrEnum

from patchpanel.core.actor import Actor


class Role(StrEnum):
    EMPLOYEE = "employee"
    IT_TECHNICIAN = "it_technician"
    SECURITY_GUARD = "security_guard"
    VISITOR = "visitor"
    CLEANER = "cleaner"


@dataclass(frozen=True)
class Clothing:
    it_vest: bool = False
    visitor_badge: bool = False
    uniform: bool = False


@dataclass(kw_only=True)
class NPC(Actor):
    role: Role
    clothing: Clothing = Clothing()
