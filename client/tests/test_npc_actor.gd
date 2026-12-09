extends SceneTree

const NpcActor := preload("res://actors/npc_actor.gd")
const NpcConfig := preload("res://actors/npc_config.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	assert(NpcConfig.all_roles().size() == 5)

	var npc := NpcActor.new(palette, "guard")
	root.add_child(npc)
	assert(npc.get_role() == "guard")
	npc.set_target_position(Vector2(100, 0), true)
	assert(npc.position == Vector2(100, 0))
	npc.set_target_position(Vector2(200, 0), false)
	npc.set_bubble("!")
	assert(npc.get_bubble() == "!")
	npc.set_bubble("coffee")
	assert(npc.get_bubble() == "coffee")

	var src := FileAccess.get_file_as_string("res://actors/npc_actor.gd")
	assert(src.find("Color(") == -1)
	assert(FileAccess.get_file_as_string("res://actors/npc_config.gd").find("Color(") == -1)

	quit(0)
