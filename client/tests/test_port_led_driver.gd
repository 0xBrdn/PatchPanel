extends SceneTree

const PortLedDriver := preload("res://cables/port_led_driver.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var driver := PortLedDriver.new()
	var led := MeshInstance3D.new()
	led.mesh = BoxMesh.new()
	root.add_child(led)

	driver.register_led("sw1:Gi0/1", led)
	assert(driver.get_state("sw1:Gi0/1") == PortLedDriver.LedState.DOWN)

	driver.on_link_state_changed({"owner_id": "sw1", "port_id": "Gi0/1"}, true)
	assert(driver.get_state("sw1:Gi0/1") == PortLedDriver.LedState.UP)
	assert((led.material_override as StandardMaterial3D).emission_enabled == true)

	driver.on_link_activity("sw1:Gi0/1", 0.8)
	assert(driver.get_state("sw1:Gi0/1") == PortLedDriver.LedState.ACTIVE)
	assert((led.material_override as StandardMaterial3D).emission_energy_multiplier > 2.0)

	driver.set_err_disabled("sw1:Gi0/1")
	assert(driver.get_state("sw1:Gi0/1") == PortLedDriver.LedState.ERR_DISABLED)

	driver.on_link_state_changed({"owner_id": "sw1", "port_id": "Gi0/1"}, false)
	assert(driver.get_state("sw1:Gi0/1") == PortLedDriver.LedState.DOWN)
	assert((led.material_override as StandardMaterial3D).emission_enabled == false)

	quit(0)
