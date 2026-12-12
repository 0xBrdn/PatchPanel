shader_type spatial;
render_mode cull_disabled;

uniform vec4 vlan_color : source_color;
uniform vec4 marks = vec4(0.0);
uniform float flow = 0.0;
uniform float phase = 0.0;
uniform float burst = 0.0;
uniform float direction = 1.0;
uniform bool linked = false;

void fragment() {
	// Arc length in metres keeps the signal continuous through bends.
	float s = UV.x;
	float edge = 1.0 - clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.0, 1.0);
	float ribs = smoothstep(0.75, 0.97, cos(s * 36.0));
	float braid = cos(s * 124.0 + UV.y * 37.699) * 0.035;
	float train = fract((s * direction - TIME * (1.3 + flow) + phase) * 0.52);
	float head = smoothstep(0.78, 0.995, train);
	float core = smoothstep(0.947, 0.998, train);
	float activity = pow(max(0.0, cos(s * direction * 7.0 - TIME * 22.0 + phase)), 8.0);
	float pulse = (head * 1.6 + core * 2.5) * flow + burst * activity * 3.8;
	vec3 tint = vlan_color.rgb;
	// Static jacket markings stay readable when packet motion is disabled.
	float period = dot(marks, vec4(1.0));
	if (period > 0.0) {
		float offset = mod(s, period);
		float second = marks.x + marks.y;
		bool ink = offset < marks.x || (offset >= second && offset < second + marks.z);
		tint = ink ? mix(tint, vec3(1.0), 0.34) : tint * 0.33;
	}
	ALBEDO = tint * (0.32 + braid - ribs * 0.11) + vec3(0.028);
	ROUGHNESS = 0.36;
	METALLIC = 0.26;
	EMISSION = tint * ((linked ? 0.53 : 0.10) + 0.36 * edge * edge + pulse) + vec3(pulse * 0.36);
}
