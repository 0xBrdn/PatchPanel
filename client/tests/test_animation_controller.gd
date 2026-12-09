extends SceneTree

const PlayerRig := preload("res://actors/player_rig.gd")
const AnimationController := preload("res://actors/animation_controller.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var rig := PlayerRig.new(palette)
	root.add_child(rig)
	assert(rig.animation_list().size() == 10)
	rig.set_role("red-team")
	assert(rig.get_role() == "red-team")
	rig.play("walk")
	assert(rig.current_animation() == "walk")

	var ctrl := AnimationController.new(rig)
	assert(ctrl.apply_actor_state({"moving": true, "speed": 1.0}) == "walk")
	assert(ctrl.apply_actor_state({"moving": true, "speed": 3.0}) == "run")
	assert(ctrl.apply_actor_state({"sneaking": true, "moving": true}) == "sneak")
	assert(ctrl.apply_actor_state({"action": "typing"}) == "typing")
	assert(ctrl.apply_actor_state({"carrying": true}) == "carry")
	var yaw := ctrl.turn_head_toward(Vector2.RIGHT)
	assert(is_equal_approx(yaw, 0.0))

	var src := FileAccess.get_file_as_string("res://actors/animation_controller.gd")
	assert(src.find("Color(") == -1)
	assert(FileAccess.get_file_as_string("res://actors/player_rig.gd").find("Color(") == -1)

	quit(0)
