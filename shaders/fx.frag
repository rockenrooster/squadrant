// Effects (TECH_SPEC 5.7): additive sprites are light (rgb, alpha = the brightest channel) times the colour; alpha sprites are
// shapes times the colour, lit by the sun and the sky when they ask (smoke). Premultiplied output: the caller blends.
in highp vec2 vUV;
in vec4 vCol;
flat in int vLit;
in highp vec3 vWorld;
uniform sampler2D uAtlas;
uniform float uAdditive;  // 1 additive batch, 0 alpha batch
layout(location = 0) out vec4 oColor;
void main() {
    vec4 t = texture(uAtlas, vec2(vUV));
    if (uAdditive > 0.5) {
        oColor = sceneOut(t.rgb * vCol.rgb * vCol.a, 0.0);
    } else {
        vec3 c = t.rgb * vCol.rgb;
        if (vLit != 0) c *= uAmbient.rgb * 1.6 + uSunColor.rgb * uSunDir.w * 0.45;
        float dist = length(vec3(uCamPos.xyz - vWorld));
        c = mix(c, uFog.rgb, 1.0 - exp(-uFog.w * dist));
        float a = t.a * vCol.a;
        oColor = sceneOut(c * a, a);
    }
}
