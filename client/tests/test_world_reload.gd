extends SceneTree

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var scene := Office.spawn(root)
	var budget = scene.get_node("LightBudget")
	var initial: int = budget._lights.size()
	assert(initial > 0 and initial < budget.MAX_LIGHTS)
	for reload in 3:
		var old_rack: Node3D = scene.world_loader.get_device_node("SW1")
		scene.world_loader.load_snapshot(Office.SNAPSHOT)
		await process_frame
		assert(not is_instance_valid(old_rack))
		assert(budget._lights.size() == initial)
		assert(scene.world_loader.get_device_node("SW1").is_inside_tree())
	quit(0)
