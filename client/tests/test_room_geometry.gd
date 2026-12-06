extends SceneTree

const ROOM := preload("res://scenes/test_room.tscn")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var room := ROOM.instantiate()
	root.add_child(room)
	var palette: Theme = root.get_node("Palette").theme
	var opening := Vector3(2, 1, -3.9)
	var valid := true
	for section_name in ["Floor", "Walls", "DoorFrame"]:
		var section := room.get_node(section_name)
		var expected := palette.get_color(section.get_meta("token"), &"Palette")
		for panel: MeshInstance3D in section.get_children():
			var material := panel.material_override as StandardMaterial3D
			valid = valid and material != null and material.albedo_color.is_equal_approx(expected)
			valid = valid and not panel.get_aabb().has_point(panel.to_local(opening))
	for path in ["Walls/Left", "Walls/Right", "DoorFrame/LeftPost", "DoorFrame/RightPost", "DoorFrame/Lintel"]:
		var panel := room.get_node(path) as MeshInstance3D
		valid = valid and panel != null and panel.mesh != null
	quit(0 if valid else 1)
