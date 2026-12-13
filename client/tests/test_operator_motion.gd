extends SceneTree

const Model := preload("res://actors/operator_model.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var actor := Node3D.new()
	root.add_child(actor)
	var palette: Theme = root.get_node("Palette").theme
	var model := Model.new()
	model.build(actor, palette, "red")
	assert(actor.get_node("Piping").material_override.albedo_color == palette.get_color(&"red_team", &"Palette"))
	model.pose(.2, .05, "walk", "")
	assert(actor.get_node("LeftLeg").rotation.x * actor.get_node("RightLeg").rotation.x < 0)
	var walking := model.phase
	model.pose(.2, .05, "run", "")
	var running := model.phase - walking
	var previous := model.phase
	model.pose(.2, .05, "sneak", "")
	assert(running < walking and model.phase - previous > walking)
	var stationary := model.phase
	for frame in 20:
		model.pose(0, .05, "walk", "typing")
	assert(model.phase == stationary)
	for side in ["Left", "Right"]:
		assert(actor.get_node(side + "Arm/Elbow").rotation.x < -.4)
	quit(0)
