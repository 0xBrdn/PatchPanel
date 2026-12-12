extends Node3D
## Recessed brushed doors, overhead indicator, threshold and landing lights.
signal sound(cue: String)

const Fabrication := preload("res://props/fabrication.gd")
const LiftPanel := preload("res://ui/lift_panel.gd")
var _leaves: Array[Node3D] = []
var _open := false
var _animate := true
var _slide: Tween
var _indicator: Label3D
var _runners: Array[Node3D] = []


func build(palette: Theme, level: int, animated: bool) -> void:
	_animate = animated
	var fab := Fabrication.new(self, palette)
	var metal := fab.finish(&"steel_500")
	var dark := fab.finish(&"ink")
	var alloy := fab.finish(&"fog")
	var amber := fab.finish(&"warn", 1.65)
	var line := fab.finish(&"blue_team", 1.5)
	fab.part(Vector3(3.28, 2.85, .08), Vector3(0, 1.42, -1.37), dark)
	fab.part(Vector3(3.13,.37,1.22), Vector3(0,2.61,-.77), dark)
	fab.part(Vector3(2.,.04,.64), Vector3(0,2.37,-.81), line)
	fab.part(Vector3(2.06,.052,1.38), Vector3(0,.01,-.65), metal)
	for i in 9:
		fab.part(Vector3(.206,2.3,.085), Vector3((i-4)*.22,1.2,-1.27), metal)
	fab.part(Vector3(1.94,.054,.11), Vector3(0,.85,-1.15), alloy)
	for x: float in [-.81, .81]:
		fab.part(Vector3(.035,2.13,.12), Vector3(x,1.23,-1.19), line)
		var bar := Node3D.new()
		bar.position = Vector3(x,.26,-1.1)
		add_child(bar)
		var track := Fabrication.new(bar,palette)
		track.part(Vector3(.16,.095,.07),Vector3.ZERO,amber)
		track.flush()
		_runners.append(bar)
	fab.part(Vector3(3.44, .14, 1.44), Vector3(0, 2.85, -.7), metal)
	fab.part(Vector3(2.84, .05, .08), Vector3(0, 2.765, -.41), line)
	fab.part(Vector3(3.04, .025, 1.81), Vector3(0, .013, -.01), metal)
	fab.part(Vector3(2.8, .03, .04), Vector3(0, .028, .87), amber)
	for n in 19:
		fab.part(Vector3(.083, .015, .18), Vector3((n-9)*.145, .03, .73), amber, Vector3(0, .55, 0))
	for side: int in [-1, 1]:
		var x := 1.32 * side
		fab.part(Vector3(.61, 2.78, 1.28), Vector3(x, 1.39, -.69), metal)
		fab.part(Vector3(.072, 2.32, .055), Vector3(x, 1.28, -.031), dark)
		fab.part(Vector3(.03, 1.84, .064), Vector3(x, 1.5, -.019), line)
		fab.part(Vector3(.1, 2.47, .12), Vector3(1.014*side, 1.24, -.09), alloy)
		var leaf := Node3D.new()
		leaf.name = "DoorL" if side < 0 else "DoorR"
		leaf.position = Vector3(.49*side, 1.215, -.235)
		_leaves.append(leaf)
		add_child(leaf)
		var sheet := Fabrication.new(leaf, palette)
		# Split the leaves around a continuous smoked observation window.
		sheet.part(Vector3(.96,.68,.108),Vector3(0,-.87,0),metal)
		sheet.part(Vector3(.96,.28,.108),Vector3(0,1.063,0),metal)
		sheet.part(Vector3(.12,1.47,.108),Vector3(.412*side,.193,0),alloy)
		var glass := sheet.finish(&"blue_team").duplicate() as StandardMaterial3D
		glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		glass.albedo_color.a = .095
		sheet.part(Vector3(.84,1.45,.014),Vector3(-.059*side,.195,0),glass)
		for y: float in [-.535,.923]:
			sheet.part(Vector3(.95,.043,.125),Vector3(0,y,0),alloy)
		for i in 6:
			sheet.part(Vector3(.063,.22,.025), Vector3((i-2.5)*.136,-.89,.063),dark,Vector3(0,0,-.31))
		sheet.part(Vector3(.92,.032,.029),Vector3(0,-.64,.06),amber)
		sheet.flush()
	fab.part(Vector3(.27, .52, .12), Vector3(1.34, 1.25, .018), dark)
	for n in 3:
		fab.part(Vector3(.12, .064, .06), Vector3(1.34, 1.37-n*.12, .09), amber if 1-n == level else alloy)
	_indicator = fab.lettering("▲   " + LiftPanel.deck(level) + "   ▼", .18, Vector3(0, 2.595, -.125), &"warn")
	fab.lettering("LIFT   A", .206, Vector3(0, .038, .18), &"text").rotation.x = -PI/2.
	fab.flush()


func is_open() -> bool:
	return _open


func indicate(origin: int, destination: int, progress: float) -> void:
	var arrow := "▲" if destination > origin else "▼"
	var number := roundi(lerpf(origin, destination, progress))
	_indicator.text = "%s   %s   %s" % [arrow, LiftPanel.deck(number), arrow]
	if _animate:
		for bar in _runners:
			bar.position.y = .26 + 1.85 * fposmod((origin-destination)*progress*3.,1.)


func set_open(value: bool) -> void:
	if value == _open:
		return
	_open = value
	sound.emit("lift_open" if value else "lift_close")
	if _slide:
		_slide.kill()
	if _animate:
		_slide = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	for leaf in _leaves:
		var x := signf(leaf.position.x) * (.99 if value else .49)
		if _animate:
			_slide.tween_property(leaf, "position:x", x, .31)
		else:
			leaf.position.x = x
