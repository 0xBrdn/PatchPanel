// Materials only used on the outer architecture. Local UVs keep the lighting
// tied to each module, including when a room changes size or orientation.
float strip(float d, float half_width, float aa) {
	return 1.0-smoothstep(half_width-aa,half_width+aa,abs(d));
}

vec3 vent(vec2 p, float seed, float t) {
	float r = length(p);
	float angle = atan(p.y,p.x+0.00001);
	float fins = smoothstep(-0.2,0.1,sin(angle*8.0+r*4.0+t*9.0+seed*22.0));
	float ring = strip(r-0.85,0.054,0.028);
	vec3 steel = vec3(0.079,0.124,0.166)*(0.27+0.73*fins);
	return mix(steel,vec3(0.017,0.031,0.046),step(0.81,r)) +
		vec3(0.16,0.22,0.28)*(ring+strip(r,0.19,0.02));
}

vec3 display(vec2 uv, float seed, float t) {
	vec2 raster = uv*vec2(12.,8.);
	float gain = 0.55 + 0.38*sin(seed*16.0+t*0.57+floor(raster.y)*7.4);
	float line = strip(fract(raster.y)-0.5,0.17,0.077);
	float trace = line*step(uv.x,gain)*step(0.084,uv.x);
	float head = strip(uv.y-0.12,0.042,0.017);
	return vec3(0.009,0.049,0.087)+vec3(0.074,0.38,0.58)*(head+trace*0.71);
}

vec3 lantern(vec2 uv, float seed, float t) {
	// Vertical, backlit relay emblem and staggered scrolling departure lines.
	vec2 p = uv-0.5;
	vec2 q = p+vec2(0.,0.19);
	float radius = length(q*vec2(0.89,1.31));
	float symbol = strip(radius-0.219,0.034,0.017)*step(0.036,abs(q.x+q.y*0.42));
	symbol += strip(radius,0.074,0.013);
	float line = fract((uv.y+t*0.07)*12.);
	float glyph = strip(line-0.5,0.18,0.087)*step(0.56,uv.y)*step(abs(p.x),0.29);
	float tint = step(0.5,seed);
	vec3 neon = mix(vec3(0.74,0.115,0.32),vec3(0.072,0.49,0.77),tint);
	return vec3(0.023,0.024,0.079)+neon*(symbol+0.46*glyph+0.23*exp(-radius*3.0));
}

vec3 office_floor(vec3 steel, vec2 border, float t) {
	bool west = border.x>border.y;
	float along = west ? world.z-floor_center.y : world.x-floor_center.x;
	float outside = max(border.x,border.y);
	float half_run = west ? half_extent.y : half_extent.x;
	float bays = max(1.0,floor(half_run*2.0/3.82+0.5));
	float index = (along+half_run)*0.5*bays/half_run;
	float across = fract(index)-0.5;
	float seam = min(abs(fract(along*1.37)-0.5),abs(fract(outside*1.37)-0.5));
	float cool = strip(mod(floor(index)+(west ? 2. : 0.),3.)-1.,0.39,0.04);
	vec3 wash = mix(vec3(0.225,0.091,0.041),vec3(0.016,0.119,0.22),cool);
	float pool = exp(-8.1*across*across-0.45*abs(outside-4.1));
	float post = abs(fract(index+outside*0.086)-0.5);
	float shadow = 1.0-smoothstep(0.426,0.496,post)*0.56;
	float contact = smoothstep(0.35,1.25,abs(outside-4.3));
	vec3 col = (steel*0.42+wash*pool)*shadow*(0.29+0.71*contact);
	col *= 1.0-strip(seam,0.012,0.014)*0.43;
	col += vec3(0.029,0.129,0.173)*exp(-6.0*abs(outside-2.37));
	col += vec3(0.074,0.106,0.115)*strip(outside-0.63,0.028,0.009)*step(0.46,fract(along*2.5));
	if (detailed && half_run>=2.0) {
		vec3 shift = route(t,west);
		float delta = along-(west ? shift.z : shift.x);
		float body = length(vec2(delta*0.76, outside-1.89));
		col *= 0.28+0.72*smoothstep(0.36,0.91,body);
		col += vec3(0.28,0.078,0.011)*exp(-3.1*length(vec2(delta,outside-1.49)));
	}
	return col;
}

vec3 condenser_cover(vec3 steel, vec2 uv, float seed, float t) {
	vec2 p = uv-0.5;
	float seam = min(abs(abs(p.x)-0.355),abs(abs(p.y)-0.434));
	float hardware = length(vec2(abs(p.x)-0.407,abs(p.y)-0.377));
	float radius = length(p*vec2(1.4,1.0));
	float shade = 0.22+0.78*smoothstep(0.39,0.49,radius);
	vec3 col = steel*(shade+0.19*step(0.36,abs(p.x)));
	col *= 1.0-strip(seam,0.003,0.003)*0.61;
	col += vec3(0.117,0.138,0.15)*strip(hardware-0.017,0.005,0.003);
	float spill = exp(-18.*abs(p.y+0.45))*(1.0-smoothstep(0.16,0.46,abs(p.x)));
	float flash = 0.63+0.37*sin(2.4*t+seed*19.0);
	col += vec3(0.33,0.075,0.006)*(spill+flash*0.49*exp(-9.0*hardware));
	return col;
}

vec3 track(vec3 steel, float t) {
	float x = world.x-floor_center.x;
	float across = abs(world.z-track_z);
	float rail = strip(across-0.57,0.082,0.018);
	float tie = strip(fract(x*2.1)-0.5,0.133,0.038)*step(across,0.93);
	vec3 col = steel*(0.36+0.71*tie+1.91*rail);
	if (detailed) {
		float delta = mod(x-train_shift(t)+spacing*0.5,spacing)-spacing*0.5;
		float shadow_factor = (1.0-smoothstep(6.88,7.53,abs(delta-0.18)))*(1.0-smoothstep(0.74,1.28,across));
		col *= 1.0-0.77*shadow_factor;
		float beam = exp(-0.77*abs(delta-7.63)-1.8*abs(across-0.52));
		col += vec3(0.135,0.39,0.56)*beam*(0.55+rail);
		col += vec3(0.31,0.053,0.009)*exp(-abs(delta+7.13))*0.5;
	}
	return col;
}
