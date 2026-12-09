extends SceneTree

const GadgetWheelOverlay := preload("res://overlays/gadget_wheel_overlay.gd")
const InventoryOverlay := preload("res://overlays/inventory_overlay.gd")
const OverlayManager := preload("res://overlays/overlay_manager.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette := Theme.new()
	for token in [&"panel", &"ink", &"mute", &"accent"]:
		palette.set_color(token, &"Palette", Color(0.2, 0.2, 0.2, 1.0))

	var wheel := GadgetWheelOverlay.new(palette)
	root.add_child(wheel)
	wheel.set_gadgets([
		{"id": "badusb", "label": "BadUSB"},
		{"id": "jammer", "label": "Jammer"},
	])
	assert(wheel.get_selected_id() == "badusb")
	wheel.move_selection(1)
	assert(wheel.get_selected_id() == "jammer")
	var picked := []
	wheel.gadget_selected.connect(func(id): picked.append(id))
	wheel.confirm_selection()
	assert(picked == ["jammer"])
	assert(not wheel.is_open())

	var inv := InventoryOverlay.new(palette)
	root.add_child(inv)
	inv.set_items([
		{"id": "badge", "label": "Cloned badge", "durability": 80},
		{"id": "cable", "label": "Patch cable", "durability": 100},
	])
	var used := []
	inv.item_used.connect(func(id): used.append(id))
	inv.quick_use()
	assert(used == ["badge"])

	var mgr := OverlayManager.new(palette)
	root.add_child(mgr)
	assert(mgr.handle_key(KEY_G))
	assert(mgr.gadgets.is_open())
	assert(mgr.handle_key(KEY_I))
	assert(mgr.inventory.is_open())

	var src1 := FileAccess.get_file_as_string("res://overlays/gadget_wheel_overlay.gd")
	var src2 := FileAccess.get_file_as_string("res://overlays/inventory_overlay.gd")
	assert(src1.find("Color(0.") == -1)
	assert(src2.find("Color(0.") == -1)

	print("test_gadget_inventory_overlays OK")
	quit(0)
