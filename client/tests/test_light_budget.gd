extends SceneTree

const LightBudget := preload("res://actors/light_budget.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var budget := LightBudget.new()
	for i in range(40):
		budget.register_light("l%d" % i, "fill", float(i), 0.3)
	budget.register_light("player", "player", 0.0, 1.0)
	budget.register_light("guard", "guard", 5.0, 0.9)
	budget.register_light("cam", "camera", 8.0, 0.8)
	assert(budget.total_registered() == 43)
	assert(budget.active_count() == 32)
	var active := budget.select_active()
	assert(active.size() == 32)
	assert(budget.shadow_allowed("player"))
	assert(budget.shadow_allowed("guard"))
	assert(budget.shadow_allowed("camera"))
	assert(not budget.shadow_allowed("fill"))

	var src := FileAccess.get_file_as_string("res://actors/light_budget.gd")
	assert(src.find("Color(") == -1)

	quit(0)
