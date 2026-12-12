extends SubViewportContainer
## Render the actual playable rig in isolation. Hidden previews cost no frames.
const Model := preload("res://actors/operator_model.gd")
const Fabrication := preload("res://props/fabrication.gd")

var _view := SubViewport.new()
var _pivot := Node3D.new()
var _model: Model
var _actor: Node3D
var _stand: Node3D
var walking := false
var reduced_motion := false


func _init() -> void:
	custom_minimum_size = Vector2(180, 236)
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	add_child(_view)
	_view.add_child(_pivot)
	_pivot.rotation.y = -.45
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.18
	camera.position = Vector3(0, 1.49, 4)
	camera.rotation.x = -.168
	_view.add_child(camera)
	for yaw: float in [-.67, 2.35]:
		var softbox := DirectionalLight3D.new()
		softbox.rotation = Vector3(-.6, yaw, 0)
		softbox.light_energy = 1.65 if yaw < 0 else 2.3
		_view.add_child(softbox)
	visibility_changed.connect(_refresh)
	_refresh()


func _refresh() -> void:
	set_process(is_visible_in_tree() and _model != null)
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if is_processing() else SubViewport.UPDATE_DISABLED


func _make_stand(palette: Theme) -> void:
	_stand = Node3D.new()
	_view.add_child(_stand)
	var fab := Fabrication.new(_stand, palette)
	fab.drum(.88, .066, Vector3(0, -.064, 0), fab.finish(&"steel_500"))
	fab.drum(.84, .018, Vector3(0, -.026, 0), fab.finish(&"blue_team", 1.15))
	fab.drum(.816, .022, Vector3(0, -.012, 0), fab.finish(&"steel_900"))
	for i in 48:
		var angle := TAU * i / 48.
		var major := i % 6 == 0
		fab.part(Vector3(.012, .005, .092 if major else .04),
			Vector3(.738*sin(angle), 0, .738*cos(angle)),
			fab.finish(&"fog" if major else &"steel_500"), Vector3(0, angle, 0))
	fab.flush()


func display(palette: Theme, role: String, style: Dictionary, low_motion: bool) -> void:
	if not _stand:
		_make_stand(palette)
	reduced_motion = low_motion
	if _actor:
		_actor.free()
	_actor = Node3D.new()
	_pivot.add_child(_actor)
	_model = Model.new()
	_model.build(_actor, palette, role, true, style)
	_refresh()


func turn(direction: int) -> void:
	_pivot.rotate_y(direction * PI / 4.)


func _process(delta: float) -> void:
	if walking or not reduced_motion:
		_model.pose(delta * 2.2 if walking else 0., delta, "walk", "")
