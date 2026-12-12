extends RefCounted

const Fabrication := preload("res://props/fabrication.gd")
const Hardware := preload("res://props/hardware.gd")
const WINDOW := preload("res://render/night_window.gdshader")


static func wall(segment: Node3D, palette: Theme, width: float, side: bool, number: int, level := 0) -> void:
	if width < .46:
		return
	var face := Node3D.new()
	face.name = "ServiceWall" if side else "ObservationWall"
	if side:
		face.rotation.y = PI
	segment.add_child(face)
	var fab := Fabrication.new(face,palette)
	var frame := fab.finish(&"steel_700")
	var deep := fab.finish(&"ink")
	var alloy := fab.finish(&"steel_500")
	var nickel := fab.finish(&"fog")
	var cold := fab.finish(&"blue_team",1.33)
	var warm := fab.finish(&"warn",1.26)
	var count := maxi(1,roundi(width/3.64))
	var pitch := width/count
	fab.part(Vector3(width,.085,.38),Vector3(0,1.177,.095),deep)
	fab.part(Vector3(width,.17,.13),Vector3(0,-.725,.137),frame)
	for y in [-1.019,-.935]:
		fab.part(Vector3(width,.034,.08),Vector3(0,y,.135),nickel if y < -1 else deep)
	for i in count+1:
		var x := (i-count*.5)*pitch
		fab.part(Vector3(.147,2.38,.239),Vector3(x,0,.112),deep)
		fab.part(Vector3(.083,2.29,.135),Vector3(x,.026,.186),alloy)
		fab.part(Vector3(.043,.39,.026),Vector3(x,.722,.261),warm if side else cold)
		for y: float in [-.82,.315,1.02]:
			fab.part(Vector3(.177,.065,.185),Vector3(x,y,.192),frame)
	for i in count:
		var x := (i+.5-count*.5)*pitch
		if pitch < 1.2:
			continue
		var length := pitch-.29
		fab.part(Vector3(length,1.64,.064),Vector3(x,.184,.128),deep)
		fab.part(Vector3(length,.071,.232),Vector3(x,-.64,.204),nickel)
		fab.part(Vector3(length*.64,.049,.142),Vector3(x,1.06,.143),warm if side else cold)
		if level >= 0 and not side and i%4 != 3:
			var pane := ShaderMaterial.new()
			pane.shader = WINDOW
			pane.set_shader_parameter("offset", i*2.35+number)
			pane.set_shader_parameter("highrise", level > 0)
			pane.set_shader_parameter("animate",not Hardware.low_motion())
			fab.part(Vector3(length-.084,1.5,.023),Vector3(x,.178,.165),pane)
			for s: float in [-1.,1.]:
				fab.part(Vector3(.047,1.55,.064),Vector3(x+s*length*.303,.186,.194),frame)
			fab.part(Vector3(length,.043,.072),Vector3(x,.643,.19),alloy)
		elif i == 0 and pitch > 2.:
			fab.part(Vector3(length-.06,1.54,.038),Vector3(x,.208,.165),frame)
			fab.lettering("0%d" % number if number < 10 else str(number),.55,Vector3(x,.306,.19))
			fab.lettering("C O O L I N G" if level < 0 else "O P E R A T I O N S",.107,Vector3(x,-.207,.193),&"warn")
			for s: int in [-1,1]:
				fab.part(Vector3(.056,1.47,.05),Vector3(x+s*length*.44,.205,.183),warm)
		else:
			# Slatted intake, service box with latches, and three parallel risers.
			for n in 14:
				fab.part(Vector3(length*.44,.052,.075),Vector3(x-length*.23,-.39+n*.086,.206),alloy,Vector3(.32,0,0))
			fab.part(Vector3(length*.36,1.34,.154),Vector3(x+length*.21,.184,.243),alloy)
			for n in 3:
				fab.part(Vector3(length*.28,.039,.03),Vector3(x+length*.21,.661-n*.105,.328),frame)
				fab.part(Vector3(.031,.326,.052),Vector3(x+length*.16+n*.085,-.643,.245),nickel)
			fab.part(Vector3(.22,.072,.028),Vector3(x+length*.22,-.13,.333),warm)
		if pitch > 2.6 and (i+number)%3 == 1:
			_planter(fab,Vector3(x+length*.33,-1.23,.357))
		elif pitch > 2.6 and side:
			for n in 3:
				var p := Vector3(x+(n-1)*.605,-.924,.29)
				fab.part(Vector3(.582,.617,.342),p,frame)
				fab.part(Vector3(.506,.513,.06),p+Vector3.BACK*.169,alloy)
				fab.part(Vector3(.182,.037,.053),p+Vector3(0,.134,.219),nickel)
	fab.flush()


static func _planter(fab: Fabrication, p: Vector3) -> void:
	fab.drum(.235,.43,p+Vector3.UP*.215,fab.finish(&"steel_500"))
	fab.drum(.248,.055,p+Vector3.UP*.419,fab.finish(&"fog"))
	var green := fab.finish(&"ok").duplicate() as StandardMaterial3D
	green.albedo_color = green.albedo_color.darkened(.44)
	for i in 12:
		var a := i*2.4
		var lean := .21+(i%5)*.177
		var along := Basis.from_euler(Vector3(lean,a,0))*Vector3.UP
		fab.part(Vector3(.117,.69,.038),p+Vector3.UP*.409+along*.328,green,Vector3(lean,a,0))


static func pad(node: Node3D, palette: Theme, rack: bool) -> void:
	var fab := Fabrication.new(node,palette)
	var edge := fab.finish(&"blue_team",.58) if rack else fab.finish(&"fog",.45)
	var w := .98 if rack else 1.26
	for sign_x: int in [-1,1]:
		for sign_z: int in [-1,1]:
			var p := Vector3(w*sign_x,.012,.83*sign_z)
			fab.part(Vector3(.26,.008,.036),p-Vector3.RIGHT*sign_x*.13,edge)
			fab.part(Vector3(.036,.008,.246),p-Vector3.BACK*sign_z*.12,edge)
	for i in 9:
		fab.part(Vector3(.047,.01,.141),Vector3(-.44+.11*i,.012,.83),edge,Vector3(0,.45,0))
	fab.flush()


static func doorway(node: Node3D, palette: Theme, locked: bool) -> void:
	var fab := Fabrication.new(node,palette)
	for sign_x: int in [-1,1]:
		var leaf := Node3D.new()
		leaf.name = "Left" if sign_x < 0 else "Right"
		node.add_child(leaf)
		leaf.position.x = sign_x*(.356 if locked else .97)
		var door := Fabrication.new(leaf,palette)
		door.part(Vector3(.705,1.97,.092),Vector3(0,1.,0),door.finish(&"steel_700"))
		for sign_z: int in [-1,1]:
			door.part(Vector3(.579,.717,.037),Vector3(0,1.39,sign_z*.052),door.finish(&"ink"))
			door.part(Vector3(.526,.66,.037),Vector3(0,1.39,sign_z*.069),door.finish(&"steel_500"))
			door.part(Vector3(.031,1.91,.039),Vector3(-sign_x*.29,1,sign_z*.086),door.finish(&"fog"))
			door.part(Vector3(.49,.042,.027),Vector3(0,.283,sign_z*.056),door.finish(&"warn",.67))
			for j in 4:
				door.part(Vector3(.31,.027,.02),Vector3(0,.51+j*.072,sign_z*.056),door.finish(&"ink"))
		door.flush()
		fab.part(Vector3(1.6,.396,.061),Vector3(0,2.25,sign_x*.11),fab.finish(&"steel_700"))
		fab.part(Vector3(.197,.331,.274),Vector3(.835,1.07,0),fab.finish(&"ink"))
	fab.part(Vector3(1.46,.022,.386),Vector3(0,.012,0),fab.finish(&"steel_500"))
	fab.flush()
