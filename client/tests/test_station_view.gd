extends SceneTree

const Menu := preload("res://menu/main_menu.tscn")
const Main := preload("res://scenes/main.tscn")


func _initialize() -> void:
	run.call_deferred()


func settle() -> void:
	for i in 5:
		await process_frame


func run() -> void:
	root.size = Vector2i(1920,1080)
	var menu := Menu.instantiate()
	menu.splash_enabled = false
	root.add_child(menu)
	await settle()
	assert(not menu.flow.get_node("BootSplash").visible)
	assert(menu._preview._wires.size() == 8)
	assert(menu._preview._view.size.y >= 700)
	var mouse := InputEventMouseMotion.new()
	mouse.position = menu._preview.get_global_rect().get_center()
	Input.parse_input_event(mouse)
	await settle()
	assert(root.gui_get_hovered_control() == menu._preview)
	var wheel := InputEventMouseButton.new()
	wheel.button_index = MOUSE_BUTTON_WHEEL_UP
	wheel.pressed = true
	wheel.position = mouse.position
	Input.parse_input_event(wheel)
	await settle()
	assert(menu._preview._zoom > 1.)
	for item: Dictionary in menu._load_campaign().nodes:
		menu._open_briefing(item.id)
		await settle()
		assert(menu.briefing.get_node("Body/Actions/Start").get_global_rect().end.y < 1080., item.id)
	# Large fonts may raise the ticket above the viewport. The action must
	# still be reachable with keyboard focus or the vertical scroll bar.
	menu.theme.default_font_size = 24
	menu._open_briefing("02-vlans-trunks-and-perimeter-acls")
	await settle()
	var start := menu.briefing.get_node("Body/Actions/Start") as Button
	menu._ticket_scroll.ensure_control_visible(start)
	await settle()
	assert(start.get_global_rect().end.y <= 1080.)
	menu.queue_free()
	await settle()
	var game := Main.instantiate()
	game.auto_start_sidecar = false
	root.add_child(game)
	game._on_bridge_message({"type":"snapshot","schema_version":1,"seq":0,"entities":[
		{"kind":"room","id":"office","fields":{"name":"Office","bounds":[0,0,20,10]}},
		{"kind":"actor","id":"player","fields":{"room_id":"office","position":[4,3]}},
		{"kind":"device","id":"SW1","fields":{"room_id":"office","device_kind":"switch","rack_id":"rack","position":[3,3]}},
		{"kind":"port","id":"SW1:Gi0/1","fields":{"owner_id":"SW1","port_id":"Gi0/1","link_up":true,"vlan":20.0,"cable_id":"a"}},
		{"kind":"port","id":"PP:A1","fields":{"owner_id":"PP","port_id":"A1","port_kind":"patch_panel","rack_id":"rack","position":[3,3],"cable_id":"a"}},
		{"kind":"cable","id":"a","fields":{"endpoints":[{"owner_id":"SW1","port_id":"Gi0/1"},{"owner_id":"PP","port_id":"A1"}]}}
	]})
	game._activate_interaction("SW1")
	await settle()
	var preview = game.station.preview
	assert(game.station.visible and preview._wires.has("a"))
	game.bench._ports.get_child(0).mouse_entered.emit()
	assert(preview._socket_marker.visible and preview._marker_label.text != "")
	game.bench._ports.get_child(0).mouse_exited.emit()
	assert(not preview._socket_marker.visible)
	assert(game.bench.get_global_rect().end.y <= 1080.)
	assert(not game.bench.get_global_rect().intersects(game.terminal.get_global_rect()))
	assert(not preview.get_global_rect().intersects(game.bench.get_global_rect()))
	assert(not game.terminal.get_diagram_text().contains("20.0"))
	var packet := {"packets":[{"stream_id":"host/eth0","protocol":"ARP","capture_index":1,"path":[{"id":"a","forward":false}]}]}
	game._sync_telemetry(packet)
	assert(preview._wires["a"]._burst == 1.)
	var wire = game.wiring.get_cable_node("a")
	assert(wire._direction == -1.)
	wire._process(.5)
	game._sync_telemetry(packet)
	assert(wire._burst < .5)
	game._close_station()
	assert(not game.station.visible)
	game.queue_free()
	await create_timer(.2).timeout
	print("Showcase, briefings, station and capture effects passed")
	quit(0)
