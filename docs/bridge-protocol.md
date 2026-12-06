# PatchPanel Bridge Protocol (Schema v1)

## Transport & Handshake

- **Endpoint:** Loopback-only WebSocket (`ws://127.0.0.1:<port>`), RFC 6455, JSON text frames (`UTF-8`).
- **One-Time Token:** Generated with `secrets.token_urlsafe(32)` per connection. Clients present it via `GET /?token=<token>` or `Authorization: Bearer <token>`. Verified with `hmac.compare_digest` and consumed atomically before `101 Switching Protocols`.
- **Reconnects:** Call `BridgeServer.rotate_token()` / `BridgeSession.issue_reconnect_token()` to issue a fresh one-time token; on reconnect, the server sends a fresh `Snapshot`.

## Envelope & Message Types

Every message carries `type`, `schema_version` (`1`), and a nonnegative monotonic `seq`:

| Direction | `type` | Key Fields |
|---|---|---|
| Server → Client | `snapshot` | `entities`: `Entity(kind, id, fields)` (`room`, `door`, `device`, `port`, `cable`, `actor`) |
| Server → Client | `diff` | `changed`: `Entity[]`, `removed`: `EntityRef(kind, id)[]` (paced at 30 Hz) |
| Server → Client | `event` | `name`: `str`, `fields`: `dict` (V2 `EventBus` events + `TerminalOutput`) |
| Client → Server | `command` | `action`: `move_intent`, `interact`, `plug`, `unplug`, `open_device`, `terminal_input` |

## Limits & Rate Limiting

- **Max Frame / Message Size:** `64 KiB` (`65536` bytes) enforced before decoding and on outgoing frames (oversized frames close with `1009`).
- **Max Handshake Headers:** `8 KiB` (`8192` bytes, `431` on overflow), `5.0s` handshake timeout (`408`).
- **Strict Schema:** All structs use `forbid_unknown_fields=True`; malformed or unknown-field commands close with `1008`.
- **Per-Command Rate Limits (rolling 1.0s window per client):**
  - `move_intent`: `60/s`
  - `terminal_input`: `30/s`
  - `interact`, `plug`, `unplug`, `open_device`: `10/s`

## Security Notes

- **Loopback Only:** `BridgeServer` rejects any `host != "127.0.0.1"`.
- **DNS Rebinding & CSWSH:** Handshake rejects non-loopback `Host` or `Origin` headers with `403 Forbidden`.
- **RFC 6455 Framing:** Unmasked client frames, RSV bits, or invalid control frames close with `1002`; invalid UTF-8 closes with `1007`.
- **Simulation Isolation:** AST import boundary tests forbid network/subprocess imports in simulation packages (`core/`, `network/`, `cli/`, `ad/`, `siem/`, `packets/`), restricting networking to `bridge/`.
