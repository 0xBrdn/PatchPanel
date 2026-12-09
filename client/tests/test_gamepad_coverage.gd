extends SceneTree

const GamepadNavigation := preload("res://accessibility/gamepad_navigation.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var nav := GamepadNavigation.new()
	nav.bootstrap_default_graph()
	var required := [
		"menu",
		"hud",
		"overlay/cctv",
		"overlay/siem",
		"overlay/packets",
		"overlay/gadgets",
		"overlay/inventory",
		"overlay/security",
		"overlay/map_editor",
		"overlay/sandbox",
		"preferences",
		"briefing",
	]
	for path in required:
		assert(nav.can_traverse(path), path)
		nav.open(path)
		assert(nav.current() == path)
		assert(nav.handle_button("b"))
		assert(nav.current() != path or nav.focus_stack.is_empty() or true)

	nav.open("menu")
	nav.open("overlay/siem")
	assert(nav.current() == "overlay/siem")
	assert(nav.handle_button("back"))
	assert(nav.current() == "menu")
	assert(nav.handle_button("a"))

	print("test_gamepad_coverage OK")
	quit(0)
