extends RefCounted
## A freight line below the plant, an all-stops train beside the offices and
## a faster, lighter express above the city. Nothing on the line is simulated.
const Batch := preload("res://world/exterior_batch.gd")
const F := Batch.Finish
const SPACING := 32.
const TRACK_Z := 3.75
const TRACK_Y := -3.76


static func install(b: Batch, bounds: Rect2, level: int, detailed: bool) -> void:
	var extent := bounds.size.x*.5+22.
	var center := Vector3(0,TRACK_Y,bounds.size.y*.5+TRACK_Z)
	b.frame = Transform3D(Basis.IDENTITY,center)
	var length := extent*2.
	b.material.set_shader_parameter("track_z", bounds.get_center().y+center.z)
	b.box(Vector3(length,.46,2.52),Vector3(0,-.28,0),F.TRACK)
	b.box(Vector3(length,.54,1.67),Vector3(0,-.74,0),F.DARK)
	b.box(Vector3(length,.14,1.97),Vector3(0,-1.03,0),F.METAL)
	for side in [-1,1]:
		b.box(Vector3(length,.11,.103),Vector3(0,.01,side*.57),F.ALLOY)
		b.box(Vector3(length,.17,.16),Vector3(0,.023,side*1.14),F.METAL)
	for i in range(-floori(extent/5.),floori(extent/5.)+1):
		var pier := Vector3(i*5.,-1.08,0)
		b.box(Vector3(.72,36.,1.68),pier-Vector3.UP*18.03,F.DARK)
		b.box(Vector3(1.31,.27,2.09),pier-Vector3.UP*.15,F.ALLOY)
		b.box(Vector3(.88,.16,1.71),pier-Vector3.UP*1.13,F.WARNING)
		b.box(Vector3(1.53,.078,.073),pier+Vector3(2.49,.87,1.27),F.AMBER if level<0 else F.ICE)
		if detailed:
			b.glow(pier+Vector3(0,3.05,-.65),Vector2(2.1,1.41),F.AMBER)
			for side in [-1,1]:
				b.box(Vector3(1.85,.21,1.08),pier+Vector3(side*.74,-.78,0),F.METAL,Vector3(0,0,side*.71))
			b.box(Vector3(.139,2.68,.112),pier+Vector3(0,1.93,-1.17),F.DARK)
			b.box(Vector3(.18,.147,1.07),pier+Vector3(0,3.23,-.76),F.ALLOY)
			b.box(Vector3(.083,.067,.76),pier+Vector3(0,3.14,-.69),F.AMBER)
	if not detailed:
		b.frame = Transform3D.IDENTITY
		return
	# All cars move together in the vertex shader. Extra copies beyond the
	# fog keep the join invisible as the offset wraps at one train spacing.
	b.material.set_shader_parameter("spacing", SPACING)
	b.movement = Batch.Motion.TRAIN
	var repeats := ceili((extent+9.)/SPACING)
	for copy in range(-repeats-1,repeats+1):
		for index in 3:
			var car := Vector3(copy*SPACING+(index-1)*4.84,0,0)
			_car(b,car,level,index)
	b.movement = Batch.Motion.FIXED
	b.frame = Transform3D.IDENTITY


static func _car(b: Batch, p: Vector3, level: int, index: int) -> void:
	var accent := F.AMBER if level<0 else F.ICE
	b.box(Vector3(4.84,.22,.93),p+Vector3.UP*.32,F.DARK)
	for end in [-1,1]:
		b.box(Vector3(.92,.261,1.35),p+Vector3(end*1.46,.2,0),F.DARK)
	b.box(Vector3(4.63,.37,1.56),p+Vector3.UP*.53,F.METAL)
	if level < 0 and index < 2:
		# Ribbed sealed coolant containers with amber corner catches.
		b.box(Vector3(4.04,1.06,1.36),p+Vector3.UP*1.19,F.GRILLE)
		for j in 4:
			var strap := p+Vector3((j-1.5)*1.26,1.2,0)
			b.box(Vector3(.16,1.12,1.47),strap,F.ALLOY)
			b.box(Vector3(.09,.27,.055),strap+Vector3(0,.31,.752),F.AMBER)
		return
	b.box(Vector3(4.51,.85,1.53),p+Vector3.UP*1.076,F.ALLOY)
	b.box(Vector3(4.63,.63,1.59),p+Vector3.UP*1.151,F.DARK)
	b.box(Vector3(4.58,.135,1.58),p+Vector3.UP*1.51,F.METAL)
	b.box(Vector3(2.49,.094,.92),p+Vector3.UP*1.609,F.GRILLE)
	b.box(Vector3(4.47,.082,.036),p+Vector3(0,.75,.797),accent)
	for j in 6:
		var window := p+Vector3((j-2.5)*.696,1.167,.804)
		b.box(Vector3(.584,.387,.025),window,F.WINDOW)
	if index==2:
		b.glow(p+Vector3(2.43,.62,.49),Vector2(3.55,1.88),F.ICE)
		b.box(Vector3(.088,.44,1.21),p+Vector3(2.31,1.16,0),F.WINDOW)
		for side in [-1,1]:
			b.box(Vector3(.11,.14,.29),p+Vector3(2.325,.612,side*.52),F.ICE)
	elif index==0:
		b.box(Vector3(.11,.118,1.21),p+Vector3(-2.31,.594,0),F.AMBER)
