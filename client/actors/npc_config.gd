class_name NpcConfig
extends RefCounted

const ROLES: Array[String] = ["employee", "it_tech", "guard", "visitor", "cleaner"]

const ROLE_TOKENS := {
	"employee": &"steel_500",
	"it_tech": &"blue_team",
	"guard": &"warn",
	"visitor": &"fog",
	"cleaner": &"ok",
}


static func is_valid_role(role: String) -> bool:
	return role in ROLES


static func token_for(role: String) -> StringName:
	return ROLE_TOKENS.get(role, &"steel_500")


static func all_roles() -> Array[String]:
	return ROLES.duplicate()
