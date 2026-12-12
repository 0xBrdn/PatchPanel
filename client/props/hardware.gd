extends RefCounted

const Fabrication := preload("res://props/fabrication.gd")
const DISPLAY := preload("res://render/diagnostics.gdshader")


static func socket(index: int, panel := false) -> Vector3:
	return Vector3(-.3675+.105*(index%8), (1.69 if panel else 1.38) - .16*floorf(index/8.0), .525)


static func display(diodes := false, seed := 0.0) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = DISPLAY
	mat.set_shader_parameter("diodes", diodes)
	mat.set_meta("diodes",diodes)
	mat.set_shader_parameter("seed", seed)
	mat.set_shader_parameter("animate", not low_motion())
	return mat


static var _low_motion := false
static var _configured := false


static func configure(settings: ConfigFile) -> void:
	_low_motion = settings.get_value("settings", "reduced_motion", false) or settings.get_value("settings", "reduced_flashing", false)
	_configured = true


static func low_motion() -> bool:
	if not _configured:
		var settings := ConfigFile.new()
		settings.load("user://patchbay_settings.cfg")
		configure(settings)
	return _low_motion


static func rack(root: Node3D, palette: Theme) -> void:
	var fab := Fabrication.new(root, palette)
	var black := fab.finish(&"void")
	var carbon := fab.finish(&"steel_900")
	var frame := fab.finish(&"steel_500")
	var nickel := fab.finish(&"fog")
	var accent := fab.finish(&"blue_team", 1.1)
	var gold := fab.finish(&"warn", .68)
	var led := display(true)
	# Extruded rails, double-skin side panels, screws and louvres.
	for side: int in [-1,1]:
		fab.part(Vector3(.057,2.1,.94),Vector3(side*.556,1.05,0),carbon)
		fab.part(Vector3(.028,1.96,.79),Vector3(side*.589,1.05,0),frame)
		fab.part(Vector3(.033,1.92,.025),Vector3(side*.59,1.05,.34),accent)
		fab.part(Vector3(.065,2.08,.12),Vector3(side*.523,1.05,.455),frame)
		for y: float in [.21,1.61]:
			for i in 12:
				fab.part(Vector3(.022,.016,.45),Vector3(side*.598,y+i*.024,-.058),black)
		for i in 18:
			fab.part(Vector3(.026,.028,.014),Vector3(side*.523,.19+.101*i,.515),black)
		for y: float in [.33,1.29]:
			for shift: float in [0.,.39]:
				fab.part(Vector3(.037,.045,.112),Vector3(side*.522,y+shift,.55),nickel)
			fab.part(Vector3(.041,.413,.041),Vector3(side*.522,y+.19,.611),carbon)
		for z: float in [-.32,.32]:
			fab.drum(.06,.085,Vector3(side*.46,.043,z),black)
	fab.part(Vector3(1.19,.065,.997),Vector3(0,2.093,0),frame)
	for i in 16:
		fab.part(Vector3(.033,.008,.514),Vector3(-.412+i*.055,2.126,-.035),black)
	fab.part(Vector3(.975,1.985,.082),Vector3(0,1.05,.437),black)
	fab.part(Vector3(.952,.183,.068),Vector3(0,1.942,.459),carbon)
	fab.lettering("P P    /    F A B R I C      0 8", .042, Vector3(-.079,1.95,.499))
	for i in 3:
		fab.part(Vector3(.023,.037,.02),Vector3(.34+i*.033,1.95,.5),accent)
	for row in 3:
		var y := socket((row-1)*8 if row else 0,row == 0).y
		fab.part(Vector3(.963,.151,.049),Vector3(0,y,.477),nickel if row == 0 else frame)
		for i in 8:
			var p := Vector3(socket(i).x,y,.51)
			fab.part(Vector3(.087,.073,.021),p,black)
			fab.part(Vector3(.042,.014,.022),p+Vector3(0,-.039,0),black)
			for k in 6:
				fab.part(Vector3(.006,.015,.006),p+Vector3(-.025+.01*k,.019,.012),gold)
			fab.part(Vector3(.022,.011,.015),p+Vector3(-.03,.052,0),led if row else carbon)
			fab.part(Vector3(.015,.011,.015),p+Vector3(.032,.052,0),gold if i%3 == 0 else carbon)
		for side: int in [-1,1]:
			fab.part(Vector3(.021,.021,.015),Vector3(side*.453,y,.505),black)
	fab.lettering("01        02        03        04        05        06        07        08", .018, Vector3(0,1.557,.496), &"fog")
	# Hot-swap drives below the switch, then a small telemetry display.
	for row in 2:
		for i in 4:
			var pos := Vector3(-.346+i*.231,1.034-.143*row,.50)
			fab.part(Vector3(.221,.133,.066),pos,frame)
			fab.part(Vector3(.163,.088,.022),pos+Vector3(-.018,0,.043),carbon)
			for k in 6:
				fab.part(Vector3(.011,.057,.015),pos+Vector3(-.077+k*.022,0,.057),black)
			fab.part(Vector3(.021,.072,.013),pos+Vector3(.082,0,.044),led)
	fab.part(Vector3(.935,.158,.061),Vector3(0,.70,.485),carbon)
	fab.part(Vector3(.31,.123,.02),Vector3(-.26,.70,.519),display())
	for i in 18:
		fab.part(Vector3(.01,.08,.019),Vector3(-.044+i*.022,.70,.52),black)
	fab.part(Vector3(.038,.085,.023),Vector3(.39,.7,.52),gold)
	fab.part(Vector3(.96,.43,.042),Vector3(0,.38,.483),frame)
	for x: float in [-.234,.234]:
		_fan(root, fab, x)
	fab.part(Vector3(1.13,.089,1.0),Vector3(0,.1,0),carbon)
	fab.flush()


static func _fan(root: Node3D, fab: Fabrication, x: float) -> void:
	var pos := Vector3(x,.38,.518)
	var disk := fab.drum(.193,.024,pos,fab.finish(&"void"))
	disk.rotation.x = PI/2
	var rotor := Node3D.new()
	rotor.name = "Impeller"
	root.add_child(rotor,true)
	rotor.position = pos + Vector3.BACK*.024
	var blades := Fabrication.new(rotor,fab.palette)
	for i in 9:
		var a := TAU*i/9
		blades.part(Vector3(.125,.051,.011),Vector3(cos(a),sin(a),0)*.106, fab.finish(&"steel_500"),Vector3(.29,0,a+.35))
	blades.flush()
	fab.drum(.046,.026,pos+Vector3.BACK*.032,fab.finish(&"steel_900")).rotation.x = PI/2
	fab.drum(.021,.027,pos+Vector3.BACK*.035,fab.finish(&"blue_team",1.3)).rotation.x = PI/2
	for i in range(-5,6):
		fab.part(Vector3(.011,2*sqrt(.19*.19-pow(.033*i,2)),.014),pos+Vector3(i*.033,0,.06),fab.finish(&"ink"))
	if not low_motion():
		rotor.tree_entered.connect(func() -> void:
			rotor.create_tween().set_loops().tween_property(rotor,"rotation:z",TAU,.96).as_relative()
		)


static func desk(root: Node3D, palette: Theme) -> void:
	var fab := Fabrication.new(root,palette)
	var dark := fab.finish(&"ink")
	var steel := fab.finish(&"steel_700")
	var silver := fab.finish(&"fog")
	var cyan := fab.finish(&"blue_team",.9)
	var amber := fab.finish(&"warn",.9)
	fab.part(Vector3(1.55,.026,.032),Vector3(0,.805,.427),cyan)
	fab.part(Vector3(.47,.032,.24),Vector3(0,.88,-.15),dark)
	fab.part(Vector3(.92,.008,.335),Vector3(.09,.87,.228),steel)
	fab.part(Vector3(.104,.048,.155),Vector3(.419,.894,.193),silver)
	fab.part(Vector3(.014,.007,.054),Vector3(.419,.92,.16),dark)
	for i in 14:
		for j in 4:
			fab.part(Vector3(.031,.01,.031),Vector3(-.221+.037*i,.914,.15+.04*j), silver if i < 13 else cyan)
	for i in 10:
		fab.part(Vector3(.21,.009,.017),Vector3(-.42,.12+i*.027,.268),dark)
	fab.part(Vector3(.126,.096,.023),Vector3(-.42,.47,.274),silver)
	fab.part(Vector3(.083,.064,.023),Vector3(-.42,.47,.285),dark)
	for i in 3:
		fab.part(Vector3(.19,.012,.22),Vector3(-.653,.878+.014*i,.19),silver,Vector3(0,i*.16,0))
	# Articulated warm task lamp.
	fab.drum(.108,.025,Vector3(-.652,.88,-.24),dark)
	fab.part(Vector3(.036,.56,.035),Vector3(-.651,1.14,-.24),silver)
	fab.part(Vector3(.034,.32,.034),Vector3(-.655,1.53,-.115),steel,Vector3(.94,0,0))
	fab.drum(.125,.083,Vector3(-.655,1.625,.063),dark)
	fab.drum(.105,.026,Vector3(-.655,1.576,.063),amber)
	fab.drum(.079,.164,Vector3(.658,.947,.213),silver)
	fab.drum(.069,.008,Vector3(.658,1.03,.213),dark)
	fab.part(Vector3(.104,.081,.033),Vector3(.722,.951,.213),silver)
	fab.part(Vector3(.167,.30,.15),Vector3(.652,1.015,-.2),dark)
	for y in [1.08,.95]:
		fab.drum(.05,.024,Vector3(.65,y,-.126),steel).rotation.x = PI/2
	fab.flush()


static func jack(root: Node3D, palette: Theme) -> void:
	var fab := Fabrication.new(root,palette)
	for i in 8:
		fab.part(Vector3(.015,.05,.01),Vector3(-.106+i*.03,1.148,.172),fab.finish(&"warn",.85))
	for x: float in [-.26,.26]:
		fab.part(Vector3(.039,.039,.025),Vector3(x,1.075,.14),fab.finish(&"ink"))
		fab.part(Vector3(.012,.69,.018),Vector3(x,.49,.096),fab.finish(&"blue_team",.75))
	fab.part(Vector3(.67,.083,.32),Vector3(0,.043,0),fab.finish(&"steel_500"))
	fab.lettering("C A T    6 A",.044,Vector3(0,.924,.144))
	fab.flush()
