// P0's ground: flat grey with a line every metre and a stronger one every 5 m (P0 subplan, task 7), lit by the sun and fog.
in highp vec2 vWorld;
uniform vec3 uBase;  // linear albedo
layout(location = 0) out vec4 oColor;
void main() {
    highp vec2 w = vWorld;
    highp vec2 fw = fwidth(w);
    highp vec2 g1 = abs(fract(w - 0.5) - 0.5) / max(fw, vec2(1e-4));
    highp vec2 g5 = abs(fract(w / 5.0 - 0.5) - 0.5) * 5.0 / max(fw, vec2(1e-4));
    float line1 = 1.0 - clamp(float(min(g1.x, g1.y)) - 0.5, 0.0, 1.0);
    float line5 = 1.0 - clamp(float(min(g5.x, g5.y)) - 1.0, 0.0, 1.0);
    vec3 albedo = uBase * (1.0 - 0.25 * line1) * (1.0 - 0.45 * line5);
    // the axes through the origin: x red, y green
    highp vec2 ga = abs(w) / max(fw, vec2(1e-4));
    albedo = mix(albedo, vec3(0.55, 0.06, 0.04), 1.0 - clamp(float(ga.y) - 1.0, 0.0, 1.0));
    albedo = mix(albedo, vec3(0.06, 0.45, 0.08), 1.0 - clamp(float(ga.x) - 1.0, 0.0, 1.0));
    vec3 c = albedo * (uAmbient.rgb + uSunColor.rgb * uSunDir.w * max(uSunDir.z, 0.0));
    float dist = length(vec3(uCamPos.xyz) - vec3(w, 0.0));
    c = mix(c, uFog.rgb, 1.0 - exp(-uFog.w * dist));
    oColor = sceneOut(c, 1.0);
}
