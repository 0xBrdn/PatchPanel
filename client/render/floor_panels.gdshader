shader_type spatial;

uniform vec4 steel : source_color;
uniform vec4 seam : source_color;
uniform vec4 guide : source_color;
uniform int deck = 0;
uniform bool animate = true;
uniform vec2 room_half = vec2(6.,4.);
varying vec3 world_pos;
varying vec3 local_pos;

float hash(vec2 p) {
	return fract(52.982 * fract(dot(p, vec2(.06711056,.00583715))));
}
float strip(float d, float w, float aa) {
	return 1. - smoothstep(w-aa,w+aa,abs(d));
}
void vertex() {
	local_pos = VERTEX;
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
}
void fragment() {
	vec2 uv = world_pos.xz + .5;
	vec2 tile = floor(uv);
	vec2 edge = .5-abs(fract(uv)-.5);
	vec2 footprint = fwidth(uv);
	float aa = max(.004,max(footprint.x,footprint.y)*.45);
	float d = min(edge.x,edge.y);
	vec2 border = room_half-abs(local_pos.xz);
	float outside = min(border.x,border.y);
	float front = local_pos.z+room_half.y;
	float noise = hash(tile);
	float bolt = strip(distance(edge,vec2(.073)),.017,aa);
	float grout = strip(d,.009,aa);
	float lip = strip(d-.024,.008,aa);
	// Tangential machining grain fades out before reaching subpixel frequencies.
	vec2 brushing = mix(uv, uv.yx, step(.5,noise));
	float brushed = (hash(floor(brushing*vec2(7.,83.)))-.5)*(1.-smoothstep(.004,.028,aa));
	float score = strip(distance(edge,vec2(.073))-.024,.005,aa);
	vec3 plate = steel.rgb*(.68+.21*noise+.094*brushed);
	plate += vec3(.028)*score;
	plate += vec3(.022,.025,.035)*lip;
	plate = mix(plate,seam.rgb,clamp(grout*.68+bolt*.72,0.,1.));
	// Raised-floor service trench with inset slotted grates and painted guide rails.
	float edge_band = strip(outside-.69,.247,aa);
	float along = border.x < border.y ? uv.y : uv.x;
	float slat = strip(fract(along*7.)-.5,.185,aa*7.);
	plate = mix(plate,seam.rgb*(.85-.61*slat*strip(outside-.69,.164,aa)),edge_band);
	float stripe = strip(outside-1.11,.023,aa);
	float caution = strip(outside-.295,.103,aa) * step(.54,fract((along+outside)*3.));
	plate = mix(plate,vec3(.72,.36,.065),caution*.87);
	float path = strip(abs(local_pos.z)-.97,.018,aa) * step(.24,fract(uv.x*.67));
	plate = mix(plate,mix(vec3(.32,.54,.66),guide.rgb,.29),min(1.,stripe*.59+path*.57));
	float occlusion = smoothstep(.02,1.92,min(front,local_pos.x+room_half.x));
	// Broken bands of reflected window light extend onto the brushed finish.
	float panes = smoothstep(.09,.27,abs(fract((uv.x-front*.26+noise*.055)/3.4)-.5));
	vec3 reflection = mix(vec3(.018,.075,.151),vec3(.083,.043,.115),noise);
	if (deck < 0) reflection = mix(guide.rgb*.096,vec3(.24,.068,.011),.49+.32*cos(uv.x*1.52));
	if (deck > 0) reflection = mix(vec3(.046,.124,.262),vec3(.148,.042,.193),noise);
	vec3 spill = reflection*exp(-front*.51)*(.33+panes)*(.52+.48*occlusion);
	spill += vec3(.135,.057,.009)*exp(-(local_pos.x+room_half.x)*.72)*(.58+.42*cos(uv.y*1.52));
	spill += vec3(.024,.23,.33)*strip(outside-.98,.012,aa)*step(.3,fract(along*.33));
	// A backlit power raceway runs under glass along the cut edge.
	float t = animate ? TIME : 0.;
	float conduit = strip(border.y-.72,.186,aa)*smoothstep(1.,1.31,border.x);
	float rails = strip(abs(border.y-.72)-.109,.021,aa);
	float pulse = pow(fract((uv.x-.89*t)*.21),6.);
	float bracket = strip(fract(uv.x*2.)-.5,.067,aa*2.);
	spill += guide.rgb * conduit * (1.-bracket) * (.053+.52*rails+.28*pulse);
	// Broad, soft projected window mullions, with different throw per elevation.
	float shade = smoothstep(.015,.115,abs(fract((uv.x-front*.43)*.58)-.5));
	float shaft = smoothstep(.34,1.52,front)*(1.-smoothstep(2.,7.,front));
	if (deck >= 0) spill += reflection*shade*shaft*(.16+.06*sin(t*.4+uv.x*.48));
	float ridge = strip(d-.018,.014,aa)*(1.-smoothstep(.008,.04,aa));
	vec2 bevel = sign(fract(uv)-.5)*vec2(step(edge.x,edge.y),step(edge.y,edge.x));
	NORMAL_MAP = vec3(.5+bevel*ridge*.21,1.);
	NORMAL_MAP_DEPTH = .73;
	ALBEDO = plate*(.49+.51*occlusion);
	ROUGHNESS = clamp(.43+noise*.21+brushed*.18-.19*conduit+grout*.16,.23,.87);
	METALLIC = .24;
	EMISSION = spill*(1.-grout*.57);
}
