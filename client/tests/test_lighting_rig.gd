extends SceneTree

const MAIN := preload("res://scenes/main.tscn")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene := MAIN.instantiate()
	root.add_child(scene)
	
	var passed := true
	
	# Test Directional Light
	var directional := scene.get_node("DirectionalLight") as DirectionalLight3D
	passed = passed and directional != null
	passed = passed and directional.shadow_enabled
	passed = passed and directional.shadow_mode == DirectionalLight3D.SHADOW_ORTHOGONAL
	passed = passed and directional.shadow_depth == 1024
	passed = passed and directional.shadow_buffer_size == 2048
	passed = passed and directional.color.is_equal_approx(Color(1.0, 0.98, 0.92, 1.0))
	passed = passed and directional.temperature == 6500
	passed = passed and directional.light_energy == 1.5
	
	# Test Player Light
	var player := scene.get_node("PlayerLight") as OmniLight3D
	passed = passed and player != null
	passed = passed and player.bloom_enabled
	passed = passed and player.color.is_equal_approx(Color(0.2, 0.8, 1.0, 1.0))
	passed = passed and player.light_energy == 3.0
	passed = passed and player.light_indirect_energy == 0.5
	passed = passed and not player.shadow_enabled
	passed = passed and player.range == 12.0
	
	# Test Rack Light
	var rack := scene.get_node("RackLight") as OmniLight3D
	passed = passed and rack != null
	passed = passed and rack.bloom_enabled
	passed = passed and rack.color.is_equal_approx(Color(1.0, 0.6, 0.2, 1.0))
	passed = passed and rack.light_energy == 2.5
	passed = passed and rack.light_indirect_energy == 0.4
	passed = passed and not rack.shadow_enabled
	passed = passed and rack.range == 16.0
	
	# Test Workstation Light
	var workstation := scene.get_node("WorkstationLight") as OmniLight3D
	passed = passed and workstation != null
	passed = passed and workstation.bloom_enabled
	passed = passed and workstation.color.is_equal_approx(Color(0.4, 0.8, 0.6, 1.0))
	passed = passed and workstation.light_energy == 2.0
	passed = passed and workstation.light_indirect_energy == 0.3
	passed = passed and not workstation.shadow_enabled
	passed = passed and workstation.range == 14.0
	
	# Test Wall Jack Light
	var wall_jack := scene.get_node("WallJackLight") as OmniLight3D
	passed = passed and wall_jack != null
	passed = passed and wall_jack.bloom_enabled
	passed = passed and wall_jack.color.is_equal_approx(Color(0.8, 0.4, 1.0, 1.0))
	passed = passed and wall_jack.light_energy == 1.8
	passed = passed and wall_jack.light_indirect_energy == 0.25
	passed = passed and not wall_jack.shadow_enabled
	passed = passed and wall_jack.range == 10.0
	
	if not passed:
		push_error("Lighting rig configuration check failed")
	quit(0 if passed else 1)