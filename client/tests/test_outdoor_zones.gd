extends SceneTree

const OutdoorZones := preload("res://world/outdoor_zones.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var zones := OutdoorZones.new(palette)
	root.add_child(zones)
	zones.build_default_campus()
	assert(zones.zone_count() == 4)
	assert(zones.has_zone("parking"))
	assert(zones.zone_kind("gate") == "gate")
	assert(zones.zone_kind("fence") == "fence")
	assert(zones.zone_kind("loading_dock") == "loading_dock")

	var src := FileAccess.get_file_as_string("res://world/outdoor_zones.gd")
	assert(src.find("Color(") == -1)

	quit(0)
