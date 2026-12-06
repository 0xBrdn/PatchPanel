extends SceneTree

const StateStore := preload("res://bridge/state_store.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var store := StateStore.new()
	var updated: Array[String] = []
	var removed: Array[String] = []
	var snapshots: Array[int] = []

	store.snapshot_applied.connect(func(seq: int) -> void: snapshots.append(seq))
	store.entity_updated.connect(func(kind: String, id: String, _f: Dictionary) -> void: updated.append("%s:%s" % [kind, id]))
	store.entity_removed.connect(func(kind: String, id: String) -> void: removed.append("%s:%s" % [kind, id]))

	var snap := {
		"type": "snapshot",
		"schema_version": 1,
		"seq": 0,
		"entities": [
			{"kind": "room", "id": "office", "fields": {"name": "Office"}},
			{"kind": "actor", "id": "player", "fields": {"room_id": "office", "position": [0, 0]}},
		],
	}
	assert(store.apply_message(snap))
	assert(store.last_seq == 0 and store.count() == 2)
	assert(snapshots == [0])
	assert(store.has_entity("actor", "player"))
	assert(store.get_fields("room", "office")["name"] == "Office")

	# Stale diff (seq <= last_seq) is rejected.
	assert(not store.apply_message({"type": "diff", "schema_version": 1, "seq": 0, "changed": [], "removed": []}))

	# Valid diff updates actor and removes room.
	var diff := {
		"type": "diff",
		"schema_version": 1,
		"seq": 1,
		"changed": [{"kind": "actor", "id": "player", "fields": {"room_id": "office", "position": [1, 0]}}],
		"removed": [{"kind": "room", "id": "office"}],
	}
	assert(store.apply_message(diff))
	assert(store.last_seq == 1 and store.count() == 1)
	assert(not store.has_entity("room", "office"))
	assert(store.get_fields("actor", "player")["position"] == [1, 0])
	assert(updated == ["actor:player"] and removed == ["room:office"])
	assert(store.entities_of_kind("actor").size() == 1)

	quit(0)
