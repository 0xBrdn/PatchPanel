# PatchPanel Bridge Protocol (Schema v1)

## Transport & Handshake

- **Endpoint:** Loopback-only WebSocket (`ws://127.0.0.1:<port>`), RFC 6455, JSON text frames (`UTF-8`).
- **One-Time Token:** The game generates 32 random bytes with Godot Crypto and passes the hex token to its child process. The standalone server can generate its own token. Clients present it via `GET /?token=<token>` or `Authorization: Bearer <token>`. Verified with `hmac.compare_digest` and consumed atomically before `101 Switching Protocols`.
- **Reconnects:** Call `BridgeServer.rotate_token()` / `BridgeSession.issue_reconnect_token()` to issue a fresh one-time token; on reconnect, the server sends a fresh `Snapshot`.

When the OS refuses the loopback bind with a permission error, the child writes `bridge:stdio` and exchanges newline-delimited JSON over its inherited pipes. The same session, command decoder and size limits apply. The local pipe is private to the launching process.

## Envelope & Message Types

Every message carries `type`, `schema_version` (`1`), and a nonnegative monotonic `seq`:

| Direction | `type` | Key Fields |
|---|---|---|
| Server → Client | `snapshot` | `entities`: `Entity(kind, id, fields)` (`room`, `door`, `device`, `port`, `cable`, `actor`, `mission`, `telemetry`, `camera`) |
| Server → Client | `diff` | `changed`: `Entity[]`, `removed`: `EntityRef(kind, id)[]` (paced at 30 Hz) |
| Server → Client | `event` | `name`: `str`, `fields`: `dict` (V2 `EventBus` events, terminal output and assistance, `ActionFeedback`, `CommandRejected`) |
| Client → Server | `command` | `action`: `move_intent`, `interact`, `plug`, `unplug`, `open_device`, `terminal_input`, `terminal_complete`, `terminal_help`, `game_action` |

The `mission/current` entity carries objectives, time remaining, detection and outcome. The `telemetry/current` entity carries bounded lists of accounts, directory events, captured frames and alerts. `game_action` accepts an operation (`lock_account`, `isolate_host`, `use_gadget`, `save_sandbox`, `select_kit` or `take_lift`), a `target_id` and an optional `domain`. The client renders confirmed changes from the next diff.

The [command schema](../src/patchpanel/bridge/schema.py) defines the wire format. [Gameplay](../src/patchpanel/bridge/gameplay.py) checks the selected role and current mission. For `select_kit`, `target_id` is `courier` or `scout`. Only Phantom can change kits while the choice is open. The `operation` field on a mission carries the team report used by the board. The command line and the board share simulation state.

A room supplies its `floor`, tile `bounds` and interior `obstacles`. The client can draw movement inside the current tile immediately and request one cardinal step as the player crosses a tile boundary. The player’s `move_seq` acknowledges the most recent movement command, including a blocked step. The reported room and tile remain authoritative.

For `terminal_complete`, send the current `device_id` and the `prefix` to the left of the caret. The `TerminalCompletion` event echoes both fields and returns up to 32 candidate lines. The client keeps the remainder of the line and ignores late replies if the input, caret or device has changed. Lookups use the current session’s command mode or simulated filesystem. No command runs during completion.

At a lift, `room.lift` supplies an `id`, a landing `tile` and a list of destination room IDs in `stops`. The display uses `door_seconds` and `seconds_per_floor` from the scenario clock. Send `take_lift` with the destination room as `target_id`. The simulation verifies the landing and the cabling, then sets `actor.in_transit` while the car travels. Switch the cutaway on the confirmed room change.

The last 24 captures include a per-interface `capture_index`, `stream_id`, decoded `layers` and a `path` array. Each path entry has a cable `id` and a boolean `forward` relative to the endpoint order in the cable entity. This is the physical path between the capturing interface and its attached peer, including passive panel wiring. The client treats the first snapshot as history and only animates new indices. Capture records keep the path seen on first observation even if a cable moves later.

## Limits & Rate Limiting

- **Max Frame / Message Size:** `64 KiB` (`65536` bytes) enforced before decoding and on outgoing frames (oversized frames close with `1009`).
- **Max Handshake Headers:** `8 KiB` (`8192` bytes, `431` on overflow), `5.0s` handshake timeout (`408`).
- **Strict Schema:** All structs use `forbid_unknown_fields=True`; malformed or unknown-field commands close with `1008`.
- **Per-Command Rate Limits (rolling 1.0s window per client):**
  - `move_intent`: `60/s`
  - `terminal_input`: `30/s`
  - `terminal_complete`, `terminal_help` at `15/s` each
  - `interact`, `plug`, `unplug`, `open_device`, `game_action` at `10/s` each

## Security Notes

- **Loopback Only:** `BridgeServer` rejects any `host != "127.0.0.1"`.
- **DNS Rebinding & CSWSH:** Handshake rejects non-loopback `Host` or `Origin` headers with `403 Forbidden`.
- **RFC 6455 Framing:** Unmasked client frames, RSV bits, or invalid control frames close with `1002`; invalid UTF-8 closes with `1007`.
- **Simulation Isolation:** AST import boundary tests forbid network/subprocess imports in simulation packages (`core/`, `network/`, `cli/`, `ad/`, `siem/`, `packets/`), restricting networking to `bridge/`.
