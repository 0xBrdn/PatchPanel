import argparse
import asyncio
import sys
from pathlib import Path

import msgspec

from patchpanel.bridge.session import BridgeSession
from patchpanel.bridge.validation import CommandIntake, MAX_MESSAGE_BYTES, encode_message
from patchpanel.bridge.gameplay import Gameplay


async def serve(scenario: Path, token: str, role='Blue', sandbox=False, **options) -> None:
    game = Gameplay(scenario, role, sandbox=sandbox, **options)
    session = BridgeSession(game.world, token=token, gameplay=game)
    try:
        try:
            info = await session.start(run_diff_loop=True)
        except PermissionError:
            print("bridge:stdio", flush=True)
            intake = CommandIntake()
            session.start_local(lambda msg: print(encode_message(msg).decode(), flush=True))
            while line := await asyncio.to_thread(sys.stdin.buffer.readline, MAX_MESSAGE_BYTES + 2):
                if not line.endswith(b"\n"):
                    break
                try:
                    command = intake.decode(line.rstrip(b"\r\n"))
                except (ValueError, msgspec.DecodeError) as error:
                    print(f"Invalid command: {error}", file=sys.stderr, flush=True)
                    continue
                session.handle_command(command)
            return
        print(info.url, flush=True)
        await asyncio.to_thread(sys.stdin.buffer.read, 1)
    finally:
        await session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--bridge-token", required=True)
    parser.add_argument("--role", choices=["Blue", "Red"], default="Blue")
    parser.add_argument("--sandbox", action="store_true")
    parser.add_argument("--preset", choices=["small_office", *Gameplay.PRESETS], default="small_office")
    parser.add_argument("--save-dir", type=Path)
    parser.add_argument("--slot", choices=["auto", "slot1", "slot2", "slot3"], default="auto")
    parser.add_argument("--exercise", action="store_true")
    args = parser.parse_args()
    asyncio.run(serve(args.scenario, args.bridge_token, args.role, args.sandbox, preset=args.preset,
                      save_dir=args.save_dir, slot=args.slot, exercise=args.exercise))
