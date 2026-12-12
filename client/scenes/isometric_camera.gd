extends Camera3D

const VIEW_SIZES := [10.0, 16.0, 24.0, 36.0]
const DISTANCE := 64.0

@export var smoothing_rate: float = 10.0
@export var pan_bounds := Rect2(-48.0, -48.0, 96.0, 96.0)

var zoom_index: int = 1
var target_focus := Vector2.ZERO
var focus := Vector2.ZERO
var _floor := Rect2()
var _iso: Basis
var _span := Vector2.ZERO
var _aspect := 1.0
var _tracking := false
var _player := Vector2.ZERO
var _sizes := PackedFloat32Array(VIEW_SIZES)
var _backdrop: ShaderMaterial
var _parallax := true
var _last_frame := Vector3.INF


func _ready() -> void:
	projection = Camera3D.PROJECTION_ORTHOGONAL
	rotation_degrees = Vector3(-35.0, 45.0, 0.0)
	_iso = basis
	if has_node("District"):
		_backdrop = $District.mesh.material
	get_viewport().size_changed.connect(_resize)
	size = _sizes[zoom_index]
	update_position()


func frame_floor(bounds: Rect2, level: int, motion: bool, detailed: bool) -> void:
	var first := not _floor.has_area()
	_floor = bounds
	_parallax = motion
	if _backdrop:
		_backdrop.set_shader_parameter("deck", level)
		_backdrop.set_shader_parameter("animate", motion)
		_backdrop.set_shader_parameter("detailed", detailed)
	_last_frame = Vector3.INF
	if not bounds.has_area():
		_sizes = PackedFloat32Array(VIEW_SIZES)
		pan_bounds = Rect2(-48., -48., 96., 96.)
		return
	pan_bounds = bounds
	# Keep the world projection even while a rack or lift owns the camera.
	var extent := Vector3(bounds.size.x, 0., bounds.size.y)
	_span = Vector2(_iso.x.abs().dot(extent), _iso.y.abs().dot(extent))
	_resize()
	if first:
		size = framing_size()


func framing_size() -> float:
	return _sizes[zoom_index]


func _resize() -> void:
	if not _floor.has_area():
		return
	var view := get_viewport().get_visible_rect().size
	_aspect = maxf(0.25, view.x / maxf(view.y, 1.))
	# Projected floor plus the rear wall, with breathing room for the HUD.
	var overview := maxf(_span.x / _aspect, _span.y + 2.85 * _iso.y.y) * 1.13
	var normal := clampf(overview * .81, 12.5, 20.5)
	_sizes[1] = normal
	_sizes[2] = maxf(normal + 3.2, overview)
	_sizes[3] = maxf(_sizes[2] * 1.48, 28.)
	if _tracking:
		follow_to(_player)


func follow_to(point: Vector2) -> void:
	if not _floor.has_area():
		pan_to(point)
		return
	_player = point
	_tracking = true
	var center := _floor.get_center()
	var delta_pos := Vector3(point.x-center.x, 0., point.y-center.y)
	var projected := Vector2(delta_pos.dot(_iso.x), delta_pos.dot(_iso.y))
	# Stop tracking at the projected edges. Each axis is independent on ultrawide screens.
	var frame := Vector2(_aspect, 1.) * framing_size()
	var limit := (_span*.5 - frame*.30).max(Vector2.ZERO)
	var bias := 0.
	if zoom_index >= 2:
		# Overview keeps both the wall tops and the opposite corner in frame.
		limit = limit.min(((frame-_span)*.5 - Vector2(.36, 1.64)).max(Vector2.ZERO))
		bias = 1.17
	projected = projected.clamp(-limit, limit)
	var along := Vector2(_iso.x.x, _iso.x.z)
	var across := Vector2(_iso.y.x, _iso.y.z)
	var shift := along*projected.x + across*((projected.y + bias) / across.length_squared())
	target_focus = center + shift


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP:
				change_zoom(-1)
			MOUSE_BUTTON_WHEEL_DOWN:
				change_zoom(1)
			_:
				return
	elif event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_MIDDLE:
		var motion := event as InputEventMouseMotion
		var viewport_height := get_viewport().get_visible_rect().size.y
		var units_per_pixel := size / maxf(viewport_height, 1.0)
		var delta_origin := basis.x * (motion.relative.x * units_per_pixel) - basis.y * (motion.relative.y * units_per_pixel)
		var direction := -basis.z
		var delta_hit := delta_origin + direction * (-delta_origin.y / direction.y)
		pan_to(target_focus - Vector2(delta_hit.x, delta_hit.z))
	else:
		return
	get_viewport().set_input_as_handled()


func change_zoom(steps: int) -> void:
	zoom_index = clampi(zoom_index + steps, 0, VIEW_SIZES.size() - 1)
	if _tracking:
		follow_to(_player)


func pan_to(point: Vector2) -> void:
	_tracking = false
	target_focus = point.clamp(pan_bounds.position, pan_bounds.end)


func snap_to(point: Vector2) -> void:
	follow_to(point)
	focus = target_focus
	update_position()


func _process(delta: float) -> void:
	var weight := 1.0 - exp(-smoothing_rate * delta)
	focus = focus.lerp(target_focus, weight)
	size = lerpf(size, framing_size(), weight)
	update_position()


func update_position() -> void:
	position = Vector3(focus.x, 0.0, focus.y) + basis.z * DISTANCE
	if not _backdrop:
		return
	var frame := Vector3(focus.x, size, focus.y)
	if frame.is_equal_approx(_last_frame):
		return
	_last_frame = frame
	var d := focus - _floor.get_center()
	var offset := Vector3(d.x, 0., d.y)
	var scroll := Vector2(offset.dot(_iso.x), offset.dot(_iso.y))
	_backdrop.set_shader_parameter("camera_offset", scroll if _parallax else Vector2.ZERO)
	_backdrop.set_shader_parameter("panorama_scale", clampf(pow(size / 16., .42), .72, 1.58))
