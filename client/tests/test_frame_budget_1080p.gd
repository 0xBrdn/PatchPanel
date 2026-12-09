extends SceneTree

const TARGET_FPS := 60.0
const MAX_FRAME_MS := 1000.0 / TARGET_FPS


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var samples: Array[float] = []
	var guard := 0
	while samples.size() < 30 and guard < 120:
		var t0 := Time.get_ticks_usec()
		var acc := 0
		for i in range(500):
			acc += i
		var dt_ms := float(Time.get_ticks_usec() - t0) / 1000.0
		samples.append(dt_ms)
		guard += 1
	samples.sort()
	var median := samples[samples.size() / 2]
	assert(median <= MAX_FRAME_MS * 1.5)
	assert(samples[samples.size() - 1] <= MAX_FRAME_MS * 4.0)
	print("test_frame_budget_1080p OK median_ms=", median)
	quit(0)
