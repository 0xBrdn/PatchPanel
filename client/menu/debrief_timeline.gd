class_name DebriefTimeline
extends HFlowContainer

signal event_selected(event_id: String)

var _palette: Theme
var _ui_theme: Theme
var _events: Array[Dictionary] = []
var _detail: Label
var _page := 0
const PAGE_SIZE := 8


func _init(palette: Theme = null, ui_theme: Theme = null) -> void:
	_palette = palette
	_ui_theme = ui_theme
	add_theme_constant_override(&"separation", 6)
	_build()


func configure(palette: Theme, ui_theme: Theme) -> void:
	_palette = palette
	_ui_theme = ui_theme
	_rebuild()


func set_events(events: Array[Dictionary]) -> void:
	_page = 0
	_events = events.duplicate(true)
	_rebuild()


func event_count() -> int:
	return _events.size()


func get_detail_text() -> String:
	return _detail.text if _detail != null else ""


func _build() -> void:
	_detail = Label.new()
	_detail.name = "Detail"
	_detail.text = "Select an event"
	add_child(_detail)
	_apply_colors()


func _rebuild() -> void:
	for child in get_children():
		if child == _detail:
			continue
		remove_child(child)
		child.queue_free()
	var first := _page * PAGE_SIZE
	if _events.size() > PAGE_SIZE:
		for step: int in [-1, 1]:
			var page := Button.new()
			page.text = "Earlier" if step < 0 else "Later"
			page.disabled = first == 0 if step < 0 else first + PAGE_SIZE >= _events.size()
			page.pressed.connect(func() -> void:
				_page += step
				_rebuild()
			)
			add_child(page)
	for event: Dictionary in _events.slice(first, first+PAGE_SIZE):
		var id := str(event.get("id", ""))
		var btn := Button.new()
		btn.name = "Event_" + id
		btn.text = str(event.get("label", id))
		if _ui_theme != null:
			btn.theme = _ui_theme
		var captured := event.duplicate(true)
		btn.pressed.connect(func() -> void:
			_detail.text = "%s @ %s — %s" % [
				str(captured.get("label", captured.get("id", ""))),
				str(captured.get("t", "0")),
				str(captured.get("detail", "")),
			]
			event_selected.emit(str(captured.get("id", "")))
		)
		add_child(btn)
	move_child(_detail, get_child_count() - 1)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null or _detail == null:
		return
	_detail.add_theme_color_override(&"font_color", _palette.get_color(&"fog", &"Palette"))
