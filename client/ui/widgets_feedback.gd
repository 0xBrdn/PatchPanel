class_name UiWidgetsFeedback
extends RefCounted


static func make_tooltip(text: String, ui_theme: Theme) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.theme = ui_theme
	var lbl := Label.new()
	lbl.name = "Text"
	lbl.text = text
	panel.add_child(lbl)
	return panel


static func make_chip(text: String, accent_token: StringName, palette: Theme, ui_theme: Theme) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.theme = ui_theme
	var box := StyleBoxFlat.new()
	box.bg_color = palette.get_color(&"ink", &"Palette")
	box.border_color = palette.get_color(accent_token, &"Palette")
	box.set_border_width_all(1)
	box.set_corner_radius_all(10)
	box.set_content_margin_all(6)
	panel.add_theme_stylebox_override(&"panel", box)
	var lbl := Label.new()
	lbl.name = "Label"
	lbl.text = text
	panel.add_child(lbl)
	return panel


static func make_toast(title: String, body: String, severity_token: StringName, palette: Theme, ui_theme: Theme) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.theme = ui_theme
	var box := StyleBoxFlat.new()
	box.bg_color = palette.get_color(&"ink", &"Palette")
	box.border_color = palette.get_color(severity_token, &"Palette")
	box.set_border_width_all(1)
	box.border_width_left = 3
	box.set_corner_radius_all(4)
	box.set_content_margin_all(10)
	panel.add_theme_stylebox_override(&"panel", box)

	var vbox := VBoxContainer.new()
	vbox.name = "Content"
	var t_lbl := Label.new()
	t_lbl.name = "Title"
	t_lbl.text = title
	var b_lbl := Label.new()
	b_lbl.name = "Body"
	b_lbl.text = body
	vbox.add_child(t_lbl)
	vbox.add_child(b_lbl)
	panel.add_child(vbox)
	return panel


static func make_modal(title: String, body: String, ui_theme: Theme) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.theme = ui_theme
	var vbox := VBoxContainer.new()
	vbox.name = "ModalBox"

	var t_lbl := Label.new()
	t_lbl.name = "Title"
	t_lbl.text = title
	var b_lbl := Label.new()
	b_lbl.name = "Body"
	b_lbl.text = body

	var actions := HBoxContainer.new()
	actions.name = "Actions"
	var confirm := Button.new()
	confirm.name = "ConfirmButton"
	confirm.text = "Confirm"
	var cancel := Button.new()
	cancel.name = "CancelButton"
	cancel.text = "Cancel"
	actions.add_child(confirm)
	actions.add_child(cancel)

	vbox.add_child(t_lbl)
	vbox.add_child(b_lbl)
	vbox.add_child(actions)
	panel.add_child(vbox)
	return panel
