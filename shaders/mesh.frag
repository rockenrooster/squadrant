// P0's mesh shading: albedo x occlusion x (ambient + sun), the seat tint, glow, a rim; ART_DIRECTION 5. P1 adds shadows,
// specular, the gobo and the effect lights.
in highp vec3 vWorld;
in vec3 vNrm;
in vec4 vColAo;
flat in int vMat;
// Materials (up to 8): x roughness, y metal, z glow strength, w flags (1 seat tint, 2 seat glow, 4 faction glow, 8 two-sided).
uniform vec4 uMats[8];
uniform vec3 uSeat;     // the seat's colour, linear
uniform vec3 uFaction;  // the world's fauna glow, linear
layout(location = 0) out vec4 oColor;

vec3 decode(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c)); }

void main() {
    vec4 m = uMats[0];
    // (a uniform array indexed by a variable is fine; a constant array is not: TECH_SPEC 12)
    for (int i = 1; i < 8; ++i)
        if (i == vMat) m = uMats[i];
    int flags = int(m.w + 0.5);
    vec3 albedo = decode(vColAo.rgb);
    if ((flags & 1) != 0) albedo *= uSeat / 0.80;
    vec3 N = normalize(vNrm);
    if (!gl_FrontFacing && (flags & 8) != 0) N = -N;
    highp vec3 V = normalize(uCamPos.xyz - vWorld);
    float ndl = max(dot(N, uSunDir.xyz), 0.0);
    float ao = vColAo.a;
    vec3 c = albedo * ao * (uAmbient.rgb * (0.6 + 0.4 * N.z) + uSunColor.rgb * uSunDir.w * ndl);
    float rim = pow(1.0 - max(dot(N, vec3(V)), 0.0), 3.0) * 0.35;
    c += uAmbient.rgb * rim * ao;
    vec3 glowTint = (flags & 2) != 0 ? uSeat : ((flags & 4) != 0 ? uFaction : albedo);
    c += glowTint * m.z;
    float dist = length(vec3(uCamPos.xyz - vWorld));
    c = mix(c, uFog.rgb, 1.0 - exp(-uFog.w * dist));
    oColor = sceneOut(c, 1.0);
}
