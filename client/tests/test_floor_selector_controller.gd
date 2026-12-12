extends SceneTree

const FloorSelector := preload("res://world/floor_selector.gd")
const FloorAlertBadges := preload("res://world/floor_alert_badges.gd")
const FloorSelectorController := preload("res://world/floor_selector_controller.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var sel := FloorSelector.new(palette, null)
	root.add_child(sel)
	var ctrl := FloorSelectorController.new(sel, FloorAlertBadges.new())

	ctrl.set_floors([0] as Array[int], 0)
	assert(ctrl.floor_count() == 1)
	assert(not ctrl.is_selector_visible())

	ctrl.set_floors([0, 1, 2] as Array[int], 0)
	assert(ctrl.is_selector_visible())
	ctrl.notify_alert(2, 3)
	var btn: Button = sel.get_node("FloorBtn_2")
	assert(btn.text.contains("!3"))

	var src := FileAccess.get_file_as_string("res://world/floor_selector_controller.gd")
	assert(src.find("Color(") == -1)
	assert(FileAccess.get_file_as_string("res://world/floor_alert_badges.gd").find("Color(") == -1)

	ctrl.badges.free()
	quit(0)
