shader_type spatial;
// An opaque far plane. It never writes depth or samples the game image.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform int deck = 0;
uniform vec2 camera_offset = vec2(0.0);
uniform float panorama_scale = 1.0;
uniform bool animate = true;
uniform bool detailed = true;

void vertex() {
	POSITION = vec4(VERTEX.xy, CLIP_SPACE_FAR + 0.00001, 1.0);
}

float hash21(vec2 p) {
	vec3 v = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y) * v.z);
}

float band(float x, float r, float aa) {
	return 1.0 - smoothstep(r - aa, r + aa, abs(x));
}

#include "res://render/district_depth.gdshaderinc"

// Different rates preserve depth in an orthographic projection. Roof caps and
// antennae interrupt the long, otherwise flat silhouette of a window ribbon.
vec3 district(vec3 sky, vec2 p, float layer, float t, float pixel) {
	float pitch = mix(16.0, 6.8, layer);
	float u = p.x * pitch + layer * 17.23;
	float id = floor(u);
	float x = fract(u) - 0.5;
	float n = hash21(vec2(id, layer + 8.3));
	float h = 0.26 + 0.24*n - layer*0.37;
	float roof = p.y - h;
	float w = 0.39 + 0.095*n;
	float aa = pixel*pitch;
	float edge = band(x, w, aa);
	float body = edge * (1.0 - smoothstep(-pixel, pixel, roof));
	float cap = band(x + 0.064, 0.21, aa)*band(roof, 0.012, pixel);
	float aerial = band(x + 0.16, 0.009, aa)*band(roof, n*0.068, pixel);
	float face = mix(0.61, 1.0, step(x, 0.16));
	vec3 shell = mix(vec3(0.029,0.060,0.111),vec3(0.005,0.013,0.030),layer)*face;
	vec2 cells = vec2(u*8.0, p.y*(64.0-39.0*layer) + n*7.0);
	vec2 window = fract(cells)-0.5;
	float lit = hash21(floor(cells)+layer*91.0);
	float panes = band(window.x,0.277,min(0.24,aa*6.0))*band(window.y,0.155,0.065);
	vec3 lamp = mix(vec3(0.047,0.124,0.195), vec3(0.246,0.125,0.057), step(0.82,n));
	shell += lamp * panes * step(0.72,lit) * lit * (0.32+0.68*layer) * body;
	float red = band(x+0.16,0.014,aa)*band(roof-n*0.068,0.0016,pixel);
	shell += vec3(0.30,0.046,0.021)*red*(0.66+0.32*sin(t*1.41+n*72.0));
	return mix(sky, shell, max(body,max(cap,aerial)));
}

// Receding service galleries with lift shafts, pipe bundles and inset lamps.
vec3 plant(vec3 haze, vec2 p, float layer, float t, float pixel) {
	vec2 cell = (p+layer*0.36)*vec2(4.0,5.6)/(0.8+layer*0.55);
	vec2 f = fract(cell)-0.5;
	float n = hash21(floor(cell));
	float aa = 6.0*pixel;
	float edge = band(f.x,0.048,aa);
	float rail = band(f.y,0.036,aa) + band(f.y-0.09,0.012,aa);
	float rib = band(abs(f.x-0.25)+f.y+0.24,0.023,aa)*step(0.0,f.x);
	float tubes = band(abs(f.x+0.163)-0.047,0.033,aa);
	vec3 beam = mix(vec3(0.016,0.032,0.052),vec3(0.003,0.009,0.022),layer);
	vec3 result = mix(haze,beam,clamp(edge+rail+rib+tubes,0.0,1.0));
	float spill = exp(-8.0*length((f-vec2(0.26,-0.085))*vec2(0.7,1.3)));
	float light = band(f.x-0.26,0.108,aa)*band(f.y+0.065,0.016,aa);
	return result + vec3(0.26,0.081,0.019)*(light+spill*0.37)*step(0.45,n)*(0.72+0.14*sin(t+n*26.0));
}

float rain(vec2 p, float t, float scale) {
	float x = (p.x-0.155*p.y)*scale;
	float n = hash21(vec2(floor(x),scale));
	float y = fract(p.y*4.9+t*(1.67+n)+n*35.0);
	return step(0.78,n) * band(fract(x)-0.5,0.053,0.061) * smoothstep(0.904,1.0,y);
}

void fragment() {
	vec2 screen = vec2(SCREEN_UV.x-0.5, 0.5-SCREEN_UV.y);
	vec2 p = screen*vec2(VIEWPORT_SIZE.x/VIEWPORT_SIZE.y,1.0)*panorama_scale;
	vec2 travel = camera_offset / 16.0;
	float pixel = panorama_scale / VIEWPORT_SIZE.y;
	float t = animate ? TIME : 0.0;
	float drift = sin(5.1*p.x + t*0.071) * 0.018 + cos(11.0*p.x - t*0.094)*0.008;
	float horizon = exp(-4.7*abs(p.y-0.227+drift));
	vec3 blue = mix(vec3(0.005,0.013,0.035),vec3(0.017,0.043,0.093),smoothstep(-0.49,0.47,p.y));
	vec3 haze = deck < 0 ? vec3(0.088,0.035,0.014) : vec3(0.043,0.099,0.152);
	vec3 field = blue + haze*horizon;
	if (deck < 0) {
		field = plant(field,p+travel*0.085,0.0,t,pixel);
		if (detailed) {
			field = turbines(field,p+travel*0.28,t);
			field = plant(field,p+travel*0.28,1.0,t,pixel);
			float mote = dust(p+travel*0.36,t,25.0)+dust(p+travel*0.62,t,13.0);
			field += vec3(0.28,0.093,0.016)*mote;
		}
	} else {
		field = district(field,p+travel*0.065,0.0,t,pixel);
		if (detailed) {
			field = district(field,p+travel*0.15,0.52,t,pixel);
		}
		field = district(field,p+travel*0.31,1.0,t,pixel);
		vec2 avenue = p+travel*0.48;
		if (detailed && avenue.y < 0.062) {
			field = streets(field,avenue,t,pixel);
		}
		if (deck > 0) {
			field += vec3(0.085,0.021,0.078)*horizon*smoothstep(-0.42,0.83,p.x);
			if (animate && detailed) {
				float streaks = rain(p+travel*0.38,t,147.0)+rain(p+travel*0.54,t*1.27,84.0);
				field += vec3(0.067,0.107,0.148)*streaks;
			}
		}
	}
	float veil = smoothstep(0.12,0.76,abs(p.y-0.12+drift));
	field = mix(field, blue*0.68 + haze*horizon*0.33, 0.14+0.62*veil);
	ALBEDO = field * (1.0-0.3*dot(screen,screen));
}
