import argparse
import asyncio
import sys
from pathlib import Path

from patchpanel.bridge.session import BridgeSession
from patchpanel.core.scenario import load_scenario


async def serve(scenario: Path, token: str) -> None:
    spec, world, _, _ = load_scenario(scenario)
    session = BridgeSession(world, token=token, layout=spec.layout)
    try:
        info = await session.start(run_diff_loop=True)
        print(info.url, flush=True)
        await asyncio.to_thread(sys.stdin.buffer.read, 1)
    finally:
        await session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--bridge-token", required=True)
    args = parser.parse_args()
    asyncio.run(serve(args.scenario, args.bridge_token))
