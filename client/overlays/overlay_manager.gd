class_name OverlayManager
extends Node

const CctvWallOverlay := preload("res://overlays/cctv_wall_overlay.gd")
const SiemConsoleOverlay := preload("res://overlays/siem_console_overlay.gd")
const PacketInspectorOverlay := preload("res://overlays/packet_inspector_overlay.gd")
const GadgetWheelOverlay := preload("res://overlays/gadget_wheel_overlay.gd")
const InventoryOverlay := preload("res://overlays/inventory_overlay.gd")
const SecurityPanelOverlay := preload("res://overlays/security_panel_overlay.gd")
const MapEditorOverlay := preload("res://overlays/map_editor_overlay.gd")
const SandboxOverlay := preload("res://overlays/sandbox_overlay.gd")

signal overlay_toggled(name: String, open: bool)

var _palette: Theme
var cctv: CctvWallOverlay
var siem: SiemConsoleOverlay
var packets: PacketInspectorOverlay
var gadgets: GadgetWheelOverlay
var inventory: InventoryOverlay
var security: SecurityPanelOverlay
var map_editor: MapEditorOverlay
var sandbox: SandboxOverlay


func _init(palette: Theme = null) -> void:
	_palette = palette
	cctv = CctvWallOverlay.new(palette)
	cctv.name = "CctvWallOverlay"
	add_child(cctv)
	siem = SiemConsoleOverlay.new(palette)
	siem.name = "SiemConsoleOverlay"
	add_child(siem)
	packets = PacketInspectorOverlay.new(palette)
	packets.name = "PacketInspectorOverlay"
	add_child(packets)
	gadgets = GadgetWheelOverlay.new(palette)
	gadgets.name = "GadgetWheelOverlay"
	add_child(gadgets)
	inventory = InventoryOverlay.new(palette)
	inventory.name = "InventoryOverlay"
	add_child(inventory)
	security = SecurityPanelOverlay.new(palette)
	security.name = "SecurityPanelOverlay"
	add_child(security)
	map_editor = MapEditorOverlay.new(palette)
	map_editor.name = "MapEditorOverlay"
	add_child(map_editor)
	sandbox = SandboxOverlay.new(palette)
	sandbox.name = "SandboxOverlay"
	add_child(sandbox)


func configure(palette: Theme) -> void:
	_palette = palette
	cctv.configure(palette)
	siem.configure(palette)
	packets.configure(palette)
	gadgets.configure(palette)
	inventory.configure(palette)
	security.configure(palette)
	map_editor.configure(palette)
	sandbox.configure(palette)


func handle_key(keycode: int) -> bool:
	if keycode == KEY_V:
		cctv.toggle()
		overlay_toggled.emit("cctv", cctv.is_open())
		return true
	if keycode == KEY_F4:
		siem.toggle()
		overlay_toggled.emit("siem", siem.is_open())
		return true
	if keycode == KEY_P:
		packets.toggle()
		overlay_toggled.emit("packets", packets.is_open())
		return true
	if keycode == KEY_G:
		gadgets.toggle()
		overlay_toggled.emit("gadgets", gadgets.is_open())
		return true
	if keycode == KEY_I:
		inventory.toggle()
		overlay_toggled.emit("inventory", inventory.is_open())
		return true
	if keycode == KEY_F3:
		security.toggle()
		overlay_toggled.emit("security", security.is_open())
		return true
	if keycode == KEY_F5:
		map_editor.toggle()
		overlay_toggled.emit("map_editor", map_editor.is_open())
		return true
	if keycode == KEY_F6:
		sandbox.toggle()
		overlay_toggled.emit("sandbox", sandbox.is_open())
		return true
	if cctv.is_open() and keycode == KEY_LEFT:
		cctv.prev_camera()
		return true
	if cctv.is_open() and keycode == KEY_RIGHT:
		cctv.next_camera()
		return true
	if siem.is_open() and keycode == KEY_TAB:
		siem.cycle_filter()
		return true
	if siem.is_open() and (keycode == KEY_ENTER or keycode == KEY_KP_ENTER):
		siem.activate_selected(0)
		return true
	if packets.is_open() and keycode == KEY_TAB:
		packets.cycle_protocol_filter()
		return true
	if packets.is_open() and (keycode == KEY_ENTER or keycode == KEY_KP_ENTER):
		packets.follow_selected(0)
		return true
	if packets.is_open() and keycode == KEY_ESCAPE:
		packets.clear_follow()
		return true
	if gadgets.is_open() and keycode == KEY_UP:
		gadgets.move_selection(-1)
		return true
	if gadgets.is_open() and keycode == KEY_DOWN:
		gadgets.move_selection(1)
		return true
	if gadgets.is_open() and (keycode == KEY_ENTER or keycode == KEY_KP_ENTER):
		gadgets.confirm_selection()
		return true
	if inventory.is_open() and keycode == KEY_UP:
		inventory.move_selection(-1)
		return true
	if inventory.is_open() and keycode == KEY_DOWN:
		inventory.move_selection(1)
		return true
	if inventory.is_open() and (keycode == KEY_ENTER or keycode == KEY_KP_ENTER):
		inventory.quick_use()
		return true
	if security.is_open() and keycode == KEY_TAB:
		security.cycle_tab()
		return true
	return false


func close_all() -> void:
	cctv.set_visible_ui(false)
	siem.set_visible_ui(false)
	packets.set_visible_ui(false)
	gadgets.set_visible_ui(false)
	inventory.set_visible_ui(false)
	security.set_visible_ui(false)
	map_editor.set_visible_ui(false)
	sandbox.set_visible_ui(false)
