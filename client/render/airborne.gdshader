shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_add;

uniform vec4 tint : source_color;
uniform bool vapor = false;
varying float life;

void vertex() {
	// Camera-facing quads preserve the individual particle scale.
	life = INSTANCE_CUSTOM.y;
	vec3 scale = vec3(length(MODEL_MATRIX[0].xyz),length(MODEL_MATRIX[1].xyz),1.);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1],
		INV_VIEW_MATRIX[2], MODEL_MATRIX[3]) *
		mat4(vec4(scale.x,0.,0.,0.),vec4(0.,scale.y,0.,0.),vec4(0.,0.,1.,0.),vec4(0.,0.,0.,1.));
}
void fragment() {
	vec2 p = UV * 2. - 1.;
	float fade = smoothstep(0., .18, life) * (1.-smoothstep(.42,1.,life));
	if (vapor) {
		p.x += .13*sin(6.*p.y+life*8.);
		p.y += .10*sin(7.*p.x-life*5.);
	}
	float radial = max(0.,1.-dot(p,p));
	ALBEDO = tint.rgb;
	ALPHA = radial*radial*fade*(vapor ? .075 : .69);
}
