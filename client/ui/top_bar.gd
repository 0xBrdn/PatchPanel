class_name HudTopBar
extends PanelContainer

var role_label: Label
var location_label: Label
var timer_label: Label
var detection_bar: ProgressBar
var detection_label: Label


func _init(ui_theme: Theme = null) -> void:
	if ui_theme != null:
		theme = ui_theme
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	var hbox := HBoxContainer.new()
	hbox.name = "Row"
	hbox.add_theme_constant_override(&"separation", 16)
	hbox.mouse_filter = Control.MOUSE_FILTER_IGNORE

	role_label = Label.new()
	role_label.name = "RoleCard"
	role_label.text = "BLUE"

	location_label = Label.new()
	location_label.name = "Location"
	location_label.add_theme_font_size_override("font_size",20)
	location_label.text = "Office"
	location_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	timer_label = Label.new()
	timer_label.name = "Timer"
	timer_label.add_theme_font_size_override("font_size",22)
	timer_label.text = "00:00"

	detection_label = Label.new()
	detection_label.name = "DetectionLabel"
	detection_label.text = "NORMAL"

	detection_bar = ProgressBar.new()
	detection_bar.name = "DetectionMeter"
	detection_bar.min_value = 0.0
	detection_bar.max_value = 100.0
	detection_bar.custom_minimum_size = Vector2(142.0, 10.0)
	detection_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	detection_bar.show_percentage = false

	for child: Control in [role_label, location_label, timer_label, detection_label, detection_bar]:
		child.mouse_filter = Control.MOUSE_FILTER_IGNORE
		hbox.add_child(child)
	add_child(hbox)


func set_role(role_name: String, palette: Theme) -> void:
	role_label.text = role_name.to_upper()
	var token := &"red_team" if role_name.to_lower() == "red" else &"blue_team"
	role_label.add_theme_color_override(&"font_color", palette.get_color(token, &"Palette"))


func set_location(room_name: String, floor_num: int = 0, show_floor: bool = false) -> void:
	if show_floor:
		location_label.text = "%s · Floor %d" % [room_name, floor_num]
	else:
		location_label.text = room_name


func set_time_seconds(seconds: float) -> void:
	var total := maxi(roundi(seconds), 0)
	var mins := total / 60
	var secs := total % 60
	timer_label.text = "%02d:%02d" % [mins, secs]


func set_detection(ratio: float, level_name: String, palette: Theme) -> void:
	detection_bar.value = clampf(ratio, 0.0, 1.0) * 100.0
	detection_label.text = level_name.to_upper()
	var token := &"ok"
	var lower := level_name.to_lower()
	if lower == "elevated":
		token = &"warn"
	elif lower == "lockdown":
		token = &"alarm"
	detection_label.add_theme_color_override(&"font_color", palette.get_color(token, &"Palette"))


func show_operation(mission: Dictionary, palette: Theme) -> void:
	var op: Dictionary = mission.operation
	var token := &"ok"
	role_label.text = str(op.track).to_upper()
	if mission.role == "Blue":
		detection_bar.value = op.uptime
		detection_label.text = "%d open   /   %d isolated   /   %d%% uptime" % [op.open, op.isolated, op.uptime]
		if op.outage > 0:
			detection_label.text = "SERVICE FAILURE IN %ds" % op.outage
			token = &"alarm"
		elif op.spread > 0:
			detection_label.text += "   /   Risk in %ds" % op.spread
			token = &"warn" if op.spread < 20 else &"blue_team"
	else:
		detection_label.text = "%d charges   /   %s   %d%% of %d%%" % [op.charges, str(op.level).to_upper(), mission.detection, op.heat_limit]
		detection_bar.value = 100. * float(mission.detection) / float(op.heat_limit)
		token = &"alarm" if detection_bar.value >= 75 else (&"warn" if detection_bar.value >= 50 else &"red_team")
	detection_label.add_theme_color_override("font_color", palette.get_color(token, &"Palette"))
