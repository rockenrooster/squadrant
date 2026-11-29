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

#ifdef SQ_SEE_THROUGH
// The props' see-through (the UX pass, 2026-11-28): a prop between the camera and the local hero hid the fight (the trees
// of world 1 stood as black shapes over it), so near the line from the eye to the hero's chest (uCamPos.w, uCamRight.w,
// uCamUp.w; z below -50: none) a prop above 1.2 m is thinned in a 4x4 ordered dither, to a fifth at its middle. Bayer by
// bit arithmetic (no constant array indexed by a variable: TECH_SPEC 12).
float bayer4(ivec2 p) {
    int x = p.x & 3, y = p.y & 3;
    int hi = (((x & 1) ^ (y & 1)) << 1) | (y & 1);
    int lo = ((((x >> 1) & 1) ^ ((y >> 1) & 1)) << 1) | ((y >> 1) & 1);
    return (float(4 * hi + lo) + 0.5) / 16.0;
}
void seeThrough() {
    highp vec3 F = vec3(uCamPos.w, uCamRight.w, uCamUp.w);
    if (F.z < -50.0 || vWorld.z < 1.2) return;
    highp vec3 E = uCamPos.xyz;
    // a tall prop's top close to the camera (a jungle trunk ran up into the lens as a black mass over a third of the
    // screen): thinned within 16 m of the eye, most at 10 m; the play floor is some 34 m away
    float fade = (1.0 - smoothstep(10.0, 16.0, length(vWorld - E))) * 0.85;
    highp vec3 d = F - E;
    highp float t = dot(vWorld - E, d) / max(dot(d, d), 1e-4);
    if (t > 0.0 && t < 0.92) fade = max(fade, (1.0 - smoothstep(2.0, 3.4, length(vWorld - (E + d * t)))) * 0.8);
    if (fade > bayer4(ivec2(gl_FragCoord.xy))) discard;
}
#endif

void main() {
#ifdef SQ_SEE_THROUGH
    seeThrough();
#endif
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
