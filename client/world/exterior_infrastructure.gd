extends RefCounted
## Outside the playable rectangle. Local +Z points towards the viewer on both
## cut edges. The carrier shares the same truss, clips and service drops on each.
const Batch := preload("res://world/exterior_batch.gd")
const F := Batch.Finish


static func install(b: Batch, bounds: Rect2, level: int, detailed: bool) -> void:
	for side in 2:
		var width := bounds.size[side]
		var depth := bounds.size[1-side] * .5
		var axes := Basis(Vector3.UP, side*PI*.5)
		b.frame = Transform3D(axes, axes.z*depth)
		if detailed:
			_looms(b, width)
		if side == 1:
			_service_bridge(b, width, level, detailed)
		b.frame.origin = -axes.z*depth
		# The two utility cores close the open ends of the glazed corridors.
		var end := (1. if side == 0 else -1.) * (width*.5 + 1.23)
		_core(b, Vector3(end,0,-2.14), level, side, detailed)
		_district(b, width, side, level, detailed)
	b.frame = Transform3D.IDENTITY
	_elbow(b, Vector3(-bounds.size.x*.5,0,-bounds.size.y*.5),level,detailed)
	# Common corner riser where the two sets of supply lines meet.
	var corner := Vector3(bounds.size.x*.5, -2.31, bounds.size.y*.5)
	b.box(Vector3(.72,3.8,.72),corner,F.DARK)
	for y in [-1.6, .56, 1.68]:
		b.box(Vector3(.84,.105,.84),corner+Vector3.UP*y,F.ALLOY)
	for i in 3:
		var tap := corner+Vector3(.34,0,.19-i*.18)
		b.tube(tap-Vector3.UP*2.7,tap+Vector3.UP*1.65,.071,F.COPPER if i==1 else F.ALLOY)


static func _looms(b: Batch, width: float) -> void:
	var spans := maxi(1, roundi(width/5.6))
	var pitch := width/spans
	for i in spans:
		var left := Vector3(i*pitch-width*.5, -1.84, .39)
		var clip := left+Vector3(.12,0,.05)
		b.box(Vector3(.21,.56,.64),clip-Vector3.BACK*.24,F.DARK)
		b.box(Vector3(.14,.41,.09),clip+Vector3.BACK*.122,F.ALLOY)
		b.box(Vector3(.16,.087,.11),clip+Vector3.BACK*.157,F.AMBER)
		# Two unequal suspended bundles. Overlapping segment ends close the
		# bends without a sphere at every joint.
		for wire in 2:
			var anchor := left+Vector3(0,-wire*.15,wire*.15)
			var sag := (.53+.18*((i+1)%3)) + wire*.36
			var prev := anchor
			for knot in range(1,9):
				var u := knot/8.
				var p := anchor+Vector3(pitch*u,-4.*sag*u*(1.-u),.12*sin(PI*u))
				var axis := (p-prev).normalized()
				b.tube(prev-axis*.012,p+axis*.012,.065-wire*.019,F.DARK if wire==0 else F.FIBRE)
				if knot == 3 or knot == 7:
					b.tube(prev-axis*.038,prev+axis*.038,.076-wire*.016,F.ALLOY)
				prev = p


static func _service_bridge(b: Batch, width: float, level: int, detailed: bool) -> void:
	# Return gantry at right, linked to the riser and the far utility block.
	var span := width+10.
	var deck := Vector3(3.4,-3.04,2.2)
	b.box(Vector3(span,.32,1.93),deck,F.GRILLE)
	b.box(Vector3(span,.16,.17),deck+Vector3(0,-.24,.89),F.ALLOY)
	for n in 2:
		var p := deck+Vector3(0,.63+n*.45,.872)
		b.tube(p-Vector3.RIGHT*span*.5,p+Vector3.RIGHT*span*.5,.038,F.ALLOY)
		p = deck+Vector3(0,-.62-n*.53,.53)
		b.tube(p-Vector3.RIGHT*span*.5,p+Vector3.RIGHT*span*.5,.21,F.COPPER if n==0 else F.METAL)
	var steps := ceili(span/2.)
	var pitch := span/steps
	for i in steps:
		var support := deck+Vector3((i+.5)*pitch-span*.5,0,.87)
		b.box(Vector3(.066,1.14,.074),support+Vector3.UP*.54,F.ALLOY)
		if i%2 == 0:
			b.box(Vector3(.31,33.,1.8),support+Vector3(0,-16.67,-.76),F.DARK)
			b.box(Vector3(.41,.19,1.98),support+Vector3(0,-.26,-.82),F.METAL)
			b.box(Vector3(.28,.071,.11),support+Vector3.UP*1.08,F.AMBER if level<0 else F.ICE)
		if detailed:
			b.box(Vector3(pitch-.07,.06,.24),support+Vector3(0,.18,-.09),F.WARNING)
			if i%4 == 1:
				var p := support+Vector3(0,.62,-1.25)
				b.box(Vector3(1.38,.96,.69),p,F.METAL)
				b.box(Vector3(1.24,.72,.07),p+Vector3.BACK*.35,F.GRILLE)
				b.box(Vector3(.072,.55,.09),p+Vector3(.49,0,.38),F.BEACON)


static func _core(b: Batch, p: Vector3, level: int, side: int, detailed: bool) -> void:
	var height := 3.86+side*.66
	var accent := F.AMBER if level < 0 else F.ICE
	var roof := p+Vector3.UP*height
	b.box(Vector3(2.24,36.,3.59),roof-Vector3.UP*18.,F.DARK)
	b.box(Vector3(2.36,.18,3.74),roof,F.ALLOY)
	b.box(Vector3(1.94,.39,3.06),roof+Vector3.UP*.24,F.GRILLE)
	b.box(Vector3(2.14,.09,.13),roof+Vector3(0,-.22,1.81),accent)
	for i in 4:
		var bay := roof+Vector3(.39,-1.21-i*1.73,1.85)
		b.box(Vector3(1.12,1.55,.18),bay,F.METAL)
		b.box(Vector3(.92,1.23,.06),bay+Vector3.BACK*.11,F.GRILLE)
		b.box(Vector3(.58,.107,.08),bay+Vector3(.19,-.61,.12),F.WARNING)
	for i in 2:
		var valve := roof+Vector3(-.84+i*.41,.12,2.)
		b.tube(valve-Vector3.UP*10., valve, .147, F.COPPER if i==0 else F.ALLOY)
		for j in 4:
			var joint := valve-Vector3.UP*(.33+j*2.26)
			b.tube(joint-Vector3.UP*.095,joint+Vector3.UP*.095,.184,F.METAL)
			b.tube(joint-Vector3.UP*.025,joint+Vector3.UP*.025,.191,accent)
	if not detailed:
		return
	# The outward-facing side is visible right up to the front cut.
	var sign_x := 1. if side==0 else -1.
	var cheek := roof+Vector3.RIGHT*sign_x*1.168
	for j in 4:
		var bay := cheek-Vector3.UP*(1.55+j*3.)
		b.box(Vector3(.129,2.77,3.21),bay,F.METAL)
		b.box(Vector3(.108,2.48,1.66),bay+Vector3(sign_x*.096,0,-.55),F.GRILLE)
		b.box(Vector3(.13,.062,1.52),bay+Vector3(sign_x*.16,1.16,-.55),accent)
		b.glow(bay+Vector3(sign_x*.24,1.16,-.55),Vector2(1.9,1.41),accent)
		for k in 2:
			var riser := bay+Vector3(sign_x*.16,0,.68+k*.43)
			b.tube(riser-Vector3.UP*1.5,riser+Vector3.UP*1.5,.126,F.COPPER if k==1 else F.ALLOY)
			b.tube(riser-Vector3.UP*.15,riser+Vector3.UP*.15,.171,F.DARK)
	for i in 2:
		var base := roof+Vector3(0,.46,i*1.43-.72)
		b.tube(base,base+Vector3.UP*.09,.59,F.DARK)
		b.tube(base+Vector3.UP*.08,base+Vector3.UP*.11,.55,F.ROTOR)
	var mast := roof+Vector3(.98,0,-1.59)
	b.tube(mast,mast+Vector3.UP*1.7,.046,F.ALLOY)
	b.tube(mast+Vector3.UP*1.7,mast+Vector3.UP*1.89,.083,F.BEACON)
	for j in 3:
		b.box(Vector3(.84-j*.21,.055,.064),mast+Vector3.UP*(.76+j*.26),F.METAL)


static func _district(b: Batch, width: float, side: int, level: int, detailed: bool) -> void:
	# Extend past the lit rooms into the corners of the viewport. One row
	# stops short of the far corner so the two rows don't occupy the same bay.
	var span := width + (24. if side==0 else 20.)
	var count := ceili(span/5.8)
	var pitch := span/count
	for i in count:
		var seed_value := fposmod((i+side*7)*.618+.23,1.)
		var x := (i+.5)*pitch-width*.5-(4. if side==0 else 14.)
		var height := 1.3+seed_value*4.8 + (2.3 if level>0 else 0.)
		var top := Vector3(x,height,-10.96-seed_value*1.21)
		var w := pitch-.39
		var face := F.GRILLE if level<0 else F.TOWER
		b.box(Vector3(w,42.,4.7),top-Vector3.UP*21.,face)
		b.box(Vector3(w+.16,.24,4.87),top,F.METAL)
		var lamp := F.AMBER if level < 0 or i%3==0 else F.ICE
		b.box(Vector3(w*.71,.12,.17),top+Vector3(0,-.29,2.38),lamp)
		if not detailed:
			continue
		var plant := top+Vector3(.14,.55,-.25)
		b.box(Vector3(w*.71,.93,2.74),plant,F.GRILLE)
		b.box(Vector3(w*.75,.099,2.81),plant+Vector3.UP*.49,F.ALLOY)
		for j in 3:
			var post := top+Vector3((j-1)*w*.461,-5.75,2.41)
			b.box(Vector3(.136,11.46,.24),post,F.DARK)
			b.box(Vector3(.069,1.34,.054),post+Vector3(0,4.61-j*.91,.15),lamp)
		if level < 0:
			for j in 2:
				var stack := top+Vector3((j-.5)*w*.46,0,.47)
				b.tube(stack,stack+Vector3.UP*2.2,.73,F.METAL)
				b.tube(stack+Vector3.UP*2.19,stack+Vector3.UP*2.33,.81,F.AMBER)
				b.tube(stack+Vector3.UP*2.32,stack+Vector3.UP*2.35,.72,F.DARK)
		elif i%2:
			var crown := top+Vector3(-w*.36,0,-1.77)
			b.tube(crown,crown+Vector3.UP*2.64,.077,F.METAL)
			b.tube(crown+Vector3.UP*2.64,crown+Vector3.UP*2.89,.12,F.BEACON)



static func _elbow(b: Batch, corner: Vector3, level: int, detailed: bool) -> void:
	# Continue both rear walls through a shared return shaft in the far corner.
	var top := corner + Vector3(-3.11,2.93 if level<=0 else 1.02,-3.11)
	b.box(Vector3(5.58,32.,5.58),top-Vector3.UP*16.,F.GRILLE if level<0 else F.TOWER)
	b.box(Vector3(5.74,.19,5.74),top,F.METAL)
	var band := F.AMBER if level<0 else F.ICE
	for side in 2:
		var facing := Basis(Vector3.UP,side*PI*.5)
		var bar := top+facing.z*2.85-Vector3.UP*.15
		b.box(Vector3(5.25,.072,.089),bar,band,Vector3(0,side*PI*.5,0))
		b.glow(bar,Vector2(3.14,1.93),band)
	if not detailed:
		return
	if level < 0:
		for i in 2:
			var tank := top+Vector3((i-.5)*2.44,0,0)
			b.tube(tank,tank+Vector3.UP*2.17,1.09,F.METAL)
			for y: float in [.21,1.39,2.15]:
				var ring := tank+Vector3.UP*y
				b.tube(ring-Vector3.UP*.061,ring+Vector3.UP*.061,1.13,F.COPPER)
			b.tube(tank+Vector3.UP*2.2,tank+Vector3.UP*2.29,.89,F.ROTOR)
	else:
		var mast := top+Vector3(-.84,.01,-.84)
		b.box(Vector3(2.16,.83,2.16),mast+Vector3.UP*.47,F.GRILLE)
		b.tube(mast,mast+Vector3.UP*4.11,.095,F.ALLOY)
		for j in 3:
			var y := 1.36+j*.84
			b.tube(mast+Vector3.UP*y,mast+Vector3.UP*(y+.17),.68-.14*j,F.METAL)
		b.tube(mast+Vector3.UP*4.11,mast+Vector3.UP*4.32,.128,F.BEACON)
		for j in 3:
			var unit := top+Vector3(1.52,.46,(j-1)*1.45)
			b.box(Vector3(1.56,.84,1.24),unit,F.GRILLE)
			b.tube(unit+Vector3.UP*.43,unit+Vector3.UP*.51,.51,F.ROTOR)
