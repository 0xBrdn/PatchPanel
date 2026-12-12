// Oblique approach lanes cross beneath the district. Each carriageway has
// separate speeds and offsets, with the same phase for headlights and spill.
vec3 lane(vec2 p, float t, float pixel) {
	float n = hash21(vec2(floor(p.y),5.41));
	float y = fract(p.y)-0.5;
	float side = sign(y);
	float dist = abs(y);
	float aa = pixel*3.4;
	float edge = band(dist-0.108,0.008,aa);
	float rail = band(dist-0.145,0.007,aa);
	float divider = band(y,0.005,aa)*step(0.52,fract(p.x*9.));
	float along = p.x*2.7 + side*t*(0.24+n*0.17) + n*51.7;
	float scatter = hash21(vec2(floor(along),floor(p.y)+side));
	float dx = (fract(along)-0.5)*side;
	float dy = dist-0.054;
	float car = band(dx,0.074,aa*2.0)*band(dy,0.022,aa);
	float head = band(dx+0.068,0.014,aa*2.0)*band(dy,0.014,aa);
	float tail = band(dx-0.064,0.012,aa*2.0)*band(dy,0.014,aa);
	float spill = exp(-12.0*abs(dx+0.132)-39.0*abs(dy));
	vec3 lamp = vec3(0.066,0.154,0.21);
	vec3 result = lamp*(0.79*edge+0.23*divider+0.34*rail);
	result += vec3(0.059,0.087,0.148)*car;
	result += (lamp*(2.14*head+0.48*spill)+vec3(0.42,0.057,0.021)*tail)*step(0.26,scatter);
	float street = band(dist-0.119,0.016,aa)*band(fract(p.x*4.0)-0.5,0.063,aa*4.0);
	result += vec3(0.24,0.104,0.032)*street;
	return result;
}

vec3 streets(vec3 city, vec2 p, float t, float pixel) {
	// Match the slope of a 35 degree isometric camera in both directions.
	vec2 grid = vec2(p.x-1.743*p.y, p.x+1.743*p.y)*2.12+vec2(0.62,0.31);
	vec2 edge = abs(fract(grid)-0.5);
	float road = min(edge.x,edge.y);
	vec3 lamps = lane(grid,t,pixel) + lane(grid.yx,t*0.69,pixel);
	float paving = 1.0-smoothstep(0.143,0.161,road);
	vec3 asphalt = vec3(0.004,0.013,0.026);
	float shade = 0.54+0.46*smoothstep(0.13,0.279,road);
	vec3 ground = mix(city*shade,asphalt,paving) + lamps;
	return mix(city,ground,0.88*(1.0-smoothstep(-0.31,0.062,p.y)));
}

// Backlit suspended dust in the warmer shafts between the girders.
float dust(vec2 p, float t, float scale) {
	float k = floor(p.x*scale);
	float wind = hash21(vec2(7.0,k));
	vec2 local = vec2(p.x*scale, p.y*scale-t*(0.17+wind*0.29));
	vec2 cell = floor(local);
	float h = hash21(cell);
	vec2 center = vec2(0.5+0.27*sin(t*0.79+h*53.0),0.19+0.64*h);
	float r = length(fract(local)-center);
	return step(0.74,h)*(0.61*exp(-r*13.0)+band(r,0.027,0.023));
}

vec3 turbines(vec3 base, vec2 p, float t) {
	vec2 grid = (p+0.36)*vec2(4.0,5.6)/1.35;
	vec2 hub = (fract(grid)-vec2(0.72,0.773))*vec2(1.4,1.0);
	float r = length(hub);
	float id = hash21(floor(grid));
	float phase = atan(hub.y,hub.x+0.00001)*9.0+4.0*r+t*(1.2+id*3.8);
	float blade = smoothstep(-0.07,0.24,sin(phase));
	vec3 lamp = vec3(0.24,0.069,0.009);
	vec3 panel = vec3(0.009,0.021,0.039)+lamp*(0.39-0.32*blade);
	panel += lamp*band(r-0.188,0.007,0.004);
	panel *= smoothstep(0.035,0.047,r);
	float gate = step(0.39,id)*band(r,0.213,0.006);
	return mix(base,panel,gate);
}
