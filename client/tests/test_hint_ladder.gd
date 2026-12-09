extends SceneTree

const HintLadder := preload("res://coach/hint_ladder.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var ladder := HintLadder.new()
	ladder.configure_texts("Check the port", "Use show vlan brief", "switchport access vlan 20")
	assert(ladder.current_tier() == 0)
	assert(is_equal_approx(ladder.get_multiplier(), 1.0))
	assert(not ladder.is_progression_blocked())

	var t1 := ladder.escalate()
	assert(t1 == "Check the port")
	assert(ladder.current_tier() == 1)
	assert(is_equal_approx(ladder.get_multiplier(), 0.90))
	var t2 := ladder.escalate()
	assert(t2 == "Use show vlan brief")
	assert(is_equal_approx(ladder.get_multiplier(), 0.75))
	var t3 := ladder.escalate()
	assert(t3 == "switchport access vlan 20")
	assert(ladder.current_tier() == 3)
	assert(is_equal_approx(ladder.get_multiplier(), 0.50))
	assert(not ladder.can_escalate())
	assert(not ladder.is_progression_blocked())
	ladder.escalate()
	assert(ladder.current_tier() == 3)

	ladder.reset()
	assert(ladder.current_tier() == 0)
	assert(is_equal_approx(ladder.get_multiplier(), 1.0))

	var src := FileAccess.get_file_as_string("res://coach/hint_ladder.gd")
	assert(src.find("Color(") == -1)

	quit(0)
