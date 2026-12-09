class_name AnimationController
extends RefCounted

const PlayerRig := preload("res://actors/player_rig.gd")

signal state_mapped(anim: String)

var rig: PlayerRig
var _head_yaw: float = 0.0


func _init(player_rig: PlayerRig = null) -> void:
	rig = player_rig


func bind_rig(player_rig: PlayerRig) -> void:
	rig = player_rig


func apply_actor_state(state: Dictionary) -> String:
	var anim := map_state_to_animation(state)
	if rig != null:
		rig.play(anim)
	state_mapped.emit(anim)
	return anim


func map_state_to_animation(state: Dictionary) -> String:
	var action := str(state.get("action", state.get("anim", ""))).to_lower()
	if action in PlayerRig.ANIMATIONS:
		return action
	var moving := bool(state.get("moving", false))
	var speed := float(state.get("speed", 0.0))
	var sneaking := bool(state.get("sneaking", false))
	var carrying := bool(state.get("carrying", false))
	if carrying:
		return "carry"
	if action in ["type", "typing", "terminal"]:
		return "typing"
	if action in ["plug", "patch"]:
		return "plug"
	if action in ["swipe", "badge"]:
		return "swipe"
	if action in ["rack", "rack_open"]:
		return "rack_open"
	if action in ["tablet", "phone"]:
		return "tablet"
	if sneaking:
		return "sneak"
	if moving:
		if speed >= 2.5:
			return "run"
		return "walk"
	return "idle"


func turn_head_toward(noise_dir: Vector2) -> float:
	if noise_dir.length() < 0.001:
		return _head_yaw
	_head_yaw = noise_dir.angle()
	return _head_yaw


func get_head_yaw() -> float:
	return _head_yaw
