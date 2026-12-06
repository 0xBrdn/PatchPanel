extends SceneTree

const PlugSequence := preload("res://cables/plug_sequence.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var seq := PlugSequence.new()
	root.add_child(seq)

	var stages: Array[int] = []
	var sfx: Array[String] = []
	var leds: Array[String] = []
	var done: Array[String] = []

	seq.stage_changed.connect(func(s: int) -> void: stages.append(s))
	seq.sfx_requested.connect(func(n: String) -> void: sfx.append(n))
	seq.port_led_ok.connect(func(p: String) -> void: leds.append(p))
	seq.completed.connect(func(c: String, p: String) -> void: done.append("%s->%s" % [c, p]))

	seq.trigger("c1", "sw1:Gi0/1")
	assert(seq.stage == PlugSequence.Stage.ANTICIPATION)

	seq.step(0.16)
	assert(seq.stage == PlugSequence.Stage.LED_FLASH)
	assert(sfx == ["rj45_click_in"])

	seq.step(0.09)
	assert(seq.stage == PlugSequence.Stage.PULSE_TRAVEL)

	seq.step(0.10)
	assert(seq.pulse_progress > 0.0 and seq.pulse_progress < 1.0)

	seq.step(0.12)
	assert(seq.stage == PlugSequence.Stage.DONE)
	assert(seq.pulse_progress == 1.0)
	assert(leds == ["sw1:Gi0/1"])
	assert(done == ["c1->sw1:Gi0/1"])
	assert(PlugSequence.Stage.CLICK in stages and PlugSequence.Stage.PORT_OK in stages)

	quit(0)
