class_name VlanPatternDraw
extends RefCounted

## Cable jackets and terminal labels use the same eight palette slots.
const PATTERNS := ["solid", "dash", "dot", "braid", "dash-dot", "double", "long", "short"]


static func pattern_for(vlan_id: int) -> String:
	return PATTERNS[posmod(vlan_id, PATTERNS.size())]


## Two alternating marks and gaps in metres along the rendered cable.
static func dash_lengths(pattern: String) -> Vector4:
	match pattern:
		"dash": return Vector4(.24, .12, 0, 0)
		"dot": return Vector4(.06, .16, 0, 0)
		"braid": return Vector4(.16, .08, .08, .08)
		"dash-dot": return Vector4(.24, .12, .06, .12)
		"double": return Vector4(.08, .06, .08, .22)
		"long": return Vector4(.42, .12, 0, 0)
		"short": return Vector4(.12, .12, 0, 0)
		_: return Vector4.ZERO
