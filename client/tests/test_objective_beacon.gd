extends SceneTree

const ObjectiveBeacon := preload("res://coach/objective_beacon.gd")
const FloorBreadcrumb := preload("res://coach/floor_breadcrumb.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var beacon := ObjectiveBeacon.new(palette)
	root.add_child(beacon)
	assert(beacon.is_active())
	beacon.set_guidance(ObjectiveBeacon.Guidance.OFF)
	assert(not beacon.is_active())
	beacon.set_guidance(ObjectiveBeacon.Guidance.FULL)
	beacon.set_active(true)
	assert(beacon.is_active())
	beacon.set_target(Vector2(32, 48))
	assert(beacon.position == Vector2(32, 48))

	var crumb := FloorBreadcrumb.new(palette)
	root.add_child(crumb)
	var walkable := func(p: Vector2i) -> bool:
		return p.x >= 0 and p.y >= 0 and p.x < 10 and p.y < 10
	var path := crumb.compute_astar_path(Vector2i(0, 0), Vector2i(3, 0), walkable)
	assert(path.size() == 4)
	crumb.set_path(path)
	assert(crumb.point_count() == 4)
	crumb.set_guidance(FloorBreadcrumb.Guidance.OFF)
	assert(not crumb.visible)

	var src := FileAccess.get_file_as_string("res://coach/objective_beacon.gd")
	assert(src.find("Color(") == -1)
	assert(FileAccess.get_file_as_string("res://coach/floor_breadcrumb.gd").find("Color(") == -1)

	quit(0)
