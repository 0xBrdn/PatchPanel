extends SceneTree

const DifficultyPresets := preload("res://coach/difficulty_presets.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var d := DifficultyPresets.new()
	assert(d.get_level() == "Standard")
	assert(d.coach_enabled())
	assert(not d.guidance_full())

	d.set_level("Story")
	assert(d.get_level() == "Story")
	assert(d.coach_enabled())
	assert(d.guidance_full())
	assert(d.timer_scale() > 1.0)
	assert(d.detection_scale() < 1.0)
	assert(d.guidance_mode_name() == "Full")

	d.set_level("Expert")
	assert(d.get_level() == "Expert")
	assert(not d.coach_enabled())
	assert(not d.guidance_full())
	assert(d.timer_scale() < 1.0)
	assert(d.detection_scale() > 1.0)
	assert(d.guidance_mode_name() == "Off")

	var src := FileAccess.get_file_as_string("res://coach/difficulty_presets.gd")
	assert(src.find("Color(") == -1)

	quit(0)
