// The train wraps by one full carriage set. Service vehicles slow to a
// stop before reversing at either end of each run, well clear of the pylons.
uniform float track_z;
uniform float spacing = 32.0;

float train_shift(float t) {
	float speed = deck < 0 ? 2.4 : (deck > 0 ? 6.4 : 4.0);
	return mod(t*speed,spacing);
}

vec3 route(float t, bool west) {
	float reach = max(0.0, (west ? half_extent.y : half_extent.x) - 1.35);
	float phase = west ? 2.15 : 0.41;
	float theta = t*(deck>0 ? 2.1 : 1.44)/max(3.0,reach) + phase;
	float along = sin(theta)*reach;
	float bob = deck > 0 ? sin(t*1.76+phase)*0.141 + 0.44*cos(theta*3.0) : 0.0;
	return west ? vec3(0.0,bob,-along) : vec3(along,bob,0.0);
}
