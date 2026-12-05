from pathlib import Path

import yaml

MAX_YAML_BYTES = 1024 * 1024


class SchemaError(ValueError):
    """A scenario or map file has an invalid structure."""


def load_yaml(path: Path) -> dict[str, object]:
    with path.open("rb") as stream:
        raw = stream.read(MAX_YAML_BYTES + 1)
    if len(raw) > MAX_YAML_BYTES:
        raise SchemaError(f"{path}: YAML exceeds {MAX_YAML_BYTES} bytes")
    try:
        data = yaml.safe_load(raw.decode("utf-8"))
    except (yaml.YAMLError, ValueError, RecursionError) as error:
        raise SchemaError(f"{path}: {error}") from error

    if not isinstance(data, dict) or not all(isinstance(key, str) for key in data):
        raise SchemaError(f"{path}: expected a top-level mapping with string keys")

    version = data.pop("schema_version", 1)
    if type(version) is not int:
        raise SchemaError(f"{path}: schema_version must be an integer (1 or 2), got {version!r}")
    if version not in (1, 2):
        raise SchemaError(f"{path}: unsupported schema_version {version}; supported versions are 1 and 2")

    # V1 fields already match the V2 payload; only the version header is consumed.
    return data
