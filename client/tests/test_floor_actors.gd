extends SceneTree

const Office := preload("res://tests/office_fixture.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var loader = Office.spawn(root).world_loader
	var snapshot := Office.SNAPSHOT.duplicate(true)
	var camera := {"position": [1, 2], "heading": 0, "range": 4, "fov": 60, "state": "idle"}
	snapshot.entities.append({"kind": "actor", "id": "staff", "fields": {"position": [2, 4]}})
	snapshot.entities.append({"kind": "camera", "id": "hall", "fields": camera})
	loader.load_snapshot(snapshot)
	var staff: Node3D = loader._people.staff.body
	assert(staff.has_node("LeftArm") and not staff.has_node("PlayerRimLight"))
	loader.update_person("staff", {"position": [3, 4]})
	loader._process(.1)
	assert(staff.position.x > 2 and staff.position.x < 3)
	assert(loader._people.staff.model.phase > 0)
	loader._process(.5)
	assert(staff.position == Vector3(3, 0, 4))
	var head: Node3D = loader._cameras.hall
	assert(head.get_node("Sweep").mesh.get_surface_count() == 1)
	camera.heading = 90
	camera.state = "alert"
	loader.update_camera("hall", camera)
	assert(is_equal_approx(head.rotation.y, -PI / 2))
	assert(head.get_node("Marker").text.ends_with("alert"))
	loader.load_snapshot(Office.SNAPSHOT)
	assert(loader._people.is_empty() and loader._cameras.is_empty())
	quit(0)
