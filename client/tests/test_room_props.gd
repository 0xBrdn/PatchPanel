extends SceneTree

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var loader = Office.spawn(root).world_loader
	var rack: Node3D = loader.get_device_node("SW1")
	var desk: Node3D = loader.get_device_node("desk-pc")
	var jack: Node3D = loader.get_device_node("J1")
	assert(rack.get_meta("decor_id") == "switch_rack" and rack.has_node("Cabinet"))
	assert(desk.get_node("Screen").material_override is ShaderMaterial)
	assert(desk.has_node("Keyboard") and desk.has_node("Monitor"))
	assert(jack.has_node("Socket") and jack.has_node("Led"))
	for device in [rack, desk, jack]:
		assert(device.get_node("Marker").text.ends_with(device.name))
		assert(device.get_meta("room_id") == "lab")
	quit(0)
