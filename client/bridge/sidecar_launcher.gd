class_name SidecarLauncher
extends Node

signal started(pid: int)
signal log_line(line: String)
signal stopped

var pid: int = -1
var logs: PackedStringArray = PackedStringArray()

var _stdio: FileAccess = null
var _stderr: FileAccess = null


func _process(_delta: float) -> void:
	if pid > 0:
		poll_logs()


func start(executable: String, base_args: PackedStringArray = PackedStringArray(), token: String = "") -> int:
	if is_running():
		stop()
	logs.clear()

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


func poll_logs() -> PackedStringArray:
	var captured := PackedStringArray()
	for pipe: FileAccess in [_stdio, _stderr]:
		if pipe == null:
			continue
		while pipe.get_position() < pipe.get_length():
			var line := pipe.get_line()
			if not line.is_empty():
				logs.append(line)
				captured.append(line)
				log_line.emit(line)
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
