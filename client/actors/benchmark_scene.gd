class_name BenchmarkScene
extends Node2D

const NpcActor := preload("res://actors/npc_actor.gd")
const VisionCone := preload("res://actors/vision_cone.gd")
const LightBudget := preload("res://actors/light_budget.gd")

var _palette: Theme
var npc_count: int = 0
var camera_count: int = 0
var budget: LightBudget


func _init(palette: Theme = null) -> void:
	_palette = palette
	budget = LightBudget.new()


func build(npc_n: int = 30, cam_n: int = 12, extra_lights: int = 40) -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	budget.clear()
	npc_count = 0
	camera_count = 0
	for i in range(npc_n):
		var npc := NpcActor.new(_palette, "employee")
		npc.name = "Npc_%d" % i
		npc.position = Vector2(float(i % 10) * 20.0, float(i / 10) * 20.0)
		add_child(npc)
		npc_count += 1
		budget.register_light("npc_light_%d" % i, "npc", float(i), 0.4)
	for i in range(cam_n):
		var cone := VisionCone.new(_palette)
		cone.name = "Cam_%d" % i
		cone.position = Vector2(float(i) * 24.0, -40.0)
		add_child(cone)
		camera_count += 1
		budget.register_light("cam_light_%d" % i, "camera", float(i) * 0.5, 0.9)
	budget.register_light("player_light", "player", 0.0, 1.0)
	for i in range(extra_lights):
		budget.register_light("fill_%d" % i, "fill", 50.0 + float(i), 0.2)


func active_light_count() -> int:
	return budget.active_count()


func assert_invariants() -> bool:
	if npc_count != 30:
		return false
	if camera_count != 12:
		return false
	if budget.active_count() > LightBudget.MAX_LIGHTS:
		return false
	if not budget.shadow_allowed("player"):
		return false
	if budget.shadow_allowed("fill"):
		return false
	return true
