extends SceneTree

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var room := Office.spawn(root)
	var budget = room.get_node("LightBudget")
	var valid: bool = budget._lights.size() > 0
	var sources := [&"player", &"guard", &"camera", &"device"]
	var anchor := room as Node3D
	for i in range(budget.MAX_LIGHTS - budget._lights.size()):
		var light := SpotLight3D.new()
		light.shadow_enabled = true
		var source: StringName = sources[i % sources.size()]
		if not budget.attach(light, anchor, source):
			light.free()
			quit(1)
			return
		valid = valid and light.shadow_enabled == (source != &"device")
	var extra := OmniLight3D.new()
	valid = valid and not budget.attach(extra, anchor, &"device")
	anchor.get_child(-1).free()
	if not budget.attach(extra, anchor, &"device"):
		extra.free()
		valid = false
	quit(0 if valid else 1)
