class_name GamepadNavigation
extends RefCounted

signal activated(path: String)
signal went_back(path: String)

var focus_stack: Array = []
var screens: Dictionary = {}


func register_screen(path: String, actions: Array) -> void:
	screens[path] = actions.duplicate()


func open(path: String) -> void:
	if not screens.has(path):
		return
	focus_stack.append(path)
	activated.emit(path)


func current() -> String:
	if focus_stack.is_empty():
		return ""
	return str(focus_stack[focus_stack.size() - 1])


func available_actions(path: String = "") -> Array:
	var key := path if path != "" else current()
	return screens.get(key, [])


func handle_button(button: String) -> bool:
	var path := current()
	if path == "":
		return false
	if button in ["b", "start", "escape", "back"]:
		return back()
	var actions: Array = available_actions(path)
	if button in ["a", "accept"] and actions.has("confirm"):
		activated.emit(path + "/confirm")
		return true
	if button in ["x"] and actions.has("secondary"):
		activated.emit(path + "/secondary")
		return true
	if button in ["y"] and actions.has("tertiary"):
		activated.emit(path + "/tertiary")
		return true
	if button in ["lb", "rb", "left", "right", "up", "down"] and actions.has("navigate"):
		activated.emit(path + "/navigate:" + button)
		return true
	return false


func back() -> bool:
	if focus_stack.is_empty():
		return false
	var path := str(focus_stack.pop_back())
	went_back.emit(path)
	return true


func can_traverse(path: String) -> bool:
	return screens.has(path) and Array(screens[path]).has("back")


func bootstrap_default_graph() -> void:
	register_screen("menu", ["navigate", "confirm", "back"])
	register_screen("hud", ["navigate", "confirm", "back"])
	register_screen("overlay/cctv", ["navigate", "back"])
	register_screen("overlay/siem", ["navigate", "confirm", "back"])
	register_screen("overlay/packets", ["navigate", "confirm", "back"])
	register_screen("overlay/gadgets", ["navigate", "confirm", "back"])
	register_screen("overlay/inventory", ["navigate", "confirm", "back"])
	register_screen("overlay/security", ["navigate", "back"])
	register_screen("overlay/map_editor", ["navigate", "confirm", "back"])
	register_screen("overlay/sandbox", ["navigate", "confirm", "back"])
	register_screen("preferences", ["navigate", "confirm", "back"])
	register_screen("briefing", ["navigate", "confirm", "back"])
