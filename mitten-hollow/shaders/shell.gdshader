shader_type spatial;
// A dark rim round a snowball in a fight, never thinner than a couple of pixels, so that white on white can be seen coming.
// It is the ball once more, turned inside out and a little larger; unlike the ink it does not ask for the Ink setting.
render_mode unshaded, cull_front, shadows_disabled, fog_disabled;
global uniform float g_night;
void vertex() {
	float dist = length((MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz - CAMERA_POSITION_WORLD);
	float w = max(0.022, dist * 0.0046 * 1.8 / abs(PROJECTION_MATRIX[1][1]));
	VERTEX += normalize(VERTEX + vec3(1e-5)) * w / length(MODEL_MATRIX[1].xyz);
}
void fragment() { ALBEDO = mix(vec3(0.020, 0.022, 0.075), vec3(0.004, 0.005, 0.020), g_night); }
