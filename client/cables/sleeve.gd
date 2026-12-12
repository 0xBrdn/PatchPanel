extends RefCounted
## A continuous tube with parallel-transported cross sections. UV.x measures
## distance along the curve, so a signal never restarts at a corner.

static func tube(points: PackedVector3Array, radius: float, material: Material, sides := 10) -> ArrayMesh:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var triangles := PackedInt32Array()
	var length := 0.0
	var axis := Vector3.RIGHT
	var last := Vector3.ZERO
	for i in points.size():
		var p := points[i]
		var tangent := (points[mini(i+1,points.size()-1)] - points[maxi(i-1,0)]).normalized()
		if tangent.is_zero_approx():
			tangent = last if i else Vector3.UP
		if i:
			length += p.distance_to(points[i-1])
			axis = Quaternion(last, tangent) * axis
		elif absf(axis.dot(tangent)) > .92:
			axis = Vector3.UP
		axis = axis.slide(tangent).normalized()
		var second := tangent.cross(axis)
		last = tangent
		for j in sides+1:
			var angle := TAU*j/sides
			var normal := axis*cos(angle) + second*sin(angle)
			var n := vertices.size()
			vertices.append(p + normal*radius)
			normals.append(normal)
			uv.append(Vector2(length, float(j)/sides))
			if i and j:
				var previous := n-sides-1
				triangles.append_array(PackedInt32Array([previous-1,n-1,n,previous-1,n,previous]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = triangles
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, material)
	return mesh


static func fillet(route: PackedVector3Array, radius := .19) -> PackedVector3Array:
	var pts := PackedVector3Array([route[0]])
	for i in range(1,route.size()-1):
		var p := route[i]
		var r := minf(radius, minf(p.distance_to(route[i-1]),p.distance_to(route[i+1]))*.43)
		var a := p.move_toward(route[i-1],r)
		var b := p.move_toward(route[i+1],r)
		for j in 7:
			var t := j/6.0
			pts.append(a.lerp(p,t).lerp(p.lerp(b,t),t))
	pts.append(route[route.size()-1])
	return pts


static func loop(a: Vector3, b: Vector3, depth: float, slack: float) -> PackedVector3Array:
	var points := PackedVector3Array()
	var belly := (a+b)*.5 + Vector3(0,-slack,depth)
	var span := Vector3((b.x-a.x)*.42,0,0)
	if absf(span.x) < .08:
		span.x = .085
	for i in 41:
		var t := i/20.0
		if i <= 20:
			points.append(a.bezier_interpolate(a+Vector3.BACK*depth,belly-span,belly,t))
		else:
			points.append(belly.bezier_interpolate(belly+span,b+Vector3.BACK*(depth*.62),b,t-1.0))
	return points
