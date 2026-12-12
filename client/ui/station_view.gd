extends Control
## Dedicated hardware inspection space, underneath the keyboard and patch controls.
const Preview := preload("res://ui/device_preview.gd")
const Hardware := preload("res://props/hardware.gd")
const Wiring := preload("res://cables/cable_renderer.gd")

var preview := Preview.new()
var _label := Label.new()
var _hint := Label.new()
var _stats := Label.new()
var _last_frame := Label.new()
var _back: ColorRect
var _target := ""
var _palette: Theme
var _fade: Tween
var _reversed := {}
var _sockets := {}


func _init() -> void:
	name = "Station"
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_back = Preview.backdrop(self,Vector2(.192,.352))
	preview.name = "Hardware"
	add_child(preview)
	for label in [_label,_stats,_hint,_last_frame]:
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(label)
	_label.add_theme_font_size_override("font_size",28)
	_hint.text = "Drag to rotate    /    Scroll to zoom    /    Double-click to reset"
	_hint.add_theme_font_size_override("font_size",15)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	hide()


static func place(control: Control, left: float, top: float, right: float, bottom: float) -> void:
	control.anchor_left = left
	control.anchor_top = top
	control.anchor_right = right
	control.anchor_bottom = bottom
	control.offset_left = 0
	control.offset_top = 0
	control.offset_right = 0
	control.offset_bottom = 0


func present(id: String, kind: String, palette: Theme, bench: Control, coach: Control, terminal: Control) -> void:
	_target = id
	_palette = palette
	theme = bench.theme
	var jack := kind == "wall_jack"
	var end := .56 if jack else .358
	_back.material.set_shader_parameter("focus",Vector2(.297,.50) if jack else Vector2(.19,.35))
	_label.text = "%s     /     %s" % [kind.to_upper().replace("_"," "),id]
	_label.add_theme_color_override("font_color",palette.get_color("text","Palette"))
	_hint.add_theme_color_override("font_color",palette.get_color("fog","Palette"))
	place(_label,.033,.087,end,.13)
	place(_stats,.033,.138,end,.167)
	place(_last_frame,.033,.138,end,.167)
	_last_frame.text = ""
	_last_frame.add_theme_color_override("font_color",palette.get_color("ok","Palette"))
	place(preview,.024,.166,end,.852 if jack else .57)
	place(_hint,.024,.872 if jack else .575,end,.91 if jack else .605)
	if jack:
		place(bench,.6,.293,.943,.293)
	else:
		place(bench,.026,.625,.36,.971)
	place(coach,.60 if jack else .382,.742 if jack else .769,.943 if jack else .973,.971)
	place(terminal,.382,.087,.973,.746 if coach.visible else .971)
	show()
	preview.inspect(kind,palette)
	if _fade:
		_fade.kill()
	if not Hardware.low_motion():
		modulate.a = .0
		_fade = create_tween()
		_fade.tween_property(self,"modulate:a",1.,.16)
	else:
		modulate.a = 1.


func sync_ports(store, positions: Dictionary, origin: Vector3, vlans: Dictionary, active: Dictionary) -> void:
	if not visible:
		return
	var rack: Variant = store.get_fields("device",_target).get("rack_id")
	var local := {}
	var indicators: Array[Dictionary] = []
	var count := 0
	for entry: Dictionary in store.entities_of_kind("port"):
		var f: Dictionary = entry.fields
		if f.owner_id == _target or (rack != null and rack == f.get("rack_id")):
			if positions.has(entry.id):
				local[entry.id] = positions[entry.id]-origin
				indicators.append({"pos":local[entry.id],"used":f.get("cable_id") != null,
					"up":active.has(f.get("cable_id"))})
			if f.get("cable_id") != null:
				count += 1
	_stats.text = "%d   /   %d    PORTS OCCUPIED" % [count,local.size()]
	_stats.add_theme_color_override("font_color",_palette.get_color("blue_team","Palette"))
	_sockets = local
	preview.clear_leads()
	preview.set_indicators(indicators,_palette)
	_reversed.clear()
	for cable: Dictionary in store.entities_of_kind("cable"):
		var ends: Array = cable.fields.endpoints
		if ends.is_empty():
			continue
		var first := Wiring._endpoint_key(ends[0])
		var last := Wiring._endpoint_key(ends[1]) if ends.size() > 1 else ""
		if not local.has(first) and not local.has(last):
			continue
		var reverse := not local.has(first)
		var a: Vector3 = local[last if reverse else first]
		var b: Vector3 = local.get(first if reverse else last,Vector3.INF)
		_reversed[cable.id] = reverse
		preview.add_lead(cable.id,a,b,int(vlans.get(cable.id,0)),active.has(cable.id))


func signal_frame(id: String, forward: bool, protocol: String) -> void:
	if visible and _reversed.has(id):
		_last_frame.text = "LAST FRAME    /    " + protocol
		preview.signal_frame(id,forward != _reversed[id])

func highlight_socket(id: String) -> void:
	if visible:
		preview.highlight_socket(id if _sockets.has(id) else "",_sockets.get(id,Vector3.ZERO))
