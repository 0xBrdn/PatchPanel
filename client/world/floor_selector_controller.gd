class_name FloorSelectorController
extends RefCounted

const FloorSelector := preload("res://world/floor_selector.gd")
const FloorAlertBadges := preload("res://world/floor_alert_badges.gd")

var selector: FloorSelector
var badges: FloorAlertBadges
var _floor_count: int = 0


func _init(sel: FloorSelector = null, badge_model: FloorAlertBadges = null) -> void:
	selector = sel
	badges = badge_model if badge_model != null else FloorAlertBadges.new()


func bind(sel: FloorSelector, badge_model: FloorAlertBadges = null) -> void:
	selector = sel
	if badge_model != null:
		badges = badge_model


func set_floors(floor_numbers: Array[int], active: int = 0) -> void:
	_floor_count = floor_numbers.size()
	if selector == null:
		return
	if _floor_count <= 1:
		selector.visible = false
		return
	selector.visible = true
	selector.set_floors(floor_numbers, active)
	_apply_badge_labels()


func is_selector_visible() -> bool:
	if selector == null:
		return false
	return selector.visible


func floor_count() -> int:
	return _floor_count


func notify_alert(floor_number: int, count: int = 1) -> void:
	badges.set_alert_count(floor_number, count)
	_apply_badge_labels()


func _apply_badge_labels() -> void:
	if selector == null or not selector.visible:
		return
	for child in selector.get_children():
		if not (child is Button):
			continue
		var btn := child as Button
		var num := int(str(btn.name).replace("FloorBtn_", ""))
		var base := str(num)
		var alerts := badges.get_alert_count(num)
		if alerts > 0:
			btn.text = "%s (!%d)" % [base, alerts]
		else:
			btn.text = base
