class_name PropsV1
extends RefCounted

const Hardware := preload("res://props/hardware.gd")

const PROP_IDS: Array[String] = [
	"desk",
	"chair",
	"workstation",
	"wall_jack",
	"switch_rack",
	"patch_panel",
]


static func build_prop(decor_id: String, palette: Theme = null) -> Node3D:
	var root_node := Node3D.new()
	root_node.name = decor_id
	root_node.set_meta("decor_id", decor_id)

	var body_mat := _material(palette, &"steel_700", false)
	var accent_mat := _material(palette, &"blue_team", true)
	var ok_mat := _material(palette, &"ok", true)

	var rail := _material(palette, &"steel_500", false)
	rail.metallic = .32
	rail.roughness = .42
	var inset := _material(palette, &"ink", false)
	var lamp := _material(palette, &"text", true)
	match decor_id:
		"desk", "workstation", "laptop", "server":
			_add_box(root_node, "Top", Vector3(1.62,.09,.85), Vector3(0,.82,0), rail)
			for x: float in [-.66,.66]:
				_add_box(root_node, "DeskLeg", Vector3(.09,.78,.62), Vector3(x,.39,0), body_mat)
			if decor_id != "desk":
				_add_box(root_node, "Tower", Vector3(.28,.65,.52), Vector3(-.42,.34,0), body_mat)
				_add_box(root_node, "Stand", Vector3(.12,.24,.14), Vector3(0,.98,-.15), rail)
				_add_box(root_node, "Monitor", Vector3(.99,.62,.12), Vector3(0,1.35,-.15), inset)
				var screen := MeshInstance3D.new()
				screen.name = "Screen"
				var lcd := QuadMesh.new()
				lcd.size = Vector2(.9,.51)
				screen.mesh = lcd
				screen.material_override = Hardware.display()
				screen.position = Vector3(0,1.35,-.067)
				root_node.add_child(screen)
				Hardware.desk(root_node, palette)
				_add_box(root_node, "Led", Vector3(.10,.025,.02), Vector3(-.42,.58,.272), _material(palette, &"blue_team", true))
				_add_box(root_node, "Keyboard", Vector3(.55,.045,.19), Vector3(.02,.89,.21), inset)
		"chair":
			_add_box(root_node, "Seat", Vector3(.5,.08,.5), Vector3(0,.45,0), rail)
			_add_box(root_node, "Back", Vector3(.5,.5,.08), Vector3(0,.74,-.21), body_mat)
		"wall_jack":
			_add_box(root_node, "Pedestal", Vector3(.58,.94,.18), Vector3(0,.47,0), body_mat)
			_add_box(root_node, "Plate", Vector3(.67,.54,.15), Vector3(0,1.08,.06), rail)
			_add_box(root_node, "Socket", Vector3(.28,.17,.04), Vector3(0,1.10,.15), inset)
			_add_box(root_node, "Led", Vector3(.38,.045,.04), Vector3(0,1.26,.15), accent_mat)
			Hardware.jack(root_node, palette)
		"switch_rack", "router", "firewall":
			_add_box(root_node, "Cabinet", Vector3(1.15,2.1,.84), Vector3(0,1.05,0), body_mat)
			Hardware.rack(root_node, palette)
			_add_box(root_node, "StatusBar", Vector3(.92,.026,.021), Vector3(0,1.839,.491), accent_mat)
		"coffee_machine", "vending_machine":
			_add_box(root_node, "Base", Vector3(.60,.84,.48), Vector3(0,.42,0), body_mat)
			_add_box(root_node, "Cabinet", Vector3(.54,.63,.36), Vector3(0,1.15,-.04), rail)
			_add_box(root_node, "Dispenser", Vector3(.35,.29,.12), Vector3(0,1.13,.15), inset)
			_add_box(root_node, "Light", Vector3(.36,.055,.12), Vector3(0,1.38,.15), lamp)
			_add_box(root_node, "Cup", Vector3(.13,.14,.12), Vector3(0,1.02,.23), rail)
		"patch_panel":
			_add_box(root_node, "Chassis", Vector3(.96,.24,.25), Vector3.ZERO, body_mat)
			_add_box(root_node, "PortRow", Vector3(.79,.055,.04), Vector3(0,0,.14), ok_mat)
		_:
			_add_box(root_node, "Chassis", Vector3(.85,1.05,.58), Vector3(0,.525,0), body_mat)
			_add_box(root_node, "Display", Vector3(.52,.21,.03), Vector3(0,.81,.30), accent_mat)
	return root_node


static func _add_box(parent: Node3D, node_name: String, size: Vector3, pos: Vector3, mat: Material) -> void:
	var mesh_inst := MeshInstance3D.new()
	mesh_inst.name = node_name
	var box := BoxMesh.new()
	box.size = size
	mesh_inst.mesh = box
	mesh_inst.position = pos
	mesh_inst.material_override = mat
	parent.add_child(mesh_inst)


static func _material(palette: Theme, token: StringName, emissive: bool) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	var color := palette.get_color(token, &"Palette") if palette != null else Color.WHITE
	mat.albedo_color = color
	if emissive:
		mat.emission_enabled = true
		mat.emission = color
		mat.emission_energy_multiplier = 1.6
	return mat


static func contact_shadow(parent: Node3D, palette: Theme, size: Vector2) -> void:
	var shadow := MeshInstance3D.new()
	shadow.name = "Contact"
	var plane := PlaneMesh.new()
	plane.size = size
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://render/contact_shadow.gdshader")
	mat.set_shader_parameter("tint", palette.get_color(&"void", &"Palette"))
	plane.material = mat
	shadow.mesh = plane
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shadow.position.y = .012
	parent.add_child(shadow)
