extends Node3D

const SidecarLauncher := preload("res://bridge/sidecar_launcher.gd")
const BridgeClient := preload("res://bridge/bridge_client.gd")
const StateStore := preload("res://bridge/state_store.gd")
const BridgeEventDispatcher := preload("res://bridge/event_dispatcher.gd")
const InputLayer := preload("res://input/input_layer.gd")
const WorldLoader := preload("res://world/world_loader.gd")
const PlayerController := preload("res://world/player_controller.gd")
const InteractionDetector := preload("res://world/interaction_detector.gd")
const HandLead := preload("res://cables/hand_lead.gd")
const PlugSequence := preload("res://cables/plug_sequence.gd")
const RackViewCamera := preload("res://world/rack_view_camera.gd")
const RackPortPanel := preload("res://world/rack_port_panel.gd")
const TerminalWindow := preload("res://terminal/terminal_window.gd")
const ObjectiveList := preload("res://ui/objective_list.gd")

@export var auto_start_sidecar: bool = true

var sidecar: SidecarLauncher
var bridge: BridgeClient
var store: StateStore
var events: BridgeEventDispatcher
var input_layer: InputLayer
var world_loader: WorldLoader
var player: PlayerController
var interaction: InteractionDetector
var hand_lead: HandLead
var plug_seq: PlugSequence
var rack_cam: RackViewCamera
var rack_panel: RackPortPanel
var terminal: TerminalWindow
var objectives: ObjectiveList

const IsometricCamera := preload("res://scenes/isometric_camera.gd")

var _camera: IsometricCamera


func _ready() -> void:
	_camera = get_node_or_null("IsometricCamera") as IsometricCamera
	_setup_components()
	_connect_signals()
	if auto_start_sidecar:
		_launch_or_connect()


func _setup_components() -> void:
	sidecar = SidecarLauncher.new()
	bridge = BridgeClient.new()
	store = StateStore.new()
	events = BridgeEventDispatcher.new()
	input_layer = InputLayer.new()
	world_loader = WorldLoader.new()
	player = PlayerController.new()
	var avatar := MeshInstance3D.new()
	avatar.mesh = CapsuleMesh.new()
	avatar.position.y = 1.0
	player.add_child(avatar)
	player.hide()
	interaction = InteractionDetector.new()
	hand_lead = HandLead.new()
	plug_seq = PlugSequence.new()
	rack_cam = RackViewCamera.new()
	rack_panel = RackPortPanel.new()
	terminal = TerminalWindow.new()
	objectives = ObjectiveList.new()

	terminal.visible = false
	terminal.bridge_client = bridge
	player.bridge_client = bridge

	for child: Node in [sidecar, bridge, input_layer, world_loader, player, hand_lead, plug_seq, rack_cam]:
		add_child(child)

	var hud := CanvasLayer.new()
	hud.name = "HUD"
	hud.add_child(objectives)
	hud.add_child(terminal)
	add_child(hud)


func _connect_signals() -> void:
	bridge.message_received.connect(_on_bridge_message)
	store.snapshot_applied.connect(_on_snapshot_applied)
	store.entity_updated.connect(_on_entity_updated)
	events.terminal_output.connect(terminal.on_terminal_output)
	events.bridge_event.connect(func(ev_name: String, fields: Dictionary, _seq: int) -> void:
		objectives.apply_event(ev_name, fields)
	)
	rack_panel.lead_patched.connect(func(cable_id: String, _from: String, to_port: String) -> void:
		plug_seq.trigger(cable_id, to_port)
	)


func _process(delta: float) -> void:
	if _camera != null:
		rack_cam.step(_camera, delta)
	hand_lead.pin_start = player.position + Vector3(0.0, 1.0, 0.0)
	hand_lead.step(delta)
	interaction.update_focus(player.position)

	if not terminal.visible and bridge.state == BridgeClient.State.CONNECTED:
		var move := input_layer.movement_vector()
		if move.length_squared() > 0.01:
			player.send_move_intent(move, input_layer.movement_mode())
		if Input.is_action_just_pressed(&"interact") and interaction.has_prompt():
			var target_id := str(interaction.get_prompt().get("id", ""))
			if not target_id.is_empty():
				bridge.send_message({
					"type": "command",
					"schema_version": 1,
					"seq": player.next_seq,
					"action": {"type": "interact", "target_id": target_id},
				})
				player.next_seq += 1


func _on_bridge_message(msg: Dictionary) -> void:
	if not store.apply_message(msg):
		events.dispatch_message(msg)


func _on_snapshot_applied(_seq: int) -> void:
	world_loader.load_snapshot({"schema_version": 1, "seq": store.last_seq, "entities": _all_entities()})
	interaction.clear()
	for dev: Dictionary in store.entities_of_kind("device"):
		var id := str(dev.get("id", ""))
		var node := world_loader.get_device_node(id)
		if node != null:
			interaction.register_target(id, node.position, "Open " + id, 2.5)
	if store.has_entity("actor", "player"):
		player.apply_server_state(store.get_fields("actor", "player"))
		player.show()
		_camera.snap_to(Vector2(player.target_position.x, player.target_position.z))
		$PlayerLight.position = player.target_position + Vector3.UP * 3.0
	else:
		var rooms := store.entities_of_kind("room")
		if not rooms.is_empty():
			var center := world_loader.get_room_node(rooms[0].id).position
			_camera.snap_to(Vector2(center.x, center.z))


func _on_entity_updated(kind: String, id: String, fields: Dictionary) -> void:
	if kind == "actor" and id == "player":
		player.apply_server_state(fields)


func _all_entities() -> Array:
	var out: Array = []
	for kind in ["room", "door", "device", "port", "cable", "actor"]:
		out.append_array(store.entities_of_kind(kind))
	return out


func _launch_or_connect() -> void:
	var url := ""
	var tok := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--bridge-url="):
			url = arg.substr(13)
		elif arg.begins_with("--bridge-token="):
			tok = arg.substr(15)
	if not url.is_empty() and not tok.is_empty():
		bridge.connect_to_bridge(url, tok)
		return
	var python_path := "res://../.venv/Scripts/python.exe" if OS.get_name() == "Windows" else "res://../.venv/bin/python"
	var scenario := ProjectSettings.globalize_path("res://../scenarios/campaign/01-small-office-lan-and-cabling.yaml")
	tok = Crypto.new().generate_random_bytes(32).hex_encode()
	sidecar.log_line.connect(func(line: String) -> void:
		if line.begins_with("ws://127.0.0.1:"):
			bridge.connect_to_bridge(line, tok)
		else:
			push_warning(line)
	)
	if sidecar.start(ProjectSettings.globalize_path(python_path), ["-m", "patchpanel.bridge", scenario], tok) < 0:
		push_error("Could not start the project Python bridge")
