import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

import msgspec

from patchpanel.core.loader import SchemaError

Volume = Annotated[float, msgspec.Meta(ge=0, le=1)]
Key = Annotated[str, msgspec.Meta(min_length=1)]
Color = Annotated[str, msgspec.Meta(pattern=r"^#[0-9a-fA-F]{6}$")]


class Volumes(msgspec.Struct):
    master: Volume = 1.0
    sfx: Volume = 1.0
    ambient: Volume = 1.0
    music: Volume = 1.0
    ui: Volume = 1.0


class Keybinds(msgspec.Struct):
    move_up: tuple[Key, ...] = ("w", "up")
    move_down: tuple[Key, ...] = ("s", "down")
    move_left: tuple[Key, ...] = ("a", "left")
    move_right: tuple[Key, ...] = ("d", "right")
    interact: Key = "e"
    inventory: Key = "i"
    plug_cable: Key = "c"
    packet_inspector: Key = "p"
    security_panel: Key = "b"
    cancel: Key = "escape"
    gadgets: Key = "g"
    cctv: Key = "v"
    door: Key = "f"
    travel: Key = "t"
    next_destination: Key = "tab"
    vision_cones: Key = "f3"
    siem: Key = "f4"
    toggle_staff: Key = "f6"
    difficulty: Key = "f7"
    incident_replay: Key = "f8"


class Accessibility(msgspec.Struct):
    reduced_flashing: bool = False
    color_blind_palette: bool = False
    visual_captions: bool = False
    text_scale: Annotated[float, msgspec.Meta(gt=0)] = 1.0


class PlayerLook(msgspec.Struct):
    name: str = "Player"
    body_color: Color = "#497AA3"
    outfit_color: Color = "#334455"
    hat: str | None = None
    vest: str | None = None


def settings_path() -> Path:
    if sys.platform == "win32":
        root = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", ""))
        if not root.is_absolute():
            root = Path.home() / ".config"
    return root / "patchpanel" / "settings.json"


class Settings(msgspec.Struct):
    volumes: Volumes = msgspec.field(default_factory=Volumes)
    keybinds: Keybinds = msgspec.field(default_factory=Keybinds)
    accessibility: Accessibility = msgspec.field(default_factory=Accessibility)
    player_look: PlayerLook = msgspec.field(default_factory=PlayerLook)

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        path = path or settings_path()
        try:
            return msgspec.json.decode(path.read_bytes(), type=cls)
        except FileNotFoundError:
            return cls()
        except msgspec.DecodeError as error:
            raise SchemaError(f"{path}: {error}") from error

    def save(self, path: Path | None = None) -> None:
        path = path or settings_path()
        data = msgspec.json.encode(self)
        try:
            msgspec.json.decode(data, type=Settings)
        except msgspec.DecodeError as error:
            raise SchemaError(f"{path}: {error}") from error

        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete_on_close=False) as pending:
            pending.write(msgspec.json.format(data) + b"\n")
            pending.close()
            Path(pending.name).replace(path)
