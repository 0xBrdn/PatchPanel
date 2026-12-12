class_name SandboxOverlay
extends CanvasLayer

signal saved(slot: String, payload: Dictionary)
signal loaded(slot: String, payload: Dictionary)
signal closed

var _palette: Theme
var _visible_ui: bool = false
var _slot: String = "slot1"
var _state: Dictionary = {}
var _store: Dictionary = {}
var _root: Control
var _title: Label
var _slot_label: Label
var _status: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 47
	_build()
	set_visible_ui(false)


func configure(palette: Theme) -> void:
	_palette = palette
	_apply_colors()


func set_visible_ui(show: bool) -> void:
	_visible_ui = show
	visible = show
	if _root:
		_root.visible = show


func is_open() -> bool:
	return _visible_ui


func toggle() -> void:
	set_visible_ui(not _visible_ui)


func set_slot(slot: String) -> void:
	if slot.strip_edges() != "":
		_slot = slot
		_slot_label.text = "slot: %s" % _slot


func set_status(text: String) -> void:
	_status.text = text


func get_slot() -> String:
	return _slot


func cycle_slot() -> void:
	var order := ["slot1", "slot2", "slot3"]
	_slot = order[(order.find(_slot) + 1) % order.size()]
	_slot_label.text = "slot: %s" % _slot


func set_world_state(state: Dictionary) -> void:
	_state = state.duplicate(true)


func get_world_state() -> Dictionary:
	return _state.duplicate(true)


func save_slot() -> bool:
	if _state.is_empty():
		_status.text = "nothing to save"
		return false
	var payload := {
		"slot": _slot,
		"saved_at": Time.get_unix_time_from_system(),
		"state": _state.duplicate(true),
	}
	_store[_slot] = payload
	saved.emit(_slot, payload)
	_status.text = "saved %s" % _slot
	return true


func load_slot() -> bool:
	if not _store.has(_slot):
		_status.text = "empty slot"
		return false
	var payload: Dictionary = _store[_slot]
	_state = payload.get("state", {}).duplicate(true)
	loaded.emit(_slot, payload)
	_status.text = "loaded %s" % _slot
	return true


func has_slot(slot: String) -> bool:
	return _store.has(slot)


func list_slots() -> Array:
	return _store.keys()


func seed_store(store: Dictionary) -> void:
	_store = store.duplicate(true)


func export_store() -> Dictionary:
	return _store.duplicate(true)


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "SandboxRoot"
	_root.set_anchors_preset(Control.PRESET_CENTER)
	_root.offset_left = -180
	_root.offset_top = -120
	_root.offset_right = 180
	_root.offset_bottom = 120
	add_child(_root)
	var vbox := VBoxContainer.new()
	_root.add_child(vbox)
	_title = Label.new()
	_title.text = "Sandbox"
	vbox.add_child(_title)
	_slot_label = Label.new()
	_slot_label.text = "slot: slot1"
	vbox.add_child(_slot_label)
	_status = Label.new()
	_status.text = "ready"
	vbox.add_child(_status)
	var hint := Label.new()
	hint.text = preload("res://input/input_layer.gd").shortcut("sandbox") + " toggle · Tab slot · S save · L load"
	vbox.add_child(hint)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var sb := StyleBoxFlat.new()
	sb.bg_color = _palette.get_color(&"panel", &"Palette")
	sb.set_content_margin_all(12)
	(_root as PanelContainer).add_theme_stylebox_override("panel", sb)
	_title.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
	_slot_label.add_theme_color_override("font_color", _palette.get_color(&"mute", &"Palette"))
	_status.add_theme_color_override("font_color", _palette.get_color(&"ok", &"Palette"))
