extends Node3D

const SidecarLauncher := preload("res://bridge/sidecar_launcher.gd")
const BridgeClient := preload("res://bridge/bridge_client.gd")
const StateStore := preload("res://bridge/state_store.gd")
const BridgeEventDispatcher := preload("res://bridge/event_dispatcher.gd")
const InputLayer := preload("res://input/input_layer.gd")
const FloorView := preload("res://world/floor_view.gd")
const LiftPanel := preload("res://ui/lift_panel.gd")
var _floor: FloorView
var _key_light: DirectionalLight3D
var _close_in_console := false
var _toggle_in_console := false
var lift: LiftPanel
var ride := preload("res://world/lift_ride.gd").new()

const WorldLoader := preload("res://world/world_loader.gd")
const PlayerController := preload("res://world/player_controller.gd")
const InteractionDetector := preload("res://world/interaction_detector.gd")
const HandLead := preload("res://cables/hand_lead.gd")
const PlugSequence := preload("res://cables/plug_sequence.gd")
const RackViewCamera := preload("res://world/rack_view_camera.gd")
const RackPortPanel := preload("res://world/rack_port_panel.gd")
const TerminalWindow := preload("res://terminal/terminal_window.gd")
const ObjectiveList := preload("res://ui/objective_list.gd")
const MenuSession := preload("res://menu/menu_session.gd")
const OverlayManager := preload("res://overlays/overlay_manager.gd")
const CoachPanel := preload("res://coach/coach_panel.gd")
const AlertToastStack := preload("res://ui/alert_toast_stack.gd")
const HudTopBar := preload("res://ui/top_bar.gd")
const FxService := preload("res://fx/fx_service.gd")
const UiTheme := preload("res://ui/ui_theme.gd")

const Station := preload("res://ui/station_view.gd")
const Hardware := preload("res://props/hardware.gd")
var station := Station.new()
var _vlans := {}
var _active_leads := {}
var _capture_counts := {}
const Operator := preload("res://actors/operator_model.gd")
const CableRenderer := preload("res://cables/cable_renderer.gd")
const Workbench := preload("res://world/port_workbench.gd")
const InteractionAudio := preload("res://audio/interaction_audio.gd")
const SettingsScreen := preload("res://menu/settings_screen.gd")

var model := Operator.new()
var wiring := CableRenderer.new()
var bench := Workbench.new()
var audio := InteractionAudio.new()
var settings := ConfigFile.new()
var palette: Theme
var ui_theme: Theme
var held_lead := ""
var _goal := ""
var _port_positions := {}
var _previous_pos := Vector3.ZERO
var _previous_accumulation := true
var _network_dirty := false
var _room_id := ""
var _last_rows: Array = []
var _mission: Dictionary = {}
var _patch_pose := 0.0
var _connecting := false
var _sandbox_dir := ""
var _saving_exit := false
var _finishing := false
var _guide_vlan_created := false
var _debug_overlay
var _toolbar
var _minimap
var _map_origin := Vector2.ZERO
var _map_scale := 1.0
const DebugPanel := preload("res://ui/debug_overlay.gd")
const Toolbar := preload("res://ui/hud_toolbar.gd")
const Minimap := preload("res://ui/hud_minimap.gd")
var _failed := false
var _connection_status := Label.new()
var _objective_title := Label.new()
var _help_text := Label.new()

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
var _events_log: Array[Dictionary] = []
var _finished: bool = false
var overlays: OverlayManager
var coach: CoachPanel
var toasts: AlertToastStack
var top_bar: HudTopBar
var fx: FxService
var _started_msec: int = 0
var _connection_timeout_msec := 8000


func _exit_tree() -> void:
	Input.use_accumulated_input = _previous_accumulation


func _ready() -> void:
	_previous_accumulation = Input.use_accumulated_input
	Input.use_accumulated_input = false
	_camera = get_node_or_null("IsometricCamera") as Camera3D
	settings.load(SettingsScreen.SAVE_PATH)
	Hardware.configure(settings)
	var colors := get_node("/root/Palette")
	colors.set_color_blind_safe(settings.get_value("settings", "color_blind", false))
	palette = colors.theme
	ui_theme = UiTheme.build_from_palette(palette)
	UiTheme.apply_preferences(ui_theme, settings)
	_apply_cold_steel_theme()
	_setup_components()
	_connect_signals()
	if auto_start_sidecar and (not DisplayServer.get_name().to_lower().contains("headless") or OS.has_environment("PATCHPANEL_SIDECAR")):
		_connecting = true
		_show_demo(false)
		player.hide()
		_connection_status.show()
		_connection_status.text = "Connecting to the mission…"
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
		world_env.environment = world_env.environment.duplicate()
		world_env.environment.background_color = palette.get_color(&"void", &"Palette")
		world_env.environment.ambient_light_color = palette.get_color(&"text", &"Palette")

	var budget := get_node_or_null("LightBudget")
	if budget != null and budget.has_method("attach"):
		var fill := DirectionalLight3D.new()
		_key_light = fill
		fill.rotation_degrees = Vector3(-55, 30, 0)
		fill.light_color = palette.get_color(&"fog", &"Palette")
		fill.light_energy = 1.22
		# The viewing camera supplies a single key. Its orientation remains in world space.
		fill.shadow_enabled = settings.get_value("settings", "enhanced_lighting", true)
		fill.top_level = true
		budget.call("attach", fill, _camera if _camera else self, &"camera")

		var rim := DirectionalLight3D.new()
		rim.rotation_degrees = Vector3(-35, -135, 0)
		rim.light_color = palette.get_color(&"blue_team", &"Palette")
		rim.light_energy = 0.43
		budget.call("attach", rim, self, &"room")

		var monitor := get_node_or_null("Props/Desk/Monitor") as Node3D
		if monitor != null:
			_attach_device_light(budget, monitor, Vector3(0, 0.6, 0.4), palette.get_color(&"blue_team", &"Palette"), 3.2)
		var wall_link := get_node_or_null("Cables/WallLink") as Node3D
		if wall_link != null:
			_attach_device_light(budget, wall_link, Vector3(-4.2, 1.03, -1.5), palette.get_color(&"ok", &"Palette"), 2.5)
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


static func _console_key(key: Key) -> bool:
	# Leave letters, arrows, modifiers, editing keys and completion to LineEdit.
	return key == KEY_ESCAPE or (key >= KEY_F1 and key <= KEY_F35)


func _setup_components() -> void:
	sidecar = SidecarLauncher.new()
	bridge = BridgeClient.new()
	store = StateStore.new()
	events = BridgeEventDispatcher.new()
	input_layer = InputLayer.new()
	var bindings: Dictionary = settings.get_value("settings", "bindings", {})
	InputLayer.apply_keyboard(bindings)
	_close_in_console = _console_key(InputLayer.primary("terminal_close", bindings))
	_toggle_in_console = _console_key(InputLayer.primary("toggle_terminal", bindings))
	player = PlayerController.new()
	world_loader = WorldLoader.new()
	world_loader.detailed = settings.get_value("settings", "enhanced_lighting", true)
	player.position = Vector3(0.0, 0.0, 1.2)
	player.room_bounds = Rect2(-5.3, -3.3, 10.7, 6.8)
	player.obstacle_rects = [
		Rect2(-5.0, -3.4, 2.4, 2.0),  # Rack
		Rect2(0.3, 0.1, 3.4, 1.9),    # Desk
		Rect2(1.4, 1.9, 1.6, 1.3),    # Chair
		Rect2(-5.1, 1.0, 1.6, 1.6),   # Plant
	]
	model.build(player, palette, MenuSession.role, true, settings.get_value("settings", "appearance", {}))
	_previous_pos = player.position

	interaction = InteractionDetector.new()
	hand_lead = HandLead.new()
	plug_seq = PlugSequence.new()
	rack_cam = RackViewCamera.new()
	rack_panel = RackPortPanel.new()
	bench.rack_panel = rack_panel
	terminal = TerminalWindow.new(palette, ui_theme)
	terminal.load_explanations({
		"invalid_input": "Check the prompt and the command spelling. Press ? to see the choices in this mode.",
		"access_denied": "This command needs a different privilege level.",
		"default": "Check the device, the port name and the current configuration mode. Press ? for available commands."
	})
	objectives = ObjectiveList.new()
	terminal.visible = false
	terminal.anchor_left = 0.025
	terminal.anchor_top = 0.45
	terminal.anchor_right = 0.64
	terminal.anchor_bottom = 0.92
	terminal.bridge_client = bridge
	player.bridge_client = bridge

	for child: Node in [sidecar, bridge, input_layer, world_loader, player, hand_lead, plug_seq, rack_cam, wiring, audio]:
		add_child(child)

	var hud := CanvasLayer.new()
	hud.name = "HUD"
	hud.layer = 5

	hand_lead.hide()
	var obj_panel := PanelContainer.new()
	obj_panel.name = "ObjectivesPanel"
	obj_panel.anchor_left = 1.0
	obj_panel.anchor_right = 1.0
	obj_panel.offset_left = -386.0
	obj_panel.offset_right = -32.0
	obj_panel.offset_top = 78.0
	obj_panel.offset_bottom = 148.0
	obj_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	objectives.mouse_filter = Control.MOUSE_FILTER_IGNORE
	obj_panel.theme = ui_theme
	var objective_box := VBoxContainer.new()
	objective_box.add_theme_constant_override("separation",12)
	objectives.add_theme_constant_override("separation",9)
	objectives.palette = palette
	objective_box.add_child(_objective_title)
	_objective_title.text = "MISSION OBJECTIVES"
	_objective_title.add_theme_color_override("font_color", palette.get_color(&"blue_team", &"Palette"))
	objective_box.add_child(objectives)
	obj_panel.add_child(objective_box)
	obj_panel.hide()
	hud.add_child(obj_panel)

	prompt_label = Label.new()
	prompt_label.name = "InteractionPrompt"
	prompt_label.visible = false
	prompt_label.anchor_left = 0.5
	prompt_label.anchor_right = 0.5
	prompt_label.anchor_top = 0.85
	prompt_label.anchor_bottom = 0.85
	prompt_label.offset_left = -245.0
	prompt_label.offset_right = 245.0
	prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prompt_label.add_theme_stylebox_override("normal", ui_theme.get_stylebox("panel", "Panel"))
	prompt_label.add_theme_color_override("font_color", palette.get_color(&"blue_team", &"Palette"))
	hud.add_child(prompt_label)
	_connection_status.name = "ConnectionStatus"
	_connection_status.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_connection_status.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_connection_status.grow_vertical = Control.GROW_DIRECTION_BOTH
	_connection_status.hide()
	_connection_status.add_theme_stylebox_override("normal", ui_theme.get_stylebox("panel", "Panel"))
	hud.add_child(_connection_status)
	_connection_status.theme = ui_theme
	prompt_label.theme = ui_theme

	hud.add_child(station)
	bench.theme = ui_theme
	bench.anchor_left = .68
	bench.anchor_right = .98
	bench.anchor_top = .39
	bench.anchor_bottom = .39
	hud.add_child(bench)
	bench.port_hovered.connect(station.highlight_socket)
	bench.patch_requested.connect(_send_action)
	bench.patch_requested.connect(func(_action: Dictionary) -> void: terminal.focus_input.call_deferred())
	bench.lead_selected.connect(func(_id: String) -> void: terminal.focus_input.call_deferred())
	terminal.command_submitted.connect(func(_cmd: Dictionary) -> void: audio.play("ui_click",-18))
	bench.close_requested.connect(_close_station)
	bench.lead_selected.connect(func(id: String) -> void: held_lead = id)

	hud.add_child(terminal)
	_build_v3_hud(hud)
	lift = LiftPanel.new(palette, ui_theme, not fx.reduced_motion)
	_refresh_coach()
	lift.mount(hud)
	lift.selected.connect(_enter_lift)
	ride.cue.connect(func(cue: String) -> void: audio.play(cue))
	ride.boarded.connect(func(id: String) -> void:
		_send_action({"type":"game_action", "operation":"take_lift", "target_id":id})
	)
	ride.finished.connect(_leave_lift)
	ride.stalled.connect(_connection_failed.bind("No lift arrival received from the simulation."))
	add_child(hud)
	audio.start_room(settings)
	world_loader.sound.connect(func(cue: String) -> void: audio.play(cue, -14.))
	terminal.get_node("Body/InputRow/Input").text_changed.connect(audio.keystroke)
	var captions := preload("res://accessibility/caption_service.gd").new(palette)
	captions.set_enabled(settings.get_value("settings", "captions", false))
	add_child(captions)
	audio.cue_played.connect(func(cue: String) -> void:
		if cue in captions.CUE_TEXT and cue != "ui_click":
			captions.show_cue(cue)
	)


func _build_v3_hud(hud: CanvasLayer) -> void:
	_debug_overlay = DebugPanel.new(palette, ui_theme)
	_debug_overlay.position = Vector2(32, 94)
	hud.add_child(_debug_overlay)

	_minimap = Minimap.new(palette, ui_theme)
	_minimap.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_minimap.offset_left = 32
	_minimap.offset_right = 282
	_minimap.offset_top = -226
	_minimap.offset_bottom = -88
	hud.add_child(_minimap)
	_minimap.hide()

	_toolbar = Toolbar.new(palette, ui_theme)
	_toolbar.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_toolbar.offset_left = 32
	_toolbar.offset_top = -72
	_toolbar.offset_bottom = -24
	hud.add_child(_toolbar)
	_toolbar.action_pressed.connect(func(id: StringName) -> void:
		overlays.toggle_panel(id)
	)
	top_bar = HudTopBar.new(ui_theme)
	top_bar.name = "TopBar"
	top_bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(top_bar)
	if palette != null:
		top_bar.set_role(MenuSession.role.capitalize() if not MenuSession.role.is_empty() else "Blue", palette)
		top_bar.set_detection(0.0, "calm", palette)
	top_bar.set_location("Office", 0, false)

	toasts = AlertToastStack.new(palette, ui_theme)
	toasts.name = "Toasts"
	toasts.position = Vector2(24.0, 72.0)
	hud.add_child(toasts)

	coach = CoachPanel.new(palette, ui_theme)
	coach.name = "Coach"
	coach.anchor_left = 1.0
	coach.anchor_right = 1.0
	coach.anchor_top = 1.0
	coach.anchor_bottom = 1.0
	coach.offset_left = -420.0
	coach.offset_right = -24.0
	coach.offset_top = -218.0
	coach.grow_vertical = Control.GROW_DIRECTION_BEGIN
	coach.offset_bottom = -32.0
	hud.add_child(coach)
	coach.suggestion_accepted.connect(func(command: String) -> void:
		if terminal.visible:
			terminal.set_ghost_suggestion(command)
			terminal.accept_ghost_suggestion()
			terminal.focus_input()
	)
	coach.get_node("Body/Objective").autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_help_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	coach.get_node("Body").add_child(_help_text)
	coach.explain_pressed.connect(func(_topic: String) -> void:
		_help_text.visible = not _help_text.visible
	)
	coach.hide()

	overlays = OverlayManager.new(palette)
	overlays.name = "Overlays"
	for overlay in overlays.get_children():
		var panel := overlay.get_child(0) as Control
		if panel:
			panel.theme = ui_theme
			UiTheme.style_tool(panel,palette,settings)
	add_child(overlays)

	fx = FxService.new(palette)
	fx.name = "Fx"
	add_child(fx)
	fx.set_accessibility(settings.get_value("settings", "reduced_motion", false), settings.get_value("settings", "reduced_flashing", false))
	if fx.reduced_motion:
		rack_cam.dolly_duration_sec = .01
	if MenuSession.start_overlay == "map_editor":
		overlays.map_editor.toggle()
		MenuSession.start_overlay = ""


func _refresh_coach() -> void:
	if coach == null:
		return
	var current := ""
	var current_id := ""
	for item: Dictionary in objectives.get_all():
		if not item.completed:
			current = item.label
			current_id = item.id
			break
	coach.visible = not lift.busy and not current.is_empty()
	coach.set_objective(current)
	if terminal.visible:
		terminal.anchor_bottom = .746 if coach.visible else .971
	_goal = ""
	var use := InputLayer.shortcut("interact")
	var hint := "Walk to the highlighted equipment and press %s to open it." % use
	for row: Dictionary in _mission.get("objectives", []):
		if row.id != current_id:
			continue
		_goal = str(row.get("target", ""))
		match row.get("panel", ""):
			"security":
				hint = "%s   Security    ·    Tab   Directory / Events    ·    L   Lock selected account" % InputLayer.shortcut("security")
			"siem":
				hint = "%s   SIEM    ·    Check the endpoint reports and isolate the affected host." % InputLayer.shortcut("siem")
			_:
				if _goal.is_empty():
					hint = str(_mission.get("briefing", "")).strip_edges().left(195)
		break
	if store.has_entity("device", "desk-pc") and store.has_entity("port", "J1"):
		var desk := store.get_fields("port", "desk-pc:eth0")
		if desk.get("cable_id") == null:
			_goal = "desk-pc"
			hint = "Walk to TERM / desk-pc. Press %s and plug the desk lead into eth0." % use
		elif store.get_fields("port", "J1").get("cable_id") == null:
			_goal = "J1"
			hint = "Take the other end to JACK / J1. Press %s and plug it in." % use
		elif store.get_fields("port", "SW1:Gi0/1").get("vlan") != 20:
			_goal = "SW1"
			hint = "Open RACK / SW1 and use the suggested commands to assign staff VLAN 20."
	if current.is_empty():
		_goal = ""
	elif _mission.has("operation"):
		var op: Dictionary = _mission.operation
		_goal = str(op.target)
		var room := str(store.get_fields("device", _goal).get("room_id", ""))
		var dest := store.get_fields("room", room)
		var level := int(dest.get("floor", 0))
		hint = str(op.hint)
		if _room_id == "closet":
			hint = "Return through the office door to reach the tower."
		elif _floor and level != _floor.level:
			_goal = store.get_fields("room", _room_id).get("lift", {}).get("id", "")
			hint = "Take the lift to %s  /  %s. Open %s." % [LiftPanel.deck(level), dest.get("name", room), op.target]
		elif not terminal.visible:
			hint = "%s   Open %s    ·    %s   %s" % [use, op.target, InputLayer.shortcut("gadget_wheel"), "Dispatch" if _mission.role == "Blue" else "Field kit"]
		elif terminal.device_id != op.target:
			hint = "Next workstation   /   " + str(op.target)
	elif _floor and _floor.level != 0 and not world_loader.get_device_node(_goal):
		_goal = store.get_fields("room", _room_id).get("lift", {}).get("id", "")
		hint = "Take the lift to G  /  Office to resume this mission."
	world_loader.guide_to("" if lift.busy else _goal)
	_update_guide_direction()
	_help_text.text = hint
	var op_hint := str(_mission.get("operation", {}).get("command", ""))
	var suggest := terminal.visible and terminal.device_id == _goal and not op_hint.is_empty() and not terminal._input_line.secret
	coach.set_guidance_full(suggest or (terminal.visible and _guided_vlan()))
	if not terminal.visible:
		coach.clear_suggestion()
	elif suggest:
		coach.set_suggestion(op_hint)
		terminal.set_ghost_suggestion(op_hint)
	elif _guided_vlan():
		_suggest_command(terminal.prompt_text)
	else:
		coach.clear_suggestion()
		terminal.clear_ghost_suggestion()


func _update_guide_direction() -> void:
	var goal: Node3D = world_loader.lifts.get(_goal, world_loader.get_device_node(_goal))
	if goal:
		var offset := goal.position - player.position
		_minimap.set_objective_edge(Vector2(offset.x, offset.z))
	else:
		_minimap.clear_objective()


func _guided_vlan() -> bool:
	return _goal == "SW1" and terminal.device_id == "SW1" and store.has_entity("port", "J1") and store.has_entity("device", "desk-pc")


func _suggest_command(prompt: String) -> void:
	if not terminal.visible or not _guided_vlan() or terminal._input_line.secret:
		return
	if store.get_fields("port", "SW1:Gi0/1").get("vlan") == 20:
		terminal.clear_ghost_suggestion()
		coach.clear_suggestion()
		return
	var command := "enable"
	var vlans: Array = store.get_fields("device", terminal.device_id).get("vlans", [])
	if "(config-if)" in prompt:
		command = "switchport access vlan 20" if 20.0 in vlans or _guide_vlan_created else "exit"
	elif "(config-vlan)" in prompt:
		_guide_vlan_created = true
		command = "exit"
	elif "(config)" in prompt:
		command = "interface Gi0/1" if 20.0 in vlans or _guide_vlan_created else "vlan 20"
	elif prompt.ends_with("#"):
		command = "configure terminal"
	terminal.set_ghost_suggestion(command)
	coach.set_suggestion(command)


func _connect_signals() -> void:
	bridge.reconnect_enabled = false
	bridge.message_received.connect(_on_bridge_message)
	bridge.disconnected.connect(func(_code: int, reason: String) -> void:
		if not _finished:
			_connection_failed("Mission disconnected. " + reason)
	)
	store.snapshot_applied.connect(_on_snapshot_applied)
	store.entity_updated.connect(_on_entity_updated)
	store.entity_removed.connect(func(kind: String, _id: String) -> void:
		if kind in ["cable", "port"]:
			_network_dirty = true
	)
	store.diff_applied.connect(func(_seq: int, _changed: int, _removed: int) -> void:
		if _network_dirty:
			_sync_network()
	)
	events.terminal_output.connect(terminal.on_terminal_output)
	events.terminal_output.connect(func(id: String, _out: String, prompt: String, closed: bool) -> void:
		if terminal.device_id == id and not closed:
			_suggest_command(prompt)
	)
	terminal.closed.connect(_close_station)
	events.bridge_event.connect(_on_sim_event)
	plug_seq.sfx_requested.connect(func(cue: String) -> void: audio.play(cue))
	interaction.prompt_changed.connect(func(prompt: Dictionary) -> void:
		world_loader.focus_target(str(prompt.get("id", "")))
		_show_interaction_key()
	)
	input_layer.device_kind_changed.connect(func(_kind: int) -> void: _show_interaction_key())
	input_layer.action_rebound.connect(func(_action: StringName) -> void: _show_interaction_key())
	overlays.map_editor.exported.connect(func(data: String) -> void:
		var path := "user://layout-%d.yaml" % Time.get_ticks_msec()
		var out := FileAccess.open(path, FileAccess.WRITE)
		if out:
			out.store_string(data)
			overlays.map_editor.set_status("Layout exported to " + ProjectSettings.globalize_path(path))
		else:
			overlays.map_editor.set_status("Could not write layout")
	)
	overlays.board.kit_requested.connect(func(kit: String) -> void:
		_send_action({"type":"game_action", "operation":"select_kit", "target_id":kit})
	)
	overlays.security.lock_requested.connect(func(account: String, domain: String) -> void:
		_send_action({"type":"game_action", "operation":"lock_account", "target_id":account, "domain":domain})
	)
	overlays.siem.isolate_requested.connect(func(host: String) -> void:
		_send_action({"type":"game_action", "operation":"isolate_host", "target_id":host})
	)
	overlays.siem.jump_to_source.connect(func(id: String) -> void:
		if world_loader.get_device_node(id):
			overlays.close_all()
			_goal = id
			world_loader.guide_to(id)
			_update_guide_direction()
		elif _mission.has("operation"):
			overlays.close_all()
			var dest := store.get_fields("device", id)
			var room := store.get_fields("room", str(dest.get("room_id", "")))
			_notify("Station / " + id, str(room.get("name", "Unknown floor")))
		else:
			overlays.close_all()
			overlays.security.set_visible_ui(true)
	)
	overlays.gadgets.gadget_selected.connect(_use_gadget)
	overlays.inventory.item_used.connect(func(id: String) -> void:
		if store.has_entity("cable", id):
			if store.get_fields("cable", id).get("endpoints", []).size() < 2:
				held_lead = id
				overlays.close_all()
				_notify("Lead selected", id)
			else:
				_notify("Lead connected", "Unplug one end to carry " + id, &"warn")
		else:
			var automatic := false
			for item: Dictionary in store.get_fields("actor", "player").get("inventory", []):
				if item.id == id and item.kind in ["Badge", "BlankCard"]:
					automatic = true
			if automatic:
				overlays.close_all()
				_notify("Inventory", id + " is used automatically when required.")
			else:
				_use_gadget(id)
	)


func _show_interaction_key() -> void:
	var prompt := interaction.get_prompt()
	if not prompt.is_empty():
		prompt_label.text = "[ %s ]    %s" % [input_layer.glyph_for_action(&"interact"), prompt.label]


func _use_gadget(id: String) -> void:
	overlays.close_all()
	_send_action({"type":"game_action", "operation":"use_gadget", "target_id":id})


func _notify(title: String, body: String, token: StringName = &"ok") -> void:
	var panel := toasts.push_alert(title, body, token)
	var expiry := panel.create_tween()
	expiry.tween_interval(3.2)
	expiry.tween_property(panel, "modulate:a", 0.0, .15)
	expiry.tween_callback(func() -> void: toasts.dismiss_at(panel.get_index()))


func _on_sim_event(event_name: String, fields: Dictionary, _seq: int) -> void:
	match event_name:
		"TerminalHelp", "TerminalCompletion":
			if fields.get("device_id") == terminal.device_id:
				if event_name == "TerminalHelp":
					terminal.on_help_response(fields.get("lines", []))
				else:
					terminal.on_completion_response(fields.get("candidates", []), fields.get("prefix"))
		"ActionFeedback":
			if lift.busy:
				audio.play("lift_travel")
				return
			if _saving_exit and fields.get("message") == "Saved auto":
				_leave_scene.call_deferred()
				return
			if overlays.sandbox.is_open():
				overlays.sandbox.set_status(str(fields.message))
			_notify("Action confirmed", str(fields.message))
			_log_event("Action confirmed", str(fields.message))
			audio.play("ui_click")
		"CommandRejected":
			if lift.busy:
				ride.abort()
			if _saving_exit:
				_saving_exit = false
				_sandbox_dir = ""
			if overlays.sandbox.is_open():
				overlays.sandbox.set_status(str(fields.message))
			_notify("Action unavailable", str(fields.get("message", "")), &"warn")
			audio.play("badge_beep_denied")
			bench.cancel_patch()
			bench.refresh()
		"LinkStateChanged":
			var endpoint: Dictionary = fields.get("port", {})
			var desc := "%s  /  %s" % [endpoint.get("owner_id", ""), endpoint.get("port_id", "")]
			var up := bool(fields.get("link_up", false))
			audio.play("link_up" if up else "link_down", -17)
			_log_event("Link up" if up else "Link down", desc)
			if not up:
				_notify("Link down", desc, &"warn")
		"FootstepEmitted":
			if fields.get("source_id") == "player":
				audio.footstep(str(fields.get("surface", "carpet")), str(fields.get("mode", "walk")))
		"CablePlugged", "CableUnplugged":
			var id := str(fields.get("cable_id", ""))
			var port: Dictionary = fields.get("port", {})
			var socket := str(port.get("owner_id", ""))
			if port.get("port_id") != null:
				socket += "/" + str(port.port_id)
			_patch_pose = .52
			if event_name == "CablePlugged":
				plug_seq.trigger(id, socket)
				_notify("Lead connected", id + " → " + socket)
			else:
				held_lead = id
				audio.play("rj45_click_out")
				_notify("Lead released", id + " · " + socket)
		"DoorAccessed":
			var granted := bool(fields.get("granted", false))
			world_loader.door_feedback(str(fields.get("door_id","")),granted)
			_notify("Access granted" if granted else "Access denied", str(fields.get("door_id", "")), &"ok" if granted else &"warn")
			audio.play("badge_beep_ok" if granted else "badge_beep_denied")
			if granted:
				audio.play("door_open", -15)
				get_tree().create_timer(1.29).timeout.connect(audio.play.bind("door_close", -16))
		"DetectionLevelChanged":
			if fields.get("tier") == "lockdown":
				audio.play("alarm_security", -15)
		"AlertRaised":
			audio.play("siem_alert", -14)
			_notify("Alert", str(fields.get("trigger", "Suspicious activity")), &"warn")
	if event_name in ["AlertRaised", "CablePlugged", "CableUnplugged", "DoorAccessed", "DetectionLevelChanged"]:
		_log_event(event_name, str(fields.get("cable_id", fields.get("door_id", fields.get("trigger", "")))))
	fx.handle_event(event_name, fields)


func _log_event(label: String, detail: String) -> void:
	_events_log.append({"id": "e%d" % _events_log.size(), "name": label, "label": label,
		"detail": detail, "t": (Time.get_ticks_msec() - _started_msec) / 1000.0})


func _connection_failed(reason: String) -> void:
	ride.abort()
	if lift.visible:
		lift.finish()
	if _failed or _finished or _finishing:
		return
	_failed = true
	_connecting = false
	_close_station()
	prompt_label.hide()
	_connection_status.show()
	_connection_status.text = reason + "    ·    %s   Return to menu" % InputLayer.shortcut("terminal_close")
	audio.play("badge_beep_denied")


func _process(delta: float) -> void:
	if _finished or _finishing or _saving_exit:
		return
	if _debug_overlay.visible:
		_debug_overlay.set_frame_time_ms(delta * 1000)
	if sidecar.pid > 0 and not sidecar.is_running() and not _failed:
		_connection_failed("The simulation stopped. Check the mission files and try again.")
	if _connecting and (Time.get_ticks_msec() - _started_msec) > _connection_timeout_msec:
		_connection_failed("The simulation did not respond. Restart the mission or check the installation.")
	if lift.busy:
		ride.step(delta, model)
		return
	# Printable remaps must never swallow text while typing in the console.
	var editing := terminal.visible and get_viewport().gui_get_focus_owner() is LineEdit
	var close_pressed := Input.is_action_just_pressed(&"terminal_close")
	if editing and not _close_in_console:
		close_pressed = Input.is_action_just_pressed(&"ui_cancel") or (close_pressed and input_layer.active_device == InputLayer.DeviceKind.GAMEPAD)
	if close_pressed:
		if lift.visible:
			lift.cancel()
			return
		if terminal.visible and terminal._find.visible:
			terminal.toggle_find()
			return
		if terminal.visible or bench.visible:
			_close_station()
		elif overlays.any_open():
			overlays.close_all()
		else:
			return_to_menu()
		return
	if _failed or _connecting:
		return
	_move_player(delta)
	if _camera != null:
		rack_cam.step(_camera, delta)
		var world_mode := rack_cam.mode == RackViewCamera.Mode.WORLD
		_camera.set_process(world_mode)
		_camera.set_process_unhandled_input(world_mode and not bench.visible and not overlays.any_open() and not lift.visible)
		if world_mode and (player.position != _previous_pos):
			_camera.follow_to(Vector2(player.position.x, player.position.z))

	var movement := player.position - _previous_pos
	_previous_pos = player.position
	var travel := Vector2(movement.x, movement.z)
	if travel.length_squared() > .000001:
		player.face_direction(travel.normalized(), delta)
		_minimap.set_player(_map_position(player.position))
		_update_guide_direction()
	_patch_pose = maxf(0, _patch_pose - delta)
	var action := "patch" if _patch_pose > 0 else ("typing" if terminal.visible else ("carry" if not held_lead.is_empty() else ""))
	model.pose(travel.length(), delta, player.movement_mode, action)
	var carrying := not held_lead.is_empty()
	if carrying and not hand_lead.visible:
		hand_lead.reset(model.hand.global_position)
	hand_lead.visible = carrying
	if carrying:
		hand_lead.pin_start = model.hand.global_position
		var ends: Array = store.get_fields("cable", held_lead).get("endpoints", [])
		hand_lead.end_pinned = false
		hand_lead.rope_length = 1.6
		if ends.size() == 1:
			var port_id := str(ends[0].owner_id)
			if ends[0].get("port_id") != null:
				port_id += ":" + str(ends[0].port_id)
			if _port_positions.has(port_id):
				hand_lead.end_pinned = true
				hand_lead.pin_end = _port_positions[port_id]
				hand_lead.rope_length = maxf(1.6, hand_lead.pin_start.distance_to(hand_lead.pin_end) + .25)
		hand_lead.step(delta)
		hand_lead.draw_lead()

	var focus := interaction.update_focus(player.position)
	var modal := lift.visible or bench.visible or terminal.visible or overlays.any_open()
	_minimap.visible = not modal and store.last_seq >= 0
	_toolbar.visible = not lift.visible and not bench.visible and not terminal.visible
	$HUD/ObjectivesPanel.visible = not bench.visible and not _last_rows.is_empty()
	prompt_label.visible = not modal and not focus.is_empty()
	if not lift.visible and Input.is_action_just_pressed(&"toggle_terminal") and not overlays.any_open() and (not editing or _toggle_in_console):
		if bench.visible:
			_close_station()
		elif not focus.is_empty():
			_activate_interaction(focus.id)
		return
	if not modal and Input.is_action_just_pressed(&"interact") and not focus.is_empty():
		_activate_interaction(focus.id)


func _move_player(delta: float) -> void:
	if bench.visible or terminal.visible or overlays.any_open() or player.in_transit or lift.visible:
		return
	var move := input_layer.movement_vector()
	var mode := input_layer.movement_mode()
	if store.last_seq >= 0:
		player.drive(move, mode, delta)
	elif not auto_start_sidecar:
		player.movement_mode = mode
		var speed := local_move_speed * (1.5 if mode == "run" else (.5 if mode == "sneak" else 1.0))
		player.position = player.clamp_walkable(player.position + Vector3(move.x,0,move.y) * speed * delta)


func _send_action(action: Dictionary) -> void:
	var command := {"type": "command", "schema_version": 1, "seq": player.next_seq, "action": action}
	player.next_seq += 1
	if bridge.send_message(command) != OK:
		if lift.busy:
			ride.abort()
		_notify("Simulation unavailable", "The action could not be sent.", &"warn")
		bench.refresh()


func _enter_lift(destination: String) -> void:
	var info: Dictionary = store.get_fields("room", _room_id).lift
	var car: Node3D = world_loader.lifts[info.id]
	var level := int(store.get_fields("room", destination).floor)
	ride.begin(car, player, _camera, _floor.level, level, destination, not fx.reduced_motion, info)
	_set_cabin_view(true)


func _set_cabin_view(active: bool) -> void:
	for marker in world_loader.find_children("Marker", "Label3D", true, false):
		marker.visible = not active
	for item: Control in [prompt_label, _toolbar, _minimap, coach, $HUD/ObjectivesPanel]:
		if active:
			item.hide()
	if active:
		hand_lead.hide()
		world_loader.guide_to("")


func _leave_lift() -> void:
	_previous_pos = player.position
	_minimap.set_player(_map_position(player.position))
	_update_guide_direction()
	lift.finish()
	_set_cabin_view(false)
	_refresh_coach()


func _activate_interaction(id: String) -> void:
	if world_loader.lifts.has(id):
		world_loader.lifts[id].set_open(true)
		audio.play("ui_click")
		lift.open(store.get_fields("room", _room_id).lift.stops, _room_id, store)
		return
	if store.has_entity("door", id):
		_send_action({"type":"interact", "target_id":id})
		return
	var node := world_loader.get_device_node(id)
	if node == null:
		return
	player.face_direction(Vector2(node.position.x-player.position.x, node.position.z-player.position.z))
	audio.play("ui_click")
	bench.open_at(id, store, held_lead)
	station.present(id,node.get_meta("device_kind"),palette,bench,coach,terminal)
	station.sync_ports(store,_port_positions,node.position,_vlans,_active_leads)
	if store.has_entity("device", id):
		var kind: String = node.get_meta("device_kind")
		if kind in ["switch", "router", "firewall"] and _camera != null:
			audio.set_at_rack(true)
			_camera.set_process(false)
			rack_cam.enter_rack_view(_camera, node.position+Vector3(0,1.0,4.0), node.position+Vector3(0,.02,0))
		terminal.open_device(id, id + ">")
		_send_action({"type":"open_device", "device_id":id})
		_sync_terminal()
	else:
		var first := bench._ports.get_child(0) as Button
		if first != null:
			first.grab_focus()
	_refresh_coach()


func _close_station() -> void:
	station.hide()
	audio.set_at_rack(false)
	coach.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	coach.offset_left = -420.
	coach.offset_top = -218.
	coach.offset_right = -24.
	coach.offset_bottom = -32.
	terminal.hide()
	bench.hide()
	if _camera != null and rack_cam.mode != RackViewCamera.Mode.WORLD:
		rack_cam.exit_rack_view(_camera)
	_refresh_coach()


func _sync_terminal() -> void:
	if not terminal.visible:
		return
	var ports: Array[Dictionary] = []
	var topology: Array[Dictionary] = [{"id": terminal.device_id, "type": store.get_fields("device", terminal.device_id).get("device_kind", "")}]
	for entry: Dictionary in _floor.entities_of_kind("port"):
		var f: Dictionary = entry.fields
		if f.owner_id == terminal.device_id:
			ports.append({"name": str(f.port_id), "state": "up" if f.get("link_up", false) else "down",
				"vlan": str(int(f.vlan)) if f.get("vlan") is float else str(f.get("vlan", "—"))})
			if f.get("cable_id") != null:
				for end: Dictionary in store.get_fields("cable", f.cable_id).get("endpoints", []):
					if end.owner_id != f.owner_id:
						topology.append({"id": "%s → %s" % [f.port_id, end.owner_id], "type": f.cable_id})
	terminal.set_ports(ports)
	terminal.set_topology(topology)


func _show_demo(show_room: bool) -> void:
	for section in ["Floor", "Walls", "DoorFrame", "Props", "Cables"]:
		get_node(section).visible = show_room


func _on_bridge_message(msg: Dictionary) -> void:
	if not store.apply_message(msg):
		events.dispatch_message(msg)


func _on_snapshot_applied(_seq: int) -> void:
	_connecting = false
	_failed = false
	_show_demo(false)
	_connection_status.hide()
	if MenuSession.mode == "sandbox":
		top_bar.timer_label.text = "SANDBOX"
	_guide_vlan_created = false
	_floor = null
	_room_id = ""
	_apply_player(store.get_fields("actor", "player"))
	player.show()
	_sync_network()
	_apply_mission(store.get_fields("mission", "current"))
	_capture_counts.clear()
	_sync_telemetry(store.get_fields("telemetry", "current"),true)
	overlays.cctv.set_cameras(store.entities_of_kind("camera"))
	for camera: Dictionary in store.entities_of_kind("camera"):
		overlays.cctv.set_status(camera.id, camera.fields.state)


func _sync_telemetry(data: Dictionary, initial := false) -> void:
	for packet: Dictionary in data.get("packets", []):
		var stream: String = packet.get("stream_id","")
		var sequence := int(packet.get("capture_index",0))
		if sequence <= _capture_counts.get(stream,0):
			continue
		_capture_counts[stream] = sequence
		if initial:
			continue
		for lead: Dictionary in packet.get("path",[]):
			var ends: Array = store.get_fields("cable",lead.id).get("endpoints",[])
			wiring.signal_on_lead(lead.id,lead.forward,ends)
			station.signal_frame(lead.id,lead.forward,packet.get("protocol","Ethernet"))
	overlays.security.set_accounts(data.get("accounts", []))
	overlays.security.set_ad_events(data.get("events", []))
	overlays.packets.set_packets(data.get("packets", []))
	overlays.siem.set_events(_mission.get("operation", {}).get("reports", data.get("alerts", [])))


func _show_floor(number: int) -> void:
	var arriving := _floor != null
	_floor = FloorView.new(store, number)
	if _key_light and world_loader.detailed:
		# A single orthographic shadow map fits the cutaway at all camera zooms.
		_key_light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		_key_light.directional_shadow_max_distance = 110.
		_key_light.shadow_normal_bias = .55
		_key_light.shadow_bias = .025
		_key_light.shadow_opacity = .72
		_key_light.light_angular_distance = .32
		var environment: Environment = $WorldEnvironment.environment
		environment.ssao_enabled = true
		environment.ssao_radius = .79
		environment.ssao_intensity = 1.74
		environment.ssao_power = 1.35
		environment.ssao_detail = .61
		environment.ambient_light_energy = .19
		_key_light.light_color = palette.get_color(&"text" if number > 0 else &"fog", &"Palette")
		_key_light.light_energy = 1.0 if number < 0 else 1.27
	audio.set_level(number)
	world_loader.load_snapshot(_floor.snapshot(), number, _floor.bounds)
	_setup_map()
	overlays.map_editor.switch_floor(_floor, arriving)
	_previous_pos = player.position
	if _camera:
		_camera.frame_floor(_floor.bounds, number, not Hardware.low_motion(), world_loader.detailed)
		_camera.snap_to(Vector2(player.position.x, player.position.z))
	if arriving:
		_network_dirty = true
		hand_lead.reset(model.hand.global_position)
		if lift.busy:
			var info: Dictionary = store.get_fields("room", _room_id).lift
			ride.arrive(world_loader.lifts[info.id])
			_set_cabin_view(true)


func _apply_player(fields: Dictionary) -> void:
	var visual := player.position
	player.apply_server_state(fields)
	if lift.busy and fields.get("room_id") == _room_id:
		player.position = visual
	var items: Array = fields.get("inventory", [])
	if items != overlays.inventory._items:
		overlays.inventory.set_items(items)
		overlays.gadgets.set_gadgets(items.filter(func(i: Dictionary) -> bool: return i.kind not in ["cable", "Badge", "BlankCard"]))
	var room := str(fields.get("room_id", ""))
	if room != _room_id or _room_id == "":
		_room_id = room
		var r := store.get_fields("room", room)
		var level := int(r.get("floor", 0))
		if _floor == null or _floor.level != level:
			_show_floor(level)
		elif _camera:
			_camera.follow_to(Vector2(player.position.x, player.position.z))
		_previous_pos = player.position
		_minimap.set_player(_map_position(player.position))
		_update_guide_direction()
		var location := str(r.get("name", room))
		if not world_loader.lifts.is_empty():
			location = "%s   /   %s" % [LiftPanel.deck(level), location]
		top_bar.set_location(location, level, level != 0 and world_loader.lifts.is_empty())
		player.configure_grid(r.get("bounds", []), r.get("obstacles", []))
		interaction.clear()
		if r.has("lift"):
			var id: String = r.lift.id
			interaction.register_target(id, world_loader.lifts[id].position, "Call lift   /   Select floor", 1.64)
		for device: Node3D in world_loader.get_node("Devices").get_children():
			if device.get_meta("room_id", "") == room:
				var id := str(device.name)
				var verb := "Patch " if device.get_meta("device_kind") == "wall_jack" else "Open "
				interaction.register_target(id, device.position, verb + id, 2.45)
		for door: Dictionary in _floor.entities_of_kind("door"):
			if room in [door.fields.room_a_id, door.fields.room_b_id]:
				interaction.register_target(door.id, world_loader.get_door_node(door.id).position, "Use " + str(door.id), 2.45)


func _on_entity_updated(kind: String, id: String, fields: Dictionary) -> void:
	if kind == "actor" and id == "player":
		_apply_player(fields)
	elif kind in ["port", "cable"]:
		_network_dirty = true
	elif kind == "telemetry":
		_sync_telemetry(fields)
	elif kind == "actor" and _floor.includes(kind, id, fields):
		world_loader.update_person(id, fields)
	elif kind == "camera":
		if _floor.includes(kind, id, fields):
			world_loader.update_camera(id, fields)
		overlays.cctv.update_view(id, fields)
		if overlays.cctv._status.get(id) != fields.state:
			overlays.cctv.set_status(id, fields.state)
	elif kind == "mission":
		_apply_mission(fields)


func _map_position(point: Vector3) -> Vector2:
	return (Vector2(point.x, point.z) - _map_origin) * _map_scale + Vector2(6,6)


func _setup_map() -> void:
	var area := Rect2()
	var rooms: Array[Dictionary] = []
	for entry: Dictionary in _floor.entities_of_kind("room"):
		var b: Array = entry.fields.get("bounds", [])
		if b.size() != 4:
			continue
		var rect := Rect2(b[0], b[1], b[2], b[3])
		area = area.merge(rect) if area.has_area() else rect
		rooms.append({"id":entry.id,"rect":rect})
	if area.has_area():
		_map_origin = area.position
		_map_scale = minf(224.0/area.size.x, 116.0/area.size.y)
		for room in rooms:
			room.rect = Rect2((room.rect.position-_map_origin)*_map_scale + Vector2(6,6), room.rect.size*_map_scale)
	if _mission.get("operation", {}).get("track") == "Phantom":
		rooms = rooms.filter(func(r: Dictionary) -> bool: return r.id in _mission.operation.visited)
	_minimap.set_rooms(rooms)


func _sync_network() -> void:
	_network_dirty = false
	var positions := {}
	var vlans := {}
	var live_devices := {}
	var active_leads := {}
	var indices := {}
	for entry: Dictionary in _floor.entities_of_kind("port"):
		var f: Dictionary = entry.fields
		var device := world_loader.get_device_node(str(f.owner_id))
		if device:
			var offset := Vector3(-.42,.47,.28)
			var kind: String = device.get_meta("device_kind")
			if kind == "wall_jack":
				offset = Vector3(0,1.10,.18)
			elif kind in ["switch","router","firewall"]:
				var n := int(indices.get(f.owner_id, 0))
				indices[f.owner_id] = n+1
				offset = Hardware.socket(n)
			positions[entry.id] = device.position + offset
			if f.get("link_up", false):
				live_devices[f.owner_id] = true
				if f.get("cable_id") != null:
					active_leads[f.cable_id] = true
		elif f.has("position"):
			var index := int(indices.get(f.owner_id,0))
			indices[f.owner_id] = index+1
			positions[entry.id] = Vector3(float(f.position[0]),0,float(f.position[1]))+Hardware.socket(index,true)
		if f.get("cable_id") != null and f.get("vlan") != null and str(f.vlan) != "trunk":
			vlans[f.cable_id] = int(f.vlan)
	var cables := _floor.entities_of_kind("cable")
	for cable: Dictionary in cables:
		if cable.fields.has("vlan"):
			vlans[cable.id] = cable.fields.vlan
	_port_positions = positions
	_vlans = vlans
	_active_leads = active_leads
	if station.visible:
		var device := world_loader.get_device_node(bench.target)
		if device:
			station.sync_ports(store,positions,device.position,vlans,active_leads)
	wiring.reduced_motion = fx.reduced_motion or fx.reduced_flashing
	wiring.sync_from_entities(cables, positions, vlans, active_leads)
	wiring.rear_runs(_floor.entities_of_kind("port"), positions, vlans, active_leads)
	var dots: Array[Dictionary] = []
	for node: Node3D in world_loader.get_node("Devices").get_children():
		var op: Dictionary = _mission.get("operation", {})
		if op.get("track") != "Phantom" or node.get_meta("room_id", "") in op.visited:
			var state := "up" if live_devices.has(str(node.name)) else "unknown"
			if str(node.name) in op.get("offline", []):
				state = "down"
			dots.append({"pos":_map_position(node.position), "state":state})
		var lamp := node.get_node_or_null("StatusBar") as MeshInstance3D
		if lamp == null:
			lamp = node.get_node_or_null("Led") as MeshInstance3D
		if lamp:
			var up: bool = live_devices.has(str(node.name)) or store.get_fields("port", str(node.name)).get("cable_id") != null
			var mat := lamp.material_override as StandardMaterial3D
			mat.emission = palette.get_color(&"ok" if up else &"blue_team", &"Palette")
			if str(node.name) in op.get("offline", []):
				mat.emission = palette.get_color(&"alarm", &"Palette")
			mat.albedo_color = mat.emission
	for car: Node3D in world_loader.lifts.values():
		dots.append({"pos":_map_position(car.position), "state":"lift"})
	_minimap.set_devices(dots)
	if held_lead.is_empty() or store.get_fields("cable", held_lead).get("endpoints", []).size() >= 2:
		held_lead = ""
		for cable: Dictionary in cables:
			if cable.fields.endpoints.size() < 2:
				held_lead = str(cable.id)
				break
	bench.refresh()
	_sync_terminal()
	_refresh_coach()


func _apply_operation(fields: Dictionary, previous: Dictionary) -> void:
	var op: Dictionary = fields.operation
	var blue: bool = fields.role == "Blue"
	terminal.team_console = str(op.track)
	overlays.board.apply_mission(fields)
	top_bar.show_operation(fields, palette)
	audio.operation_music(op.track, mini(3, op.offline.size() if blue else int(fields.detection / 25.)))
	if previous.is_empty():
		_minimap.accent = &"blue_team" if blue else &"red_team"
		_notify(str(op.track), "Protect service uptime  /  soc help" if blue else "Collect and extract  /  op help")
		audio.play("badge_beep_ok" if blue else "lift_bell", -16)
	if previous.get("visited") != op.visited or previous.get("offline") != op.get("offline"):
		_setup_map()
		_sync_network()
	if not blue:
		world_loader.show_signal_tiles(op.tiles)
		if not op.tiles.is_empty() and previous.get("tiles") != op.tiles:
			_notify("Signal tiles", "Striped squares add suspicion.", &"warn")
	if blue and previous.get("reports") != op.reports:
		overlays.siem.set_events(op.reports)
	if not previous.is_empty() and previous.get("level") != op.get("level"):
		_notify("Suspicion   /   " + str(op.level), "%d%%    ·    Limit %d%%" % [fields.detection, op.heat_limit], &"warn")
		audio.play("alarm_security" if fields.detection >= 75 else "siem_alert", -17)
	if _key_light:
		var tint := palette.get_color(&"text" if _floor.level > 0 else &"fog", &"Palette")
		var urgency := (1.0 - float(op.uptime) / 100.0) if blue else float(fields.detection) / 100.0
		_key_light.light_color = tint.lerp(palette.get_color(&"alarm", &"Palette"), urgency * .32)
	if previous.get("log") != op.log:
		for line: String in op.log:
			if line not in previous.get("log", []):
				_log_event(str(op.track), line)
				if "Signal tile" in line:
					audio.play("badge_beep_denied", -14)
					_notify("Signal tile", line, &"warn")
				if "Outage" in line:
					_notify("Service interruption", line, &"alarm")
					audio.play("siem_alert")
	if previous.get("hint") != op.hint or previous.get("target") != op.target:
		_refresh_coach()


func _apply_mission(fields: Dictionary) -> void:
	if fields.is_empty():
		return
	var previous_op: Dictionary = _mission.get("operation", {})
	var first := _mission.is_empty()
	_mission = fields
	if first:
		overlays.team_role = str(fields.role)
		overlays.in_operation = fields.has("operation")
		_toolbar.configure_team(str(fields.role), overlays.in_operation)
	top_bar.set_time_seconds(float(fields.seconds_left))
	top_bar.set_detection(float(fields.detection)/100.0, str(fields.tier), palette)
	top_bar.set_role(str(fields.role), palette)
	if fields.has("operation"):
		_apply_operation(fields, previous_op)
	var rows: Array[Dictionary] = []
	rows.assign(fields.objectives)
	if rows != _last_rows:
		for row: Dictionary in rows:
			var previous := objectives.get_objective(str(row.id))
			if not previous.is_empty() and not previous.completed and row.completed:
				audio.play("objective_complete")
				_notify("Objective complete", str(row.id))
				_log_event("Objective complete", str(row.id))
		objectives.set_objectives(rows)
		_last_rows = rows.duplicate(true)
		_objective_title.text = "MISSION OBJECTIVES     %d / %d" % [objectives.completed_count(), rows.size()]
		$HUD/ObjectivesPanel.show()
		_refresh_coach()
	if fields.outcome != "Running" and not _finished and not _finishing:
		_finishing = true
		_close_station()
		overlays.close_all()
		_notify("Mission complete" if fields.outcome == "Won" else "Mission ended", str(fields.outcome))
		get_tree().create_timer(1.25).timeout.connect(finish_mission)


func _launch_or_connect() -> void:
	_started_msec = Time.get_ticks_msec()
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
	var runtime := _simulation_command(MenuSession.scenario_or_default())
	var executable: String = runtime[0]
	var args := runtime.slice(1)
	if OS.has_feature("template") and (not FileAccess.file_exists(executable) or not FileAccess.file_exists(args[-1])):
		_connection_failed("Game files are missing. Extract the entire PatchPanel archive and try again.")
		return
	tok = Crypto.new().generate_random_bytes(32).hex_encode()
	sidecar.log_line.connect(func(line: String) -> void:
		if line == "bridge:stdio":
			bridge.local_sidecar = sidecar
			bridge.state = BridgeClient.State.CONNECTED
			bridge.connected.emit()
		elif bridge.local_sidecar != null and line.begins_with("{"):
			var message: Variant = JSON.parse_string(line)
			if message is Dictionary:
				bridge.message_received.emit(message)
		elif line.begins_with("ws://127.0.0.1:"):
			bridge.connect_to_bridge(line, tok)
		else:
			push_warning(line)
	)
	args.append_array(PackedStringArray(["--role", MenuSession.role.capitalize()]))
	if MenuSession.mode == "sandbox":
		args.append("--sandbox")
		var preset := str(MenuSession.sandbox_options.get("scenario", "small_office"))
		if preset not in ["small_office", "perimeter", "datacenter"]:
			preset = "small_office"
		_sandbox_dir = ProjectSettings.globalize_path("user://sandbox/" + preset)
		args.append_array(PackedStringArray(["--save-dir", _sandbox_dir, "--preset", preset,
			"--slot", str(MenuSession.sandbox_options.get("slot", "auto"))]))
		if MenuSession.sandbox_options.get("detection_enabled", false):
			args.append("--exercise")
	if sidecar.start(executable, args, tok) < 0:
		_connection_failed("Could not start the simulation. Check the installation and file permissions.")


func _simulation_command(relative_path: String) -> PackedStringArray:
	if not OS.has_feature("template"):
		var scenario := ProjectSettings.globalize_path("res://../" + relative_path)
		return PackedStringArray([_find_python(), "-m", "patchpanel.bridge", scenario])

	# Always resolve the runtime and external YAML from the installed game, independent of cwd.
	var base := OS.get_executable_path().get_base_dir()
	if OS.get_name() == "macOS":
		var resources := base.get_base_dir().path_join("Resources")
		return PackedStringArray([resources.path_join("simulation/patchpanel-sidecar"), resources.path_join(relative_path)])
	var python := "python/python.exe" if OS.get_name() == "Windows" else "python/bin/python3.12"
	return PackedStringArray([base.path_join(python), "-I", "-B", "-X", "utf8",
		"-m", "patchpanel.bridge", base.path_join(relative_path)])


func _find_python() -> String:
	var venv := "res://../.venv/Scripts/python.exe" if OS.get_name() == "Windows" else "res://../.venv/bin/python"
	var venv_abs := ProjectSettings.globalize_path(venv)
	if FileAccess.file_exists(venv_abs):
		return venv_abs
	return "python" if OS.get_name() == "Windows" else "python3"


func _input(event: InputEvent) -> void:
	if overlays == null or lift == null or lift.visible or lift.busy or not event.is_pressed() or event.is_echo():
		return
	if event is InputEventKey and bench.visible and event.keycode >= KEY_1 and event.keycode <= KEY_9 and event.alt_pressed:
		bench.use_port(int(event.keycode) - KEY_1)
		get_viewport().set_input_as_handled()
		return
	if terminal.visible or bench.visible or _connecting or _failed or _finishing or _saving_exit:
		return
	# Match actions before Godot turns Tab, Space or arrow keys into GUI navigation.
	for action in InputLayer.PANELS:
		if event.is_action_pressed(action):
			if action == "sandbox" and _sandbox_dir.is_empty():
				_notify("Sandbox", "Save slots are available during sandbox sessions.", &"warn")
			else:
				overlays.toggle_panel(action)
			get_viewport().set_input_as_handled()
			return
	if event is InputEventKey and event.keycode == KEY_TAB and overlays.any_open():
		if _sandbox_input(KEY_TAB) or overlays.handle_context(KEY_TAB):
			get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo or overlays == null or lift.visible or lift.busy or bench.visible or terminal.visible:
		return
	if overlays.any_open() and not event.is_action("terminal_close"):
		if _sandbox_input(event.keycode) or overlays.handle_context(event.keycode):
			get_viewport().set_input_as_handled()
			return
	if event.keycode == KEY_F10:
		for action in InputLayer.KEYS:
			if event.is_action(action):
				return
	if _debug_overlay != null and _debug_overlay.handle_key_event(event):
		get_viewport().set_input_as_handled()


func _sandbox_input(key: Key) -> bool:
	if not overlays.sandbox.is_open():
		return false
	var slot: String = overlays.sandbox.get_slot()
	match key:
		KEY_TAB:
			overlays.sandbox.cycle_slot()
		KEY_S:
			_send_action({"type":"game_action", "operation":"save_sandbox", "target_id":slot})
		KEY_L:
			if not FileAccess.file_exists(_sandbox_dir.path_join(slot + ".json")):
				overlays.sandbox.set_status("Empty slot")
			else:
				MenuSession.sandbox_options["slot"] = slot
				get_tree().reload_current_scene.call_deferred()
		_:
			return false
	return true


## Leave the gameplay scene without recording a result.
func return_to_menu() -> void:
	if not _sandbox_dir.is_empty() and not _failed and not _connecting:
		_saving_exit = true
		_send_action({"type":"game_action", "operation":"save_sandbox", "target_id":"auto"})
		get_tree().create_timer(2.0).timeout.connect(_save_timeout)
		return
	_leave_scene()


func _save_timeout() -> void:
	if _saving_exit:
		_saving_exit = false
		_sandbox_dir = ""
		_notify("Save not confirmed", "Press %s again to leave without saving." % InputLayer.shortcut("terminal_close"), &"warn")


func _leave_scene() -> void:
	_finished = true
	sidecar.stop()
	MenuSession.reset()
	get_tree().change_scene_to_file(MenuSession.MENU_SCENE)


## All objectives done: persist progress, hand the result to the Debrief screen, go back to the menu.
func finish_mission() -> void:
	if _finished:
		return
	_finished = true
	var rows: Array = []
	for item: Dictionary in objectives.get_all():
		rows.append({"id": item.get("id", ""), "label": item.get("label", ""), "completed": bool(item.get("completed", false))})
	var done := objectives.completed_count()
	var total := maxi(objectives.total_count(), 1)
	var score := int(round(100.0 * done / total))
	var operation: Dictionary = _mission.get("operation", {})
	var breakdown: Dictionary = operation.get("score", {})
	if not breakdown.is_empty():
		score = 0
		for points: Variant in breakdown.values():
			score += int(points)
	var outcome := str(_mission.get("outcome", "Running"))
	var stealth := 1.0 - float(_mission.get("detection", 0)) / 100.0
	var saved := MenuSession.record_result(MenuSession.mission_id, score, roundi(stealth * 100), outcome == "Won", operation)
	var result := {"score": score, "saved": saved, "outcome": outcome, "objectives": rows, "stealth": stealth,
		"alert_fatigue": clampf(float(_mission.get("alert_fatigue", 0)) / 10.0, 0, 1),
		"events": _events_log.duplicate(true), "operation": operation}
	sidecar.stop()
	MenuSession.pending_debrief = result
	get_tree().change_scene_to_file(MenuSession.MENU_SCENE)
