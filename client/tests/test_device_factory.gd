extends SceneTree

const DeviceFactory := preload("res://world/device_factory.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var factory := DeviceFactory.new()

	var template := Node3D.new()
	template.name = "RackTemplate"
	var packed := PackedScene.new()
	assert(packed.pack(template) == OK)
	factory.register_scene("rack_42u", packed)

	assert(factory.has_asset("rack_42u"))
	assert(not factory.has_asset("missing_decor"))

	var known := factory.create_device_node("rack1", "rack_42u", {"device_kind": "rack"})
	assert(known.name == "rack1")
	assert(known.get_meta("decor_id") == "rack_42u")
	assert(known.get_meta("is_placeholder") == false)
	assert(known.get_meta("device_kind") == "rack")

	var fallback := factory.create_device_node("mystery1", "missing_decor")
	assert(fallback.name == "mystery1")
	assert(fallback.get_meta("decor_id") == "missing_decor")
	assert(fallback.get_meta("is_placeholder") == true)
	var mesh := fallback.get_node_or_null("PlaceholderMesh") as MeshInstance3D
	assert(mesh != null and mesh.mesh is BoxMesh)

	for fixture: Node in [template, known, fallback]:
		fixture.free()
	quit(0)
