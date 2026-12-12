shader_type canvas_item;
render_mode unshaded;
uniform vec2 focus = vec2(.691,.47);
uniform vec3 tint : source_color = vec3(.12,.72,.92);
uniform bool animate = true;

void fragment(){
	vec2 p = (UV - focus) / SCREEN_PIXEL_SIZE;
	float r = length(p) * SCREEN_PIXEL_SIZE.y;
	vec2 grid = abs(fract((p+.5)/54.)-.5);
	float g = 1.-smoothstep(.0,.021,min(grid.x,grid.y));
	float dots = 1.-smoothstep(.015,.048,length(grid));
	float t = animate ? TIME : 0.;
	vec3 base = vec3(.020,.037,.070);
	base += tint * (.205*exp(-r*r*5.) + .041*UV.y);
	base += vec3(.084,.033,.074)*exp(-length(UV-vec2(.82,.83))*5.);
	base += tint * (.026*g+.128*dots) * (1.-smoothstep(.32,.96,r));
	float ring = abs(r-.362);
	float tick = step(.67,cos(atan(p.y,p.x)*128.-t*.32));
	base += tint * (.14*step(ring,.0007) + .086*tick*step(ring,.007));
	// Subtle grain avoids bands in the wide dark areas.
	base += (fract(sin(dot(floor(FRAGCOORD.xy),vec2(12.9898,78.233)))*43758.5453)-.5)*.014;
	COLOR = vec4(base,1.);
}
