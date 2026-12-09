extends SceneTree

const CodexModel := preload("res://coach/codex_model.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var raw := FileAccess.get_file_as_string("res://codex_pack.json")
	assert(not raw.is_empty())
	var data: Variant = JSON.parse_string(raw)
	assert(typeof(data) == TYPE_DICTIONARY)
	var model := CodexModel.new()
	model.load_from_dictionary(data)
	assert(model.entry_count() == 20)
	assert(model.has_entry("vlan"))
	assert(model.has_entry("trunk"))
	assert(model.has_entry("acl"))
	assert(model.has_entry("802.1x"))
	assert(model.has_entry("dhcp_snooping"))
	var entry := model.get_entry("vlan")
	assert(entry.has("explanation"))
	assert((entry["explanation"] as Array).size() >= 3)

	quit(0)
