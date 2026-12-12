shader_type spatial;
// Depth-tested light scatter from the maintenance lamps. Kept in a single
// transparent batch, with no screen read or light nodes on the playable floor.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, blend_add;

uniform vec2 floor_center;
uniform vec2 half_extent;
uniform int deck;
uniform bool animate = true;
#include "res://render/exterior_motion.gdshaderinc"
varying vec3 tint;

void vertex() {
	float t = animate ? TIME : 0.0;
	vec3 pos = MODEL_MATRIX[3].xyz;
	float motion = INSTANCE_CUSTOM.b;
	if (motion > 0.5) {
		pos += motion < 1.5 ? vec3(train_shift(t),0.0,0.0) : route(t,motion>2.5);
	}
	float dist = length(max(abs(pos.xz-floor_center)-half_extent,vec2(0.0)));
	float gain = 1.0-smoothstep(3.0,13.5,dist);
	tint = INSTANCE_CUSTOM.r<4.5 ? vec3(0.086,0.41,0.65) : vec3(0.67,0.187,0.029);
	if (INSTANCE_CUSTOM.r>10.5) {
		gain *= 0.24+0.76*smoothstep(-0.15,0.99,sin(2.4*t+INSTANCE_CUSTOM.g*19.0));
		tint = vec3(0.97,0.095,0.017);
	}
	tint *= gain;
	vec4 point = VIEW_MATRIX*vec4(pos,1.0);
	point.xy += VERTEX.xy*vec2(length(MODEL_MATRIX[0].xyz),length(MODEL_MATRIX[1].xyz));
	point.z += 0.129;
	POSITION = PROJECTION_MATRIX*point;
}

void fragment() {
	vec2 p = UV*2.0-1.0;
	float r2 = dot(p,p);
	float core = exp(-24.0*r2);
	float streak = exp(-6.0*abs(p.x)-45.0*abs(p.y));
	ALBEDO = tint;
	ALPHA = (0.25*core+0.118*exp(-4.3*r2)+0.34*streak)*max(0.0,1.0-r2);
}
