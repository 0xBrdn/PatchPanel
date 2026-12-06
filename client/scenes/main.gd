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
@export var local_move_speed: float = 4.0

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
var prompt_label: Label

var _camera: Camera3D


func _ready() -> void:
	_camera = get_node_or_null("IsometricCamera") as Camera3D
	_apply_cold_steel_theme()
	_setup_components()
	_connect_signals()
	if auto_start_sidecar and not DisplayServer.get_name().to_lower().contains("headless"):
		_launch_or_connect()


func _apply_cold_steel_theme() -> void:
	var palette_node := get_node_or_null("/root/Palette")
	if palette_node == null:
		return
	var palette: Theme = palette_node.theme
	for section_name in ["Floor", "Walls", "DoorFrame"]:
		var section := get_node_or_null(section_name)
		if section == null or not section.has_meta("token"):
			continue
		var material := StandardMaterial3D.new()
		material.albedo_color = palette.get_color(section.get_meta("token"), &"Palette")
		for child in section.get_children():
			if child is MeshInstance3D:
				child.material_override = material

	var world_env := get_node_or_null("WorldEnvironment") as WorldEnvironment
	if world_env != null and world_env.environment != null:
		world_env.environment.background_color = palette.get_color(&"void", &"Palette")
		world_env.environment.ambient_light_color = palette.get_color(&"text", &"Palette")

	var budget := get_node_or_null("LightBudget")
	if budget != null and budget.has_method("attach"):
		var fill := DirectionalLight3D.new()
		fill.rotation_degrees = Vector3(-55, 30, 0)
		fill.light_color = palette.get_color(&"fog", &"Palette")
		fill.light_energy = 0.65
		budget.call("attach", fill, self, &"room")

		var monitor := get_node_or_null("Props/Desk/Monitor") as Node3D
		if monitor != null:
			_attach_device_light(budget, monitor, Vector3(0, 0.6, 0.4), palette.get_color(&"blue_team", &"Palette"), 3.2)
		var rack := get_node_or_null("Props/Rack") as Node3D
		if rack != null:
			_attach_device_light(budget, rack, Vector3(0, 1.4, 1.0), palette.get_color(&"ok", &"Palette"), 4.0)


func _attach_device_light(budget: Node, anchor: Node3D, offset: Vector3, color: Color, radius: float) -> void:
	var light := OmniLight3D.new()
	light.position = offset
	light.light_color = color
	light.light_energy = 2.0
	light.omni_range = radius
	if not budget.call("attach", light, anchor, &"device"):
		light.free()


func _setup_components() -> void:
	sidecar = SidecarLauncher.new()
	bridge = BridgeClient.new()
	store = StateStore.new()
	events = BridgeEventDispatcher.new()
	input_layer = InputLayer.new()
	world_loader = WorldLoader.new()
	player = PlayerController.new()
	_build_player_visual(player)
	interaction = InteractionDetector.new()
	hand_lead = HandLead.new()
	plug_seq = PlugSequence.new()
	rack_cam = RackViewCamera.new()
	rack_panel = RackPortPanel.new()
	terminal = TerminalWindow.new()
	objectives = ObjectiveList.new()
	prompt_label = Label.new()
	prompt_label.visible = false
	prompt_label.anchor_left = 0.5
	prompt_label.anchor_right = 0.5
	prompt_label.anchor_top = 0.85
	prompt_label.offset_left = -120.0
	prompt_label.offset_right = 120.0
	prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

	terminal.visible = false
	terminal.bridge_client = bridge
	player.bridge_client = bridge

	for child: Node in [sidecar, bridge, input_layer, world_loader, player, hand_lead, plug_seq, rack_cam]:
		add_child(child)

	var hud := CanvasLayer.new()
	hud.name = "HUD"
	hud.add_child(objectives)
	hud.add_child(prompt_label)
	hud.add_child(terminal)
	add_child(hud)


func _build_player_visual(target: Node3D) -> void:
	var body := MeshInstance3D.new()
	body.name = "PlayerBody"
	var cap := CapsuleMesh.new()
	cap.radius = 0.28
	cap.height = 1.2
	body.mesh = cap
	body.position = Vector3(0.0, 0.75, 0.0)
	var mat := StandardMaterial3D.new()
	var palette_node := get_node_or_null("/root/Palette")
	var accent := Color(0.16, 0.85, 1.0)
	if palette_node != null:
		accent = (palette_node.theme as Theme).get_color(&"blue_team", &"Palette")
	mat.albedo_color = accent
	mat.emission_enabled = true
	mat.emission = accent
	mat.emission_energy_multiplier = 0.8
	body.material_override = mat
	target.add_child(body)

	var light := OmniLight3D.new()
	light.position = Vector3(0.0, 1.2, 0.0)
	light.light_color = accent
	light.light_energy = 1.4
	light.omni_range = 3.5
	target.add_child(light)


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
	interaction.prompt_changed.connect(func(prompt: Dictionary) -> void:
		if prompt.is_empty():
			prompt_label.visible = false
		else:
			prompt_label.text = "[%s] %s" % [input_layer.glyph_for_action(&"interact"), str(prompt.get("label", ""))]
			prompt_label.visible = true
	)


func _process(delta: float) -> void:
	if _camera != null:
		rack_cam.step(_camera, delta)
	hand_lead.pin_start = player.position + Vector3(0.0, 1.0, 0.0)
	hand_lead.step(delta)
	interaction.update_focus(player.position)

	if not terminal.visible:
		var move := input_layer.movement_vector()
		if move.length_squared() > 0.01:
			if bridge.state == BridgeClient.State.CONNECTED:
				player.send_move_intent(move, input_layer.movement_mode())
			else:
				var speed := local_move_speed * (1.5 if input_layer.movement_mode() == "run" else (0.5 if input_layer.movement_mode() == "sneak" else 1.0))
				player.position += Vector3(move.x, 0.0, move.y) * speed * delta
		if Input.is_action_just_pressed(&"interact") and interaction.has_prompt():
			var target_id := str(interaction.get_prompt().get("id", ""))
			if not target_id.is_empty() and bridge.state == BridgeClient.State.CONNECTED:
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
