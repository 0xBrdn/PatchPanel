extends SceneTree

const BridgeClient := preload("res://bridge/bridge_client.gd")
const WS_GUID := "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


class MockWsServer:
	var tcp := TCPServer.new()
	var client: StreamPeerTCP = null
	var expected_token: String = ""
	var handshake_done: bool = false
	var received_texts: Array[String] = []
	var last_request_line: String = ""
	var _buf: PackedByteArray = PackedByteArray()

	func start(token: String) -> int:
		expected_token = token
		var err := tcp.listen(0, "127.0.0.1")
		assert(err == OK)
		return tcp.get_local_port()

	func poll() -> void:
		if client == null and tcp.is_connection_available():
			client = tcp.take_connection()
			handshake_done = false
			_buf.clear()
		if client == null:
			return
		client.poll()
		var avail := client.get_available_bytes()
		if avail > 0:
			var res := client.get_data(avail)
			if res[0] == OK:
				_buf.append_array(res[1])
		if not handshake_done:
			var text := _buf.get_string_from_utf8()
			var end_idx := text.find("\r\n\r\n")
			if end_idx != -1:
				_handle_handshake(text.substr(0, end_idx))
				_buf = _buf.slice(end_idx + 4)
		else:
			_read_frames()

	func _handle_handshake(header_text: String) -> void:
		var lines := header_text.split("\r\n")
		last_request_line = lines[0]
		var ws_key := ""
		for line in lines:
			if line.to_lower().begins_with("sec-websocket-key:"):
				ws_key = line.split(":", true, 1)[1].strip_edges()
		if not last_request_line.contains("token=" + expected_token):
			client.put_data("HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n".to_utf8_buffer())
			client.disconnect_from_host()
			client = null
			return
		var ctx := HashingContext.new()
		ctx.start(HashingContext.HASH_SHA1)
		ctx.update((ws_key + WS_GUID).to_ascii_buffer())
		var accept := Marshalls.raw_to_base64(ctx.finish())
		var resp := (
			"HTTP/1.1 101 Switching Protocols\r\n"
			+ "Upgrade: websocket\r\n"
			+ "Connection: Upgrade\r\n"
			+ "Sec-WebSocket-Accept: " + accept + "\r\n\r\n"
		)
		client.put_data(resp.to_ascii_buffer())
		handshake_done = true

	func _read_frames() -> void:
		while _buf.size() >= 6:
			var b0 := _buf[0]
			var b1 := _buf[1]
			var length := b1 & 0x7F
			var offset := 2
			if length == 126:
				if _buf.size() < 8:
					return
				length = (_buf[2] << 8) | _buf[3]
				offset = 4
			if _buf.size() < offset + 4 + length:
				return
			var mask := _buf.slice(offset, offset + 4)
			var payload := PackedByteArray()
			payload.resize(length)
			for i in length:
				payload[i] = _buf[offset + 4 + i] ^ mask[i & 3]
			_buf = _buf.slice(offset + 4 + length)
			var opcode := b0 & 0x0F
			if opcode == 0x1:
				received_texts.append(payload.get_string_from_utf8())
			elif opcode == 0x8:
				send_frame(0x8, PackedByteArray([0x03, 0xE8]))
				client.disconnect_from_host()
				client = null
				return

	func send_text(text: String) -> void:
		send_frame(0x1, text.to_utf8_buffer())

	func send_frame(opcode: int, payload: PackedByteArray) -> void:
		if client == null:
			return
		var out := PackedByteArray()
		out.append(0x80 | opcode)
		if payload.size() < 126:
			out.append(payload.size())
		else:
			out.append(126)
			out.append((payload.size() >> 8) & 0xFF)
			out.append(payload.size() & 0xFF)
		out.append_array(payload)
		client.put_data(out)

	func drop_client() -> void:
		if client != null:
			client.disconnect_from_host()
			client = null


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var server := MockWsServer.new()
	var port := server.start("tok-1")

	var client := BridgeClient.new()
	client.reconnect_delay_sec = 0.05
	root.add_child(client)

	var events: Array[String] = []
	var received: Array[Dictionary] = []
	client.connected.connect(func() -> void: events.append("connected"))
	client.disconnected.connect(func(_c: int, _r: String) -> void: events.append("disconnected"))
	client.message_received.connect(func(msg: Dictionary) -> void: received.append(msg))

	var err := client.connect_to_bridge("ws://127.0.0.1:%d" % port, "tok-1")
	assert(err == OK)

	# Pump until connected
	for _i in 60:
		server.poll()
		client.poll(0.016)
		if client.state == BridgeClient.State.CONNECTED:
			break
		OS.delay_msec(5)
	assert(client.state == BridgeClient.State.CONNECTED)
	assert(server.last_request_line.contains("token=tok-1"))

	# Send command and receive snapshot
	assert(client.send_message({"type": "command", "seq": 0}) == OK)
	server.send_text('{"type":"snapshot","schema_version":1,"seq":0,"entities":[]}')
	for _i in 60:
		server.poll()
		client.poll(0.016)
		if server.received_texts.size() == 1 and received.size() == 1:
			break
		OS.delay_msec(5)
	assert(server.received_texts.size() == 1)
	assert(received.size() == 1 and received[0]["type"] == "snapshot")

	# Simulate drop + token rotation + reconnect
	server.expected_token = "tok-2"
	client.rotate_token("tok-2")
	server.drop_client()
	for _i in 80:
		server.poll()
		client.poll(0.02)
		if events.count("connected") >= 2:
			break
		OS.delay_msec(5)
	assert(events.count("disconnected") >= 1)
	assert(events.count("connected") == 2)
	assert(server.last_request_line.contains("token=tok-2"))

	client.disconnect_from_bridge()
	assert(client.state == BridgeClient.State.DISCONNECTED)
	quit(0)
