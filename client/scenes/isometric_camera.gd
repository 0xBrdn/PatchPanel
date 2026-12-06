extends Camera3D

const VIEW_SIZES := [10.0, 16.0, 24.0, 36.0]
const DISTANCE := 64.0

@export var smoothing_rate: float = 10.0
@export var pan_bounds := Rect2(-48.0, -48.0, 96.0, 96.0)

var zoom_index: int = 1
var target_focus := Vector2.ZERO
var focus := Vector2.ZERO


func _ready() -> void:
	projection = Camera3D.PROJECTION_ORTHOGONAL
	rotation_degrees = Vector3(-35.0, 45.0, 0.0)
	size = VIEW_SIZES[zoom_index]
	update_position()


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


func pan_to(point: Vector2) -> void:
	target_focus = point.clamp(pan_bounds.position, pan_bounds.end)


func snap_to(point: Vector2) -> void:
	pan_to(point)
	focus = target_focus
	update_position()


func _process(delta: float) -> void:
	var weight := 1.0 - exp(-smoothing_rate * delta)
	focus = focus.lerp(target_focus, weight)
	size = lerpf(size, VIEW_SIZES[zoom_index], weight)
	update_position()


func update_position() -> void:
	position = Vector3(focus.x, 0.0, focus.y) + basis.z * DISTANCE
