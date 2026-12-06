extends SceneTree

const WorkstationScreen := preload("res://props/workstation_screen.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var screen := WorkstationScreen.new()
	screen.mesh = BoxMesh.new()
	root.add_child(screen)

	screen.apply_state_name("off")
	assert((screen.material_override as StandardMaterial3D).emission_enabled == false)

	for state_name in ["locked", "login", "desktop", "terminal"]:
		assert(screen.apply_state_name(state_name))
		assert((screen.material_override as StandardMaterial3D).emission_enabled == true)

	assert(not screen.apply_state_name("invalid"))
	quit(0)
