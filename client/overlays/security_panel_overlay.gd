class_name SecurityPanelOverlay
extends CanvasLayer

signal closed
signal lock_requested(account: String, domain: String)

var _selected := 0

var _palette: Theme
var _visible_ui: bool = false
var _accounts: Array = []
var _ad_events: Array = []
var _firewall_alerts: Array = []
var _tab: String = "directory"
var _root: Control
var _title: Label
var _tab_label: Label
var _list: VBoxContainer
var _hint: Label


func _init(palette: Theme = null) -> void:
	_palette = palette
	layer = 45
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


func set_accounts(accounts: Array) -> void:
	_accounts = accounts.duplicate()
	_selected = clampi(_selected, 0, maxi(0, _accounts.size() - 1))
	_rebuild()


func set_ad_events(events: Array) -> void:
	_ad_events = events.duplicate()
	_rebuild()


func set_firewall_alerts(alerts: Array) -> void:
	_firewall_alerts = alerts.duplicate()
	_rebuild()


func set_tab(tab: String) -> void:
	if tab in ["directory", "ad", "firewall"]:
		_tab = tab
		_rebuild()


func get_tab() -> String:
	return _tab


func cycle_tab() -> void:
	var order := ["directory", "ad", "firewall"]
	_tab = order[(order.find(_tab) + 1) % order.size()]
	_rebuild()


func select_account(step: int) -> void:
	if _tab == "directory" and not _accounts.is_empty():
		_selected = posmod(_selected + step, _accounts.size())
		_rebuild()


func lock_selected() -> void:
	if _tab != "directory" or _accounts.is_empty():
		return
	var account: Dictionary = _accounts[_selected]
	if account.get("state") == "active":
		lock_requested.emit(str(account.account), str(account.get("domain", "")))


func _build() -> void:
	_root = PanelContainer.new()
	_root.name = "SecurityPanelRoot"
	_root.set_anchors_preset(Control.PRESET_CENTER)
	_root.offset_left = -240
	_root.offset_top = -200
	_root.offset_right = 240
	_root.offset_bottom = 200
	add_child(_root)
	var vbox := VBoxContainer.new()
	_root.add_child(vbox)
	_title = Label.new()
	_title.text = "Security Panel"
	vbox.add_child(_title)
	_tab_label = Label.new()
	_tab_label.text = "tab: directory"
	vbox.add_child(_tab_label)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)
	_list = VBoxContainer.new()
	scroll.add_child(_list)
	_hint = Label.new()
	_hint.text = "Tab   Section    ↑ ↓   Account    L   Lock    %s   Close" % preload("res://input/input_layer.gd").shortcut("terminal_close")
	vbox.add_child(_hint)
	_apply_colors()


func _apply_colors() -> void:
	if _palette == null:
		return
	var sb := StyleBoxFlat.new()
	sb.bg_color = _palette.get_color(&"panel", &"Palette")
	sb.set_content_margin_all(12)
	(_root as PanelContainer).add_theme_stylebox_override("panel", sb)
	_title.add_theme_color_override("font_color", _palette.get_color(&"ink", &"Palette"))
	_tab_label.add_theme_color_override("font_color", _palette.get_color(&"mute", &"Palette"))
	_hint.add_theme_color_override("font_color", _palette.get_color(&"mute", &"Palette"))


func _rebuild() -> void:
	for c in _list.get_children():
		c.queue_free()
	_tab_label.text = "tab: %s" % _tab
	var rows: Array = []
	if _tab == "directory":
		rows = _accounts
	elif _tab == "ad":
		rows = _ad_events
	else:
		rows = _firewall_alerts
	if rows.is_empty():
		var empty := Label.new()
		empty.text = "No entries in this section"
		_list.add_child(empty)
	for i in rows.size():
		var row: Variant = rows[i]
		var label := Label.new()
		if typeof(row) == TYPE_DICTIONARY:
			if _tab == "directory":
				var button := Button.new()
				var active: bool = row.get("state") == "active"
				button.text = "%s %s    /    %s    ·    %s" % ["›" if i == _selected else " ", row.get("account", ""), row.get("domain", ""), "Lock" if active else "Locked"]
				button.disabled = not active
				button.pressed.connect(func() -> void:
					_selected = i
					lock_selected()
				)
				_list.add_child(button)
				label.free()
				continue
			elif _tab == "ad":
				label.text = "%s · %s" % [str(row.get("event", "")), str(row.get("account", ""))]
			else:
				label.text = "%s · %s" % [str(row.get("action", "")), str(row.get("rule", ""))]
		else:
			label.text = str(row)
		if _palette:
			var token := &"ink"
			if _tab == "firewall":
				token = &"alarm"
			elif _tab == "ad":
				token = &"warn"
			label.add_theme_color_override("font_color", _palette.get_color(token, &"Palette"))
		_list.add_child(label)
