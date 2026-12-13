shader_type canvas_item;

// The opaque artwork has a faint grain in its navy backing. Preserve the bright
// lettering and let the panel show through the dark pixels, including the edges.
void fragment() {
	vec4 art = texture(TEXTURE, UV);
	float ink = max(art.r, max(art.g, art.b));
	COLOR = vec4(art.rgb, art.a * smoothstep(0.13, 0.38, ink)) * COLOR;
}
