shader_type spatial;
render_mode unshaded;
uniform float offset = 0.;
uniform bool animate = true;
float rand(vec2 id) {
	return fract(sin(dot(id,vec2(73.926,13.21)))*1532.738);
}
void fragment(){
	vec2 p = vec2(UV.x*2.35 + offset,1.-UV.y);
	float t = animate ? TIME : 0.;
	vec3 sky = mix(vec3(.207,.072,.191),vec3(.009,.032,.088),smoothstep(.17,1.,p.y));
	for(int layer=0;layer<3;layer++){
		float i = float(layer);
		float column = p.x*(6.-i*1.52)+i*12.;
		float n = rand(vec2(floor(column),i));
		float height = .51+n*.52-i*.171;
		if(p.y<height && fract(column)>.032) {
			vec2 windows = vec2(column*(5.+i), p.y*(28.-5.*i));
			vec2 pane = fract(windows);
			float light = rand(floor(windows)+i);
			vec3 tint = mix(vec3(.088,.46,.74),vec3(1.,.452,.124),step(.74,light));
			float power = smoothstep(.32,.97,light) * (.8+.2*sin(t*.71+n*18.));
			float on = step(.26,pane.x)*step(.44,pane.y)*step(.48,light);
			sky = vec3(.031,.063,.136)*(1.-i*.39)+on*tint*power*.64;
			if(n>.76 && height-p.y < .013) sky = vec3(.53,.064,.209);
		}
	}
	float drops = floor(p.x*53.+p.y*6.);
	float rain = step(.91,fract(p.x*53.+p.y*6.))*step(.76,rand(vec2(drops,3.)))
		* smoothstep(.80,1.,fract(p.y*2.+t*(1.+rand(vec2(drops,4.)))+drops*.731));
	vec3 glass = vec3(.024,.144,.247)*(.21+.35*p.y+.45*rain);
	glass += .036*step(.91,fract(UV.x+.29*UV.y));
	ALBEDO = sky+glass;
}
