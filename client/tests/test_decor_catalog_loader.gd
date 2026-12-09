extends SceneTree

const DecorCatalogLoader := preload("res://decor/decor_catalog_loader.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var loader := DecorCatalogLoader.new()
	assert(loader.load_from_dictionary({
		"props": [
			{"id": "plants", "path": "res://props/plants.tscn"},
			{"id": "racks", "mesh": "rack_42u"},
			{"id": ""},
		]
	}))
	assert(loader.has_decor("plants"))
	assert(loader.has_decor("racks"))
	assert(loader.get_decor("missing")["fallback"] == true)
	assert(loader.resolve_scene_path("plants").contains("plants"))
	assert(loader.entry_count() >= 3)

	var src := FileAccess.get_file_as_string("res://decor/decor_catalog_loader.gd")
	assert(src.find("Color(") == -1)

	quit(0)
