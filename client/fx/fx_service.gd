class_name FxService
extends Node

const MotionPolicy := preload("res://accessibility/motion_policy.gd")

const FootstepFx := preload("res://fx/footstep_fx.gd")
const CameraFeel := preload("res://fx/camera_feel.gd")
const BadgeReaderFx := preload("res://fx/badge_reader_fx.gd")
const ObjectivePulseFx := preload("res://fx/objective_pulse_fx.gd")
const DetectionVignetteFx := preload("res://fx/detection_vignette_fx.gd")

signal accessibility_changed(reduced_motion: bool, reduced_flashing: bool)
signal music_state_changed(state: String)

var reduced_motion: bool = false
var reduced_flashing: bool = false
var policy: MotionPolicy = MotionPolicy.new()
var footsteps: FootstepFx
var camera: CameraFeel
var badge: BadgeReaderFx
var objective: ObjectivePulseFx
var detection: DetectionVignetteFx


func _init(palette: Theme = null) -> void:
	footsteps = FootstepFx.new(palette)
	footsteps.name = "FootstepFx"
	add_child(footsteps)
	camera = CameraFeel.new()
	camera.name = "CameraFeel"
	add_child(camera)
	badge = BadgeReaderFx.new(palette)
	badge.name = "BadgeReaderFx"
	add_child(badge)
	objective = ObjectivePulseFx.new(palette)
	objective.name = "ObjectivePulseFx"
	add_child(objective)
	detection = DetectionVignetteFx.new(palette)
	detection.name = "DetectionVignetteFx"
	add_child(detection)
	detection.music_state_changed.connect(func(state: String) -> void:
		music_state_changed.emit(state)
	)
	_sync_access()


func configure(palette: Theme) -> void:
	footsteps.configure(palette)
	badge.configure(palette)
	objective.configure(palette)
	detection.configure(palette)


func set_accessibility(motion: bool, flashing: bool) -> void:
	reduced_motion = motion
	reduced_flashing = flashing
	policy.configure(motion, flashing)
	_sync_access()
	accessibility_changed.emit(reduced_motion, reduced_flashing)


func handle_event(event_name: String, payload: Dictionary = {}) -> void:
	match event_name:
		"FootstepEmitted":
			footsteps.on_footstep(payload)
		"BadgeScanned":
			badge.on_badge_scanned(payload)
		"ObjectiveCompleted":
			objective.on_objective_completed(payload)
		"DetectionLevelChanged":
			detection.on_detection_level_changed(payload)
		"CameraShake":
			camera.add_trauma(float(payload.get("trauma", 0.3)))
		"HitStop":
			camera.request_hit_stop(float(payload.get("ms", 40.0)))
		_:
			pass


func get_music_state() -> String:
	return detection.get_music_state()


func get_detection_grade() -> String:
	return detection.get_grade()


func _sync_access() -> void:
	footsteps.set_accessibility(reduced_motion, reduced_flashing)
	camera.set_reduced_motion(reduced_motion)
	badge.set_accessibility(reduced_motion, reduced_flashing)
	objective.set_accessibility(reduced_motion, reduced_flashing)
	detection.set_accessibility(reduced_motion, reduced_flashing)
