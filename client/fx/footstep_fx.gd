class_name FootstepFx
extends Node2D

signal footstep_played(surface: String)

const SURFACE_TOKENS := {
	"carpet": &"steel_900",
	"tile": &"steel_700",
	"concrete": &"steel_700",
	"metal": &"steel_500",
	"default": &"fog",
}

var _palette: Theme
var _reduced_motion: bool = false
var _last_surface: String = ""
var _ripple: Polygon2D
var _play_count: int = 0
var _fade: Tween


func _init(palette: Theme = null) -> void:
	_palette = palette
	_ripple = Polygon2D.new()
	_ripple.name = "Ripple"
	_ripple.polygon = PackedVector2Array([
		Vector2(-6, -2), Vector2(6, -2), Vector2(6, 2), Vector2(-6, 2)
	])
	_ripple.visible = false
	add_child(_ripple)


func configure(palette: Theme) -> void:
	_palette = palette


func set_accessibility(reduced_motion: bool, _reduced_flashing: bool) -> void:
	_reduced_motion = reduced_motion
	if _reduced_motion:
		_ripple.visible = false


func on_footstep(payload: Dictionary) -> void:
	var surface := str(payload.get("surface", payload.get("material", "default"))).to_lower()
	if surface.is_empty():
		surface = "default"
	_last_surface = surface
	_play_count += 1
	if _reduced_motion:
		footstep_played.emit(surface)
		return
	var pos: Variant = payload.get("position")
	if pos is Array and pos.size() >= 2:
		var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
		pos = camera.unproject_position(Vector3(pos[0], .01, pos[1])) if camera else Vector2(pos[0], pos[1])
	if pos is not Vector2:
		pos = Vector2(float(payload.get("x", 0.0)), float(payload.get("y", 0.0)))
	_ripple.position = pos
	_ripple.modulate.a = 1.0
	if _fade:
		_fade.kill()
	if is_inside_tree():
		_fade = create_tween()
		_fade.tween_property(_ripple, "modulate:a", 0.0, .23)
	_ripple.visible = true
	_apply_surface(surface)
	footstep_played.emit(surface)


func get_last_surface() -> String:
	return _last_surface


func play_count() -> int:
	return _play_count


func _apply_surface(surface: String) -> void:
	if _palette == null:
		return
	var token: StringName = SURFACE_TOKENS.get(surface, SURFACE_TOKENS["default"])
	var c: Color = _palette.get_color(token, &"Palette")
	c.a = 0.45
	_ripple.color = c
