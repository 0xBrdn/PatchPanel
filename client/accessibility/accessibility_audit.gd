class_name AccessibilityAudit
extends RefCounted

const REQUIRED_GATES := [
	"reduced_motion",
	"reduced_flashing",
	"set_accessibility",
	"set_reduced_motion",
	"set_reduced_flashing",
]


static func scan_script_text(source: String) -> Dictionary:
	var has_strobe := source.find("strobe") != -1 or source.find("pulse") != -1
	var has_shake := source.find("trauma") != -1 or source.find("shake") != -1
	var has_particles := source.find("particle") != -1 or source.find("dust") != -1
	var gated := false
	for token in REQUIRED_GATES:
		if source.find(token) != -1:
			gated = true
			break
	return {
		"needs_gate": has_strobe or has_shake or has_particles,
		"gated": gated,
		"has_strobe": has_strobe,
		"has_shake": has_shake,
		"has_particles": has_particles,
	}


static func assert_fx_module_gated(source: String) -> bool:
	var report := scan_script_text(source)
	if report["needs_gate"] and not report["gated"]:
		return false
	return true
