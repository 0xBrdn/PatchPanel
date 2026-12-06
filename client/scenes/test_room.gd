extends Node3D


func _ready() -> void:
	var palette: Theme = get_node("/root/Palette").theme
	for section in [$Floor, $Walls, $DoorFrame]:
		var material := StandardMaterial3D.new()
		material.albedo_color = palette.get_color(section.get_meta("token"), &"Palette")
		for panel: MeshInstance3D in section.get_children():
			panel.material_override = material
	RenderingServer.set_default_clear_color(palette.get_color(&"void", &"Palette"))
