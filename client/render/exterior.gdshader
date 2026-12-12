shader_type spatial;
// Set dressing has its own restrained light and atmospheric perspective. It
// neither consumes the task-light budget nor changes the player's exposure.
render_mode unshaded, shadows_disabled, fog_disabled;

uniform vec2 floor_center;
uniform vec2 half_extent;
uniform int deck;
uniform bool animate = true;
uniform bool detailed = true;
varying vec3 world;
varying vec3 outward;
varying vec3 surface;
#include "res://render/exterior_motion.gdshaderinc"
#include "res://render/exterior_detail.gdshaderinc"

void vertex() {
	surface = INSTANCE_CUSTOM.rgb;
	// Godot packs the six faces of BoxMesh into a 3x2 atlas. Give each
	// physical face its full UV range before animating the instance.
	if (INSTANCE_CUSTOM.a > 0.5) {
		if (abs(NORMAL.y)>0.9) {
			UV = VERTEX.xz+0.5;
		} else {
			UV = vec2(abs(NORMAL.x)>0.9 ? -VERTEX.z : VERTEX.x, -VERTEX.y)+0.5;
		}
	}
	if (surface.z > 0.5) {
		float t = animate ? TIME : 0.0;
		vec3 shift = surface.z < 1.5 ? vec3(train_shift(t),0.0,0.0) : route(t,surface.z > 2.5);
		VERTEX += inverse(mat3(MODEL_MATRIX))*shift;
	}
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	outward = normalize((MODEL_NORMAL_MATRIX * NORMAL));
}

float noise_at(vec2 p) {
	vec3 v = fract(p.xyx * vec3(0.1031,0.1030,0.0973));
	v += dot(v,v.yzx + 33.33);
	return fract((v.x + v.y)*v.z);
}

vec3 tower(vec3 base, vec2 m, float seed, float time) {
	vec2 grid = m*mix(vec2(1.81,1.23),vec2(2.75,1.58),step(0.52,seed))+vec2(seed*63.0,0.0);
	vec2 id = floor(grid);
	vec2 pane = abs(fract(grid)-0.5);
	vec2 aa = clamp(fwidth(grid)*0.56, vec2(0.008),vec2(0.19));
	vec2 edge = 1.0-smoothstep(vec2(0.34,0.207)-aa,vec2(0.34,0.207)+aa,pane);
	float bank = noise_at(vec2(floor(id.x/4.0),id.y));
	float light = noise_at(id);
	float power = smoothstep(0.42,0.82,bank+0.29*light);
	vec3 tint = mix(vec3(0.064,0.202,0.31),vec3(0.38,0.159,0.062),step(0.82,bank));
	power *= 0.63+0.22*light+0.11*sin(time*0.52+id.y*12.7);
	float spandrel = smoothstep(0.43,0.5,pane.y);
	float panes = edge.x*edge.y;
	vec3 facade = base*(0.48+0.26*bank-0.23*spandrel);
	if (detailed) {
		// Split glazing, blinds, interior silhouettes and the reflections of
		// passing traffic. The stagger is per window bank, never per frame.
		float shade = 0.61+0.39*step(0.094,pane.y)*step(0.64,bank);
		float mullion = strip(pane.x,0.021,aa.x)*step(0.47,light);
		float blinds = smoothstep(0.4,0.66,light)*strip(fract(grid.y*6.0)-0.5,0.22,0.08);
		power *= (0.73+0.27*shade)*(1.0-mullion*0.68-0.26*blinds);
		float highlight = abs(fract(m.x*0.16-m.y*0.082+seed)-0.5);
		facade += vec3(0.031,0.063,0.082)*strip(highlight,0.082,0.057)*(0.29+0.71*panes);
		float glint = abs(fract(m.x*0.08+time*0.068+seed)-0.5);
		facade += vec3(0.12,0.051,0.074)*exp(-25.0*glint)*panes;
		facade += tint*power*exp(-5.3*length(pane))*0.23;
	}
	return facade+tint*power*panes;
}

vec3 sign_panel(vec2 uv, float seed, float time) {
	// Brushed acrylic with three staggered luminous chevrons and a crawling underline.
	vec2 p = vec2(uv.x,1.0-uv.y);
	float line = p.y-abs(p.x-0.5)*0.34;
	float ink = smoothstep(0.14,0.17,p.x)*(1.0-smoothstep(0.83,0.86,p.x));
	float mark = 0.0;
	for (int k=0;k<3;k++) {
		float i = float(k);
		float power = 0.68+0.28*sin(time*1.6+seed*9.0-i*0.89);
		mark += power*(1.0-smoothstep(0.048,0.063,abs(line-0.29-i*0.17)));
	}
	mark += (1.0-smoothstep(0.012,0.027,abs(p.y-0.113))) * fract(p.x-time*0.22);
	vec3 light = mix(vec3(0.13,0.49,0.65),vec3(0.51,0.144,0.38),step(0.49,seed));
	return vec3(0.015,0.027,0.058)+ink*mark*light;
}

void fragment() {
	vec3 n = normalize(outward);
	vec2 m = abs(n.y)>0.79 ? world.xz : (abs(n.x)>0.77 ? world.zy : world.xy);
	int kind = int(surface.x+0.5);
	float seed = surface.y;
	float t = animate ? TIME : 0.0;
	vec3 key = normalize(vec3(0.29,0.81,-0.39));
	float diffuse = 0.48+0.52*max(dot(key,n),0.0);
	float sheen = pow(max(dot(n,normalize(vec3(0.46,0.78,0.43))),0.0),13.0);
	vec3 steel = vec3(0.043,0.076,0.124);
	vec3 orange = vec3(0.63,0.206,0.046);
	vec3 ice = vec3(0.095,0.342,0.465);
	vec3 color = steel*diffuse + vec3(0.048,0.069,0.085)*sheen;
	// Finish numbers are shared with exterior_batch.gd.
	if (kind == 0) {
		color *= 0.25;
	} else if (kind == 2) {
		color *= 1.81;
	} else if (kind == 3 && abs(n.y)<0.2) {
		color = tower(color,m,seed,t);
	} else if (kind == 4) {
		color = ice;
	} else if (kind == 5) {
		color = orange;
	} else if (kind == 6) {
		color = sign_panel(UV, seed, t);
	} else if (kind == 7) {
		float slats = fract(m.y*6.8);
		float seam = smoothstep(0.67,0.78,slats)*(1.0-smoothstep(0.92,1.0,slats));
		color *= 0.27+seam*0.81;
	} else if (kind == 8) {
		color = mix(color, vec3(0.198,0.058,0.017)*diffuse,0.74) + sheen*vec3(0.081,0.048,0.021);
	} else if (kind == 9) {
		color = vec3(0.011,0.024,0.043)+ice*0.08*sheen;
	} else if (kind == 10) {
		float stripe = fract((m.x+m.y)*3.42);
		color = mix(color*0.22,vec3(0.42,0.188,0.038)*diffuse,strip(stripe-0.5,0.232,0.064));
	} else if (kind == 11) {
		float pulse = 0.45+0.55*smoothstep(-0.15,0.99,sin(2.4*t+seed*19.0));
		color = vec3(0.97,0.114,0.018)*pulse;
	} else if (kind == 12 && n.y>0.85) {
		color = vent(4.0*(UV-vec2(0.25,0.75)),seed,t);
	} else if (kind == 13) {
		color = track(color,t);
	} else if (kind == 14) {
		float band = strip(UV.x-0.5,0.038,0.012);
		float silhouette = smoothstep(0.51,0.68,UV.y)*strip(UV.x-0.29,0.11,0.05);
		color = mix(ice,orange,step(0.71,seed))*(0.74+0.26*seed)*(1.0-0.69*band-0.5*silhouette);
	} else if (kind == 15 && n.y>0.86) {
		color = office_floor(color,abs(world.xz-floor_center)-half_extent,t);
	} else if (kind == 16) {
		float cone = exp(-4.3*UV.y)*exp(-7.0*(UV.x-0.5)*(UV.x-0.5));
		color = color*0.29+mix(orange,ice,step(0.7,seed))*cone*0.29;
	} else if (kind == 17 && detailed && n.y>0.86) {
		color = condenser_cover(color,UV,seed,t);
	} else if (kind == 18) {
		color = display(UV,seed,t);
	} else if (kind == 19) {
		color = lantern(UV,seed,t);
	} else if (kind == 20) {
		color = vec3(0.017,0.136,0.103)*diffuse;
	}
	vec2 border = abs(world.xz-floor_center)-half_extent;
	float beyond = length(max(border,vec2(0.0)));
	float below = max(0.0,-world.y-0.6);
	float depth = beyond*0.69 + below*0.84;
	// Paint fine edge highlights onto structural steel. Keep it quieter than
	// the active floor, with cool fill on one face and warm bounce on the other.
	if (detailed && (kind==1 || kind==2 || kind==7 || kind==17)) {
		vec2 edge = min(UV,1.0-UV)/max(fwidth(UV),vec2(0.0001));
		float bevel = 1.0-smoothstep(0.05,1.06,min(edge.x,edge.y));
		float grain = noise_at(floor(m*43.0))-0.5;
		color *= 0.83+0.12*grain+0.13*n.x;
		color += vec3(0.036,0.055,0.069)*bevel*diffuse;
	}
	if (detailed && deck<0 && world.y>0.41 && world.y<2.6 && beyond>1.0) {
		float spill = exp(-abs(world.y-2.04)*2.3-abs(beyond-4.88)*1.7);
		color += orange*(0.16+0.046*sin(t*0.84+world.x))*spill;
	}
	if (surface.z > 0.5 && surface.z < 1.5) {
		float overhead = exp(-6.0*abs(fract((world.x-floor_center.x)/5.0+0.5)-0.5));
		color += vec3(0.114,0.06,0.012)*overhead*max(n.y,0.0);
	}
	// Reflected strip lighting on the exposed service pipes. Match the bay
	// spacing on each face without allocating an omni light for each lamp.
	if (detailed && world.y < -0.55 && beyond < 0.7) {
		bool east = border.x > border.y;
		float half_span = east ? half_extent.y : half_extent.x;
		float along = east ? world.z-floor_center.y : world.x-floor_center.x;
		float bays = max(1.0, floor(2.0*half_span/3.5+0.5));
		float edge = abs(fract((along/half_span+1.0)*0.5*bays)-0.5);
		float falloff = exp((world.y+0.55)*1.95)*(1.0-smoothstep(0.14,0.42,edge));
		color += (deck < 0 ? orange : ice) * falloff * 0.32;
	}
	// A copper bounce from below the plant, an indigo falloff at street level.
	float mist = 0.0;
	if (detailed) {
		mist = sin(world.x*0.69+world.z*0.51+t*0.096)*0.43 + sin(1.43*world.y-t*0.083)*0.29;
	}
	vec3 haze = mix(vec3(0.012,0.028,0.056),vec3(0.032,0.065,0.115),
		smoothstep(-6.0,2.0,world.y+mist));
	if (deck < 0) {
		haze = mix(vec3(0.015,0.021,0.036),vec3(0.085,0.039,0.022),
			0.53+0.39*sin(world.x*0.54+world.z*0.38+mist));
		color += vec3(0.085,0.023,0.004)*exp(-abs(world.y+1.62)*1.45);
	} else if (deck > 0) {
		haze += vec3(0.026,0.008,0.039)*(0.5+0.49*sin(world.x*0.54+mist));
	}
	float veil = smoothstep(0.91,14.4,depth+mist);
	haze *= 1.0-0.64*smoothstep(4.0,17.0,below);
	// Silhouettes fade into haze before the end of the suspended line.
	float tail = smoothstep(11.0,20.0,beyond);
	veil = max(veil,tail);
	float luminance = dot(color,vec3(0.2126,0.7152,0.0722));
	color = mix(color,vec3(luminance),0.12+veil*0.18);
	float fog = 0.049+veil*0.876;
	ALBEDO = mix(color,haze,mix(fog,1.0,tail));
}
