extends SceneTree

const RoleKeycards := preload("res://menu/role_keycards.gd")
const PatchBayMenu := preload("res://menu/patch_bay_menu.gd")
const UiTheme := preload("res://ui/ui_theme.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	var cards := RoleKeycards.new(palette, ui_theme)
	root.add_child(cards)

	var changes: Array[StringName] = []
	cards.role_changed.connect(func(role: StringName) -> void:
		changes.append(role)
	)

	cards.set_role(&"blue")
	assert(cards.is_blue())
	cards.set_role(&"red")
	assert(cards.is_red())
	assert(changes.has(&"red"))

	cards.set_role(&"blue")
	assert(cards.is_blue())

	var cards2 := RoleKeycards.new(palette, ui_theme)
	root.add_child(cards2)
	assert(cards2.get_role() == &"blue")

	cards2.set_role(&"red")
	var cards3 := RoleKeycards.new(palette, ui_theme)
	root.add_child(cards3)
	assert(cards3.get_role() == &"red")

	var menu := PatchBayMenu.new(palette, ui_theme)
	root.add_child(menu)
	menu.set_role(&"blue")
	assert(menu.get_role() == &"blue")
	menu.set_role(&"red")
	assert(menu.get_role() == &"red")

	var src := FileAccess.get_file_as_string("res://menu/role_keycards.gd")
	assert(src.find("Color(") == -1)
	assert(src.find("Color.html") == -1)

	quit(0)
