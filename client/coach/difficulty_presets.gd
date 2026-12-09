class_name DifficultyPresets
extends RefCounted

signal difficulty_changed(level: String)

const STORY := "Story"
const STANDARD := "Standard"
const EXPERT := "Expert"

var _level: String = STANDARD


func get_level() -> String:
	return _level


func set_level(level: String) -> void:
	var next := STANDARD
	match level:
		STORY, "story":
			next = STORY
		EXPERT, "expert":
			next = EXPERT
		_:
			next = STANDARD
	if next == _level:
		return
	_level = next
	difficulty_changed.emit(_level)


func timer_scale() -> float:
	match _level:
		STORY:
			return 1.50
		EXPERT:
			return 0.75
		_:
			return 1.00


func detection_scale() -> float:
	match _level:
		STORY:
			return 0.60
		EXPERT:
			return 1.40
		_:
			return 1.00


func coach_enabled() -> bool:
	return _level != EXPERT


func guidance_full() -> bool:
	return _level == STORY


func guidance_mode_name() -> String:
	match _level:
		STORY:
			return "Full"
		EXPERT:
			return "Off"
		_:
			return "Hints"
