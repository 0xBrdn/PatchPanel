shader_type spatial;

uniform vec4 vlan_color : source_color;
uniform float mark_width;
instance uniform float segment_length;
instance uniform float segment_start;
varying float distance_along;

void vertex() {
	distance_along = segment_start + VERTEX.y + segment_length * 0.5;
}

void fragment() {
	float mark = 1.0 - smoothstep(mark_width, mark_width + 0.06, fract(distance_along / 0.55));
	ALBEDO = vlan_color.rgb * 0.35;
	EMISSION = vlan_color.rgb * mix(0.35, 1.25, mark);
	ROUGHNESS = 0.7;
}
