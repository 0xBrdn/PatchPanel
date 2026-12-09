extends SceneTree

const ObjectivePulseFx := preload("res://fx/objective_pulse_fx.gd")
const FxService := preload("res://fx/fx_service.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var pulse := ObjectivePulseFx.new(palette)
	root.add_child(pulse)
	var stings: Array[String] = []
	pulse.sting_requested.connect(func(cue: String) -> void:
		stings.append(cue)
	)
	pulse.on_objective_completed({"target_id": "SW1", "sting": "objective_complete"})
	assert(pulse.get_target_id() == "SW1")
	assert(stings == ["objective_complete"])
	assert(pulse.is_pulsing())
	pulse.set_accessibility(true, false)
	assert(not pulse.is_pulsing())

	var svc := FxService.new(palette)
	root.add_child(svc)
	svc.handle_event("ObjectiveCompleted", {"id": "PC1"})
	assert(svc.objective.get_target_id() == "PC1")

	var src := FileAccess.get_file_as_string("res://fx/objective_pulse_fx.gd")
	assert(src.find("Color(") == -1)

	quit(0)
