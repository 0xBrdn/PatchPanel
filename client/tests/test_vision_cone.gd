extends SceneTree

const VisionCone := preload("res://actors/vision_cone.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var cone := VisionCone.new(palette)
	root.add_child(cone)
	assert(cone.get_state() == "online")
	cone.set_state("alerted")
	assert(cone.get_state() == "alerted")
	cone.set_state("looped")
	assert(cone.get_state() == "looped")
	cone.set_state("offline")
	assert(cone.get_state() == "offline")
	cone.set_geometry(64.0, 0.7)
	assert(cone.get_node("Cone").polygon.size() > 3)

	var src := FileAccess.get_file_as_string("res://actors/vision_cone.gd")
	assert(src.find("Color(") == -1)

	quit(0)
