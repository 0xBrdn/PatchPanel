extends Node

signal cue_played(cue: String)

var _players: Array[AudioStreamPlayer] = []
var _streams: Dictionary = {}
var _next := 0
var _fans: AudioStreamPlayer
var _mix: Tween
var _key := 0
var _last_key_ms := 0
var _muted := false


func _ready() -> void:
	for cue in ["key_mech_1","key_mech_2","key_mech_3","ui_click", "objective_complete", "rj45_click_in", "rj45_click_out",
			"badge_beep_denied", "step_carpet_1", "step_carpet_2"]:
		var path := "res://audio/" + str(cue) + ".wav"
		if ResourceLoader.exists(path):
			_streams[cue] = load(path)
	for i in 4:
		var player := AudioStreamPlayer.new()
		add_child(player)
		_players.append(player)


func play(cue: String, db: float = -9.0) -> void:
	if _muted or not _streams.has(cue):
		return
	var player := _players[_next]
	_next = (_next + 1) % _players.size()
	player.stream = _streams[cue]
	player.volume_db = db
	player.play()
	cue_played.emit(cue)


func start_room(settings: ConfigFile) -> void:
	_muted = settings.get_value("settings","mute_sound",false)
	if _muted:
		return
	_room_loop("hvac", -27.)
	_fans = _room_loop("server_fans", -39.)


func _room_loop(cue: String, level: float) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	add_child(player)
	var path := "res://audio/" + cue + ".wav"
	if ResourceLoader.exists(path):
		var stream := load(path).duplicate() as AudioStreamWAV
		stream.loop_begin = 0
		stream.loop_end = roundi(stream.get_length()*stream.mix_rate)
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		player.stream = stream
		player.volume_db = level
		player.play()
	return player


func set_at_rack(near: bool) -> void:
	if not _fans:
		return
	if _mix:
		_mix.kill()
	_mix = create_tween()
	_mix.tween_property(_fans,"volume_db",-21.0 if near else -39.,.46)


func keystroke(_text: String) -> void:
	var now := Time.get_ticks_msec()
	if now - _last_key_ms < 58:
		return
	_last_key_ms = now
	_key = (_key+1)%3
	play("key_mech_%d" % (_key+1),-22.)


func _exit_tree() -> void:
	for child in get_children():
		if child is AudioStreamPlayer:
			child.stop()
			child.stream = null
