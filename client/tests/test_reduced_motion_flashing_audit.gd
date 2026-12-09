extends SceneTree

const MotionPolicy := preload("res://accessibility/motion_policy.gd")
const AccessibilityAudit := preload("res://accessibility/accessibility_audit.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var policy := MotionPolicy.new()
	policy.configure(false, false)
	assert(policy.allow_strobe())
	assert(policy.allow_shake())
	assert(is_equal_approx(policy.trauma_scale(0.4), 0.4))
	policy.configure(true, true)
	assert(not policy.allow_strobe())
	assert(not policy.allow_shake())
	assert(not policy.allow_bob())
	assert(not policy.allow_particles())
	assert(is_equal_approx(policy.trauma_scale(0.4), 0.0))
	assert(policy.strobe_alpha(0.22, 1.0) <= 0.10)

	var paths := [
		"res://fx/camera_feel.gd",
		"res://fx/detection_vignette_fx.gd",
		"res://fx/badge_reader_fx.gd",
		"res://fx/objective_pulse_fx.gd",
		"res://fx/footstep_fx.gd",
		"res://fx/fx_service.gd",
	]
	for path in paths:
		if FileAccess.file_exists(path):
			var src := FileAccess.get_file_as_string(path)
			assert(AccessibilityAudit.assert_fx_module_gated(src), path)

	print("test_reduced_motion_flashing_audit OK")
	quit(0)
