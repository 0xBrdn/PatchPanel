class_name WorldLoader
extends Node3D

signal sound(cue: String)

const Props := preload("res://props/props_v1.gd")
const Details := preload("res://world/office_details.gd")
const Structure := preload("res://world/structure_builder.gd")

const Exterior := preload("res://world/architectural_exterior.gd")
const LiftModel := preload("res://world/lift_model.gd")
var lifts := {}
var _base_floor := 0

const FLOOR_SHADER := preload("res://render/floor_panels.gdshader")

var detailed := true
var palette: Theme
var _markers: Dictionary = {}
var _focused := ""
var _goal: MeshInstance3D
var _elapsed := 0.
var _signal_tiles: Node3D
var _tile_layout: Array = []
var _animate := true
var _people := {}
var _cameras := {}
var _extras := Node3D.new()
var _rooms: Dictionary = {}
var _doors: Dictionary = {}
var _devices: Dictionary = {}

var _rooms_root: Node3D
var _doors_root: Node3D
var _devices_root: Node3D


func _init() -> void:
	_extras.name = "Details"
	add_child(_extras)

	_rooms_root = Node3D.new()
	_rooms_root.name = "Rooms"
	add_child(_rooms_root)

	_doors_root = Node3D.new()
	_doors_root.name = "Doors"
	add_child(_doors_root)

	_devices_root = Node3D.new()
	_devices_root.name = "Devices"
	add_child(_devices_root)


func clear_world() -> void:
	for container: Node3D in [_rooms_root, _doors_root, _devices_root, _extras]:
		for child in container.get_children():
			container.remove_child(child)
			child.queue_free()
	lifts.clear()
	_goal = null
	_signal_tiles = null
	_tile_layout = []
	_people.clear()
	_cameras.clear()
	_markers.clear()
	_focused = ""
	_rooms.clear()
	_doors.clear()
	_devices.clear()


func load_snapshot(snapshot: Dictionary, base_floor := 0, floor_bounds := Rect2()) -> void:
	_base_floor = base_floor
	clear_world()
	var entities: Array = snapshot.get("entities", [])
	palette = get_node("/root/Palette").theme
	_animate = not Props.Hardware.low_motion()
	var openings: Array = []
	for entity: Dictionary in entities:
		if entity.kind == "door" and entity.fields.has("position"):
			openings.append(entity.fields.position)
	var room_index := 0
	for raw: Variant in entities:
		if typeof(raw) != TYPE_DICTIONARY:
			continue
		var entity: Dictionary = raw
		var kind: String = str(entity.get("kind", ""))
		var id: String = str(entity.get("id", ""))
		var fields: Dictionary = entity.get("fields", {})
		if kind == "room":
			var node := _build_room(id, fields, room_index, openings)
			_rooms[id] = node
			_rooms_root.add_child(node)
			var bounds: Array = fields.get("bounds", [])
			if bounds.size() == 4:
				var half := Vector3(bounds[2],0,bounds[3])*.5
				preload("res://world/atmosphere.gd").install(node, palette, half, int(fields.get("floor",0)),
					get_parent().get_node_or_null("LightBudget"), _animate, detailed)
			room_index += 1
			if fields.has("lift"):
				var info: Dictionary = fields.lift
				var car := LiftModel.new()
				car.name = info.id
				car.position = Vector3(info.tile[0], 0, info.tile[1])
				_extras.add_child(car)
				car.build(palette, int(fields.floor), _animate)
				car.sound.connect(sound.emit)
				lifts[info.id] = car
				_add_marker(car, info.id, "LIFT", 3.24)
				_markers[info.id].text = "LIFT   /   B1    G    L1"
				_markers[info.id].position.z = -.79
			var fixtures: Dictionary = fields.get("fixtures", {})
			for key: String in fixtures:
				var tile: Array = fixtures[key]
				var fixture := Props.build_prop(key, palette)
				fixture.position = Vector3(tile[0], 0, tile[1]-.49)
				_add_marker(fixture, key, "STOP", 1.9)
				_extras.add_child(fixture)
		elif kind == "actor" and id != "player" and fields.has("position"):
			update_person(id, fields)
		elif kind == "camera":
			update_camera(id, fields)
		elif kind == "door":
			var node := _build_door(id, fields)
			_doors[id] = node
			_doors_root.add_child(node)
		elif kind == "device" or (kind == "port" and fields.get("port_kind") == "wall_jack"):
			var node := _build_device(id, fields)
			_devices[id] = node
			_devices_root.add_child(node)
			var device_kind: String = node.get_meta("device_kind")
			var is_rack := device_kind in ["switch", "router", "firewall"]
			var footprint := Vector2(1.85,1.55) if is_rack else Vector2(2.40,1.58)
			Props.contact_shadow(node, palette, Vector2(1.08,.61) if device_kind == "wall_jack" else footprint)
			if device_kind != "wall_jack":
				Details.pad(node,palette,is_rack)
			var short_type := "RACK" if is_rack else ("JACK" if device_kind == "wall_jack" else "TERM")
			_add_marker(node, id, short_type, 2.45 if is_rack else 1.95)
			var budget := get_parent().get_node_or_null("LightBudget")
			if budget != null:
				var light := OmniLight3D.new()
				light.position = Vector3(0,1.30,.72)
				light.light_color = palette.get_color(&"blue_team", &"Palette")
				light.light_energy = 1.24 if is_rack else .92
				light.omni_range = 3.2
				if not budget.attach(light, node, &"device"):
					light.free()
				if device_kind in ["workstation","server","laptop"]:
					var task := OmniLight3D.new()
					task.position = Vector3(-.655,1.495,.07)
					task.light_color = palette.get_color(&"warn",&"Palette")
					task.light_energy = 1.19
					task.omni_range = 1.87
					if not budget.attach(task,node,&"device"):
						task.free()

	if floor_bounds.has_area():
		var exterior := Exterior.new()
		exterior.name = "Exterior"
		_extras.add_child(exterior)
		exterior.build(floor_bounds, base_floor, palette, _animate, detailed)


func get_room_node(id: String) -> Node3D:
	return _rooms.get(id, null)


func get_door_node(id: String) -> Node3D:
	return _doors.get(id, null)


func get_device_node(id: String) -> Node3D:
	return _devices.get(id, null)


func _build_room(id: String, fields: Dictionary, index: int, openings: Array) -> Node3D:
	var node := Node3D.new()
	node.name = id
	var floor_num := int(fields.get("floor", 0))
	node.position = Vector3(index * 12.0, (floor_num - _base_floor) * 4.0, 0)
	var bounds: Array = fields.get("bounds", [])
	if bounds.size() == 4:
		var half := Vector3(float(bounds[2]), 0, float(bounds[3])) * .5
		node.position = Vector3(float(bounds[0]) - .5 + half.x, (floor_num - _base_floor) * 4.0, float(bounds[1]) - .5 + half.z)
		var floor_mat := ShaderMaterial.new()
		floor_mat.shader = FLOOR_SHADER
		floor_mat.set_shader_parameter("room_half", Vector2(half.x,half.z))
		floor_mat.set_shader_parameter("steel", palette.get_color(&"steel_500", &"Palette").lightened(.15))
		floor_mat.set_shader_parameter("deck", floor_num)
		floor_mat.set_shader_parameter("animate", _animate)
		var guide := &"ok" if floor_num < 0 else (&"warn" if floor_num > 0 else &"blue_team")
		floor_mat.set_shader_parameter("guide", palette.get_color(guide, &"Palette"))
		floor_mat.set_shader_parameter("seam", palette.get_color(&"steel_700", &"Palette"))
		Props._add_box(node, "Slab", Vector3(2*half.x,.25,2*half.z), Vector3(0,-.125,0), floor_mat)
		var wall := Props._material(palette, &"steel_500", false)
		var trim := Props._material(palette, &"steel_700", false)
		for axis in 2:
			var extent := half.x if axis == 0 else half.z
			var start := -extent
			var cuts: Array[float] = []
			for tile: Array in openings:
				var local := Vector3(float(tile[0]), 0, float(tile[1])) - node.position
				if absf(local.z + half.z if axis == 0 else local.x + half.x) <= .51:
					cuts.append(local.x if axis == 0 else local.z)
			cuts.sort()
			cuts.append(extent + .7)
			for cut: float in cuts:
				var end := minf(extent, cut - .7)
				if end > start:
					var v := Vector3.RIGHT if axis == 0 else Vector3.BACK
					var origin := Vector3(0,0,-half.z) if axis == 0 else Vector3(-half.x,0,0)
					var segment := Structure.build_wall_segment("Wall", origin+v*start, origin+v*end, wall)
					node.add_child(segment)
					Props._add_box(segment, "Skirting", Vector3(end-start,.18,.24), Vector3(0,-1.14,0), trim)
					Props._add_box(segment, "Crown", Vector3(end-start,.12,.27), Vector3(0,1.22,0), trim)
					Details.wall(segment,palette,end-start,axis==1,index+1,floor_num)
				start = cut + .7
	node.set_meta("room_name", str(fields.get("name", id)))
	node.set_meta("building_id", str(fields.get("building_id", "main")))
	node.set_meta("floor", floor_num)
	node.set_meta("ambient_light", float(fields.get("ambient_light", 1.0)))
	return node


func _add_marker(node: Node3D, id: String, kind: String, height: float) -> void:
	var label := Label3D.new()
	label.name = "Marker"
	label.text = kind + "  /  " + id
	label.position.y = height
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.pixel_size = .008
	label.no_depth_test = true
	label.font_size = 34
	label.outline_size = 9
	label.modulate = palette.get_color(&"text", &"Palette")
	label.outline_modulate = palette.get_color(&"ink", &"Palette")
	node.add_child(label)
	_markers[id] = label


func focus_target(id: String) -> void:
	if _markers.has(_focused):
		_markers[_focused].modulate = palette.get_color(&"text", &"Palette")
		_markers[_focused].scale = Vector3.ONE
	if lifts.has(_focused):
		lifts[_focused].set_open(false)
	if lifts.has(id):
		lifts[id].set_open(true)
	_focused = id
	if _markers.has(id):
		_markers[id].modulate = palette.get_color(&"blue_team", &"Palette")
		_markers[id].scale = Vector3.ONE * 1.12


func _build_door(id: String, fields: Dictionary) -> Node3D:
	var node := Node3D.new()
	node.name = id
	var tile: Array = fields.get("position", [])
	if tile.size() == 2:
		node.position = Vector3(float(tile[0]), 0, float(tile[1]))
		node.add_child(Structure.build_door_frame("Doorway", Vector3.ZERO, 1.45, 2.0, Props._material(palette, &"fog", false)))
		var a := get_room_node(str(fields.get("room_a_id", "")))
		var b := get_room_node(str(fields.get("room_b_id", "")))
		if a and b and absf(a.position.x-b.position.x) > absf(a.position.z-b.position.z):
			node.rotation.y = PI*.5
		var locked := bool(fields.get("locked",false))
		Details.doorway(node,palette,locked)
		var lamp := Props._material(palette,&"warn" if locked else &"ok",true)
		Props._add_box(node,"Indicator",Vector3(1.15,.082,.301),Vector3(0,2.25,0),lamp)
		Props._add_box(node,"Reader",Vector3(.101,.072,.296),Vector3(.835,1.10,0),lamp)
		_add_marker(node, id, "DOOR", 2.7)
	node.set_meta("room_a_id", str(fields.get("room_a_id", "")))
	node.set_meta("room_b_id", str(fields.get("room_b_id", "")))
	node.set_meta("locked", bool(fields.get("locked", false)))
	node.set_meta("required_badge_level", int(fields.get("required_badge_level", 1)))
	return node


func door_feedback(id: String, granted: bool) -> void:
	var door := get_door_node(id)
	if not door or not door.has_node("Indicator"):
		return
	var lamp := door.get_node("Indicator").material_override as StandardMaterial3D
	var resting := palette.get_color(&"warn" if door.get_meta("locked") else &"ok",&"Palette")
	lamp.emission = palette.get_color(&"ok" if granted else &"alarm",&"Palette")
	var tween := door.create_tween()
	tween.tween_interval(.69)
	tween.tween_property(lamp,"emission",resting,.31)
	if granted and _animate:
		for leaf: Node3D in [door.get_node("Left"),door.get_node("Right")]:
			var rest := leaf.position.x
			var slide := leaf.create_tween().set_trans(Tween.TRANS_CUBIC)
			slide.tween_property(leaf,"position:x",signf(rest)*1.12,.36).set_ease(Tween.EASE_OUT)
			slide.tween_interval(.93)
			slide.tween_property(leaf,"position:x",rest,.46).set_ease(Tween.EASE_IN_OUT)


func _build_device(id: String, fields: Dictionary) -> Node3D:
	var kind := str(fields.get("device_kind", fields.get("port_kind", "")))
	var node := Props.build_prop("switch_rack" if kind == "switch" else kind, palette)
	node.name = id
	var room_id: String = str(fields.get("room_id", ""))
	if _rooms.has(room_id):
		node.position = (_rooms[room_id] as Node3D).position
	var tile: Array = fields.get("position", [])
	if tile.size() == 2:
		node.position.x = float(tile[0])
		node.position.z = float(tile[1])
	node.set_meta("device_kind", kind)
	node.set_meta("room_id", room_id)
	node.set_meta("rack_id", fields.get("rack_id", null))
	node.set_meta("monitor_on", bool(fields.get("monitor_on", true)))
	node.set_meta("screen_locked", bool(fields.get("screen_locked", false)))
	return node


func show_signal_tiles(tiles: Array) -> void:
	if _tile_layout == tiles:
		return
	_tile_layout = tiles.duplicate(true)
	if _signal_tiles:
		_signal_tiles.queue_free()
	_signal_tiles = Node3D.new()
	_signal_tiles.name = "SignalTiles"
	_extras.add_child(_signal_tiles)
	var stripe := Props._material(palette, &"red_team", true)
	var base := Props._material(palette, &"ink", false)
	for tile: Array in tiles:
		var pos := Vector3(tile[0], .025, tile[1])
		Props._add_box(_signal_tiles, "Plate", Vector3(.94,.022,.94), pos, base)
		for index in 3:
			var bar := Vector3(0, .018, (index - 1)*.23)
			Props._add_box(_signal_tiles, "Band", Vector3(.79,.012,.09), pos + bar, stripe)


func guide_to(id: String) -> void:
	if _goal:
		_goal.hide()
	var device: Node3D = lifts.get(id, get_device_node(id))
	if not device:
		return
	if not _goal:
		_goal = MeshInstance3D.new()
		var ring := TorusMesh.new()
		ring.inner_radius = .91
		ring.outer_radius = .97
		ring.rings = 32
		ring.ring_segments = 6
		_goal.mesh = ring
		_goal.material_override = Props._material(palette, &"warn", true)
		_goal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_extras.add_child(_goal)
	_goal.position = device.position + Vector3.UP*.04
	_goal.show()


func update_person(id: String, fields: Dictionary) -> void:
	var tile: Array = fields.position
	var dest := Vector3(tile[0], 0, tile[1])
	if not _people.has(id):
		var body := Node3D.new()
		body.name = id
		body.position = dest
		var model := preload("res://actors/operator_model.gd").new()
		model.build(body, palette, str(fields.get("role", "")), false)
		_extras.add_child(body)
		_add_marker(body, id, "STAFF", 2.05)
		_people[id] = {"body":body, "model":model}
	_people[id].destination = dest


func _process(delta: float) -> void:
	if _animate and _goal and _goal.visible:
		_elapsed += delta
		_goal.scale = Vector3.ONE*(1.+.059*sin(_elapsed*3.4))
	for person: Dictionary in _people.values():
		var body: Node3D = person.body
		var before := body.position
		body.position = before.move_toward(person.destination, delta*3)
		var d := body.position - before
		if d.length_squared() > .00001:
			body.rotation.y = atan2(d.x, d.z)
		person.model.pose(d.length(), delta, "walk", "")


func update_camera(id: String, fields: Dictionary) -> void:
	if not _cameras.has(id):
		var camera := Node3D.new()
		camera.name = id
		camera.position = Vector3(fields.position[0], 0, fields.position[1])
		Props._add_box(camera, "Stand", Vector3(.10, 2.25, .10), Vector3(0, 1.12, 0), Props._material(palette, &"steel_500", false))
		Props._add_box(camera, "Housing", Vector3(.47, .24, .26), Vector3(.15, 2.2, 0), Props._material(palette, &"fog", false))
		Props._add_box(camera, "Lens", Vector3(.06, .16, .16), Vector3(.4, 2.2, 0), Props._material(palette, &"warn", true))
		var sector := MeshInstance3D.new()
		sector.name = "Sweep"
		var area := ImmediateMesh.new()
		var tint := Props._material(palette, &"warn", false)
		tint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		tint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		tint.albedo_color.a = .21
		tint.cull_mode = BaseMaterial3D.CULL_DISABLED
		area.surface_begin(Mesh.PRIMITIVE_TRIANGLES, tint)
		for i in 16:
			area.surface_add_vertex(Vector3.ZERO)
			for j in [i, i+1]:
				var angle := deg_to_rad(float(fields.fov)*(float(j)/16.0-.5))
				area.surface_add_vertex(Vector3(cos(angle), 0, sin(angle))*float(fields.range))
		area.surface_end()
		sector.mesh = area
		sector.position.y = .025
		sector.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		camera.add_child(sector)
		_extras.add_child(camera)
		_cameras[id] = camera
		_add_marker(camera, id, "CCTV", 2.65)
	var head: Node3D = _cameras[id]
	head.rotation.y = -deg_to_rad(float(fields.heading))
	_markers[id].text = "CCTV  /  %s  ·  %s" % [id, fields.state]
