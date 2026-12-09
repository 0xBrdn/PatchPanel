class_name MotionPolicy
extends RefCounted

var reduced_motion: bool = false
var reduced_flashing: bool = false


func configure(motion: bool, flashing: bool) -> void:
	reduced_motion = motion
	reduced_flashing = flashing


func allow_strobe() -> bool:
	return not reduced_flashing


func allow_shake() -> bool:
	return not reduced_motion


func allow_bob() -> bool:
	return not reduced_motion


func allow_particles() -> bool:
	return not reduced_motion


func strobe_alpha(base: float, pulse: float) -> float:
	if reduced_flashing:
		return minf(base, 0.10)
	return base + 0.12 * absf(sin(pulse))


func trauma_scale(amount: float) -> float:
	if reduced_motion:
		return 0.0
	return amount
