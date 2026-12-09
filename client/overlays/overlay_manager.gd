class_name OverlayManager
extends Node

const CctvWallOverlay := preload("res://overlays/cctv_wall_overlay.gd")

signal overlay_toggled(name: String, open: bool)

var _palette: Theme
var cctv: CctvWallOverlay
var _hotkeys := {
	"cctv": KEY_V,
}


func _init(palette: Theme = null) -> void:
	_palette = palette
	cctv = CctvWallOverlay.new(palette)
	cctv.name = "CctvWallOverlay"
	add_child(cctv)


func configure(palette: Theme) -> void:
	_palette = palette
	cctv.configure(palette)


func handle_key(keycode: int) -> bool:
	if keycode == _hotkeys["cctv"]:
		cctv.toggle()
		overlay_toggled.emit("cctv", cctv.is_open())
		return true
	if cctv.is_open():
		if keycode == KEY_LEFT:
			cctv.prev_camera()
			return true
		if keycode == KEY_RIGHT:
			cctv.next_camera()
			return true
	return false


func close_all() -> void:
	cctv.set_visible_ui(false)
