extends SceneTree

const SidecarLauncher := preload("res://bridge/sidecar_launcher.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var launcher := SidecarLauncher.new()
	root.add_child(launcher)

	var python_bin := ProjectSettings.globalize_path("res://../.venv/bin/python")
	if not FileAccess.file_exists(python_bin):
		python_bin = "python3"
	var script := "import sys, time; print('TOKEN=' + sys.argv[1], flush=True); time.sleep(0.05)"
	var pid := launcher.start(python_bin, PackedStringArray(["-c", script]), "sidecar-tok-123")
	assert(pid > 0)

	for _i in 40:
		launcher.poll_logs()
		if launcher.logs.size() >= 1:
			break
		OS.delay_msec(10)

	assert(launcher.logs.size() >= 1)
	assert(launcher.logs[0] == "TOKEN=--bridge-token=sidecar-tok-123")

	launcher.stop()
	assert(not launcher.is_running())
	quit(0)
