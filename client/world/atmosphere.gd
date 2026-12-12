extends RefCounted
## Set dressing stays in the non-walkable wall band. Dimensions are in metres.
const Batch := preload("res://props/fabrication.gd")
const Air := preload("res://render/airborne.gdshader")
const Glass := preload("res://render/ops_glass.gdshader")


static func install(room: Node3D, palette: Theme, half: Vector3, level: int, budget: Node,
		motion: bool, detailed: bool) -> void:
	var fab := Batch.new(room, palette)
	var ink := fab.finish(&"ink")
	var alloy := fab.finish(&"steel_500")
	var token := &"ok" if level < 0 else (&"warn" if level > 0 else &"blue_team")
	var accent := fab.finish(token, 1.36)
	# Exposed raised-floor substructure, cable strata and locating studs on the two cut edges.
	for axis in 2:
		var length := half[axis*2]
		var along := Vector3.RIGHT if axis == 0 else Vector3.BACK
		var normal := Vector3.BACK if axis == 0 else Vector3.RIGHT
		var edge := normal * half[2-axis*2]
		var rot := Vector3(0, -axis*PI*.5, 0)
		fab.part(Vector3(2*length, .42, .13), edge - Vector3.UP*.243, ink, rot)
		fab.part(Vector3(2*length, .06, .17), edge - Vector3.UP*.047, alloy, rot)
		for y: float in [.15, .235, .329]:
			fab.part(Vector3(2*length, .034, .13), edge - Vector3.UP*y + normal*.032, alloy, rot)
		for n in int(length):
			var p := edge + along * (1.-length+n*2.) - Vector3.UP*.249
			fab.part(Vector3(.183, .39, .219), p, alloy, rot)
			fab.part(Vector3(.071, .129, .049), p+normal*.116, ink, rot)
			fab.part(Vector3(.51, .036, .064), p+normal*.099+along*.61+Vector3.UP*.1, accent, rot)
	if room.name == &"plant":
		_plant(room, fab, half, motion)
	elif room.name == &"gallery":
		_gallery(fab, half, motion)
	elif room.name == &"office" and half.x > 7.:
		_office(fab, half)
	fab.flush()
	if not detailed or half.x < 3. or half.z < 2.:
		return
	if motion:
		air(room, palette, Vector3(0, 1.66, -.49*half.z), Vector3(half.x-.4, .94, half.z*.44), false)
		if level < 0:
			for x: float in [-.58, .62]:
				air(room, palette, Vector3(x*half.x, .08, .74-half.z), Vector3(.41,.01,.095), true)
	if budget:
		for side in [-1, 1]:
			var lamp := OmniLight3D.new()
			lamp.name = "WallWash"
			lamp.position = Vector3(half.x*side*.62, 1.82, 1.05-half.z)
			var wash := token if side > 0 else &"warn"
			if level > 0:
				wash = &"blue_team" if side > 0 else &"red_team"
			lamp.light_color = palette.get_color(wash, &"Palette")
			lamp.light_energy = 2.6
			lamp.omni_range = 5.85
			lamp.omni_attenuation = 1.28
			if not budget.attach(lamp, room, &"room"):
				lamp.free()


static func air(room: Node3D, palette: Theme, origin: Vector3, half: Vector3, mist: bool,
		tint: StringName = &"blue_team") -> void:
	var particles := GPUParticles3D.new()
	particles.name = "CoolantVapor" if mist else "SuspendedDust"
	particles.position = origin
	particles.amount = 22 if mist else clampi(int(half.x*half.z*2.35), 24, 104)
	particles.lifetime = 2.85 if mist else 7.
	particles.fixed_fps = 30
	particles.preprocess = 1.4
	particles.local_coords = true
	particles.visibility_aabb = AABB(-half-Vector3(1.,.51,1.), 2.*half+Vector3(2.,3.,2.))
	particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sim := ParticleProcessMaterial.new()
	sim.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	sim.emission_box_extents = half
	sim.direction = Vector3(.1, 1., .08) if mist else Vector3(.7, -.21, .3)
	sim.gravity = Vector3(0, .068, 0) if mist else Vector3.ZERO
	sim.spread = 27.0
	sim.initial_velocity_min = .28 if mist else .06
	sim.initial_velocity_max = .61 if mist else .18
	sim.scale_min = .55
	sim.scale_max = 1.45
	particles.process_material = sim
	var quad := QuadMesh.new()
	quad.size = Vector2(.98, .73) if mist else Vector2(.038,.038)
	var material := ShaderMaterial.new()
	material.shader = Air
	material.set_shader_parameter("tint", palette.get_color(tint if mist else &"text", &"Palette"))
	material.set_shader_parameter("vapor", mist)
	quad.material = material
	particles.draw_pass_1 = quad
	room.add_child(particles, true)


static func _plant(root: Node3D, fab: Batch, half: Vector3, motion: bool) -> void:
	var pipe := fab.finish(&"steel_500")
	var nickel := fab.finish(&"fog")
	var dark := fab.finish(&"ink")
	var mint := fab.finish(&"ok", 1.25)
	var amber := fab.finish(&"warn", .68)
	# Paired turbine banks with radial guards and insulated return lines.
	for sign_x: int in [-1,1]:
		var origin := Vector3(sign_x * half.x * .60, 1.31, .48-half.z)
		fab.part(Vector3(5.21, 2.44, .36), origin, dark)
		for n in 3:
			var line := origin+Vector3(0, 1.31+.161*n, -.04)
			fab.drum(.071, 5.52, line, pipe if n != 1 else mint).rotation.z = PI/2.
			for i in 6:
				fab.drum(.088, .09, line+Vector3(i-2.5, 0, 0), nickel).rotation.z = PI/2.
		for index in 2:
			var p := origin+Vector3(-1.22+2.44*index, 0, .19)
			fab.drum(1.09, .18, p, pipe).rotation.x = PI/2.
			fab.drum(.99, .21, p, dark).rotation.x = PI/2.
			var turbine := Node3D.new()
			turbine.name = "Turbine"
			root.add_child(turbine, true)
			turbine.position = p+Vector3.BACK*.14
			var blades := Batch.new(turbine, fab.palette)
			for k in 12:
				var a := k*TAU/12
				var spoke := Vector3(cos(a), sin(a), 0)
				blades.part(Vector3(.69,.215,.048), spoke*.543, pipe, Vector3(.45,0,a+.31))
				blades.part(Vector3(.134,.207,.051), spoke*.813 + Vector3(-spoke.y,spoke.x,0)*.087, nickel, Vector3(.45,0,a+.31))
				fab.part(Vector3(.127,.045,.038), p+spoke*1.034+Vector3.BACK*.111, amber if k%3 == 0 else mint, Vector3(0,0,a+PI*.5))
			blades.flush()
			for k in 13:
				var y := (k-6)*.152
				fab.part(Vector3(2.*sqrt(1.-y*y), .025, .049), p+Vector3(0,y,.251), dark)
			fab.drum(.21, .31, p+Vector3.BACK*.131, dark).rotation.x = PI/2.
			fab.drum(.116, .03, p+Vector3.BACK*.3, mint).rotation.x = PI/2.
			if motion:
				turbine.create_tween().set_loops().tween_property(turbine, "rotation:z", sign_x*TAU, 3.8+index*.5).as_relative()
		fab.lettering("CHILLED WATER   /   %02d" % (1 if sign_x < 0 else 2), .136, origin + Vector3(0, -1.121, .36), &"ok")


static func _gallery(fab: Batch, half: Vector3, motion: bool) -> void:
	# A curved bank of large displays above the service corridor.
	var pivot := Vector3(.51-half.x, 1.39, .1)
	var dark := fab.finish(&"ink")
	var edge := fab.finish(&"steel_500")
	for i in 3:
		var rotation := Vector3(0, PI*.5+(i-1)*.095, 0)
		var front := Basis.from_euler(rotation)*Vector3.BACK
		var pos := pivot+Vector3(absf(i-1)*.166,0,(i-1)*3.19)
		fab.part(Vector3(3.21, 1.81, .21), pos, dark, rotation)
		fab.part(Vector3(3.12, .047, .29), pos+Vector3.UP*.895, edge, rotation)
		var panel := ShaderMaterial.new()
		panel.shader = Glass
		panel.set_shader_parameter("ink", fab.palette.get_color(&"ink", &"Palette"))
		panel.set_shader_parameter("trace", fab.palette.get_color(&"blue_team", &"Palette"))
		panel.set_shader_parameter("target", fab.palette.get_color(&"warn", &"Palette"))
		panel.set_shader_parameter("phase", i*2.8)
		panel.set_shader_parameter("animate", motion)
		fab.part(Vector3(3.078, 1.47, 0), pos+front*.122, panel, rotation)
		var label := fab.lettering(["METRO   /   01", "UPLINK   /   02", "WEATHER   /   03"][i], .099, pos+front*.14-Vector3.UP*.817)
		label.rotation = rotation


static func _office(fab: Batch, half: Vector3) -> void:
	# Low lockers, patch bins and a planted shelf under the side service wall.
	var edge := fab.finish(&"steel_500")
	var dark := fab.finish(&"steel_900")
	var tag := fab.finish(&"warn", .73)
	var base := Vector3(.57-half.x, .41, 0)
	for i in 5:
		var p := base+Vector3(0, 0, (i-2)*.86)
		fab.part(Vector3(.51,.8,.852), p, dark)
		for j in 3:
			var face := p+Vector3(.269,(j-1)*.236,0)
			fab.part(Vector3(.045,.208,.775), face, edge)
			fab.part(Vector3(.04,.055,.284), face+Vector3.RIGHT*.041, dark)
			fab.part(Vector3(.047,.063,.071), face+Vector3(.04,0,.261), tag)
	fab.part(Vector3(.64,.055,4.35), base+Vector3.UP*.423, edge)
	for sign_z in [-1,1]:
		preload("res://world/office_details.gd")._planter(fab, base+Vector3(0,.448,sign_z*1.73))
	for i in 3:
		var p := base+Vector3(.035,.49+i*.084,-.127+i*.067)
		fab.part(Vector3(.44,.077,.69), p, edge if i%2 else dark)
		fab.part(Vector3(.019,.044,.18), p+Vector3.RIGHT*.225, tag)
