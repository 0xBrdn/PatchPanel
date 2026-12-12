shader_type spatial;
render_mode unshaded;
uniform bool animate = true;
uniform bool diodes = false;
uniform float seed = 0.0;

float hash(float n) {
	return fract(sin(n * 18.731) * 1572.73);
}
void fragment() {
	float t = animate ? TIME : 0.;
	vec2 p = UV * vec2(48., 23.);
	vec2 id = floor(p);
	vec2 local = fract(p);
	vec3 mint = vec3(.09, 1., .64);
	vec3 ice = vec3(.08, .74, 1.);
	vec3 col = vec3(.006,.044,.091) + ice * .058 * (1.-UV.y);
	if (diodes) {
		float power = step(.58, hash(floor(t*3.) + seed + id.x));
		col = mix(ice, mint, step(.4, hash(seed+id.x))) * (.32 + power * 1.7);
	} else {
		// Terminal glyph blocks, sparkline, utilisation meters and scanning caret.
		float row = id.y + floor(t*.72);
		float glyph = step(.19, local.x) * step(.26, local.y) * step(.13, hash(id.x + row * 73.));
		float width = 8. + hash(row) * 21.;
		if (id.x > 1. && id.y > 3. && id.y < 21. && id.x < width)
			col += glyph * (id.x < 5. ? mint : ice * (.26+.65*hash(row+3.)));
		if (id.y == 1. && id.x > 1. && id.x < 46.) col += ice * .81;
		if (id.x > 30. && id.x < 46.) {
			float h = 8. + 2. * sin((p.x-t*4.)*.52) + 1.6*sin((p.x-t*4.)*1.1);
			if (abs(h-p.y) < .55) col += mint;
			if (id.y > 13. && id.y < 21. && mod(id.y, 2.) < 1.) {
				float level = 38.+6.*sin(id.y+t*.94);
				col += (id.x <= level ? ice : ice*.12) * step(.12, local.x);
			}
		}
		col *= .94 + .06 * cos(p.y*6.28);
	}
	ALBEDO = col;
}
