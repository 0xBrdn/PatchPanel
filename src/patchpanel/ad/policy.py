from __future__ import annotations

from dataclasses import dataclass, fields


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

    enforce_aes: bool | None = None
    require_preauth: bool | None = None
    protected_users: bool | None = None
    laps_enabled: bool | None = None
    require_smb_signing: bool | None = None
    disable_llmnr: bool | None = None
    disable_nbt_ns: bool | None = None

    def __post_init__(self) -> None:
        for name in ("usb_enabled", "enforce_aes", "require_preauth", "protected_users", "laps_enabled",
                     "require_smb_signing", "disable_llmnr", "disable_nbt_ns"):
            value = getattr(self, name)
            if value is not None and type(value) is not bool:
                raise ValueError(f"{name} must be a boolean")
        for name in ("local_admin_groups", "blocked_ports"):
            values = getattr(self, name)
            if values is not None:
                if isinstance(values, str) or any(not isinstance(value, str) or not value.strip() for value in values):
                    raise ValueError(f"{name} requires a collection of names")
                object.__setattr__(self, name, frozenset(value.casefold() for value in values))

    def overlay(self, child: WorkstationPolicy) -> WorkstationPolicy:
        settings = {setting.name: getattr(self, setting.name) for setting in fields(self)}
        for name in settings:
            override = getattr(child, name)
            if override is not None:
                settings[name] = override
        return WorkstationPolicy(**settings)

    def permits_port(self, port_id: str, *, usb: bool = False) -> bool:
        return not (usb and self.usb_enabled is False) and port_id.casefold() not in (self.blocked_ports or ())
