extends SceneTree

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var scene := Office.spawn(root)
	var palette: Theme = root.get_node("Palette").theme
	for id in ["SW1", "J1", "desk-pc"]:
		var device: Node3D = scene.world_loader.get_device_node(id)
		var expected := [&"blue_team"]
		if id == "desk-pc":
			expected.append(&"warn")
		for light: OmniLight3D in device.find_children("*", "OmniLight3D", false, false):
			assert(not light.shadow_enabled)
			assert(light.light_energy > 0 and light.omni_range > 1)
			assert(light in scene.get_node("LightBudget")._lights)
			var token := &"warn" if light.light_color.is_equal_approx(palette.get_color(&"warn", &"Palette")) else &"blue_team"
			assert(token in expected and light.light_color.is_equal_approx(palette.get_color(token, &"Palette")))
			expected.erase(token)
		assert(expected.is_empty())
	quit(0)
