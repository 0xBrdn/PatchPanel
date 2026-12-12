extends RefCounted
## The walk and camera run locally. Only a confirmed room change opens the destination.
const DISTANCE := preload("res://scenes/isometric_camera.gd").DISTANCE

enum Phase { IDLE, ENTER, CLOSE, TRAVEL, OPEN, EXIT }
signal boarded(destination: String)
signal cue(name: String)
signal finished
signal stalled

var phase := Phase.IDLE
var _time := 0.
var _from: int
var _to: int
var _dispatch_delay: float
var _duration: float
var _target: String
var _car: Node3D
var _actor: Node3D
var _camera: Camera3D
var _motion: bool
var _start: Vector3
var _outer: Transform3D
var _wide: float
var _inside: Vector3


func begin(car: Node3D, actor: Node3D, camera: Camera3D, source: int, level: int,
		destination: String, motion: bool, timing: Dictionary) -> void:
	_car = car
	_actor = actor
	_camera = camera
	_motion = motion
	_from = source
	_to = level
	_dispatch_delay = timing.get("door_seconds", .3)
	_duration = maxf(.01, absf(_to - _from) * float(timing.get("seconds_per_floor", .7)))
	_target = destination
	_start = actor.position
	_outer = camera.transform
	_wide = camera.size
	_inside = car.position + Vector3(0, .036, -.82)
	camera.set_process(false)
	camera.set_process_unhandled_input(false)
	car.set_open(true)
	phase = Phase.ENTER
	_time = 0.


func arrive(car: Node3D) -> void:
	_car = car
	_inside = car.position + Vector3(0, .036, -.82)
	_actor.position = _inside
	_actor.rotation.y = 0
	_outer.origin = Vector3(_camera.focus.x, 0., _camera.focus.y) + _outer.basis.z * DISTANCE
	_wide = _camera.framing_size()
	_frame(1.)
	phase = Phase.OPEN
	_time = 0.
	cue.emit("lift_bell")


func _frame(zoom: float) -> void:
	# Interpolate focus and viewing direction separately to keep the actor in frame.
	var close := Basis.from_euler(Vector3(-.12, 0, 0))
	var basis := _outer.basis.slerp(close, zoom)
	var focus := _outer.origin - _outer.basis.z * DISTANCE
	focus = focus.lerp(_car.position + Vector3(0, 1.37, -.55), zoom)
	_camera.transform = Transform3D(basis, focus + basis.z * lerpf(DISTANCE, 3.9, zoom))
	_camera.size = lerpf(_wide, 3.56, zoom)


func step(delta: float, model) -> void:
	_time += delta
	var before := _actor.position
	match phase:
		Phase.ENTER:
			var p := minf(1., _time / .81) if _motion else 1.
			_frame(smoothstep(0., 1., p))
			var sill := _car.position + Vector3(0, .036, .27)
			_actor.position = _start.lerp(sill, minf(1., p/.5)) if p < .5 else sill.lerp(_inside, (p-.5)*2.)
			var walk := _actor.position - before
			if walk.length_squared() > .000001:
				_actor.rotation.y = atan2(walk.x, walk.z)
			if p == 1.:
				phase = Phase.CLOSE
				_time = 0.
				_car.set_open(false)
		Phase.CLOSE:
			var p := minf(1., _time / .43) if _motion else 1.
			_actor.rotation.y = PI * (1.-smoothstep(0., .83, p))
			if p == 1.:
				phase = Phase.TRAVEL
				_time = 0.
				boarded.emit(_target)
		Phase.TRAVEL:
			if _time > _dispatch_delay + _duration + 8.:
				stalled.emit()
				return
			var p := clampf((_time - _dispatch_delay) / _duration, 0., 1.)
			_car.indicate(_from, _to, p)
			if _motion:
				_actor.position.y = _inside.y + .017*sin(p*TAU) * signf(_to-_from)
		Phase.OPEN:
			if _time >= .12 and not _car.is_open():
				_car.set_open(true)
			if _time >= .48 or not _motion:
				_car.set_open(true)
				phase = Phase.EXIT
				_time = 0.
		Phase.EXIT:
			var p := minf(1., _time / .72) if _motion else 1.
			_actor.position = _inside.lerp(_car.position, smoothstep(0., .82, p))
			_frame(1.-smoothstep(.06,1.,p))
			if p == 1.:
				_end()
				return
	if phase != Phase.IDLE:
		model.pose(before.distance_to(_actor.position), delta, "walk", "")


func abort() -> void:
	if phase != Phase.IDLE:
		_actor.position = _start
		if is_instance_valid(_car):
			_car.set_open(true)
		_end()


func _end() -> void:
	_camera.transform = _outer
	_camera.size = _wide
	_camera.snap_to(Vector2(_actor.position.x, _actor.position.z))
	_camera.set_process(true)
	_camera.set_process_unhandled_input(true)
	phase = Phase.IDLE
	finished.emit()
