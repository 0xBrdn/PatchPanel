extends SceneTree

const ROOM := preload("res://scenes/test_room.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var room := ROOM.instantiate()
	root.add_child(room)
	var props := room.get_node("Props")
	var ids := {"Desk": "desk", "Chair": "chair", "Plant": "plant", "Rack": "server_rack"}
	for prop in ids:
		if props.get_node(prop).get_meta("decor_id") != StringName(ids[prop]):
			quit(1)
			return
	var theme: Theme = root.get_node("Palette").theme
	for path in ["Desk/Monitor/Display", "Rack/Blade0"]:
		var panel := props.get_node(path) as MeshInstance3D
		var material := panel.material_override as StandardMaterial3D
		if not material.emission_enabled or material.emission_texture == null or not material.emission.is_equal_approx(theme.get_color(panel.get_meta("emission_token"), &"Palette")):
			quit(1)
			return
	quit(0)
