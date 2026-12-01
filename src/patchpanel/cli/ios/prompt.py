from patchpanel.cli.ios.mode import IosMode


def render_prompt(hostname: str, mode: IosMode) -> str:
    if mode is IosMode.USER:
        return f"{hostname}>"
    if mode is IosMode.PRIV:
        return f"{hostname}#"
    return f"{hostname}({mode.value})#"
