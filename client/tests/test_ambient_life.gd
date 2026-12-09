extends SceneTree

const AmbientLife := preload("res://decor/ambient_life.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var life := AmbientLife.new(palette)
	root.add_child(life)
	assert(life.is_dust_emitting())
	assert(life.is_monitor_flickering())
	life.set_accessibility(true, true)
	assert(not life.is_dust_emitting())
	assert(not life.is_monitor_flickering())
	life.set_npc_count(3)

	var src := FileAccess.get_file_as_string("res://decor/ambient_life.gd")
	assert(src.find("Color(") == -1)

	quit(0)
