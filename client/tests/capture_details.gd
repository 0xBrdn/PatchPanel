extends SceneTree
## Cinematic inserts shot in a controlled room with the shipping meshes, rigs and shaders.
## No mission, input bindings or user progress are modified.

const Office := preload("res://tests/office_fixture.gd")
const Rig := preload("res://actors/operator_model.gd")
const Cable := preload("res://cables/routed_cable.gd")
const Sleeve := preload("res://cables/sleeve.gd")
const Hardware := preload("res://props/hardware.gd")
const TAKES := ["fabric", "rotors", "console", "plug", "looks", "sweep", "visor"]
const FRAMES := 84
const STYLES := [
	{"jacket":"steel_500", "lights":"blue_team", "headgear":"cap", "equipment":"radio"},
	{"jacket":"warn", "lights":"warn", "headgear":"hardhat", "equipment":"vest"},
	{"jacket":"text", "lights":"ok", "headgear":"hood", "equipment":"vest"},
	{"jacket":"steel_900", "lights":"red_team", "headgear":"hood", "equipment":"light"},
]

var scene: Node3D
var lens: Camera3D
var dof := CameraAttributesPractical.new()
var actors: Array[Node3D] = []
var rigs: Array = []
var cords: Array = []
var plug: Node3D
var port: Node3D
var rack: Node3D
var desk: Node3D
var edge: OmniLight3D
var palette: Theme


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var take := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--take="):
			take = arg.trim_prefix("--take=")
	var dry := "--rehearse" in OS.get_cmdline_user_args()
	if not take in TAKES or (not dry and (RenderingServer.is_render_loop_enabled() or
			DisplayServer.get_name() == "headless" or RenderingServer.get_current_rendering_method() != "forward_plus")):
		push_error("Use Forward+ with --fixed-fps 30 --disable-render-loop and a detail take.")
		quit(1)
		return
	var dest := ProjectSettings.globalize_path("res://../build/trailer/" + take)
	if not dry and DirAccess.make_dir_recursive_absolute(dest) != OK:
		quit(1)
		return
	setup(take)
	await process_frame
	for i in FRAMES:
		var t := float(i) / (FRAMES - 1)
		frame(take, i, t)
		if not dry:
			if i == 0:
				RenderingServer.force_draw(false, 0)
				RenderingServer.force_draw(false, 0)
			RenderingServer.force_draw(false, 1.0/30.0)
			var image := root.get_texture().get_image()
			if image == null or image.is_empty() or image.save_jpg(dest.path_join("%03d.jpg" % i), .986) != OK:
				push_error("Could not save frame")
				quit(1)
				return
		if i % 12 == 0:
			print(take, " ", i, " / ", FRAMES)
		await process_frame
	# Fixed-step rendering can finish before the audio thread drains the room loops.
	var loops: Array[WeakRef] = []
	for player in scene.audio.get_children():
		if player is AudioStreamPlayer and player.stream:
			loops.append(weakref(player.stream))
	scene.queue_free()
	await process_frame
	var deadline := Time.get_ticks_msec() + 3000
	while loops.any(func(ref: WeakRef) -> bool: return ref.get_ref() != null):
		if Time.get_ticks_msec() >= deadline:
			push_error("Audio streams still active after the last frame")
			quit(1)
			return
		OS.delay_msec(8)
		await process_frame
	quit()


func lamp(at: Vector3, token: StringName, energy: float, reach: float) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.light_color = palette.get_color(token, &"Palette")
	light.light_energy = energy
	light.omni_range = reach
	light.position = at
	scene.add_child(light)
	return light


func setup(take: String) -> void:
	scene = Office.spawn(root)
	scene.set_process(false)
	scene.get_node("HUD").hide()
	lens = scene.get_node("IsometricCamera")
	lens.set_process(false)
	lens.get_node("District").hide()
	lens.projection = Camera3D.PROJECTION_PERSPECTIVE
	lens.near = .018
	lens.far = 60
	lens.attributes = dof
	dof.dof_blur_far_enabled = true
	dof.dof_blur_near_enabled = true
	dof.dof_blur_amount = .055
	var environment: Environment = scene.get_node("WorldEnvironment").environment
	environment.glow_intensity = .76
	environment.ambient_light_energy = .23
	environment.ssao_enabled = true
	environment.ssao_radius = .38
	environment.ssao_intensity = 1.25
	palette = root.get_node("Palette").theme
	var loader = scene.world_loader
	rack = loader.get_device_node("SW1")
	desk = loader.get_device_node("desk-pc")
	port = loader.get_device_node("J1")
	for node: Label3D in scene.find_children("*","Label3D",true,false):
		if node.name == "Marker":
			node.hide()
	for device in [port, desk, rack]:
		for child in device.get_children():
			if child is OmniLight3D:
				child.light_energy *= .27
	edge = lamp(Vector3.ZERO, &"red_team", 1.35, 3.8)
	match take:
		"fabric", "rotors":
			for j in [0, 1, 3, 5, 6, 7]:
				var cord := Cable.new()
				cord.radius = .019
				cord.vlan_slot = [0, 3, 2, 0, 0, 1, 4, 0][j]
				cord.traffic = .34
				cord.route = Sleeve.loop(Hardware.socket(j,true), Hardware.socket(j+8), .23+.021*j, .25+.015*j)
				rack.add_child(cord)
				cords.append(cord)
			lamp(rack.position+Vector3(-.72,.83,.94),&"blue_team",.48,1.8)
		"console":
			lamp(desk.position+Vector3(0,1.26,.17),&"blue_team",.15,.84)
		"plug":
			plug = Cable.new()
			plug.radius = .052
			plug.route = PackedVector3Array([Vector3.ZERO,Vector3(0,0,.4),Vector3(-.08,-.08,.65),Vector3(-.48,-.64,1.57),Vector3(-1,-1.06,2.1)])
			plug.rounded = true
			plug.traffic = .25
			port.add_child(plug)
		"visor", "looks", "sweep":
			for style in STYLES:
				var body := Node3D.new()
				scene.add_child(body)
				var rig := Rig.new()
				rig.build(body,palette,"blue",true,style)
				body.hide()
				actors.append(body)
				rigs.append(rig)
			lamp(Vector3(6,2.36,5.6),&"blue_team",2.5,4.4)
			if take == "sweep":
				loader.update_camera("CCTV", {"position":[9,3],"heading":90,"range":6,"fov":34,"state":"online"})
				loader._markers["CCTV"].hide()


func focus_on(target: Vector3, offset: Vector3, angle: float, depth: float) -> void:
	lens.position = target + offset
	lens.look_at(target, Vector3.UP)
	lens.fov = angle
	dof.dof_blur_far_distance = offset.length()+depth
	dof.dof_blur_near_distance = maxf(.05,offset.length()-depth)
	dof.dof_blur_far_transition = depth*4
	dof.dof_blur_near_transition = depth*2


func frame(take: String, i: int, t: float) -> void:
	var u := smoothstep(-.15,1.15,t)
	match take:
		"fabric":
			edge.position = rack.position+Vector3(1.16-u,1.63,.93)
			edge.light_energy = .27
			var target := rack.position+Vector3(lerpf(-.29,.21,u),1.52-.145*u,.62)
			focus_on(target,Vector3(.34-.78*u,.16-.24*u,.56+.42*u),34,.13)
			if i % 9 == 0:
				cords[(i/9)%cords.size()].signal_frame(true)
		"rotors":
			edge.position = rack.position+Vector3(.81-u,.3,1.0)
			edge.light_energy = .27
			focus_on(rack.position+Vector3(.21-.42*u,.38+.39*u*u,.56),Vector3(-.38+.48*u,.06+.1*u,.60+.56*u),32,.14)
		"console":
			edge.position = desk.position+Vector3(1.15,1.1,.59)
			edge.light_energy = .34
			focus_on(desk.position+Vector3(.08-.15*u,.93+.4*u,.22-.27*u),Vector3(-.51+.91*u,.27-.2*u,.69+.63*u),31,.11)
		"plug":
			edge.position = port.position+Vector3(.72,1.17,.43)
			edge.light_energy = .15
			var insertion := smoothstep(.16,.47,t)
			plug.position = Vector3(0,1.10,.176+.54*(1-insertion))
			if i == 39:
				plug.signal_frame(true)
			focus_on(port.position+Vector3(0,1.10,.34-.16*u),Vector3(-.82+.53*u,.23-.1*u,.55+.54*u),32,.16)
		"looks", "visor", "sweep":
			var index := floori(i/21.0) if take == "looks" else (3 if take == "sweep" or i >= 42 else 0)
			for j in rigs.size():
				actors[j].visible = j == index
				rigs[j].pose(.069 if take != "visor" else 0.,1.0/30.0,"walk","")
			var hero := actors[index]
			hero.position = Vector3(7,0,6)
			edge.position = Vector3(7.85,1.7,5.45)
			edge.light_energy = 2.45
			if take == "looks":
				hero.rotation.y = lerpf(-.78,.78,u)
				focus_on(hero.position+Vector3.UP*.94,Vector3(.1,.18,3.8-.32*u),32,.43)
			elif take == "visor":
				hero.rotation.y = lerpf(-.79,.65,u)
				focus_on(hero.position+Vector3.UP*(1.49-.145*u),Vector3(.06,-.035,.74+.85*u),33,.19)
			else:
				var angle := 105.-24.*u
				scene.world_loader._cameras["CCTV"].rotation.y = -deg_to_rad(angle)
				hero.position = Vector3(6.7,0,4.2+5.25*t)
				edge.position = Vector3(7.0,1.65,5.7+3.1*u)
				focus_on(Vector3(8.15,.37,5.6+1.32*u),Vector3(3.9-3.5*u,7.05,4.0),48,3.5)
