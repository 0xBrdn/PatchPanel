extends SubViewportContainer
## Isolated turntable. The same geometry and socket coordinates are used on the floor.
const Props := preload("res://props/props_v1.gd")
const Hardware := preload("res://props/hardware.gd")
const Fabrication := preload("res://props/fabrication.gd")
const Cable := preload("res://cables/routed_cable.gd")
const Sleeve := preload("res://cables/sleeve.gd")

var _view := SubViewport.new()
var _camera := Camera3D.new()
var _turntable := Node3D.new()
var _patches := Node3D.new()
var _equipment: Node3D
var _moving := true
var _dragging := false
var _angle := -.39
var _clock := 0.0
var _kind := ""
var _height := 2.85
var _zoom := 1.0
var _wires := {}
var _socket_marker := Node3D.new()
var _indicators := Node3D.new()
var _marker_label := Label3D.new()


static func backdrop(parent: Control, center := Vector2(.682,.47)) -> ColorRect:
	var rect := ColorRect.new()
	rect.name = "Blueprint"
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://render/blueprint.gdshader")
	mat.set_shader_parameter("focus",center)
	mat.set_shader_parameter("animate",not Hardware.low_motion())
	rect.material = mat
	parent.add_child(rect)
	return rect


func _init() -> void:
	stretch = true
	_moving = not Hardware.low_motion()
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_2X
	_view.handle_input_locally = false
	add_child(_view)
	_view.add_child(_camera)
	_view.add_child(_turntable)
	_turntable.add_child(_patches)
	_turntable.add_child(_socket_marker)
	_turntable.add_child(_indicators)
	_turntable.add_child(_marker_label)
	_socket_marker.hide()
	_marker_label.hide()
	var env := Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_energy = .54
	env.glow_enabled = true
	env.glow_intensity = .58
	env.glow_bloom = .09
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	_camera.environment = env
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	resized.connect(_fit)
	visibility_changed.connect(_visibility)


func _light(rotation_deg: Vector3, color: Color, energy: float) -> void:
	var light := DirectionalLight3D.new()
	light.rotation_degrees = rotation_deg
	light.light_color = color
	light.light_energy = energy
	_view.add_child(light)


func _visibility() -> void:
	_dragging = false
	_turntable.process_mode = Node.PROCESS_MODE_INHERIT if is_visible_in_tree() else Node.PROCESS_MODE_DISABLED
	_view.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE if is_visible_in_tree() else SubViewport.UPDATE_DISABLED
	set_process(is_visible_in_tree() and _moving)


func _ready() -> void:
	_visibility()


func inspect(kind: String, palette: Theme, showcase := false) -> void:
	_moving = not Hardware.low_motion()
	_visibility()
	clear_leads()
	if _equipment:
		_turntable.remove_child(_equipment)
		_equipment.queue_free()
	if _kind.is_empty():
		var marker := Fabrication.new(_socket_marker,palette)
		var gold := marker.finish(&"warn",2.4)
		for side in [-1,1]:
			marker.part(Vector3(.129,.012,.014),Vector3(0,.068*side,0),gold)
			marker.part(Vector3(.012,.14,.014),Vector3(.069*side,0,0),gold)
		marker.flush()
		_marker_label.fixed_size = true
		_marker_label.font_size = 20
		_marker_label.outline_size = 9
		_marker_label.pixel_size = .0018
		_marker_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		_marker_label.modulate = palette.get_color(&"warn",&"Palette")
		_marker_label.outline_modulate = palette.get_color(&"ink",&"Palette")
		_marker_label.no_depth_test = true
		var white := palette.get_color(&"text",&"Palette")
		_camera.environment.ambient_light_color = white.lerp(palette.get_color(&"fog",&"Palette"),.42)
		_light(Vector3(-42,-32,0),white,1.8)
		_light(Vector3(-25,127,0),palette.get_color(&"blue_team",&"Palette"),2.8)
		_light(Vector3(-10,65,0),palette.get_color(&"warn",&"Palette").lerp(white,.38),.87)
	_kind = kind
	_angle = -.39 if showcase else -.237
	_zoom = 1.
	_clock = 0.
	var rack := kind in ["switch","switch_rack","router","firewall"]
	_equipment = Props.build_prop("switch_rack" if rack else kind, palette)
	_turntable.add_child(_equipment)
	var fab := Fabrication.new(_equipment,palette)
	var radius := .81 if kind == "wall_jack" else 1.04
	fab.drum(radius,.046,Vector3(0,-.076,0),fab.finish(&"blue_team",.78))
	fab.drum(radius+.014,.065,Vector3(0,-.03,0),fab.finish(&"steel_700"))
	fab.drum(radius+.018,.062,Vector3(0,-.124,0),fab.finish(&"ink"))
	for i in 64:
		var a := i*TAU/64
		fab.part(Vector3(.017,.004,.064 if i%4 == 0 else .03),Vector3(sin(a),0,cos(a))*(radius-.065),fab.finish(&"fog",.34), Vector3(0,a,0))
	fab.flush()
	Props.contact_shadow(_equipment,palette,Vector2(1.62,1.33))
	var target := Vector3(0,.95 if rack else (.60 if kind == "wall_jack" else .76),0)
	_height = 2.79 if rack else (1.96 if kind == "wall_jack" else 2.48)
	_camera.position = target + Vector3(0,1.49 if rack else 1.87,6.1)
	_camera.look_at_from_position(_camera.position, target)
	_turntable.rotation.y = _angle
	_fit()
	if showcase and rack:
		var destinations := [2,0,5,1,6,3,7,4]
		var colors := [1,3,6,2,0,1,2,4]
		for i in 8:
			var end := int(destinations[i]) + (8 if i%3 == 0 else 0)
			add_lead("Demo%d" % i,Hardware.socket(i,true),Hardware.socket(end),colors[i],true)


func highlight_socket(id: String, socket: Vector3 = Vector3.ZERO) -> void:
	_socket_marker.visible = not id.is_empty()
	_marker_label.visible = _socket_marker.visible
	if id.is_empty():
		return
	var radius := 2.67 if _kind == "wall_jack" else 1.
	_socket_marker.scale = Vector3.ONE*radius
	_socket_marker.position = socket + Vector3.BACK*.056
	_marker_label.text = id
	_marker_label.position = socket + Vector3(0,.163*radius,.159)


func set_indicators(ports: Array[Dictionary], palette: Theme) -> void:
	for child in _indicators.get_children():
		_indicators.remove_child(child)
		child.queue_free()
	var indicators := Fabrication.new(_indicators,palette)
	for port: Dictionary in ports:
		var token := &"ok" if port.up else (&"warn" if port.used else &"fog")
		var pos: Vector3 = port.pos
		var rack := _kind in ["switch","switch_rack","firewall","router"]
		var led := Vector3(.046,.016,.018) if rack else Vector3(.074,.023,.02)
		indicators.part(led,pos+Vector3(0,.054 if rack else .09,.007),indicators.finish(token,2.1 if port.up else .45))
	indicators.flush()


func clear_leads() -> void:
	highlight_socket("")
	for child in _patches.get_children():
		_patches.remove_child(child)
		child.queue_free()
	_wires.clear()


func add_lead(id: String, a: Vector3, b: Vector3, slot: int, linked: bool) -> void:
	var cable := Cable.new()
	cable.name = id
	cable.vlan_slot = posmod(slot,8)
	cable.radius = .019 if _kind != "wall_jack" else .036
	cable.linked = linked
	cable.traffic = .57 if linked and _moving else 0.0
	var lane := _wires.size()%8
	if b.is_finite():
		cable.route = Sleeve.loop(a,b,.30+lane*.036,.34+.052*lane)
	else:
		var side := -.73 if a.x <= 0 else .73
		var knee := Vector3(side,.15,.61)
		cable.route = Sleeve.fillet(PackedVector3Array([a,a+Vector3.BACK*.23, knee+Vector3.UP*.15,knee,Vector3(side,.08,-.24)]))
	_patches.add_child(cable)
	_wires[id] = cable


func signal_frame(id: String, forward: bool) -> void:
	if _wires.has(id):
		_wires[id].signal_frame(forward)


func _fit() -> void:
	_camera.size = maxf(_height, 2.28*size.y/maxf(1.,size.x)) / _zoom


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
			if event.double_click:
				_angle = -.237
				_zoom = 1.
		elif event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			_zoom = clampf(_zoom + (.12 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -.12), .86, 1.85)
		_fit()
	elif event is InputEventMouseMotion and _dragging:
		_angle += event.relative.x*.009
	_turntable.rotation.y = _angle


func _process(delta: float) -> void:
	if not _dragging:
		_clock += delta
		_turntable.rotation.y = _angle + .113*sin(_clock*.49)
