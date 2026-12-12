extends Node3D
## A single envelope around the entire active floor. Local +Z faces the viewer on
## either side. Tall structures only go behind the two negative-axis walls.
const Batch := preload("res://world/exterior_batch.gd")
const F := Batch.Finish
const Detail := preload("res://world/exterior_detail.gd")
const Infrastructure := preload("res://world/exterior_infrastructure.gd")
const Transit := preload("res://world/exterior_transit.gd")
const Atmosphere := preload("res://world/atmosphere.gd")
var _detail := true
var _motion := true
var _palette: Theme


func build(bounds: Rect2, level: int, palette: Theme, motion: bool, detailed: bool) -> void:
	var center := bounds.get_center()
	position = Vector3(center.x, 0., center.y)
	_detail = detailed
	_motion = motion
	_palette = palette
	var batch := Batch.new(bounds, level, motion, detailed)
	for side in 2:
		var width := bounds.size[side]
		var depth := bounds.size[1-side] * .5
		var basis_side := Basis(Vector3.UP, side*PI*.5)
		batch.frame = Transform3D(basis_side, basis_side.z*depth)
		_truss(batch, width, level)
		if level > 0:
			_buildings(batch, width, side, false)
		batch.frame.origin = -basis_side.z*depth
		if width < 4.:
			continue
		if detailed:
			Detail.patrol(batch, side, level, width)
		if level < 0:
			_cooling(batch, bounds, width, side)
		elif level > 0:
			_buildings(batch, width, side, true)
			if motion and detailed:
				_rain(batch.frame, width)
		else:
			_annex(batch, width, side)
	Infrastructure.install(batch, bounds, level, detailed)
	Transit.install(batch, bounds, level, detailed)
	batch.flush(self)


func _truss(b: Batch, width: float, level: int) -> void:
	# Leave the top 45 cm to the playable deck's cable trough and illuminated lip.
	var count := maxi(1, roundi(width/3.5))
	var bay := width/count
	var accent := F.AMBER if level < 0 else F.ICE
	b.box(Vector3(width,.29,.26), Vector3(0,-.585,-.075), F.METAL)
	b.box(Vector3(width,.12,.33), Vector3(0,-1.69,-.04), F.ALLOY)
	b.box(Vector3(width,1.22,.14), Vector3(0,-1.08,-.28), F.DARK)
	b.box(Vector3(width,.19,.28), Vector3(0,-3.15,-.13), F.METAL)
	for i in (3 if _detail else 1):
		var p := Vector3(0,-.86-.28*i,.085)
		var pipe := F.COPPER if i == 1 or level < 0 else F.METAL
		b.tube(p-Vector3.RIGHT*width*.5, p+Vector3.RIGHT*width*.5, .108, pipe)
	for i in count:
		var x := (i+.5)*bay-width*.5
		var post := Vector3(x-.5*bay+.13, -2.44,-.06)
		b.box(Vector3(.29,3.98,.47),post,F.DARK)
		b.box(Vector3(.15,3.74,.048),post+Vector3.BACK*.25,F.ALLOY)
		b.box(Vector3(.233,.22,.11),post+Vector3(0,.52,.264),accent)
		b.box(Vector3(bay-.44,1.15,.12),Vector3(x,-2.43,-.44),F.TOWER if level>0 else F.GRILLE)
		b.box(Vector3(bay*.43,.043,.085),Vector3(x,-.56,.092),accent)
		if not _detail:
			continue
		var start := Vector3(x-bay*.5+.2,-3.06,-.21)
		var end := Vector3(x+bay*.5-.12,-1.78,-.21)
		b.tube(start,end,.071,F.ALLOY)
		for j in 3:
			var p := Vector3(x-bay*.31,-.86-.28*j,.085)
			b.tube(p-Vector3.RIGHT*.046,p+Vector3.RIGHT*.046,.135,F.ALLOY)
		if i % 3 == 1:
			var duct := Vector3(x+bay*.22,-2.02,.16)
			b.box(Vector3(.69,2.87,.36),duct,F.METAL)
			b.box(Vector3(.56,1.02,.076),duct+Vector3(0,.62,.206),F.GRILLE)
			for j in 2:
				var riser := duct+Vector3(j*.21-.1,-.1,.2)
				b.tube(riser,riser-Vector3.UP*3.1,.071,F.COPPER)


func _annex(b: Batch, width: float, side: int) -> void:
	# A glazed catwalk, with workstations and plant rooms behind the mullions.
	var bays := maxi(1, roundi(width/3.82))
	var pitch := width/bays
	b.box(Vector3(width,.28,5.74),Vector3(0,.17,-3.04),F.WALKWAY)
	b.box(Vector3(width,3.11,.26),Vector3(0,1.77,-5.84),F.DARK)
	b.box(Vector3(width,.13,.43),Vector3(0,3.38,-5.75),F.ALLOY)
	b.box(Vector3(width,.135,.23),Vector3(0,2.99,-2.51),F.METAL)
	b.box(Vector3(width,.052,.11),Vector3(0,1.12,-2.51),F.ALLOY)
	b.box(Vector3(width,.08,.19),Vector3(0,.33,-1.18),F.ICE)
	_glazing(b.frame,width)
	for i in bays:
		var x := (i+.5)*pitch-width*.5
		var col := x-pitch*.5+.08
		b.box(Vector3(.138,3.12,.15),Vector3(col,1.69,-2.51),F.METAL)
		b.box(Vector3(.13,.14,3.4),Vector3(col,3.16,-4.13),F.METAL)
		b.box(Vector3(pitch-.24,2.27,.086),Vector3(x,1.94,-5.66),F.LOUVER)
		var services := (i+side*2)%3 == 1
		b.box(Vector3(pitch*.68,.056,.17),Vector3(x,3.14,-5.36),F.ICE if services else F.AMBER)
		if _detail:
			Detail.office(b, x, pitch, i+side, services)
		if services:
			for k in 3:
				var unit := Vector3(x+(k-1)*pitch*.28,1.44,-4.96)
				b.box(Vector3(pitch*.25,2.24,1.04),unit,F.DARK)
				b.box(Vector3(pitch*.19,1.71,.045),unit+Vector3.BACK*.54,F.GRILLE)
				b.box(Vector3(.05,.4,.06),unit+Vector3(-pitch*.08,.76,.553),F.ICE)
			continue
		var desk := Vector3(x,1.17,-4.26)
		b.box(Vector3(pitch*.83,.1,1.04),desk,F.ALLOY)
		for k in [-1,1]:
			b.box(Vector3(.12,.84,.83),desk+Vector3(k*pitch*.33,-.43,0),F.DARK)
			var screen := desk+Vector3(k*.586,.58,-.16)
			b.box(Vector3(1.02,.61,.094),screen,F.DARK)
			b.box(Vector3(.91,.491,.017),screen+Vector3.BACK*.053,F.DISPLAY)
			b.box(Vector3(.084,.31,.08),screen-Vector3.UP*.341,F.DARK)
		if _detail:
			b.box(Vector3(.62,.11,.69),desk+Vector3(0,-.32,.93),F.DARK)
			b.box(Vector3(.58,.68,.14),desk+Vector3(0,.03,1.23),F.METAL,Vector3(.14,0,0))
			b.tube(desk+Vector3(0,-.81,.93),desk+Vector3(0,-.36,.93),.056,F.ALLOY)
			b.box(Vector3(.52,.38,.55),desk+Vector3(-pitch*.33,.235,.12),F.DARK)
	for i in 2:
		var p := Vector3(0,3.4+i*.14,-5.73-i*.13)
		b.tube(p-Vector3.RIGHT*width*.5,p+Vector3.RIGHT*width*.5,.087,F.METAL)


func _glazing(frame: Transform3D, width: float) -> void:
	var pane := MeshInstance3D.new()
	pane.name = "CorridorGlass"
	var surface := QuadMesh.new()
	surface.size = Vector2(width,2.61)
	var glass := ShaderMaterial.new()
	glass.shader = preload("res://render/corridor_glass.gdshader")
	glass.set_shader_parameter("bays", maxi(1, roundi(width/3.82)))
	glass.set_shader_parameter("animate", _detail and _motion)
	surface.material = glass
	pane.mesh = surface
	pane.transform = frame.translated_local(Vector3(0,1.65,-2.51))
	pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pane, true)


func _cooling(b: Batch, bounds: Rect2, width: float, side: int) -> void:
	var span := Vector3.RIGHT*width*.5
	var count := maxi(1, floori(width/5.33))
	var pitch := width/count
	b.box(Vector3(width,.39,5.9),Vector3(0,.31,-3.11),F.GRILLE)
	for i in 3:
		var p := Vector3(0,1.14+.62*i,-5.62)
		b.tube(p-span,p+span,.26,F.COPPER if i==1 else F.ALLOY)
		for j in count:
			var valve := p+Vector3.RIGHT*((j+.18)*pitch-width*.5)
			b.tube(valve-Vector3.RIGHT*.07,valve+Vector3.RIGHT*.07,.308,F.DARK)
			b.tube(valve-Vector3.RIGHT*.024,valve+Vector3.RIGHT*.024,.313,F.AMBER)
	for i in count:
		var x := (i+.5)*pitch-width*.5
		var center := Vector3(x,1.22,-3.04)
		var r := minf(1.61,pitch*.32)
		b.box(Vector3(pitch-.37,1.47,3.91),center,F.HOUSING)
		b.box(Vector3(pitch*.67,.073,.12),center+Vector3(0,.64,1.96),F.AMBER)
		b.tube(center+Vector3.UP*.73,center+Vector3.UP*.89,r,F.ALLOY)
		b.tube(center+Vector3.UP*.86,center+Vector3.UP*.906,r*.937,F.DARK)
		b.tube(center+Vector3.UP*.9,center+Vector3.UP*1.14,.254,F.COPPER)
		b.tube(center+Vector3.UP*1.14,center+Vector3.UP*1.17,.142,F.AMBER)
		var rotor := Node3D.new()
		rotor.name = "Condenser"
		rotor.position = b.frame * (center+Vector3.UP*.97)
		add_child(rotor,true)
		var blades := Batch.new(bounds,-1,_motion,_detail)
		for k in 10:
			var theta := TAU*k/10.
			var tip := Vector3(cos(theta),0,-sin(theta))
			blades.box(Vector3(r*.67,.06,r*.168),tip*r*.524,F.ALLOY,Vector3(.24,theta+.29,0))
			if _detail:
				b.box(Vector3(r*.099,.028,r*.057),center+Vector3.UP*.91+tip*r*.961,F.AMBER,Vector3(0,theta,0))
		blades.flush(rotor)
		if _motion:
			var turn := TAU if (i+side)%2 else -TAU
			rotor.create_tween().set_loops().tween_property(rotor,"rotation:y",turn,5.2+.49*i).as_relative()
		if _detail:
			Detail.condenser(b,center,pitch,r)
			for k in 11:
				var offset := (k-5)*r*.16
				var bar := center+Vector3(0,1.12,offset)
				var reach := Vector3.RIGHT*sqrt(r*r-offset*offset)
				b.tube(bar-reach,bar+reach,.019,F.DARK)
			if _motion and (i+side)%2 == 0:
				Atmosphere.air(self,_palette,b.frame*(center+Vector3(0,1.19,-.7)),Vector3(.53,.04,.32),true,&"warn")


func _buildings(b: Batch, width: float, side: int, rear: bool) -> void:
	# Front roofs stay below the playable plane, even the tips of the aerials.
	var count := maxi(1, roundi(width/5.6))
	var pitch := width/count
	for i in count:
		var seed_value := fposmod((i+1)*.618+side*.37,1.)
		var h := .58+seed_value*3.94 if rear else -5.86-seed_value*2.7
		var distance := (5.04 if rear else 7.59)+seed_value*1.27
		var roof := Vector3((i+.5)*pitch-width*.5,h,-distance if rear else distance)
		var span := pitch*(.63+.21*seed_value)
		b.box(Vector3(span,36.,3.82),roof-Vector3.UP*18.,F.TOWER)
		b.box(Vector3(span+.23,.24,4.0),roof,F.METAL)
		b.box(Vector3(span*.74,.84,2.36),roof+Vector3.UP*.45,F.GRILLE)
		b.box(Vector3(span*.86,.06,.12),roof+Vector3.BACK*2.,F.ICE)
		if not _detail:
			continue
		Detail.rooftop(b,roof,span,i+side)
		var mast := roof+Vector3(span*.27,.73,-.61)
		b.tube(mast,mast+Vector3.UP*1.8,.042,F.ALLOY)
		b.tube(mast+Vector3.UP*1.81,mast+Vector3.UP*1.94,.075,F.BEACON)
		var sign_pos := roof+Vector3(-span*.15,1.49,1.32)
		for x in [-.53,.53]:
			b.box(Vector3(.093,1.45,.14),sign_pos+Vector3(x,-.66,-.16),F.DARK)
		b.box(Vector3(1.61,1.73,.174),sign_pos,F.DARK)
		b.glow(sign_pos+Vector3.BACK*.14,Vector2(3.1,2.65),F.ICE)
		b.box(Vector3(1.43,1.56,.026),sign_pos+Vector3.BACK*.094,F.SIGN if i%2 else F.LIGHTBOX)


func _rain(frame: Transform3D, width: float) -> void:
	var rain := GPUParticles3D.new()
	rain.name = "RainCurtain"
	rain.amount = clampi(int(width*13.),80,320)
	rain.fixed_fps = 30
	rain.lifetime = 1.34
	rain.preprocess = 1.34
	rain.local_coords = true
	rain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rain.transform = frame.translated_local(Vector3(0,7.3,-2.33))
	rain.visibility_aabb = AABB(Vector3(-width*.5-2.,-17.,-1.6),Vector3(width+4.,18.,3.2))
	var sim := ParticleProcessMaterial.new()
	sim.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	sim.emission_box_extents = Vector3(width*.5,.43,1.23)
	sim.direction = Vector3(.105,-1.,0.)
	sim.spread = 0.
	sim.initial_velocity_min = 8.7
	sim.initial_velocity_max = 11.6
	sim.gravity = Vector3.ZERO
	rain.process_material = sim
	var drop := BoxMesh.new()
	drop.size = Vector3(.017,.31,.017)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = _palette.get_color(&"fog",&"Palette")
	mat.albedo_color.a = .27
	drop.material = mat
	rain.draw_pass_1 = drop
	add_child(rain,true)
