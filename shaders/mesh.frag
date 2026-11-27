// Every mesh (ART_DIRECTION 5): vertex colour times baked occlusion, the material's roughness, metal, coat and glow, the seat
// tint, the hit flash; lit by lit.glsl.
#pragma sq_lit
in highp vec3 vWorld;
in vec3 vNrm;
in vec4 vColAo;
in vec4 vTint;
flat in int vMat;
// Materials (up to 8): x roughness, y metal, z glow strength, w flags (1 seat tint, 2 seat glow, 4 faction glow, 8 two-sided)
// + 16 * coat (0..1 in steps of 1/15).
uniform vec4 uMats[8];
uniform vec3 uFaction;  // the world's fauna glow, linear
uniform float uGlowGain;
layout(location = 0) out vec4 oColor;

vec3 decode(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c)); }

void main() {
    vec4 m = uMats[0];
    // (a uniform array indexed by a variable is fine; a constant array is not: TECH_SPEC 12)
    for (int i = 1; i < 8; ++i)
        if (i == vMat) m = uMats[i];
    int packed = int(m.w + 0.5);
    int flags = packed & 15;
    float coat = float(packed >> 4) / 15.0;
    vec3 albedo = decode(vColAo.rgb);
    if ((flags & 1) != 0) albedo *= vTint.rgb / 0.80;
    vec3 N = normalize(vNrm);
    if (!gl_FrontFacing) N = -N;
    vec3 c = shade(vWorld, N, albedo, vColAo.a, m.x, m.y, coat, 1.0);
    vec3 glowTint = (flags & 2) != 0 ? vTint.rgb : ((flags & 4) != 0 ? uFaction : albedo);
    c += glowTint * m.z * uGlowGain;
    c += vec3(vTint.a * 2.5);  // the hit flash (GAME_DESIGN 11)
    oColor = sceneOut(fogged(c, vWorld), 1.0);
}
