class_name OperatorModel
extends RefCounted
## The walk cycle advances in metres travelled, including server interpolation.
## All joint origins sit at their hinge, so a planted leg swings from the hip.

# Stored keys are independent of their presentation labels.
const STYLES := {
	"jacket": {"steel_500": "Slate", "steel_900": "Midnight", "fog": "Silver", "text": "Polar", "warn": "Rescue"},
	"lights": {"team": "Team colour", "blue_team": "Cyan", "red_team": "Magenta", "ok": "Mint", "warn": "Amber", "text": "Ice"},
	"headgear": {"cap": "Field cap", "hardhat": "Hard hat", "hood": "Tech hood"},
	"equipment": {"radio": "Radio pack", "vest": "Utility vest", "light": "Light kit"},
}

var _hips: Array[Node3D] = []
var _knees: Array[Node3D] = []
var _shoulders: Array[Node3D] = []
var _elbows: Array[Node3D] = []
var hand: Node3D
var _time := 0.0
var _animate := true
var phase := 0.0
var _stride := 0.0
var _reach := 0.0
var _piping: MeshInstance3D
var _torso: MeshInstance3D
var _head: MeshInstance3D
var _visor: MeshInstance3D


func build(root: Node3D, palette: Theme, role: String, is_player := true, style: Dictionary = {}) -> void:
	preload("res://props/props_v1.gd").contact_shadow(root, palette, Vector2(1.05,.82))
	_animate = not preload("res://props/hardware.gd").low_motion()
	var look := {}
	for key: String in STYLES:
		var choice: String = str(style.get(key, ""))
		look[key] = choice if STYLES[key].has(choice) else STYLES[key].keys()[0]
	var coat := _material(palette, look.jacket)
	var fabric := _material(palette, &"steel_700")
	var rubber := _material(palette, &"ink")
	var team := &"red_team" if role.to_lower().begins_with("red") else &"blue_team"
	var trim := _material(palette, team if look.lights == "team" else StringName(look.lights), 1.25)
	var metal := _material(palette, &"fog")
	_torso = _box(root, "Torso", Vector3(.46,.51,.29), Vector3(0,1.04,0), coat)
	_box(_torso, "Belt", Vector3(.47,.075,.30), Vector3(0,-.23,0), rubber)
	_box(_torso, "ToolPouch", Vector3(.14,.14,.12), Vector3(.15,-.22,.16), fabric)
	_box(_torso, "Radio", Vector3(.10,.16,.055), Vector3(-.12,.09,.16), rubber)
	_piping = _box(root, "Piping", Vector3(.46,.036,.305), Vector3(0,1.20,0), trim)
	_head = _box(root, "Head", Vector3(.32,.33,.32), Vector3(0,1.49,0), metal)
	match look.headgear:
		"hardhat":
			_box(_head, "HardHat", Vector3(.406,.17,.41), Vector3(0,.142,0), coat)
			_box(_head, "Ridge", Vector3(.086,.045,.36), Vector3(0,.234,0), trim)
			_box(_head, "Rim", Vector3(.45,.034,.49), Vector3(0,.089,.02), rubber)
		"hood":
			_box(_head, "Hood", Vector3(.392,.405,.36), Vector3(0,.018,-.044), coat)
			_box(_head, "Cowl", Vector3(.404,.102,.41), Vector3(0,-.116,0), fabric)
			_box(_head, "Band", Vector3(.39,.052,.082), Vector3(0,.142,.144), coat)
		_:
			_box(_head, "Helmet", Vector3(.36,.14,.36), Vector3(0,.12,0), fabric)
			_box(_head, "Brim", Vector3(.38,.036,.128), Vector3(0,.092,.147), fabric)
	_visor = _box(root, "Visor", Vector3(.33,.117,.045), Vector3(0,1.509,.166), rubber)
	_box(_head, "Lens", Vector3(.294,.069,.023), Vector3(0,.023,.187), trim)
	if look.equipment == "vest":
		_box(_torso, "Vest", Vector3(.473,.285,.34), Vector3(0,-.024,0), fabric)
		for i in 3:
			_box(_torso, "Pocket%d" % i, Vector3(.116,.144,.064), Vector3((i-1)*.14,-.066,.186), rubber)
			_box(_torso, "Clip%d" % i, Vector3(.052,.025,.02), Vector3((i-1)*.14,-.055,.217), metal)
	elif look.equipment == "radio":
		_box(_torso, "Pack", Vector3(.348,.32,.136), Vector3(0,.011,-.18), rubber)
		_box(_torso, "Battery", Vector3(.265,.178,.04), Vector3(0,.031,-.251), fabric)
		_box(_torso, "PackLight", Vector3(.181,.032,.044), Vector3(0,.024,-.256), trim)
		_box(_torso, "Aerial", Vector3(.019, .155, .019), Vector3(-.14, .22, -.20), rubber)
	_box(_torso, "RadioLED", Vector3(.049, .016, .025), Vector3(-.12, .13, .184), trim)
	for sign_x: float in [-1.0, 1.0]:
		var side := "Left" if sign_x < 0 else "Right"
		_box(_head, side+"Headset", Vector3(.057,.161,.136), Vector3(sign_x*.172,-.014,.012), rubber)
		_box(_head, side+"Receiver", Vector3(.034,.091,.077), Vector3(sign_x*.192,-.016,.01), trim)
		var hip := _joint(root, side + "Leg", Vector3(sign_x*.125,.80,0))
		_box(hip, "Thigh", Vector3(.195,.36,.225), Vector3(0,-.17,0), fabric)
		var knee := _joint(hip, "Knee", Vector3(0,-.36,0))
		_box(knee, "Shin", Vector3(.16,.29,.175), Vector3(0,-.15,0), coat)
		var boot := _box(knee, "Boot", Vector3(.195,.15,.29), Vector3(0,-.355,.044), rubber)
		_box(boot, "ToeCap", Vector3(.184,.072,.089), Vector3(0,.026,.116), fabric)
		_box(boot, "Sole", Vector3(.201,.032,.311), Vector3(0,-.065,.01), fabric)
		_box(knee,"KneePad",Vector3(.18,.128,.071),Vector3(0,-.044,.092),rubber)
		_box(knee,"Reflector",Vector3(.17,.032,.191),Vector3(0,-.225,0),metal)
		var shoulder := _joint(root, side + "Arm", Vector3(sign_x*.295,1.24,0))
		_box(shoulder, "Sleeve", Vector3(.16,.235,.20), Vector3(0,-.10,0), coat)
		_box(shoulder, "SleeveBand", Vector3(.163,.035,.203), Vector3(0,-.13,0), trim)
		var elbow := _joint(shoulder, "Elbow", Vector3(0,-.227,0))
		_box(elbow, "Forearm", Vector3(.135,.20,.16), Vector3(0,-.095,0), fabric)
		var glove := _box(elbow, "Glove", Vector3(.14,.125,.17), Vector3(0,-.23,0), rubber)
		if sign_x > 0:
			hand = glove
		_hips.append(hip)
		_knees.append(knee)
		_shoulders.append(shoulder)
		_elbows.append(elbow)
	if not is_player:
		return
	var rim := OmniLight3D.new()
	rim.name = "PlayerRimLight"
	rim.position = Vector3(0,.65,.25)
	rim.light_color = trim.emission
	rim.light_energy = .95
	rim.omni_range = 2.4
	root.add_child(rim)


func pose(distance: float, delta: float, mode: String, action: String) -> void:
	if delta <= 0.0:
		return
	var moving := minf(distance / delta / 2.5, 1.0)
	var blend := 1.0 - exp(-14.0 * delta)
	_stride = lerpf(_stride, moving, blend)
	_reach = lerpf(_reach, 1.0 if action != "" else 0.0, blend)
	var sneak := mode == "sneak"
	var run := mode == "run"
	var step_length := .53 if sneak else (.98 if run else .77)
	phase = fmod(phase + minf(distance, .6) * PI / step_length, TAU)
	if _animate:
		_time += delta
	var bob := .013*sin(_time*2.41) + _stride*(.028*absf(sin(phase))-(.067 if sneak else 0.))
	_head.position.y = 1.49+bob
	_torso.position.y = 1.04+bob
	_head.rotation.y = .076*sin(_time*1.52)*(1.-_stride)
	_head.rotation.x = lerpf(_head.rotation.x, .19 if action in ["patch","typing"] else .0, blend)
	_torso.rotation.y = .097*sin(phase)*_stride
	_torso.rotation.z = .034*cos(phase)*_stride
	_visor.transform = _head.transform.translated_local(Vector3(0,.019,.166))
	for i in 2:
		_shoulders[i].position.y = 1.24+bob
		var wave := sin(phase + i * PI) * _stride
		var crouch := .27 * _stride if sneak else 0.0
		_hips[i].rotation.x = -wave * (.73 if run else .50) - crouch
		_knees[i].rotation.x = maxf(0.0, wave) * .55 + 1.65 * crouch
		_hips[i].position.y = .80 - crouch * .26
		var reach := _reach if (i == 1 or action == "typing") else 0.0
		_shoulders[i].rotation.x = lerpf(wave * .50, -.64, reach)
		_elbows[i].rotation.x = lerpf(-.15 - .27 * absf(wave), -.72, reach)
		if action == "typing":
			_elbows[i].rotation.x += .093*sin(_time*13.7+i*PI)
	_torso.rotation.x = _stride * (.13 if run or sneak else .04)
	_piping.transform = _torso.transform.translated_local(Vector3(0,.16,0))


static func _material(palette: Theme, token: StringName, emission: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = palette.get_color(token, &"Palette")
	m.roughness = .78
	if emission > 0:
		m.emission_enabled = true
		m.emission = m.albedo_color
		m.emission_energy_multiplier = emission
	return m


static func _joint(root: Node3D, id: String, pos: Vector3) -> Node3D:
	var pivot := Node3D.new()
	pivot.name = id
	pivot.position = pos
	root.add_child(pivot)
	return pivot


static func _box(root: Node3D, id: String, dimensions: Vector3, pos: Vector3, material: Material) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = dimensions
	part.mesh = shape
	part.material_override = material
	part.name = id
	part.position = pos
	root.add_child(part)
	return part
