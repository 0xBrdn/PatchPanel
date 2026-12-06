extends SceneTree

const InteractionDetector := preload("res://world/interaction_detector.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var detector := InteractionDetector.new()
	var history: Array[String] = []
	detector.prompt_changed.connect(func(prompt: Dictionary) -> void:
		history.append(str(prompt.get("id", "<none>")))
	)

	detector.register_target("door1", Vector3(1.5, 0, 0), "Open Door", 2.0)
	detector.register_target("pc1", Vector3(3.0, 0, 0), "Use Terminal", 2.0)

	# Only one prompt at a time: nearest in range wins.
	var p1 := detector.update_focus(Vector3(1.8, 0, 0))
	assert(detector.has_prompt())
	assert(p1["id"] == "door1" and p1["label"] == "Open Door")

	# Moving closer to pc1 switches the single active prompt.
	var p2 := detector.update_focus(Vector3(2.8, 0, 0))
	assert(p2["id"] == "pc1" and p2["label"] == "Use Terminal")

	# Moving out of range clears the prompt.
	var p3 := detector.update_focus(Vector3(10.0, 0, 0))
	assert(not detector.has_prompt() and p3.is_empty())

	assert(history == ["door1", "pc1", "<none>"])
	quit(0)
