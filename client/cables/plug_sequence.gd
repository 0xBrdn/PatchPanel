class_name PlugSequence
extends Node

enum Stage {
	IDLE,
	ANTICIPATION,
	CLICK,
	LED_FLASH,
	PULSE_TRAVEL,
	PORT_OK,
	DONE,
}

signal stage_changed(stage: Stage)
signal sfx_requested(sfx_name: String)
signal port_led_ok(port_key: String)
signal completed(cable_id: String, port_key: String)

const ANTICIPATION_SEC := 0.15
const LED_FLASH_SEC := 0.08
const PULSE_TRAVEL_SEC := 0.20

var stage: Stage = Stage.IDLE
var pulse_progress: float = 0.0
var cable_id: String = ""
var port_key: String = ""

var _timer: float = 0.0


func _process(delta: float) -> void:
	step(delta)


func trigger(target_cable_id: String, target_port_key: String) -> void:
	cable_id = target_cable_id
	port_key = target_port_key
	pulse_progress = 0.0
	_enter_stage(Stage.ANTICIPATION, ANTICIPATION_SEC)


func step(delta: float) -> void:
	if stage == Stage.IDLE or stage == Stage.DONE or delta <= 0.0:
		return
	_timer -= delta
	if stage == Stage.PULSE_TRAVEL:
		pulse_progress = clampf(1.0 - (_timer / PULSE_TRAVEL_SEC), 0.0, 1.0)
	if _timer > 0.0:
		return

	match stage:
		Stage.ANTICIPATION:
			_enter_stage(Stage.CLICK, 0.0)
			sfx_requested.emit("rj45_click_in")
			_enter_stage(Stage.LED_FLASH, LED_FLASH_SEC)
		Stage.LED_FLASH:
			_enter_stage(Stage.PULSE_TRAVEL, PULSE_TRAVEL_SEC)
		Stage.PULSE_TRAVEL:
			pulse_progress = 1.0
			_enter_stage(Stage.PORT_OK, 0.0)
			port_led_ok.emit(port_key)
			_enter_stage(Stage.DONE, 0.0)
			completed.emit(cable_id, port_key)


func _enter_stage(next_stage: Stage, duration: float) -> void:
	stage = next_stage
	_timer = duration
	stage_changed.emit(stage)
