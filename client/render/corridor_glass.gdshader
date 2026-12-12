shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform int bays = 1;
uniform bool animate = true;

void fragment() {
	vec2 p = vec2(UV.x*float(bays), 1.0-UV.y);
	float t = animate ? TIME : 0.0;
	float rim = abs(fract(p.x)-0.5);
	float facet = smoothstep(0.475,0.493,rim);
	float stripe = abs(fract(p.x*0.53-p.y*0.27+0.07*sin(t*0.34))-0.5);
	float streak = 1.0-smoothstep(0.034,0.055,stripe);
	streak += 0.59*(1.0-smoothstep(0.002,0.006,abs(stripe-0.067)));
	float frosting = 1.0-smoothstep(0.019,0.024,abs(p.y-0.41));
	float print_line = step(0.42,fract(p.x*17.0))*frosting;
	float glare = pow(max(0.0,1.0-abs(p.y-0.84)),4.0);
	float trace = 1.0-smoothstep(0.004,0.21,abs(fract(p.x*0.22-t*0.066)-0.5));
	vec3 glass = mix(vec3(0.011,0.042,0.08), vec3(0.061,0.169,0.241), glare);
	ALBEDO = glass + vec3(0.136,0.28,0.36)*(facet+streak*0.68+print_line*0.67+trace*glare*0.61);
	ALPHA = 0.127 + 0.18*glare + streak*0.135 + print_line*0.27 + facet*0.31;
}
