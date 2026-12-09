class_name FloorAlertBadges
extends Node

signal badges_changed

var _counts: Dictionary = {}


func clear() -> void:
	_counts.clear()
	badges_changed.emit()


func set_alert_count(floor_number: int, count: int) -> void:
	if count <= 0:
		_counts.erase(floor_number)
	else:
		_counts[floor_number] = count
	badges_changed.emit()


func increment(floor_number: int, amount: int = 1) -> void:
	var next := int(_counts.get(floor_number, 0)) + amount
	set_alert_count(floor_number, next)


func get_alert_count(floor_number: int) -> int:
	return int(_counts.get(floor_number, 0))


func floors_with_alerts() -> Array[int]:
	var nums: Array[int] = []
	for k: Variant in _counts.keys():
		nums.append(int(k))
	nums.sort()
	return nums


func total_alerts() -> int:
	var total := 0
	for k: Variant in _counts.keys():
		total += int(_counts[k])
	return total
