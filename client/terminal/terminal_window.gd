class_name TerminalWindow
extends PanelContainer

signal command_submitted(command: Dictionary)
signal closed

var device_id: String = ""
var prompt_text: String = "> "
var next_seq: int = 0
var history: Array[String] = []
var lines: Array[String] = []
var bridge_client: Node = null


func open_device(target_device_id: String, initial_prompt: String = "> ") -> void:
	device_id = target_device_id
	prompt_text = initial_prompt
	lines.clear()
	visible = true


func submit_line(text: String) -> Dictionary:
	if device_id.is_empty():
		return {}
	if not text.is_empty():
		history.append(text)
	lines.append("%s%s" % [prompt_text, text])
	var command := {
		"type": "command",
		"schema_version": 1,
		"seq": next_seq,
		"action": {
			"type": "terminal_input",
			"device_id": device_id,
			"text": text,
		},
	}
	next_seq += 1
	command_submitted.emit(command)
	if bridge_client != null and bridge_client.has_method("send_message"):
		bridge_client.call("send_message", command)
	return command


func on_terminal_output(out_device_id: String, output: String, prompt: String, is_closed: bool) -> void:
	if out_device_id != device_id:
		return
	if not output.is_empty():
		lines.append(output)
	prompt_text = prompt
	if is_closed:
		visible = false
		closed.emit()
