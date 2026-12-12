shader_type spatial;
render_mode unshaded;
uniform bool animate = true;
uniform float phase = 0.;
uniform vec4 ink : source_color;
uniform vec4 trace : source_color;
uniform vec4 target : source_color;

float line(float d, float half_width) {
	return 1. - smoothstep(half_width-.004,half_width+.004,abs(d));
}
void fragment() {
	float t = (animate ? TIME : 0.) + phase;
	vec2 p = (UV-.5)*vec2(2.48,1.);
	float r = length(p);
	float a = atan(p.y,p.x);
	vec2 grid = abs(fract(p*10.+.5)-.5);
	vec3 col = ink.rgb + trace.rgb*(.034+.087*line(min(grid.x,grid.y),.024));
	float rings = line(r-.409,.004) + line(r-.29,.003) + line(r-.17,.003);
	col += trace.rgb * (.48*rings + .12*line(min(abs(p.x),abs(p.y)),.002));
	float sweep = fract((a-t*.83)/6.28318);
	col += trace.rgb * pow(sweep,9.) * .45 * (1.-step(.41,r));
	for(int i=0;i<6;i++) {
		float k = float(i)+phase;
		float angle = k*2.39+t*.047;
		vec2 node = vec2(cos(angle),sin(angle))*(.11+.048*float(i));
		col += target.rgb*line(distance(p,node),.014);
	}
	if(abs(p.x)>.54 && abs(p.x)<1.17) {
		float f = floor(p.x*19.);
		float level = .21+.078*sin(f+t*.72)+.033*sin(t+f*7.3);
		float bar = step(.26,fract(p.x*19.))*step(.15,fract(p.y*36.));
		col += (p.x>0. ? target.rgb : trace.rgb)*bar*.79*step(.33-level,p.y)*step(p.y,.33);
		float wave = sin(p.x*28.-t*1.72)*.04+sin(p.x*9.+t*.6)*.048;
		col += trace.rgb*line(p.y+.24+wave,.008);
	}
	ALBEDO = col;
}
