extends Node
## One-shot pool and continuous room stems. Gains are linear in the settings file.
signal cue_played(cue: String)

const EFFECTS := [
	"key_mech_1", "key_mech_2", "key_mech_3", "ui_click", "objective_complete",
	"rj45_click_in", "rj45_click_out", "badge_beep_denied", "badge_beep_ok",
	"step_carpet_1", "step_carpet_2", "step_carpet_3",
	"step_tile_1", "step_tile_2", "step_tile_3", "step_metal_1", "step_metal_2", "step_metal_3",
	"lift_open", "lift_close", "lift_travel", "lift_bell", "door_open", "door_close",
	"alarm_security", "siem_alert", "link_up", "link_down",
]
const STEMS := ["hvac", "server_fans", "open_space_murmur", "roof_wind"]

var _players: Array[AudioStreamPlayer] = []
var _streams: Dictionary = {}
var _stems: Dictionary = {}
var _music: AudioStreamPlayer
var _music_mix: Tween
var _intensity := -1
var _volumes: Dictionary
var _next := 0
var _floor := 0
var _mix: Tween
var _key := 0
var _step := 0
var _last_key_ms := -100
var _muted := false


func _ready() -> void:
	for cue: String in EFFECTS:
		_streams[cue] = load("res://audio/" + cue + ".wav")
	for i in 8:
		var player := AudioStreamPlayer.new()
		add_child(player)
		_players.append(player)


static func level_for(volumes: Dictionary, group: String, muted: bool) -> float:
	if muted:
		return 0.
	return clampf(volumes.get("master", 1.), 0., 1.) * clampf(volumes.get(group, 1.), 0., 1.)


func gain(group: String) -> float:
	return level_for(_volumes, group, _muted)


func play(cue: String, db: float = -9.0) -> void:
	if not _streams.has(cue):
		return
	cue_played.emit(cue)
	var volume := gain("typing" if cue.begins_with("key_mech") else "effects")
	if volume <= 0.:
		return
	var player := _players[_next]
	_next = (_next + 1) % _players.size()
	player.stream = _streams[cue]
	player.volume_db = db + linear_to_db(volume)
	player.play()


func start_room(settings: ConfigFile) -> void:
	_muted = settings.get_value("settings", "mute_sound", false)
	_volumes = settings.get_value("settings", "volumes", {})
	if gain("ambience") == 0.:
		return
	for cue: String in STEMS:
		var player := AudioStreamPlayer.new()
		add_child(player)
		var stream := load("res://audio/" + cue + ".wav").duplicate() as AudioStreamWAV
		stream.loop_begin = 0
		stream.loop_end = roundi(stream.get_length() * stream.mix_rate)
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		player.stream = stream
		player.volume_db = -80.
		player.play()
		_stems[cue] = player
	set_at_rack(false)


func operation_music(track: String, intensity: int) -> void:
	if gain("ambience") == 0. or _intensity == intensity:
		return
	_intensity = intensity
	if not _music:
		_music = AudioStreamPlayer.new()
		add_child(_music)
		var clip := preload("res://audio/phantom.wav") if track == "Phantom" else preload("res://audio/sentinel.wav")
		var loop := clip.duplicate() as AudioStreamWAV
		loop.loop_begin = 0
		loop.loop_end = roundi(loop.get_length() * loop.mix_rate)
		loop.loop_mode = AudioStreamWAV.LOOP_FORWARD
		_music.stream = loop
		_music.volume_db = -70.
		_music.play()
	if _music_mix:
		_music_mix.kill()
	_music_mix = create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	_music_mix.tween_property(_music, "pitch_scale", 1.0 + intensity * .027, 1.4)
	_music_mix.tween_property(_music, "volume_db", -27. + intensity * 2. + linear_to_db(gain("ambience")), 1.4)


func set_level(level: int) -> void:
	_floor = level
	set_at_rack(false)


func set_at_rack(near: bool) -> void:
	if _stems.is_empty():
		return
	if _mix:
		_mix.kill()
	var bed := {
		"hvac": -26. if _floor == 0 else -33.,
		"server_fans": -21. if near else (-25. if _floor < 0 else -41.),
		"open_space_murmur": -32. if _floor == 0 and not near else -80.,
		"roof_wind": -26. if _floor > 0 else -80.,
	}
	_mix = create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	for cue: String in STEMS:
		_mix.tween_property(_stems[cue], "volume_db", bed[cue] + linear_to_db(gain("ambience")), .64)


func footstep(surface: String, mode: String) -> void:
	# The default office grid uses carpet even on the service and gallery decks.
	var material := "carpet"
	if surface in ["metal_grating", "raised_floor"] or (_floor < 0 and surface == "carpet"):
		material = "metal"
	elif surface in ["tile", "concrete"] or _floor > 0:
		material = "tile"
	_step = (_step + 1) % 3
	play("step_%s_%d" % [material, _step + 1], -28. if mode == "sneak" else (-15. if mode == "run" else -20.))


func keystroke(_text: String) -> void:
	var now := Time.get_ticks_msec()
	if now - _last_key_ms < 58:
		return
	_last_key_ms = now
	_key = (_key + 1) % 3
	play("key_mech_%d" % (_key+1), -22.)


func _exit_tree() -> void:
	for child in get_children():
		if child is AudioStreamPlayer:
			child.stop()
			child.stream = null
