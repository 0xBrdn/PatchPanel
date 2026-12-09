class_name CampusView
extends Node2D

const FloorStack := preload("res://world/floor_stack.gd")
const CutawayVisibility := preload("res://world/cutaway_visibility.gd")
const VerticalLandmarks := preload("res://world/vertical_landmarks.gd")
const RiserConduits := preload("res://world/riser_conduits.gd")

var _palette: Theme
var stack: FloorStack
var cutaway: CutawayVisibility
var landmarks: VerticalLandmarks
var risers: RiserConduits


func _init(palette: Theme = null) -> void:
	_palette = palette
	stack = FloorStack.new(palette)
	stack.name = "FloorStack"
	add_child(stack)
	cutaway = CutawayVisibility.new()
	cutaway.configure(palette)
	landmarks = VerticalLandmarks.new(palette)
	landmarks.name = "Landmarks"
	add_child(landmarks)
	risers = RiserConduits.new(palette)
	risers.name = "Risers"
	add_child(risers)


func configure(palette: Theme) -> void:
	_palette = palette
	stack.configure(palette)
	cutaway.configure(palette)
	landmarks.configure(palette)
	risers.configure(palette)


func apply_floors(floors: Array) -> void:
	stack.apply_snapshot_floors(floors)
	_apply_cutaway()


func set_active_floor(floor_number: int) -> void:
	stack.set_active_floor(floor_number)
	_apply_cutaway()


func _apply_cutaway() -> void:
	var active := stack.get_active_floor()
	for n: int in stack.floor_numbers():
		var group := stack.get_floor_node(n)
		if group == null:
			continue
		var state := cutaway.classify(n, active)
		cutaway.apply_to_floor_group(group, state, ["Riser", "Cable"] as Array[String])
