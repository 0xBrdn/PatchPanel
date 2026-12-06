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
	_register_default_interactions()
	_connect_signals()
	if auto_start_sidecar and not DisplayServer.get_name().to_lower().contains("headless"):
		_launch_or_connect()


func _apply_cold_steel_theme() -> void:
	var palette_node := get_node_or_null("/root/Palette")
	if palette_node == null:
		return
	var palette: Theme = palette_node.theme
	var surface_params := {
		"Floor": {"roughness": 0.85, "metallic": 0.08},
		"Walls": {"roughness": 0.65, "metallic": 0.15},
		"DoorFrame": {"roughness": 0.48, "metallic": 0.25},
	}
	for section_name: String in ["Floor", "Walls", "DoorFrame"]:
		var section := get_node_or_null(section_name)
		if section == null or not section.has_meta("token"):
			continue
		var material := StandardMaterial3D.new()
		material.albedo_color = palette.get_color(section.get_meta("token"), &"Palette")
		material.roughness = surface_params[section_name]["roughness"]
		material.metallic = surface_params[section_name]["metallic"]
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

		var rim := DirectionalLight3D.new()
		rim.rotation_degrees = Vector3(-35, -135, 0)
		rim.light_color = palette.get_color(&"blue_team", &"Palette")
		rim.light_energy = 0.28
		budget.call("attach", rim, self, &"room")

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
	player.position = Vector3(0.0, 0.0, 1.2)
	player.room_bounds = Rect2(-5.3, -3.3, 10.7, 6.8)
	player.obstacle_rects = [
		Rect2(-5.0, -3.4, 2.4, 2.0),  # Rack
		Rect2(0.3, 0.1, 3.4, 1.9),    # Desk
		Rect2(1.4, 1.9, 1.6, 1.3),    # Chair
		Rect2(-5.1, 1.0, 1.6, 1.6),   # Plant
	]
	_build_player_visual(player)

	interaction = InteractionDetector.new()
	hand_lead = HandLead.new()
	plug_seq = PlugSequence.new()
	rack_cam = RackViewCamera.new()
	rack_panel = RackPortPanel.new()
	terminal = TerminalWindow.new()
	objectives = ObjectiveList.new()
	objectives.set_objectives([
		{"id": "plug_pc", "label": "Inspect wall jack & patch lead", "completed": false},
		{"id": "open_sw", "label": "Open switch terminal (F1)", "completed": false},
	])

	terminal.visible = false
	terminal.anchor_left = 0.04
	terminal.anchor_top = 0.55
	terminal.anchor_right = 0.48
	terminal.anchor_bottom = 0.94
	terminal.bridge_client = bridge
	player.bridge_client = bridge

	for child: Node in [sidecar, bridge, input_layer, world_loader, player, hand_lead, plug_seq, rack_cam]:
		add_child(child)

	var hud := CanvasLayer.new()
	hud.name = "HUD"
	hud.layer = 5

	var obj_panel := PanelContainer.new()
	obj_panel.name = "ObjectivesPanel"
	obj_panel.anchor_left = 1.0
	obj_panel.anchor_right = 1.0
	obj_panel.offset_left = -360.0
	obj_panel.offset_right = -32.0
	obj_panel.offset_top = 32.0
	obj_panel.offset_bottom = 148.0
	obj_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	objectives.mouse_filter = Control.MOUSE_FILTER_IGNORE
	obj_panel.add_child(objectives)
	hud.add_child(obj_panel)

	prompt_label = Label.new()
	prompt_label.name = "InteractionPrompt"
	prompt_label.visible = false
	prompt_label.anchor_left = 0.5
	prompt_label.anchor_right = 0.5
	prompt_label.anchor_top = 0.88
	prompt_label.offset_left = -160.0
	prompt_label.offset_right = 160.0
	prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(prompt_label)

	hud.add_child(terminal)
	add_child(hud)


func _register_default_interactions() -> void:
	interaction.register_target("rack", Vector3(-3.8, 0.0, -2.4), "Open Rack View", 2.6)
	interaction.register_target("desk", Vector3(2.0, 0.0, 1.0), "Use Workstation", 2.6)
	interaction.register_target("wall_jack", Vector3(-5.8, 0.0, 2.85), "Inspect Wall Jack", 2.2)


func _build_player_visual(target: Node3D) -> void:
	var palette_node := get_node_or_null("/root/Palette")
	var theme: Theme = palette_node.theme if palette_node != null else null
	var steel := theme.get_color(&"steel_500", &"Palette") if theme != null else Color(0.18, 0.24, 0.31)
	var dark := theme.get_color(&"ink", &"Palette") if theme != null else Color(0.05, 0.07, 0.09)
	var accent := theme.get_color(&"blue_team", &"Palette") if theme != null else Color(0.16, 0.85, 1.0)

	var body_mat := StandardMaterial3D.new()
	body_mat.albedo_color = steel
	body_mat.roughness = 0.7

	var dark_mat := StandardMaterial3D.new()
	dark_mat.albedo_color = dark
	dark_mat.roughness = 0.8

	var glow_mat := StandardMaterial3D.new()
	glow_mat.albedo_color = accent
	glow_mat.emission_enabled = true
	glow_mat.emission = accent
	glow_mat.emission_energy_multiplier = 2.0

	for leg_x: float in [-0.12, 0.12]:
		var leg := MeshInstance3D.new()
		leg.name = "LeftLeg" if leg_x < 0.0 else "RightLeg"
		var leg_mesh := BoxMesh.new()
		leg_mesh.size = Vector3(0.16, 0.55, 0.18)
		leg.mesh = leg_mesh
		leg.position = Vector3(leg_x, 0.275, 0.0)
		leg.material_override = dark_mat
		target.add_child(leg)

	var torso := MeshInstance3D.new()
	torso.name = "Torso"
	var torso_mesh := BoxMesh.new()
	torso_mesh.size = Vector3(0.44, 0.62, 0.26)
	torso.mesh = torso_mesh
	torso.position = Vector3(0.0, 0.86, 0.0)
	torso.material_override = body_mat
	target.add_child(torso)

	var piping := MeshInstance3D.new()
	piping.name = "Piping"
	var pipe_mesh := BoxMesh.new()
	pipe_mesh.size = Vector3(0.46, 0.06, 0.28)
	piping.mesh = pipe_mesh
	piping.position = Vector3(0.0, 1.02, 0.0)
	piping.material_override = glow_mat
	target.add_child(piping)

	var head := MeshInstance3D.new()
	head.name = "Head"
	var head_mesh := BoxMesh.new()
	head_mesh.size = Vector3(0.32, 0.32, 0.30)
	head.mesh = head_mesh
	head.position = Vector3(0.0, 1.35, 0.0)
	head.material_override = body_mat
	target.add_child(head)

	var visor := MeshInstance3D.new()
	visor.name = "Visor"
	var visor_mesh := BoxMesh.new()
	visor_mesh.size = Vector3(0.26, 0.10, 0.06)
	visor.mesh = visor_mesh
	visor.position = Vector3(0.0, 1.37, 0.14)
	visor.material_override = glow_mat
	target.add_child(visor)

	var rim := OmniLight3D.new()
	rim.name = "PlayerRimLight"
	rim.position = Vector3(0.0, 0.45, 0.0)
	rim.light_color = accent
	rim.light_energy = 1.2
	rim.omni_range = 2.8
	target.add_child(rim)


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

	if Input.is_action_just_pressed(&"toggle_terminal"):
		if terminal.visible:
			terminal.visible = false
		else:
			terminal.open_device("sw1", "sw1>")
		return
	if Input.is_action_just_pressed(&"terminal_close"):
		if terminal.visible:
			terminal.visible = false
		elif _camera != null and rack_cam.mode != RackViewCamera.Mode.WORLD:
			rack_cam.exit_rack_view(_camera)
		return

	if not terminal.visible:
		var move := input_layer.movement_vector()
		if move.length_squared() > 0.01:
			player.face_direction(move, delta)
			if bridge.state == BridgeClient.State.CONNECTED:
				player.send_move_intent(move, input_layer.movement_mode())
			else:
				var speed := local_move_speed * (1.5 if input_layer.movement_mode() == "run" else (0.5 if input_layer.movement_mode() == "sneak" else 1.0))
				player.position = player.clamp_walkable(player.position + Vector3(move.x, 0.0, move.y) * speed * delta)
		if Input.is_action_just_pressed(&"interact") and interaction.has_prompt():
			var target_id := str(interaction.get_prompt().get("id", ""))
			_activate_interaction(target_id)


func _activate_interaction(target_id: String) -> void:
	if target_id == "rack" and _camera != null:
		if rack_cam.mode == RackViewCamera.Mode.WORLD:
			rack_cam.enter_rack_view(_camera, Vector3(-3.8, 1.5, 0.4), Vector3(-3.8, 1.4, -2.4))
		else:
			rack_cam.exit_rack_view(_camera)
	elif target_id == "desk":
		terminal.open_device("pc1", "operator@pc1:~$ ")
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
	_register_default_interactions()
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
