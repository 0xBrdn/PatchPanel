from patchpanel.audio.backends.base import AudioBackend
from patchpanel.audio.backends.null_backend import NullBackend


def create_backend() -> AudioBackend:
    try:
        from patchpanel.audio.backends.pygame_backend import MixerUnavailable, PygameMixerBackend
    except ImportError:
        return NullBackend()
    try:
        return PygameMixerBackend()
    except MixerUnavailable:
        return NullBackend()
