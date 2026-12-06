extends Node3D


func _ready() -> void:
	var palette: Theme = get_node("/root/Palette").theme
	for piece: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		var material := StandardMaterial3D.new()
		material.albedo_color = palette.get_color(piece.get_meta("token"), &"Palette")
		if piece.has_meta("emission_map"):
			material.emission_enabled = true
			material.emission = palette.get_color(piece.get_meta("emission_token"), &"Palette")
			material.emission_texture = piece.get_meta("emission_map")
			material.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			material.emission_energy_multiplier = 1.8
		piece.material_override = material
