shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform vec4 tint : source_color;

void fragment() {
	vec2 centered = UV * 2.0 - 1.0;
	float radius = dot(centered, centered);
	ALBEDO = tint.rgb;
	ALPHA = 0.64 * (1.0 - smoothstep(0.06, 1.0, radius));
}
