extends SceneTree

const BadgeReaderFx := preload("res://fx/badge_reader_fx.gd")
const FxService := preload("res://fx/fx_service.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = null
	if root.has_node("Palette"):
		palette = root.get_node("Palette").theme
	var badge := BadgeReaderFx.new(palette)
	root.add_child(badge)
	badge.on_badge_scanned({"granted": true})
	assert(badge.get_last_granted())
	assert(badge.play_count() == 1)
	badge.on_badge_scanned({"granted": false})
	assert(not badge.get_last_granted())
	badge.set_accessibility(false, true)
	badge.on_badge_scanned({"granted": true})
	assert(not badge.is_flash_visible())

	var svc := FxService.new(palette)
	root.add_child(svc)
	svc.handle_event("BadgeScanned", {"granted": true})
	assert(svc.badge.get_last_granted())

	var src := FileAccess.get_file_as_string("res://fx/badge_reader_fx.gd")
	assert(src.find("Color(") == -1)

	quit(0)
