extends RefCounted
## Load the same meshes, shaders and lights that a mission snapshot creates.

const MAIN := preload("res://scenes/main.tscn")
const SNAPSHOT := {"entities": [
	{"kind": "room", "id": "lab", "fields": {"name": "Office", "bounds": [0, 0, 16, 10], "floor": 0}},
	{"kind": "device", "id": "SW1", "fields": {"room_id": "lab", "device_kind": "switch", "position": [4, 4]}},
	{"kind": "device", "id": "desk-pc", "fields": {"room_id": "lab", "device_kind": "workstation", "position": [10, 5]}},
	{"kind": "port", "id": "J1", "fields": {"room_id": "lab", "port_kind": "wall_jack", "position": [10, 1]}},
]}


static func spawn(root: Window) -> Node3D:
	var scene := MAIN.instantiate()
	scene.auto_start_sidecar = false
	root.add_child(scene)
	scene.world_loader.load_snapshot(SNAPSHOT)
	return scene
