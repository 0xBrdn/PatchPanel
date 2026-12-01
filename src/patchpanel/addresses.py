import re


def normalize_mac(address: str) -> str:
    mac = address.lower()
    if not re.fullmatch(r"[0-9a-f]{2}([:-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){4}", mac):
        raise ValueError(f"Invalid MAC address: {address}")
    return mac.replace("-", ":")
