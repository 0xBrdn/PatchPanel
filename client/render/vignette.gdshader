shader_type canvas_item;
render_mode unshaded;

void fragment() {
	vec2 offset = UV * 2.0 - 1.0;
	float edge = smoothstep(0.35, 1.85, dot(offset, offset));
	COLOR = vec4(0.0, 0.0, 0.0, 0.15 * edge);
}
