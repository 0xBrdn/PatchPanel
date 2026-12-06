class_name UiWidgetsCore
extends RefCounted


static func make_button(text: String, ui_theme: Theme) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.focus_mode = Control.FOCUS_ALL
	btn.theme = ui_theme
	return btn


static func make_panel(title: String, ui_theme: Theme) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.theme = ui_theme
	var box := VBoxContainer.new()
	box.name = "Body"
	if not title.is_empty():
		var header := Label.new()
		header.name = "Title"
		header.text = title
		box.add_child(header)
	panel.add_child(box)
	return panel


static func make_tabs(titles: Array[String], ui_theme: Theme) -> TabContainer:
	var tabs := TabContainer.new()
	tabs.theme = ui_theme
	tabs.focus_mode = Control.FOCUS_ALL
	for title: String in titles:
		var page := Control.new()
		page.name = title
		tabs.add_child(page)
	return tabs


static func make_toggle(text: String, pressed: bool, ui_theme: Theme) -> CheckButton:
	var toggle := CheckButton.new()
	toggle.text = text
	toggle.button_pressed = pressed
	toggle.focus_mode = Control.FOCUS_ALL
	toggle.theme = ui_theme
	return toggle


static func make_slider(min_val: float, max_val: float, initial: float, ui_theme: Theme) -> HSlider:
	var slider := HSlider.new()
	slider.min_value = min_val
	slider.max_value = max_val
	slider.value = clampf(initial, min_val, max_val)
	slider.focus_mode = Control.FOCUS_ALL
	slider.theme = ui_theme
	return slider
