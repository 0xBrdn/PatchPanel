extends SceneTree

const Settings := preload("res://menu/settings_screen.gd")
const Mixer := preload("res://audio/interaction_audio.gd")


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var theme := preload("res://ui/ui_theme.gd").build_from_palette(palette)
	var original := ConfigFile.new()
	var had_file := original.load(Settings.SAVE_PATH) == OK
	var settings := Settings.new(palette, theme)
	root.add_child(settings)
	settings.size = Vector2(700, 820)
	settings.open()
	settings._tabs[2].pressed.emit()
	await process_frame
	assert(settings._preview.is_processing())
	settings._choices.headgear.item_selected.emit(1)
	settings._choices.equipment.item_selected.emit(1)
	settings._choices.lights.item_selected.emit(3)
	var avatar: Node3D = settings._preview._actor
	assert(avatar.has_node("Head/HardHat") and avatar.has_node("Torso/Vest"))
	assert(not avatar.has_node("Torso/Pack"))
	assert(avatar.get_node("Piping").material_override.emission == palette.get_color(&"ok", &"Palette"))
	settings._preview.walking = true
	await process_frame
	assert(settings._preview._model.phase > 0)
	settings._tabs[3].pressed.emit()
	assert(not settings._preview.is_processing())
	settings.set_toggle("mute_sound", false)
	var levels := {"master": 50, "typing": 0, "ambience": 25, "effects": 80}
	for key: String in levels:
		settings._audio.get_node(key).value = levels[key]
	settings._test_level("master")
	assert(settings._sample.playing)
	settings._test_level("typing")
	assert(not settings._sample.playing)
	var cfg := ConfigFile.new()
	assert(cfg.load(Settings.SAVE_PATH) == OK)
	assert(cfg.get_value("settings", "appearance").headgear == "hardhat")
	var mix := Mixer.new()
	root.add_child(mix)
	mix.start_room(cfg)
	assert(mix.gain("typing") == 0 and is_equal_approx(mix.gain("effects"), .4))
	assert(is_equal_approx(mix.gain("ambience"), .125))
	assert(mix._stems.size() == 4)
	for cue: String in Mixer.EFFECTS:
		assert(mix._streams[cue].get_length() > .02)
	var played: Array[String] = []
	mix.cue_played.connect(func(cue: String) -> void: played.append(cue))
	for floor_number: int in [-1, 0, 1]:
		mix.set_level(floor_number)
		mix.footstep("carpet", "walk")
	assert(played[0].begins_with("step_metal") and played[1].begins_with("step_carpet") and played[2].begins_with("step_tile"))
	# The audio thread may retain the last playback buffers after queue_free().
	# Track both the settings preview and each active room/footstep stream.
	var streams: Array[WeakRef] = [weakref(settings._sample.stream)]
	for player: AudioStreamPlayer in mix.get_children():
		if player.stream:
			streams.append(weakref(player.stream))
	mix.queue_free()
	cfg.set_value("settings", "mute_sound", true)
	var muted := Mixer.new()
	root.add_child(muted)
	muted.start_room(cfg)
	muted.play("lift_bell")
	assert(muted._stems.is_empty() and muted._next == 0 and muted.gain("effects") == 0.)
	muted.queue_free()
	settings.queue_free()
	if had_file:
		original.save(Settings.SAVE_PATH)
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(Settings.SAVE_PATH))
	var deadline := Time.get_ticks_msec() + 3000
	while streams.any(func(ref: WeakRef) -> bool: return ref.get_ref() != null):
		if Time.get_ticks_msec() >= deadline:
			push_error("Audio streams still retained after both mixers and settings were freed")
			quit(1)
			return
		await process_frame
	print("Operator, preview, preferences and audio mix passed")
	quit()
