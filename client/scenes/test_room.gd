extends Node3D


func _ready() -> void:
	var palette: Theme = get_node("/root/Palette").theme
	for section in [$Floor, $Walls, $DoorFrame]:
		var material := StandardMaterial3D.new()
		material.albedo_color = palette.get_color(section.get_meta("token"), &"Palette")
		for panel: MeshInstance3D in section.get_children():
			panel.material_override = material
	var environment: Environment = $WorldEnvironment.environment
	environment.background_color = palette.get_color(&"void", &"Palette")
	environment.ambient_light_color = palette.get_color(&"text", &"Palette")

	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-55, 30, 0)
	fill.light_color = palette.get_color(&"fog", &"Palette")
	fill.light_energy = 0.65
	$LightBudget.attach(fill, self, &"room")

	add_device_light($Props/Desk/Monitor, Vector3(0, 0.6, 0.4), &"blue_team", 3.2)
	add_device_light($Props/Rack, Vector3(0, 1.4, 1.0), &"ok", 4.0)


func add_device_light(anchor: Node3D, offset: Vector3, token: StringName, radius: float) -> void:
	var light := OmniLight3D.new()
	light.position = offset
	light.light_color = get_node("/root/Palette").theme.get_color(token, &"Palette")
	light.light_energy = 2.0
	light.omni_range = radius
	if not $LightBudget.attach(light, anchor, &"device"):
		light.free()
