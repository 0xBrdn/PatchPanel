from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from time import monotonic

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.commands import CommandDispatcher
from patchpanel.bridge.diff import DIFF_HZ, compute_diff
from patchpanel.bridge.events import EventForwarder
from patchpanel.bridge.schema import (
    Command, Event as BridgeEvent, GameAction, MoveIntent, ServerMessage, Snapshot, TerminalComplete, TerminalHelp,
)
from patchpanel.bridge.server import BridgeConnection, BridgeServer
from patchpanel.bridge.snapshot import build_snapshot
from patchpanel.bridge.terminal import TerminalChannel
from patchpanel.core.events import PortRef
from patchpanel.core.scenario import MapLayout
from patchpanel.core.spatial.grid import TileGrid
from patchpanel.core.topology import World


@dataclass(frozen=True)
class LaunchInfo:
    """Connection details emitted when a bridge session starts or rotates token."""

    url: str
    connect_url: str
    port: int
    token: str


class BridgeSession:
    """Coordinate bridge server, snapshot/diff stream, events, commands, and reconnects."""

    def __init__(
        self,
        world: World,
        *,
        layout: MapLayout | None = None,
        gameplay: Gameplay | None = None,
        port: int = 0,
        token: str | None = None,
        actor_id: str | None = None,
        grids: Mapping[str, TileGrid] | None = None,
        terminal: TerminalChannel | None = None,
        diff_hz: int = DIFF_HZ,
        clock: Callable[[], float] = monotonic,
        on_launch: Callable[[LaunchInfo], Awaitable[None] | None] | None = None,
        on_shutdown: Callable[[], Awaitable[None] | None] | None = None,
    ) -> None:
        if diff_hz <= 0:
            raise ValueError("Diff rate must be positive")
        self.gameplay = gameplay
        self._local_output: Callable[[ServerMessage], None] | None = None
        self._layout = gameplay.layout if gameplay else layout
        self._world = world
        self._clock = clock
        self._diff_interval = 1.0 / diff_hz
        self._on_launch = on_launch
        self._on_shutdown = on_shutdown

        self._seq = 0
        self._move_seq = -1
        self._baseline: Snapshot | None = None
        self._last_diff_at: float | None = None
        self._closed = False
        self._started = False
        self._pending_tasks: set[asyncio.Task[None]] = set()
        self._diff_task: asyncio.Task[None] | None = None

        if gameplay:
            terminal = gameplay.terminal
        self._terminal = terminal if terminal is not None else TerminalChannel(seq_source=self._next_seq)
        if terminal is not None and terminal._seq_source is None:
            terminal._seq_source = self._next_seq
        self._terminal._on_output = self._enqueue_message

        self._dispatcher = CommandDispatcher(
            world,
            actor_id="player" if gameplay else actor_id,
            layout=self._layout,
            grids=gameplay.grids if gameplay else grids,
            on_open_device=gameplay.open_device if gameplay else None,
            on_terminal_input=lambda action: bool(self._terminal.handle_input(action)),
        )
        self._forwarder: EventForwarder | None = None
        self._server = BridgeServer(
            port=port,
            token=token,
            on_connect=self._on_client_connect,
            on_command=self.handle_command,
            clock=clock,
        )

    @property
    def server(self) -> BridgeServer:
        return self._server

    @property
    def terminal(self) -> TerminalChannel:
        return self._terminal

    @property
    def seq(self) -> int:
        return self._seq

    @property
    def launch_info(self) -> LaunchInfo:
        return LaunchInfo(
            url=self._server.url,
            connect_url=self._server.connect_url,
            port=self._server.port,
            token=self._server.token,
        )

    def _next_seq(self) -> int:
        seq = self._seq
        self._seq += 1
        return seq

    async def start(self, *, run_diff_loop: bool = False) -> LaunchInfo:
        if self._started:
            return self.launch_info
        await self._server.start()
        self._started = True
        self._closed = False
        self._forwarder = EventForwarder(
            self._world.cabling.events,
            self._enqueue_message,
            seq_source=self._next_seq,
        )
        if run_diff_loop:
            self._diff_task = asyncio.create_task(self._diff_loop())
        info = self.launch_info
        if self._on_launch is not None:
            result = self._on_launch(info)
            if inspect.isawaitable(result):
                await result
        return info

    def issue_reconnect_token(self, token: str | None = None) -> LaunchInfo:
        """Issue a fresh one-time token so a client can reconnect."""
        self._server.rotate_token(token)
        return self.launch_info

    async def tick_diff(self, *, force: bool = False) -> bool:
        """Compute and send a Diff if the client is connected and state changed."""
        client = self._server.client
        if (client is None and self._local_output is None) or self._baseline is None:
            return False
        now = self._clock()
        if not force and self._last_diff_at is not None and now - self._last_diff_at < self._diff_interval:
            return False
        if self.gameplay and self._last_diff_at is not None:
            self.gameplay.advance(max(0.0, now - self._last_diff_at))
        self._last_diff_at = now
        current = self._snapshot(self._seq)
        diff = compute_diff(self._baseline, current, seq=self._seq)
        if not diff.changed and not diff.removed:
            return False
        self._seq += 1
        self._baseline = current
        if self._local_output:
            self._local_output(diff)
        else:
            await client.send_message(diff)
        return True

    def start_local(self, send: Callable[[ServerMessage], None]) -> None:
        """Serve the same protocol over inherited pipes when loopback is unavailable."""
        self._local_output = send
        self._forwarder = EventForwarder(self._world.cabling.events, self._enqueue_message, seq_source=self._next_seq)
        self._baseline = self._snapshot(self._next_seq())
        self._last_diff_at = self._clock()
        send(self._baseline)
        self._diff_task = asyncio.create_task(self._diff_loop())

    async def close(self) -> None:
        self._local_output = None
        if self._closed:
            return
        self._closed = True
        if self._diff_task is not None:
            self._diff_task.cancel()
            await asyncio.gather(self._diff_task, return_exceptions=True)
            self._diff_task = None
        if self._forwarder is not None:
            self._forwarder.close()
            self._forwarder = None
        for task in tuple(self._pending_tasks):
            task.cancel()
        if self._pending_tasks:
            await asyncio.gather(*self._pending_tasks, return_exceptions=True)
        await self._server.close()
        if self._on_shutdown is not None:
            result = self._on_shutdown()
            if inspect.isawaitable(result):
                await result

    async def __aenter__(self) -> BridgeSession:
        await self.start()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def _on_client_connect(self, connection: BridgeConnection) -> None:
        snapshot = self._snapshot(self._next_seq())
        self._baseline = snapshot
        self._last_diff_at = self._clock()
        await connection.send_message(snapshot)

    def handle_command(self, command: Command) -> None:
        action = command.action
        # A blocked step still needs an acknowledgement to release client prediction.
        if self.gameplay and isinstance(action, MoveIntent):
            self._move_seq = command.seq
        try:
            if isinstance(action, GameAction) and self.gameplay:
                message = self.gameplay.game_action(action)
                self._enqueue_message(BridgeEvent(1, self._next_seq(), "ActionFeedback", {"message": message}))
            elif isinstance(action, (TerminalComplete, TerminalHelp)):
                name, fields = self.terminal.assist(action)
                self._enqueue_message(BridgeEvent(1, self._next_seq(), name, fields))
            elif isinstance(action, GameAction):
                raise ValueError("This action requires a running scenario")
            elif not self._dispatcher.dispatch(command) and not isinstance(action, MoveIntent):
                raise ValueError("Access denied or target unavailable")
            elif self.gameplay and self.gameplay.sandbox:
                self.gameplay.sandbox.restock()
        except ValueError as exc:
            self._enqueue_message(BridgeEvent(1, self._next_seq(), "CommandRejected", {"message": str(exc)}))

    def _snapshot(self, seq: int) -> Snapshot:
        snapshot = build_snapshot(self._world, seq=seq, layout=self._layout)
        if self.gameplay is None:
            return snapshot
        switches = self.gameplay.services.ios_devices
        cable_vlans = {}
        for e in snapshot.entities:
            if e.kind == "actor" and e.id == "player":
                e.fields["move_seq"] = self._move_seq
            if e.kind == "room":
                e.fields["obstacles"] = self.gameplay.obstacles.get(e.id, [])
            if e.kind == "device" and e.id in switches:
                e.fields["vlans"] = sorted(switches[e.id].vlans)
            if e.kind != "port" or e.fields["port_kind"] != "interface":
                continue
            owner, port = e.fields["owner_id"], e.fields["port_id"]
            if owner in switches:
                vlan = switches[owner].access_vlan(port)
                e.fields["vlan"] = vlan if vlan is not None else "trunk"
                for endpoint in self._world.cabling.trace_path(PortRef(owner, port)):
                    cable = self._world.cabling.cable_at(endpoint)
                    if cable and vlan is not None:
                        cable_vlans.setdefault(cable.id, vlan)
        for e in snapshot.entities:
            if e.kind == "cable" and e.id in cable_vlans:
                e.fields["vlan"] = cable_vlans[e.id]
        extra = self.gameplay.presentation_entities()
        return Snapshot(1, seq, (*snapshot.entities, *extra))

    def _enqueue_message(self, message: BridgeEvent | ServerMessage) -> None:
        if self._local_output:
            self._local_output(message)
            return
        client = self._server.client
        if client is None or client.closed:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        task = loop.create_task(self._send_safe(client, message))
        self._pending_tasks.add(task)
        task.add_done_callback(self._pending_tasks.discard)

    @staticmethod
    async def _send_safe(client: BridgeConnection, message: ServerMessage) -> None:
        try:
            await client.send_message(message)
        except (ConnectionError, OSError):
            pass

    async def _diff_loop(self) -> None:
        while not self._closed:
            await asyncio.sleep(self._diff_interval)
            await self.tick_diff()
