class_name BridgeClient
extends Node

enum State {
	DISCONNECTED,
	CONNECTING,
	CONNECTED,
	RECONNECTING,
}

signal connected
signal disconnected(code: int, reason: String)
signal message_received(message: Dictionary)
signal connection_error(message: String)

@export var reconnect_enabled: bool = true
@export var reconnect_delay_sec: float = 0.5
@export var max_reconnect_attempts: int = 5

var url: String = ""
var token: String = ""
var state: State = State.DISCONNECTED
var reconnect_attempts: int = 0

var local_sidecar: Node
var _command_seq := 0
var _peer: WebSocketPeer = WebSocketPeer.new()
var _manual_close: bool = false
var _reconnect_timer: float = 0.0
var _was_open: bool = false


func _process(delta: float) -> void:
	poll(delta)


func connect_to_bridge(base_url: String, handshake_token: String) -> Error:
	if base_url.is_empty() or handshake_token.is_empty():
		connection_error.emit("Bridge URL and token must not be empty")
		return ERR_INVALID_PARAMETER
	url = base_url
	token = handshake_token
	_manual_close = false
	reconnect_attempts = 0
	state = State.CONNECTING
	return _open_peer()


func rotate_token(new_token: String) -> void:
	token = new_token


func disconnect_from_bridge(code: int = 1000, reason: String = "Client closing") -> void:
	_manual_close = true
	_was_open = false
	if _peer.get_ready_state() in [WebSocketPeer.STATE_OPEN, WebSocketPeer.STATE_CONNECTING]:
		_peer.close(code, reason)
	state = State.DISCONNECTED


func next_command_seq() -> int:
	return _command_seq


func send_message(payload: Dictionary) -> Error:
	if payload.get("type") == "command":
		payload = payload.duplicate()
		payload["seq"] = _command_seq
		_command_seq += 1
	if local_sidecar != null and state == State.CONNECTED:
		return local_sidecar.send_command(payload)
	if state != State.CONNECTED or _peer.get_ready_state() != WebSocketPeer.STATE_OPEN:
		return ERR_CONNECTION_ERROR
	return _peer.send_text(JSON.stringify(payload))


func poll(delta: float = 0.0) -> void:
	if state == State.DISCONNECTED or local_sidecar != null:
		return
	if state == State.RECONNECTING:
		_reconnect_timer -= delta
		if _reconnect_timer <= 0.0:
			reconnect_attempts += 1
			state = State.CONNECTING
			var err := _open_peer()
			if err != OK:
				_handle_closed(-1, "Reconnect failed")
		return

	_peer.poll()
	var ready_state := _peer.get_ready_state()
	if ready_state == WebSocketPeer.STATE_OPEN:
		if not _was_open:
			_was_open = true
			reconnect_attempts = 0
			state = State.CONNECTED
			connected.emit()
		while _peer.get_available_packet_count() > 0:
			var raw := _peer.get_packet().get_string_from_utf8()
			var parsed: Variant = JSON.parse_string(raw)
			if typeof(parsed) == TYPE_DICTIONARY:
				message_received.emit(parsed)
			else:
				connection_error.emit("Expected JSON object from bridge")
	elif ready_state == WebSocketPeer.STATE_CLOSED:
		var code := _peer.get_close_code()
		var reason := _peer.get_close_reason()
		_handle_closed(code, reason)


func _open_peer() -> Error:
	_peer = WebSocketPeer.new()
	_was_open = false
	var target := url if url.contains("?") or url.ends_with("/") else url + "/"
	var sep := "&" if target.contains("?") else "?"
	var full_url := "%s%stoken=%s" % [target, sep, token.uri_encode()]
	var err := _peer.connect_to_url(full_url)
	if err != OK:
		connection_error.emit("WebSocket connect_to_url failed: %d" % err)
	return err


func _handle_closed(code: int, reason: String) -> void:
	_was_open = false
	disconnected.emit(code, reason)
	if reconnect_enabled and not _manual_close and reconnect_attempts < max_reconnect_attempts:
		state = State.RECONNECTING
		_reconnect_timer = reconnect_delay_sec
	else:
		state = State.DISCONNECTED
