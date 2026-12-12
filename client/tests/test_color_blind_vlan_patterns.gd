extends SceneTree

const Patterns := preload("res://accessibility/vlan_pattern_draw.gd")
const Cable := preload("res://cables/routed_cable.gd")
const Terminal := preload("res://terminal/terminal_window.gd")


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var palette := root.get_node("Palette")
	var terminal := Terminal.new(palette.theme)
	root.add_child(terminal)
	var seen := {}
	for enabled: bool in [true, false]:
		palette.set_color_blind_safe(enabled)
		for slot: int in palette.vlan_colors.size():
			var vlan := slot + 16
			var pattern := Patterns.pattern_for(vlan)
			var cable := Cable.new()
			cable.route = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT])
			cable.vlan_slot = slot
			cable.traffic = 0.
			root.add_child(cable)
			var marks: Variant = cable._jacket.get_shader_parameter("marks")
			if enabled:
				assert(marks == Patterns.dash_lengths(pattern))
				assert(not seen.has(marks))
				seen[marks] = true
			else:
				assert(marks == null or marks == Vector4.ZERO)
			terminal.set_ports([{"name":"Gi0/1", "state":"up", "vlan":str(vlan)}])
			assert(terminal.get_diagram_text().contains(" · " + pattern) == enabled)
			cable.free()
	terminal.free()
	print("VLAN jacket patterns and terminal labels agree")
	quit()
