extends SceneTree

const ColorBlindSupport := preload("res://accessibility/color_blind.gd")
const VlanPatternDraw := preload("res://accessibility/vlan_pattern_draw.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var cb := ColorBlindSupport.new()
	assert(cb.resolve_sprite_key("office_plant") == "office_plant")
	cb.set_enabled(true)
	assert(cb.resolve_sprite_key("office_plant") == "office_plant_color_blind_safe")
	assert(cb.sprite_suffix() == "_color_blind_safe")

	var seen: Dictionary = {}
	for vlan in range(0, 10):
		var pattern := VlanPatternDraw.pattern_for(vlan)
		seen[pattern] = true
		assert(VlanPatternDraw.dash_lengths(pattern).size() >= 2)
		var legend := cb.vlan_legend_text(vlan)
		assert(legend.find(str(vlan)) != -1)
		assert(legend.find(pattern) != -1)
	assert(seen.size() >= 3)

	assert(cb.encode_status("ok").find("solid") != -1)
	assert(cb.encode_status("alarm").find("braid") != -1)

	print("test_color_blind_vlan_patterns OK")
	quit(0)
