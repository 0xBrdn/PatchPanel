extends SceneTree

const Main := preload("res://scenes/main.tscn")
const Store := preload("res://bridge/state_store.gd")
const FloorView := preload("res://world/floor_view.gd")
const Exterior := preload("res://world/architectural_exterior.gd")
const Camera := preload("res://scenes/isometric_camera.gd")
const Transit := preload("res://world/exterior_transit.gd")
const Detail := preload("res://world/exterior_detail.gd")
const Batch := preload("res://world/exterior_batch.gd")
const Loader := preload("res://world/world_loader.gd")


func _initialize() -> void:
	run.call_deferred()


func _floor() -> FloorView:
	var store := Store.new()
	store.apply_message({"type":"snapshot", "seq":0, "schema_version":1, "entities":[
		{"id":"west", "kind":"room", "fields":{"floor":0, "bounds":[2,4,16,12]}},
		{"id":"east", "kind":"room", "fields":{"floor":0, "bounds":[17,4,11,12]}},
		{"id":"other", "kind":"room", "fields":{"floor":1, "bounds":[0,0,45,19]}},
	]})
	return FloorView.new(store,0)


func _check_routes(bounds: Rect2, level: int, detailed: bool) -> void:
	# Inspect the construction data before upload. The dummy rendering driver
	# returns identity transforms when reading a MultiMesh back headlessly.
	var b := Batch.new(bounds,level,true,detailed)
	Transit.install(b,bounds,level,detailed)
	assert(b.frame == Transform3D.IDENTITY and b.movement == Batch.Motion.FIXED)
	assert(b.material.get_shader_parameter("track_z") == bounds.end.y+Transit.TRACK_Z)
	var has_train := false
	for i in b._boxes.size():
		var xf := b._boxes[i]
		var shape := xf * AABB(-Vector3.ONE*.5,Vector3.ONE)
		assert(shape.end.y < 0 and shape.position.z > bounds.size.y*.5)
		has_train = has_train or int(b._box_surface[i].b) == Batch.Motion.TRAIN
	assert(has_train == detailed)
	if not detailed:
		return
	for side in 2:
		var old_count := b._boxes.size()
		Detail.patrol(b,side,level,bounds.size[side])
		assert((b._boxes.size()>old_count) == (level>=0))
		assert(b.movement == Batch.Motion.FIXED)
		for index in range(old_count,b._boxes.size()):
			var box := b._boxes[index] * AABB(-Vector3.ONE*.5,Vector3.ONE)
			assert(box.end.z < 0 and box.position.y >= 0)
			assert(int(b._box_surface[index].b) == (Batch.Motion.NORTH if side==0 else Batch.Motion.WEST))


func run() -> void:
	var floor_view := _floor()
	var bounds := floor_view.bounds
	assert(bounds == Rect2(1.5, 3.5, 26., 12.))
	var loader := Loader.new()
	root.add_child(loader)
	loader.load_snapshot(floor_view.snapshot(), 0, bounds)
	var annex: Node3D = loader.get_node("Details/Exterior")
	assert(annex.position == Vector3(14.5, 0., 9.5))
	assert(annex.find_children("CorridorGlass*", "MeshInstance3D", true, false).size() == 2)
	assert(annex.find_children("*", "CollisionObject3D", true, false).is_empty())
	var facade: MultiMeshInstance3D = annex.get_node("Facade")
	assert(facade.multimesh.instance_count > 100)
	assert(facade.multimesh.use_custom_data and facade.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	assert(facade.material_override.get_shader_parameter("floor_center") == bounds.get_center())
	loader.load_snapshot(floor_view.snapshot(), 0, bounds)
	assert(not annex.is_inside_tree())
	loader.queue_free()
	var palette: Theme = root.get_node("Palette").theme
	for level: int in [-1, 0, 1]:
		for detail: bool in [true,false]:
			_check_routes(bounds,level,detail)
			for motion: bool in [true,false]:
				var exterior := Exterior.new()
				root.add_child(exterior)
				exterior.build(bounds,level,palette,motion,detail)
				var air := exterior.find_children("*", "GPUParticles3D", true, false)
				assert(air.is_empty() == (level == 0 or not motion or not detail))
				var fans := exterior.find_children("Condenser*", "Node3D", true, false)
				assert(fans.is_empty() == (level >= 0))
				var material: ShaderMaterial = exterior.get_node("Facade").material_override
				assert(material.get_shader_parameter("deck") == level)
				assert(material.get_shader_parameter("animate") == motion)
				assert(material.get_shader_parameter("detailed") == detail)
				assert(exterior.find_children("*","Light3D",true,false).is_empty())
				assert(exterior.find_children("*","CollisionObject3D",true,false).is_empty())
				assert(exterior.has_node("LampScatter") == detail)
				if detail:
					var light: MultiMeshInstance3D = exterior.get_node("LampScatter")
					assert(light.multimesh.instance_count>10)
					assert(light.material_override.get_shader_parameter("animate") == motion)
					assert(light.material_override.get_shader_parameter("spacing") == Transit.SPACING)
					assert(light.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
				if level == 1 and motion and detail:
					assert(air.size() == 2)
				exterior.free()
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1920,1080)
	root.add_child(viewport)
	var scene := Main.instantiate()
	var camera: Camera = scene.get_node("IsometricCamera")
	scene.auto_start_sidecar = false
	viewport.add_child(scene)
	scene.set_process(false)
	camera.set_process(false)
	var sky: ShaderMaterial = camera.get_node("District").mesh.material
	camera.frame_floor(bounds,0,true,true)
	camera.snap_to(bounds.get_center())
	var origin: Vector2 = sky.get_shader_parameter("camera_offset")
	var normal := camera.framing_size()
	camera.follow_to(bounds.get_center()+Vector2(2.,0.))
	camera._process(2.)
	assert(camera.framing_size() == normal)
	assert(sky.get_shader_parameter("camera_offset") != origin)
	camera.change_zoom(1)
	for resolution: Vector2i in [Vector2i(1440,1080),Vector2i(1920,1080),Vector2i(2560,1080)]:
		viewport.size = resolution
		await process_frame
		for point: Vector2 in [bounds.get_center(), bounds.position, bounds.end, Vector2(bounds.position.x,bounds.end.y)]:
			camera.snap_to(point)
			camera._process(2.)
			assert(camera.zoom_index == 2)
			for x: float in [bounds.position.x,bounds.end.x]:
				for z: float in [bounds.position.y,bounds.end.y]:
					for y: float in [0.,2.85]:
						assert(camera.is_position_in_frustum(Vector3(x,y,z)))
		print("Overview at ",resolution,"  ",camera.size)
	camera.frame_floor(Rect2(1.5,3.5,19,13),-1,false,false)
	camera.snap_to(Vector2(10,9))
	assert(camera.zoom_index == 2)
	assert(sky.get_shader_parameter("deck") == -1)
	assert(sky.get_shader_parameter("camera_offset") == Vector2.ZERO)
	assert(not sky.get_shader_parameter("animate") and not sky.get_shader_parameter("detailed"))
	camera.change_zoom(-1)
	assert(camera.framing_size() < normal)
	camera.pan_to(Vector2(-1000,1000))
	assert(camera.target_focus == Vector2(1.5,16.5))
	viewport.queue_free()
	await create_timer(.2).timeout
	print("Exterior, motion, projection, manual zoom and parallax passed")
	quit()
