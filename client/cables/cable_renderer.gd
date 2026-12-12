class_name CableRenderer
extends Node3D

const RoutedCable := preload("res://cables/routed_cable.gd")

const BASEBOARD_Y := 0.08
const TRAY_Y := 2.65

var reduced_motion := false
var _cables: Dictionary = {}
var _rear: Dictionary = {}


func clear_cables() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	_cables.clear()
	_rear.clear()


func is_plugged(cable_id: String) -> bool:
	return _cables.has(cable_id)


func get_cable_node(cable_id: String) -> Node3D:
	return _cables.get(cable_id, null)


static func build_orthogonal_route(p_a: Vector3, p_b: Vector3, tray_y: float = BASEBOARD_Y) -> PackedVector3Array:
	var pts := PackedVector3Array([p_a])
	var wp1 := Vector3(p_a.x, tray_y, p_a.z)
	if not wp1.is_equal_approx(pts[pts.size() - 1]):
		pts.append(wp1)
	var wp2 := Vector3(p_b.x, tray_y, p_a.z)
	if not wp2.is_equal_approx(pts[pts.size() - 1]):
		pts.append(wp2)
	var wp3 := Vector3(p_b.x, tray_y, p_b.z)
	if not wp3.is_equal_approx(pts[pts.size() - 1]):
		pts.append(wp3)
	if not p_b.is_equal_approx(pts[pts.size() - 1]):
		pts.append(p_b)
	return pts


func sync_from_entities(cables: Array[Dictionary], port_positions: Dictionary, vlan_by_cable: Dictionary = {}, active_leads: Variant = null) -> void:
	clear_cables()
	for entry: Dictionary in cables:
		var cable_id: String = str(entry.get("id", ""))
		var fields: Dictionary = entry.get("fields", {})
		var endpoints: Array = fields.get("endpoints", [])
		if cable_id.is_empty() or endpoints.size() < 2:
			continue
		var key_a := _endpoint_key(endpoints[0])
		var key_b := _endpoint_key(endpoints[1])
		if not port_positions.has(key_a) or not port_positions.has(key_b):
			continue
		var p_a: Vector3 = port_positions[key_a]
		var p_b: Vector3 = port_positions[key_b]
		var cable := RoutedCable.new()
		cable.name = cable_id
		if p_a.distance_to(p_b) < .001:
			cable.free()
			continue
		var same_rack := Vector2(p_a.x-p_b.x,p_a.z-p_b.z).length() < 1.02 and minf(p_a.y,p_b.y) > .3
		if same_rack:
			cable.route = preload("res://cables/sleeve.gd").loop(p_a,p_b,.48,.54)
			cable.radius = .025
		else:
			var lane := float(_cables.size()%6) * .095
			var a := p_a + Vector3(0,0,.24+lane)
			var b := p_b + Vector3(0,0,.24+lane)
			cable.route = PackedVector3Array([p_a])
			cable.route.append_array(build_orthogonal_route(a,b,BASEBOARD_Y))
			cable.route.append(p_b)
			cable.rounded = true
		cable.vlan_slot = posmod(int(vlan_by_cable.get(cable_id, 0)), 8)
		var active: bool = active_leads == null or active_leads.has(cable_id)
		cable.linked = active
		cable.traffic = .6 if active and not reduced_motion else 0.0
		_cables[cable_id] = cable
		add_child(cable)


static func _endpoint_key(ep: Dictionary) -> String:
	var owner_id: String = str(ep.get("owner_id", ""))
	var port_id: Variant = ep.get("port_id", null)
	if port_id == null or str(port_id).is_empty():
		return owner_id
	return "%s:%s" % [owner_id, str(port_id)]


## Fixed rear runs are not patchable. Expose their route in a recessed floor
## channel so that the wall jack and its corresponding panel can be traced.
func rear_runs(ports: Array[Dictionary], positions: Dictionary, vlans: Dictionary, active: Dictionary) -> void:
	var palette: Theme = get_node("/root/Palette").theme
	var fab := preload("res://props/fabrication.gd").new(self,palette)
	var trough := fab.finish(&"ink")
	var lip := fab.finish(&"steel_500")
	var lane := 0
	for entry: Dictionary in ports:
		var f: Dictionary = entry.fields
		var jack: Variant = f.get("wall_jack_id")
		if jack == null or not positions.has(jack) or not positions.has(entry.id):
			continue
		var start: Vector3 = positions[jack] - Vector3(0,0,.18)
		var end: Vector3 = positions[entry.id] - Vector3(0,0,.86)
		var channel := .049
		var bend := Vector3(end.x,channel,start.z+.15*(lane%4))
		var a := Vector3(start.x,channel,bend.z)
		var b := Vector3(end.x,channel,end.z)
		var run := RoutedCable.new()
		run.name = "Rear_" + str(jack)
		run.route = PackedVector3Array([start,a])
		if not a.is_equal_approx(bend):
			run.route.append(bend)
		if not b.is_equal_approx(bend):
			run.route.append(b)
		run.route.append(end)
		run.rounded = true
		run.radius = .035
		run.vlan_slot = posmod(int(vlans.get(f.get("cable_id"),1)),8)
		run.linked = active.has(f.get("cable_id"))
		run.traffic = .45 if run.linked and not reduced_motion else 0.
		add_child(run)
		_rear[jack] = run
		for leg in [[a,bend],[bend,b]]:
			var mid: Vector3 = (leg[0]+leg[1])*.5
			mid.y = .008
			var span: Vector3 = (leg[0]-leg[1]).abs()
			if span.length_squared() < .001:
				continue
			var normal := span.normalized().cross(Vector3.UP).abs()
			fab.part(span+normal*.155+Vector3.UP*.012,mid,trough)
			for side: int in [-1,1]:
				fab.part(span+normal*.017+Vector3.UP*.027,mid+normal*.081*side,lip)
		lane += 1
	fab.flush()


func signal_on_lead(id: String, forward: bool, ends: Array) -> void:
	if _cables.has(id):
		_cables[id].signal_frame(forward)
	for index in ends.size():
		var jack := _endpoint_key(ends[index])
		if _rear.has(jack):
			_rear[jack].signal_frame(forward == (index == 1))
