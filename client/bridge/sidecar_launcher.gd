class_name SidecarLauncher
extends Node

signal started(pid: int)
signal log_line(line: String)
signal stopped

var pid: int = -1
var logs: PackedStringArray = PackedStringArray()

var _pending := [PackedByteArray(), PackedByteArray()]
var _stdio: FileAccess = null
var _stderr: FileAccess = null


func _process(_delta: float) -> void:
	if pid > 0:
		poll_logs()


func start(executable: String, base_args: PackedStringArray = PackedStringArray(), token: String = "") -> int:
	if is_running():
		stop()
	logs.clear()
	_pending = [PackedByteArray(), PackedByteArray()]

	var full_args := PackedStringArray(base_args)
	if not token.is_empty():
		full_args.append("--bridge-token=%s" % token)

	var info := OS.execute_with_pipe(executable, full_args, false)
	if info.is_empty() or int(info.get("pid", -1)) <= 0:
		pid = -1
		return -1

	pid = int(info["pid"])
	_stdio = info.get("stdio", null)
	_stderr = info.get("stderr", null)
	started.emit(pid)
	return pid


func is_running() -> bool:
	return pid > 0 and OS.is_process_running(pid)


func send_command(payload: Dictionary) -> Error:
	if _stdio == null:
		return ERR_CONNECTION_ERROR
	var data := (JSON.stringify(payload) + "\n").to_utf8_buffer()
	if data.size() > 65537:
		return ERR_INVALID_DATA
	return OK if _stdio.store_buffer(data) else ERR_FILE_CANT_WRITE


func poll_logs() -> PackedStringArray:
	var captured := PackedStringArray()
	for i in 2:
		var pipe := _stdio if i == 0 else _stderr
		if pipe == null:
			continue
		var bytes := pipe.get_buffer(4096)
		_pending[i].append_array(bytes)
		var newline: int = _pending[i].find(10)
		while newline >= 0:
			var line: String = _pending[i].slice(0, newline).get_string_from_utf8().strip_edges()
			_pending[i] = _pending[i].slice(newline + 1)
			if not line.begins_with("{"):
				logs.append(line)
			captured.append(line)
			log_line.emit(line)
			newline = _pending[i].find(10)
	return captured


func stop() -> void:
	if pid <= 0:
		return
	poll_logs()
	if OS.is_process_running(pid):
		OS.kill(pid)
	pid = -1
	_stdio = null
	_stderr = null
	stopped.emit()


func _exit_tree() -> void:
	stop()
