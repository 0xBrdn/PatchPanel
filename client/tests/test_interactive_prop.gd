extends SceneTree

const InteractiveProp := preload("res://decor/interactive_prop.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var prop := InteractiveProp.new(palette, "printers")
	root.add_child(prop)
	assert(prop.get_state() == "idle")
	prop.set_state("hover_outline")
	assert(prop.get_state() == "hover_outline")
	assert(prop.get_node("Outline").visible)
	prop.set_state("active")
	prop.set_state("alert")
	assert(prop.get_state() == "alert")
	prop.set_state("broken")
	assert(prop.get_state() == "broken")

	var src := FileAccess.get_file_as_string("res://decor/interactive_prop.gd")
	assert(src.find("Color(") == -1)

	quit(0)
