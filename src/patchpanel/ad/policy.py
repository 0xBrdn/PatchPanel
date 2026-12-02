from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PasswordPolicy:
    min_length: int = 0
    min_categories: int = 0

    def __post_init__(self) -> None:
        if type(self.min_length) is not int or self.min_length < 0:
            raise ValueError("Minimum password length must be a nonnegative integer")
        if type(self.min_categories) is not int or not 0 <= self.min_categories <= 4:
            raise ValueError("Minimum password categories must be between 0 and 4")

    def validate(self, password: str) -> None:
        categories = (
            any(c.islower() for c in password), any(c.isupper() for c in password),
            any(c.isdecimal() for c in password), any(not c.isalnum() and not c.isspace() for c in password),
        )
        if len(password) < self.min_length or sum(categories) < self.min_categories:
            raise ValueError("Password does not meet the domain password policy")


@dataclass(frozen=True, kw_only=True)
class WorkstationPolicy:
    """An unset field inherits the setting from the parent scope."""

    local_admin_groups: frozenset[str] | None = None
    usb_enabled: bool | None = None
    blocked_ports: frozenset[str] | None = None

    def __post_init__(self) -> None:
        if self.usb_enabled is not None and type(self.usb_enabled) is not bool:
            raise ValueError("USB setting must be a boolean")
        for name in ("local_admin_groups", "blocked_ports"):
            values = getattr(self, name)
            if values is not None:
                if isinstance(values, str) or any(not isinstance(value, str) or not value.strip() for value in values):
                    raise ValueError(f"{name} requires a collection of names")
                object.__setattr__(self, name, frozenset(value.casefold() for value in values))

    def overlay(self, child: WorkstationPolicy) -> WorkstationPolicy:
        return WorkstationPolicy(
            local_admin_groups=self.local_admin_groups if child.local_admin_groups is None else child.local_admin_groups,
            usb_enabled=self.usb_enabled if child.usb_enabled is None else child.usb_enabled,
            blocked_ports=self.blocked_ports if child.blocked_ports is None else child.blocked_ports,
        )

    def permits_port(self, port_id: str, *, usb: bool = False) -> bool:
        return not (usb and self.usb_enabled is False) and port_id.casefold() not in (self.blocked_ports or ())
