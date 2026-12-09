extends SceneTree

const BenchmarkScene := preload("res://actors/benchmark_scene.gd")
const LightBudget := preload("res://actors/light_budget.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var scene := BenchmarkScene.new(palette)
	root.add_child(scene)
	scene.build(30, 12, 40)
	assert(scene.npc_count == 30)
	assert(scene.camera_count == 12)
	assert(scene.active_light_count() <= LightBudget.MAX_LIGHTS)
	assert(scene.assert_invariants())

	var start_us := Time.get_ticks_usec()
	for _i in range(30):
		scene.budget.select_active()
	var elapsed_ms := float(Time.get_ticks_usec() - start_us) / 1000.0
	assert(elapsed_ms < 50.0)

	var src := FileAccess.get_file_as_string("res://actors/benchmark_scene.gd")
	assert(src.find("Color(") == -1)

	quit(0)
