class_name MainMenu
extends Control
## Root controller for the Patch Bay menu flow:
## Boot splash -> Patch Bay -> (Mission Map -> Briefing | Sandbox | Settings) -> Play -> Debrief.

const MenuSession := preload("res://menu/menu_session.gd")
const MenuFlow := preload("res://menu/menu_flow.gd")
const PatchBayMenu := preload("res://menu/patch_bay_menu.gd")
const MissionMap := preload("res://menu/mission_map.gd")
const BriefingTicket := preload("res://menu/briefing_ticket.gd")
const CodexModel := preload("res://coach/codex_model.gd")
const CodexUI := preload("res://coach/codex_ui.gd")
const SandboxSetup := preload("res://menu/sandbox_setup.gd")
const UiTheme := preload("res://ui/ui_theme.gd")

signal screen_changed(screen: String)
signal launch_requested(mode: String, mission_id: String)

@export var auto_launch: bool = true
@export var splash_enabled: bool = true

const Preview := preload("res://ui/device_preview.gd")
var _preview := Preview.new()
var _back := Button.new()
var flow: MenuFlow
var patch_bay: PatchBayMenu
var mission_map: MissionMap
var _mission_scroll := ScrollContainer.new()
var briefing: BriefingTicket
var _ticket_scroll := ScrollContainer.new()
var sandbox: SandboxSetup

var _palette: Theme
var _ui_theme: Theme
var _screen: String = "splash"
var _status: Label
var _gear: Button
var _codex: CodexUI
var _codex_model: CodexModel
var _settings_return: String = "patch_bay"


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var palette_node := get_node_or_null("/root/Palette")
	if palette_node != null:
		_palette = palette_node.theme
		_ui_theme = UiTheme.build_from_palette(_palette)
		var settings := ConfigFile.new()
		settings.load("user://patchbay_settings.cfg")
		UiTheme.apply_preferences(_ui_theme, settings)
		theme = _ui_theme
	_build()
	if DisplayServer.get_name() == "headless" and "--verify-package" in OS.get_cmdline_user_args():
		_verify_package.call_deferred()
		return
	var pending := MenuSession.take_pending_debrief()
	if not pending.is_empty():
		var node := mission_map.get_node_data(MenuSession.mission_id)
		mission_map.select_track(str(node.get("track", "Classics")))
		_show("debrief")
		flow.open_debrief(pending)
	elif splash_enabled:
		_show("splash")
		flow.start_boot()
	else:
		_show("patch_bay")


# Exercise the installed PCK, runtime, content and handshake without writing campaign progress.
func _verify_package() -> void:
	OS.set_environment("PATCHPANEL_SIDECAR", "1")
	var missions: Array = _load_campaign().nodes
	if missions.is_empty():
		get_tree().quit(1)
		return
	var scene := load(MenuSession.GAMEPLAY_SCENE) as PackedScene
	for preset: String in ["small_office", "perimeter", "datacenter"]:
		missions.append({"id": preset, "preset": preset})
	for entry: Dictionary in missions:
		if entry.has("preset"):
			MenuSession.begin_sandbox({"scenario": entry.preset})
		else:
			MenuSession.begin_mission("", entry.role.to_lower(), entry.scenario)
		var game = scene.instantiate()
		add_child(game)
		var deadline := Time.get_ticks_msec() + 12000
		while game.store.last_seq < 0 and not game._failed and Time.get_ticks_msec() < deadline:
			await get_tree().process_frame
		var ok: bool = game.store.last_seq >= 0 and not game._failed and not game._room_id.is_empty()
		if entry.has("role"):
			ok = ok and game._mission.get("role") == entry.role
		if not ok:
			push_error("Cannot load packaged scenario " + str(entry.id))
			get_tree().quit(1)
			return
		print("Loaded ", entry.id)
		game.queue_free()
		await get_tree().process_frame
	# Let the audio mixer release the final room loops before terminating.
	await get_tree().create_timer(.25).timeout
	print("PATCHPANEL_PACKAGE_OK ", missions.size())
	get_tree().quit()


func current_screen() -> String:
	return _screen


func _build() -> void:
	Preview.backdrop(self)
	_preview.name = "Showcase"
	_preview.anchor_left = .421
	_preview.anchor_right = .955
	_preview.anchor_top = .12
	_preview.anchor_bottom = .873
	add_child(_preview)
	_back.text = "‹   Main menu"
	_back.position = Vector2(48,12)
	_back.pressed.connect(func() -> void: _show("patch_bay"))
	add_child(_back)
	patch_bay = PatchBayMenu.new(_palette, _ui_theme)
	patch_bay.name = "PatchBay"
	add_child(patch_bay)

	mission_map = MissionMap.new(_palette, _ui_theme)
	mission_map.name = "MissionMap"
	_mission_scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_mission_scroll.offset_left = 48
	_mission_scroll.offset_right = -48
	_mission_scroll.offset_top = 64
	_mission_scroll.offset_bottom = -32
	_mission_scroll.follow_focus = true
	_mission_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(_mission_scroll)
	mission_map.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mission_map.select_track(_team_track())
	mission_map.apply_campaign_progress(_load_campaign())
	mission_map.track_selected.connect(func(track: String) -> void:
		if track != "Classics":
			patch_bay.set_role(&"red" if track == "Phantom" else &"blue")
		_mission_scroll.scroll_vertical = 0
	)
	_mission_scroll.add_child(mission_map)

	briefing = BriefingTicket.new(_palette, _ui_theme)
	briefing.name = "Briefing"
	_ticket_scroll.anchor_left = .07
	_ticket_scroll.anchor_right = .548
	_ticket_scroll.anchor_top = .095
	_ticket_scroll.anchor_bottom = .92
	_ticket_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_ticket_scroll.follow_focus = true
	briefing.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	briefing.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(_ticket_scroll)
	_ticket_scroll.add_child(briefing)

	sandbox = SandboxSetup.new(_palette, _ui_theme)
	sandbox.anchor_left = .08
	sandbox.anchor_right = .43
	sandbox.anchor_top = .29
	sandbox.anchor_bottom = .78
	sandbox.theme = _ui_theme
	add_child(sandbox)

	_status = Label.new()
	_status.name = "Status"
	_status.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	add_child(_status)

	_gear = Button.new()
	_gear.name = "SettingsGear"
	_gear.text = "⚙ Settings"
	_gear.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_gear.offset_left = -140.0
	_gear.offset_top = 12.0
	_gear.offset_right = -12.0
	_gear.pressed.connect(_open_settings)
	add_child(_gear)

	_codex_model = CodexModel.new()
	_codex_model.load_from_json_file("res://codex_pack.json")
	_codex = CodexUI.new(_palette, _ui_theme)
	_codex.name = "Codex"
	_codex.set_model(_codex_model)
	add_child(_codex)

	# Flow overlays (splash/settings/debrief) are added last so they draw on top.
	flow = MenuFlow.new(_palette, _ui_theme)
	flow.name = "Flow"
	# Full-rect overlay container: must not swallow clicks meant for the screens below.
	flow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(flow)

	flow.get_node("BootSplash").finished.connect(func() -> void: _show("patch_bay"))
	flow.get_node("Settings").closed.connect(func() -> void:
		if _screen == "settings":
			_show(_settings_return)
	)
	var debrief := flow.get_node("Debrief")
	debrief.closed.connect(func() -> void:
		if _screen == "debrief":
			_show("patch_bay")
	)
	debrief.map_pressed.connect(func() -> void:
		debrief.visible = false
		_show("mission_map")
	)
	debrief.next_pressed.connect(func() -> void:
		debrief.visible = false
		_continue_campaign(mission_map.track)
	)
	debrief.retry_pressed.connect(func() -> void:
		debrief.visible = false
		_open_briefing(MenuSession.mission_id)
	)

	patch_bay.entry_activated.connect(_on_entry_activated)
	mission_map.mission_selected.connect(_open_briefing)
	briefing.start_pressed.connect(_on_briefing_start)
	briefing.back_pressed.connect(func() -> void: _show("mission_map"))
	briefing.learn_first_pressed.connect(_on_learn_first)
	sandbox.start_pressed.connect(_on_sandbox_start)
	sandbox.back_pressed.connect(func() -> void: _show("patch_bay"))


func _on_entry_activated(entry_id: StringName) -> void:
	match entry_id:
		&"continue":
			_continue_campaign()
		&"missions":
			mission_map.select_track(_team_track())
			_mission_scroll.scroll_vertical = 0
			_show("mission_map")
		&"sandbox":
			sandbox.open()
			_show("sandbox")
		&"settings":
			_open_settings()
		&"editor":
			MenuSession.begin_sandbox({"scenario": "office"}, str(patch_bay.get_role()))
			MenuSession.start_overlay = "map_editor"
			_launch("sandbox", "")
		&"quit":
			if is_inside_tree():
				get_tree().quit()


func _open_settings() -> void:
	if _screen == "settings" or _screen == "splash":
		return
	_settings_return = _screen if _screen != "debrief" else "patch_bay"
	_show("settings")
	flow.get_node("Settings").operator_role = str(patch_bay.get_role())
	flow.open_settings()


func _on_learn_first() -> void:
	var node := mission_map.get_node_data(briefing.get_mission_id())
	for chip: Variant in node.get("concept_chips", []):
		var entry_id := str(chip).to_lower()
		if _codex_model.has_entry(entry_id):
			_codex_model.unlock(entry_id)
			if _codex.open_entry(entry_id):
				return
	_set_status("No codex entry for this mission yet.")


func _team_track() -> String:
	return "Phantom" if patch_bay.get_role() == &"red" else "Sentinel"


func _continue_campaign(track: String = "") -> void:
	if track.is_empty():
		track = _team_track()
	mission_map.select_track(track)
	var data := _load_campaign()
	for node: Dictionary in data.get("nodes", []):
		if node.get("standalone", false) or node.get("track", "Classics") != track:
			continue
		if bool(node.get("unlocked", false)) and not bool(node.get("completed", false)):
			_show("mission_map")
			_open_briefing(str(node["id"]))
			return
	_show("mission_map")


func _open_briefing(mission_id: String) -> void:
	var node := mission_map.get_node_data(mission_id)
	if node.is_empty():
		node = {"id": mission_id, "title": mission_id}
	MenuSession.mission_id = mission_id
	briefing.open_from_node(node)
	_show("briefing")


func _on_briefing_start() -> void:
	var id := briefing.get_mission_id()
	var data := mission_map.get_node_data(id)
	var scenario_rel := str(data.get("scenario", ""))
	var role := str(patch_bay.get_role())
	if not data.is_empty():
		if not data.get("unlocked", false):
			_set_status("Complete the previous mission first.")
			return
		if data.has("track") and data.track != _team_track():
			_show("mission_map")
			return
		# Classics retain their original roles. The start button names that role explicitly.
		role = str(data.role).to_lower()
	MenuSession.begin_mission(id, role, scenario_rel)
	_launch("mission", id)


func _on_sandbox_start(options: Dictionary) -> void:
	MenuSession.begin_sandbox(options, str(patch_bay.get_role()))
	_launch("sandbox", "")


func _launch(mode: String, mission_id: String) -> void:
	launch_requested.emit(mode, mission_id)
	if auto_launch and is_inside_tree():
		get_tree().change_scene_to_file(MenuSession.GAMEPLAY_SCENE)


func _show(screen: String) -> void:
	_screen = screen
	flow.get_node("BootSplash").visible = screen == "splash"
	if screen == "mission_map":
		mission_map.apply_campaign_progress(_load_campaign())
	_back.visible = screen == "mission_map"
	_preview.visible = screen in ["patch_bay","briefing","sandbox"]
	if _preview.visible:
		_preview.anchor_left = .421 if screen == "patch_bay" else .55
		_preview.inspect("workstation" if screen == "briefing" else "switch",_palette, screen != "briefing")
	patch_bay.visible = screen == "patch_bay"
	_mission_scroll.visible = screen == "mission_map"
	mission_map.visible = _mission_scroll.visible
	_ticket_scroll.visible = screen == "briefing"
	briefing.visible = _ticket_scroll.visible
	if screen == "briefing":
		_ticket_scroll.scroll_vertical = 0
	sandbox.visible = screen == "sandbox"
	if screen != "settings" and screen != "splash" and screen != "debrief":
		flow.get_node("Settings").visible = false
	_set_status("")
	if _gear != null:
		_gear.visible = screen in ["mission_map","briefing","sandbox"]
	screen_changed.emit(screen)


func _set_status(text: String) -> void:
	if _status != null:
		_status.text = text


func _unhandled_input(event: InputEvent) -> void:
	if flow == null:
		return
	if flow.handle_back_event(event):
		get_viewport().set_input_as_handled()
		return
	if _codex.visible and event.is_action_pressed("ui_cancel"):
		_codex.hide()
		get_viewport().set_input_as_handled()
		return
	if _screen == "patch_bay":
		if patch_bay.handle_nav_event(event):
			get_viewport().set_input_as_handled()
		return
	if event is InputEventKey and event.pressed and not event.echo and (event as InputEventKey).keycode == KEY_ESCAPE:
		match _screen:
			"briefing":
				_show("mission_map")
			"mission_map", "sandbox":
				_show("patch_bay")
			_:
				return
		get_viewport().set_input_as_handled()


func _load_campaign() -> Dictionary:
	var pack: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://menu/campaign_pack.json"))
	if typeof(pack) != TYPE_DICTIONARY:
		return {"nodes": [], "links": []}
	var progress := MenuSession.load_progress()
	var nodes: Array = []
	var done: Dictionary = {}
	for raw: Variant in (pack as Dictionary).get("nodes", []):
		var node: Dictionary = (raw as Dictionary).duplicate(true)
		var saved: Dictionary = progress.get(str(node["id"]), {})
		node["completed"] = bool(saved.get("completed", false))
		node["best_score"] = int(saved.get("best_score", 0))
		node["best_stealth"] = int(saved.get("best_stealth", 0))
		if node.has("track"):
			node["medal"] = str(saved.get("medal", ""))
			node["attempts"] = int(saved.get("attempts", 0))
			node["wins"] = int(saved.get("wins", 0))
		if node["completed"]:
			done[str(node["id"])] = true
		nodes.append(node)
	for node: Dictionary in nodes:
		var req: Array = node.get("requires", [])
		node["unlocked"] = req.is_empty() or bool(node["completed"])
		if not node["unlocked"]:
			node["unlocked"] = req.all(func(r: Variant) -> bool: return done.has(str(r)))
	var links: Array = []
	for raw_link: Variant in (pack as Dictionary).get("links", []):
		var link: Dictionary = (raw_link as Dictionary).duplicate()
		var src_done := done.has(str(link["source"]))
		var dst_done := done.has(str(link["target"]))
		link["state"] = "ok" if src_done and dst_done else ("available" if src_done else "locked")
		links.append(link)
	return {"nodes": nodes, "links": links}
