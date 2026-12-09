class_name MaterialLibrary
extends RefCounted

const SURFACES := {
	"carpet": &"steel_900",
	"tile": &"steel_700",
	"concrete": &"steel_700",
	"raised_floor": &"steel_500",
	"metal_grating": &"steel_500",
	"steel_wall": &"steel_900",
}

static func token_for(surface_id: String) -> StringName:
	return SURFACES.get(surface_id, &"steel_700")

static func all_surface_ids() -> Array[String]:
	var ids: Array[String] = []
	for k in SURFACES.keys():
		ids.append(str(k))
	ids.sort()
	return ids
