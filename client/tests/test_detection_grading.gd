extends SceneTree

const DetectionGrading := preload("res://actors/detection_grading.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var grading := DetectionGrading.new(palette)
	root.add_child(grading)
	assert(grading.get_grade() == "normal")
	grading.set_grade("elevated")
	assert(grading.get_grade() == "elevated")
	grading.set_grade("lockdown")
	assert(grading.is_strobing_enabled())
	grading.set_reduced_flashing(true)
	assert(not grading.is_strobing_enabled())
	assert(grading.is_reduced_flashing())

	var src := FileAccess.get_file_as_string("res://actors/detection_grading.gd")
	assert(src.find("Color(") == -1)

	quit(0)
