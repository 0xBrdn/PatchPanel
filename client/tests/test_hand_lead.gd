extends SceneTree

const HandLead := preload("res://cables/hand_lead.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var lead := HandLead.new()
	root.add_child(lead)
	lead.reset(Vector3(0.0, 1.2, 0.0))

	for _i in 20:
		lead.step(0.016)

	var pts := lead.get_points()
	assert(pts.size() == 11)
	assert(pts[0].is_equal_approx(Vector3(0.0, 1.2, 0.0)))
	# Free end sags under gravity but stays above floor clamp.
	assert(pts[pts.size() - 1].y < 1.2 and pts[pts.size() - 1].y >= 0.02)

	# Move hand and verify start pin follows.
	lead.pin_start = Vector3(2.0, 1.2, 1.0)
	lead.step(0.016)
	assert(lead.get_points()[0].is_equal_approx(Vector3(2.0, 1.2, 1.0)))

	quit(0)
