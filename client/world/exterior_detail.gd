extends RefCounted
## Close-range details for the strip of scenery just behind the playable walls.
const Batch := preload("res://world/exterior_batch.gd")
const F := Batch.Finish


static func office(b: Batch, x: float, pitch: float, index: int, services: bool) -> void:
	var lamp := Vector3(x,3.04,-4.75)
	b.box(Vector3(pitch*.79,.104,.53),lamp,F.DARK)
	b.box(Vector3(pitch*.73,.045,.36),lamp-Vector3.UP*.068,F.ICE if services else F.AMBER)
	b.glow(lamp-Vector3.UP*.15,Vector2(3.3,1.86),F.ICE if services else F.AMBER)
	for side in [-1,1]:
		var hook := lamp+Vector3(side*pitch*.31,.154,0)
		b.box(Vector3(.043,.39,.066),hook,F.ALLOY)
		b.box(Vector3(.056,.16,.79),hook+Vector3(0,.134,-.33),F.METAL)
	var base := Vector3(x,.41,-2.46)
	b.box(Vector3(pitch-.21,.086,.084),base,F.ALLOY)
	b.box(Vector3(pitch*.39,.04,.09),base+Vector3(0,.078,0),F.ICE)
	# Fins between workstations and illuminated equipment niches.
	b.box(Vector3(.091,2.77,2.46),Vector3(x-pitch*.5,1.77,-4.51),F.DARK)
	b.box(Vector3(.102,2.39,.084),Vector3(x-pitch*.5,1.67,-3.27),F.ALLOY)
	if services:
		for i in 3:
			var start := Vector3(x+(i-1)*pitch*.28,2.45,-4.67)
			var end := start+Vector3(.34,.41,-.09)
			b.tube(start,end,.049,F.COPPER if i==1 else F.ALLOY)
			b.tube(end,end+Vector3.UP*.47,.05,F.DARK)
		return
	var plant := Vector3(x+pitch*.36,1.34,-3.99)
	if index%2:
		b.box(Vector3(.27,.28,.26),plant,F.ALLOY)
		for j in 4:
			var theta := j*PI*.5
			var leaf := Vector3(cos(theta),0,-sin(theta))
			b.box(Vector3(.117,.38,.07),plant+leaf*.112+Vector3.UP*.255,F.FOLIAGE,Vector3(0,theta,-.49))
	else:
		b.box(Vector3(.44,.16,.42),plant,F.DARK)
		b.box(Vector3(.32,.058,.42),plant+Vector3.UP*.11,F.ALLOY)
	for i in 2:
		var key := Vector3(x+(i-.5)*1.13,1.242,-3.94)
		b.box(Vector3(.62,.042,.206),key,F.DARK)
		b.box(Vector3(.42,.015,.05),key+Vector3.UP*.024,F.ALLOY)
	# Warm, slatted partition at the back of alternating desks.
	if index%3:
		for j in 6:
			b.box(Vector3(pitch*.72,.053,.136),Vector3(x,2.14+j*.13,-5.51),F.ALLOY,Vector3(-.43,0,0))


static func condenser(b: Batch, center: Vector3, pitch: float, radius: float) -> void:
	var cap := center+Vector3.UP*.75
	var ledge := pitch*.5-.34
	for side in [-1,1]:
		b.box(Vector3(.18,.083,3.68),cap+Vector3.RIGHT*ledge*side,F.ALLOY)
		b.box(Vector3(.144,.071,1.44),cap+Vector3(ledge*side,.06,.52),F.WARNING)
		b.box(Vector3(.28,.11,.44),cap+Vector3(ledge*side,.042,-1.47),F.DARK)
		b.box(Vector3(.17,.04,.27),cap+Vector3(ledge*side,.119,-1.47),F.BEACON)
		var flap := cap+Vector3(side*(radius+.32),.036,-.32)
		if radius+.55 < ledge:
			b.box(Vector3(.416,.096,2.26),flap,F.GRILLE)
		for j in 3:
			var stud := cap+Vector3(side*ledge,.059,-1.02+j*1.25)
			b.tube(stud,stud+Vector3.UP*.056,.056,F.DARK)
	b.box(Vector3(pitch*.65,.05,.22),cap+Vector3(0,0,1.78),F.WARNING)
	b.glow(cap+Vector3(0,.15,-1.79),Vector2(2.73,1.49),F.AMBER)
	b.box(Vector3(pitch*.47,.113,.135),cap+Vector3(0,.039,-1.79),F.AMBER)
	# Feed and return with a bolted valve wheel and an inspection cap.
	var handle := cap+Vector3(-ledge+.35,.36,-1.91)
	b.tube(handle-Vector3.UP*.38,handle,.077,F.METAL)
	b.tube(handle,handle+Vector3.UP*.046,.237,F.COPPER)
	b.tube(handle+Vector3.UP*.045,handle+Vector3.UP*.056,.18,F.DARK)
	for i in 3:
		b.box(Vector3(.41,.049,.043),handle+Vector3.UP*.061,F.COPPER,Vector3(0,i*PI/3.,0))


static func rooftop(b: Batch, roof: Vector3, span: float, index: int) -> void:
	for i in 2:
		var vent := roof+Vector3((i-.5)*span*.312,.91,-.22)
		var r := minf(span*.139,.59)
		b.tube(vent,vent+Vector3.UP*.085,r,F.DARK)
		b.tube(vent+Vector3.UP*.085,vent+Vector3.UP*.112,r*.86,F.ROTOR)
		var trim := roof+Vector3((i-.5)*(span-.22),-4.42,1.954)
		b.box(Vector3(.172,8.78,.37),trim,F.METAL)
		b.box(Vector3(.047,3.86,.075),trim+Vector3(0,1.84,.201),F.ICE if index%2 else F.AMBER)
	# Maintenance landings with sunken glazing and head-high guard rails.
	for j in 2:
		var edge := roof+Vector3(0,-2.08-3.77*j,2.28)
		b.box(Vector3(span-.18,.146,.72),edge,F.DARK)
		b.box(Vector3(span-.22,.049,.068),edge+Vector3(0,.056,.36),F.ALLOY)
		b.box(Vector3(span-.28,.047,.05),edge+Vector3(0,.51,.31),F.ALLOY)
		for k in 5:
			b.box(Vector3(.046,.51,.046),edge+Vector3((k-2)*(span-.32)*.25,.25,.31),F.METAL)
	if index%2:
		var blade := roof+Vector3(-span*.5-.06,-1.55,1.31)
		b.box(Vector3(.22,3.22,.92),blade,F.DARK)
		b.box(Vector3(.04,3.09,.79),blade+Vector3.LEFT*.121,F.LIGHTBOX)
		b.box(Vector3(.04,3.09,.79),blade+Vector3.RIGHT*.121,F.LIGHTBOX)


static func patrol(b: Batch, side: int, level: int, width: float) -> void:
	if width < 4. or level < 0:
		return
	# Movement is shared with the floor shadow and the glass reflection.
	b.movement = Batch.Motion.NORTH if side == 0 else Batch.Motion.WEST
	if level == 0:
		var p := Vector3(0,.83,-1.89)
		b.box(Vector3(1.46,.36,.78),p-Vector3.UP*.181,F.DARK)
		b.box(Vector3(1.32,.68,.75),p+Vector3.UP*.21,F.ALLOY)
		b.box(Vector3(1.38,.13,.8),p+Vector3.UP*.509,F.METAL)
		b.box(Vector3(1.05,.41,.035),p+Vector3(0,.193,.389),F.GRILLE)
		b.box(Vector3(.59,.072,.077),p+Vector3(0,.29,.399),F.AMBER)
		b.box(Vector3(.74,.89,.67),p+Vector3(-.16,1.01,0),F.DARK)
		b.box(Vector3(.67,.37,.037),p+Vector3(-.16,1.14,.345),F.DISPLAY)
		b.tube(p+Vector3(.44,.55,0),p+Vector3(.44,1.34,0),.038,F.ALLOY)
		b.tube(p+Vector3(.44,1.34,0),p+Vector3(.44,1.49,0),.092,F.BEACON)
		for x in [-.48,.48]:
			b.tube(p+Vector3(x,-.29,-.414),p+Vector3(x,-.29,.414),.163,F.DARK)
			b.tube(p+Vector3(x,-.29,.412),p+Vector3(x,-.29,.428),.098,F.METAL)
	else:
		var p := Vector3(0,2.68,-1.87)
		b.glow(p-Vector3.UP*.32,Vector2(1.62,1.42),F.ICE)
		b.box(Vector3(.86,.29,.58),p,F.METAL)
		b.box(Vector3(.61,.14,.42),p-Vector3.UP*.17,F.DARK)
		b.box(Vector3(.21,.08,.23),p-Vector3.UP*.263,F.ICE)
		b.box(Vector3(.52,.087,.06),p+Vector3.BACK*.296,F.AMBER)
		for x in [-1,1]:
			b.box(Vector3(.56,.087,.13),p+Vector3(x*.57,.09,0),F.DARK)
			for z in [-1,1]:
				var motor := p+Vector3(x*.76,.135,z*.317)
				b.tube(motor-Vector3.UP*.087,motor,.26,F.DARK)
				b.tube(motor,motor+Vector3.UP*.023,.226,F.ROTOR)
				b.box(Vector3(.086,.048,.095),motor+Vector3.UP*.043,F.BEACON)
	b.movement = Batch.Motion.FIXED
