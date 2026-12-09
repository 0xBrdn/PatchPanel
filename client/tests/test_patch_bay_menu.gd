extends SceneTree

const PatchBayMenu := preload("res://menu/patch_bay_menu.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)
	var menu := PatchBayMenu.new(palette, ui_theme)
	root.add_child(menu)

	assert(menu.entry_count() == 6)
	var ids := menu.get_entry_ids()
	assert(ids.has(&"continue"))
	assert(ids.has(&"missions"))
	assert(ids.has(&"sandbox"))
	assert(ids.has(&"editor"))
	assert(ids.has(&"settings"))
	assert(ids.has(&"quit"))
	assert(menu.get_node("Root/Stage/Desk") != null)
	assert(menu.get_node("Root/Stage/Rack") != null)
	assert(menu.get_focused_id() == &"continue")

	menu.focus_entry(&"settings")
	assert(menu.get_focused_id() == &"settings")
	menu.focus_next()
	assert(menu.get_focused_id() == &"quit")
	menu.focus_prev()
	assert(menu.get_focused_id() == &"settings")

	var src := FileAccess.get_file_as_string("res://menu/patch_bay_menu.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	quit(0)
