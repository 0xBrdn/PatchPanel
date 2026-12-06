extends SceneTree

const ROOM := preload("res://scenes/test_room.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var room := ROOM.instantiate()
	root.add_child(room)
	var budget = room.get_node("LightBudget")
	var palette: Theme = root.get_node("Palette").theme
	var ambient: float = room.get_node("WorldEnvironment").environment.ambient_light_energy
	var valid := ambient >= 0.08 and ambient <= 0.12
	var devices := {"Props/Rack": &"ok", "Props/Desk/Monitor": &"blue_team"}
	for path in devices:
		var lights := room.get_node(path).find_children("*", "OmniLight3D", false, false)
		if lights.size() != 1:
			quit(1)
			return
		var light := lights[0] as OmniLight3D
		valid = valid and not light.shadow_enabled
		valid = valid and light.light_color.is_equal_approx(palette.get_color(devices[path], &"Palette"))
	var sources := [&"player", &"guard", &"camera", &"device"]
	var anchor := room as Node3D
	for i in range(29):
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
