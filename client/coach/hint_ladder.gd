class_name HintLadder
extends RefCounted

signal tier_changed(tier: int, multiplier: float)
signal hint_shown(tier: int, text: String)

const TIER_NONE := 0
const TIER_NUDGE := 1
const TIER_HINT := 2
const TIER_SOLUTION := 3

const MULTIPLIERS := {
	0: 1.00,
	1: 0.90,
	2: 0.75,
	3: 0.50,
}

var _tier: int = TIER_NONE
var _nudge: String = ""
var _hint: String = ""
var _solution: String = ""


func configure_texts(nudge: String, hint: String, solution: String) -> void:
	_nudge = nudge
	_hint = hint
	_solution = solution


func reset() -> void:
	_tier = TIER_NONE
	tier_changed.emit(_tier, get_multiplier())


func current_tier() -> int:
	return _tier


func get_multiplier() -> float:
	return float(MULTIPLIERS.get(_tier, 1.0))


func can_escalate() -> bool:
	return _tier < TIER_SOLUTION


func escalate() -> String:
	if _tier < TIER_SOLUTION:
		_tier += 1
		tier_changed.emit(_tier, get_multiplier())
	var text := text_for_tier(_tier)
	hint_shown.emit(_tier, text)
	return text


func text_for_tier(tier: int) -> String:
	match tier:
		TIER_NUDGE:
			return _nudge
		TIER_HINT:
			return _hint
		TIER_SOLUTION:
			return _solution
		_:
			return ""


func is_progression_blocked() -> bool:
	return false
