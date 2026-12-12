extends SceneTree

const UiTheme := preload("res://ui/ui_theme.gd")
const UiWidgetsFeedback := preload("res://ui/widgets_feedback.gd")


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var palette: Theme = root.get_node("Palette").theme
	var ui_theme := UiTheme.build_from_palette(palette)

	var tip := UiWidgetsFeedback.make_tooltip("Press E to interact", ui_theme)
	assert(tip.get_node("Text").text == "Press E to interact")

	var chip := UiWidgetsFeedback.make_chip("VLAN 20", &"blue_team", palette, ui_theme)
	assert(chip.get_node("Label").text == "VLAN 20")

	var toast := UiWidgetsFeedback.make_toast("Alert", "Door unlocked", &"ok", palette, ui_theme)
	assert(toast.get_node("Content/Title").text == "Alert")
	assert(toast.get_node("Content/Body").text == "Door unlocked")

	var modal := UiWidgetsFeedback.make_modal("Reset", "Discard changes?", ui_theme)
	assert(modal.get_node("ModalBox/Actions/ConfirmButton").text == "Confirm")
	assert(modal.get_node("ModalBox/Actions/CancelButton").text == "Cancel")

	for fixture: Node in [tip, chip, toast, modal]:
		fixture.free()
	quit(0)
