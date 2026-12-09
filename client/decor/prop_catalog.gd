class_name PropCatalog
extends RefCounted

const OFFICE: Array[String] = ["plants", "coffee_machine", "vending", "printers", "lockers", "whiteboards"]
const IT: Array[String] = ["racks", "ups", "crac", "cable_trays"]
const SECURITY_MEETING: Array[String] = ["cameras", "lit_badge_readers", "projectors", "signage", "exits"]
const MATERIALS: Array[String] = ["carpet", "tile", "concrete", "raised_floor", "metal_grating", "steel_wall"]

static func all_prop_ids() -> Array[String]:
	var out: Array[String] = []
	out.append_array(OFFICE)
	out.append_array(IT)
	out.append_array(SECURITY_MEETING)
	return out
