extends SceneTree

const Cable := preload("res://cables/routed_cable.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var colors: PackedColorArray = root.get_node("Palette").vlan_colors
	for slot in [0, 4]:
		var cable := Cable.new()
		cable.route = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3(1, 0, 2)])
		cable.vlan_slot = slot
		cable.traffic = .35 if slot == 0 else .8
		root.add_child(cable)
		var points: PackedVector3Array = cable.route
		for i in range(1, points.size()):
			var delta := points[i] - points[i - 1]
			if int(delta.x != 0) + int(delta.y != 0) + int(delta.z != 0) != 1:
				quit(1)
				return
		var jacket: ShaderMaterial = cable.get_child(0).mesh.material
		if jacket.get_shader_parameter("vlan_color") != colors[cable.vlan_slot]:
			quit(1)
			return
		var speed: float = 1.0 + 3.0 * cable.traffic
		var first_leg := points[0].distance_to(points[1])
		cable._process((first_leg + 0.12) / speed)
		var expected := points[1].move_toward(points[2], 0.12)
		if cable._packets.is_empty() or cable._packets[0].position.distance_to(expected) > 0.01:
			quit(1)
			return
	quit(0)
