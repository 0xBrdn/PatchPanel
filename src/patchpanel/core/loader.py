from pathlib import Path

import yaml


class SchemaError(ValueError):
    """A scenario or map file has an invalid structure."""


def load_yaml(path: Path) -> dict[str, object]:
    with path.open(encoding="utf-8") as stream:
        try:
            data = yaml.safe_load(stream)
        except yaml.YAMLError as error:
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
