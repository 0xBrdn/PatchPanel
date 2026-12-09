class_name VlanPatternDraw
extends RefCounted


static func pattern_for(vlan_id: int) -> String:
	var patterns := ["solid", "dash", "dot", "braid", "dash_dot"]
	return patterns[abs(vlan_id) % patterns.size()]


static func dash_lengths(pattern: String) -> PackedFloat32Array:
	match pattern:
		"dash":
			return PackedFloat32Array([6.0, 4.0])
		"dot":
			return PackedFloat32Array([2.0, 4.0])
		"braid":
			return PackedFloat32Array([4.0, 2.0, 2.0, 2.0])
		"dash_dot":
			return PackedFloat32Array([6.0, 3.0, 2.0, 3.0])
		_:
			return PackedFloat32Array([1.0, 0.0])
