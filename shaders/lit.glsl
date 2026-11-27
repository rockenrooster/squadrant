// The lighting of every lit surface (TECH_SPEC 5.5; ART_DIRECTION 3): the sun through its shadow map and the gobo, a sky
// ambient by the normal, the effect lights binned into screen tiles, a rim. A fragment shader includes it with the line
// "#pragma sq_lit" (gfx/shader.cpp and cmake/ValidateShader.cmake insert this file there).

layout(std140) uniform Lights {
    highp vec4 uLightPos[48];  // xyz, w range (metres)
    highp vec4 uLightCol[48];  // rgb linear times intensity, w unused
};
uniform highp usampler2D uLightTiles;  // per tile 8 light indices in two RGBA8UI texels (255: none)
uniform mediump sampler2DShadow uShadow;
uniform sampler2D uGoboTex;

float sunShadow(highp vec3 P, vec3 N) {
    if (uHdr.y < 0.5) return 1.0;  // Low: no map (blob shadows instead)
    highp vec4 s = uShadowMat * vec4(P + N * 0.04, 1.0);
    if (s.x <= 0.0 || s.x >= 1.0 || s.y <= 0.0 || s.y >= 1.0) return 1.0;
    float bias = 0.0015;
    highp float t = uSunColor.w;
    if (uHdr.y < 1.5) {
        return 0.25 * (texture(uShadow, vec3(s.xy + vec2(-0.5, -0.5) * t, s.z - bias)) + texture(uShadow, vec3(s.xy + vec2(0.5, -0.5) * t, s.z - bias)) +
                       texture(uShadow, vec3(s.xy + vec2(-0.5, 0.5) * t, s.z - bias)) + texture(uShadow, vec3(s.xy + vec2(0.5, 0.5) * t, s.z - bias)));
    }
    float sum = 0.0;
    for (int y = -1; y <= 1; ++y)
        for (int x = -1; x <= 1; ++x) sum += texture(uShadow, vec3(s.xy + vec2(float(x), float(y)) * t, s.z - bias));
    return sum / 9.0;
}

float gobo(highp vec3 P) {
    if (uGobo.w <= 0.0) return 1.0;
    // the canopy's shadow where the sun's ray through P meets the ground
    highp vec2 g = (P.xy - uSunDir.xy / max(uSunDir.z, 0.1) * P.z + uGobo.xy) * uGobo.z;
    return mix(1.0, texture(uGoboTex, vec2(g)).r, uGobo.w);
}

float specTerm(vec3 N, vec3 H, float rough) {
    float r = clamp(rough, 0.04, 1.0);
    float n = clamp(2.0 / (r * r * r * r) - 2.0, 1.0, 2048.0);
    return (n + 8.0) * 0.0398 * pow(max(dot(N, H), 0.0), n);
}

// One effect light (TECH_SPEC 5.5): a window to zero at its range over (d^2 + 1).
vec3 effectLight(uint id, highp vec3 P, vec3 N, vec3 V, vec3 diff, vec3 F0, float rough, float ao) {
    if (id >= 255u) return vec3(0.0);
    highp vec4 lp = uLightPos[int(id)];
    highp vec3 d = lp.xyz - P;
    highp float dist2 = dot(d, d);
    float range = float(lp.w);
    if (float(dist2) >= range * range) return vec3(0.0);
    float dist = sqrt(float(dist2));
    vec3 Ld = vec3(d) / max(dist, 1e-3);
    float x = dist / range;
    float win = clamp(1.0 - x * x * x * x, 0.0, 1.0);
    float att = win * win / (float(dist2) + 1.0);
    float nl = max(dot(N, Ld), 0.0);
    vec3 H = normalize(Ld + V);
    vec3 spec = F0 * specTerm(N, H, max(rough, 0.2));
    return uLightCol[int(id)].rgb * att * (nl * (diff + spec) + diff * 0.15 * ao);
}

// albedo linear; ao 0..1; returns the light leaving the surface toward the eye.
vec3 shade(highp vec3 P, vec3 N, vec3 albedo, float ao, float rough, float metal, float coat, float sunMul) {
    highp vec3 Vh = uCamPos.xyz - P;
    vec3 V = normalize(vec3(Vh));
    vec3 F0 = mix(vec3(0.04), albedo, metal);
    vec3 diff = albedo * (1.0 - metal);
    // the sun
    vec3 L = uSunDir.xyz;
    float ndl = max(dot(N, L), 0.0);
    vec3 c = vec3(0.0);
    if (ndl > 0.0 && uSunDir.w > 0.0) {
        float vis = sunShadow(P, N) * gobo(P) * sunMul;
        vec3 H = normalize(L + V);
        float fres = pow(1.0 - max(dot(H, V), 0.0), 5.0);
        vec3 F = F0 + (1.0 - F0) * fres;
        vec3 spec = F * specTerm(N, H, rough) + vec3(coat * 0.04 * specTerm(N, H, 0.18));
        c += uSunColor.rgb * uSunDir.w * vis * ndl * (diff + spec);
    }
    // the sky
    c += uAmbient.rgb * (0.65 + 0.35 * N.z) * ao * (diff + F0);  // a metal mirrors the sky as a matte surface takes it
    // the effect lights of this fragment's tile
    ivec2 tile = ivec2(gl_FragCoord.xy * uTiles.zw);
    tile = clamp(tile, ivec2(0), ivec2(uTiles.xy) - 1);
    // (components by name, never a vector indexed by a variable: TECH_SPEC 12)
    uvec4 ids = texelFetch(uLightTiles, ivec2(tile.x * 2, tile.y), 0);
    if (ids.x < 255u) {
        c += effectLight(ids.x, P, N, V, diff, F0, rough, ao) + effectLight(ids.y, P, N, V, diff, F0, rough, ao) +
             effectLight(ids.z, P, N, V, diff, F0, rough, ao) + effectLight(ids.w, P, N, V, diff, F0, rough, ao);
        if (ids.w < 255u) {
            uvec4 more = texelFetch(uLightTiles, ivec2(tile.x * 2 + 1, tile.y), 0);
            c += effectLight(more.x, P, N, V, diff, F0, rough, ao) + effectLight(more.y, P, N, V, diff, F0, rough, ao) +
                 effectLight(more.z, P, N, V, diff, F0, rough, ao) + effectLight(more.w, P, N, V, diff, F0, rough, ao);
        }
    }
    // the rim: a thin edge of sky so dark things keep their outline on dark ground
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0) * uAmbient.w;
    c += uAmbient.rgb * rim * ao;
    return c;
}

// The concept's fog (docs/concept/look_scene.py): a scattering volume of uFog.rgb's colour and uFog.w's density, 14 m deep
// from the ground, lit by the sun through a Henyey-Greenstein phase of g 0.55, and by the sky. In this engine's units (the
// sun's 1.0 lights a white floor to 1.0) the sun's in-scatter is colour x sun x pi x phase.
vec3 fogged(vec3 c, highp vec3 P) {
    highp vec3 d = uCamPos.xyz - P;
    float dist = length(vec3(d));
    float inside = clamp(float((14.0 - P.z) / max(d.z, 0.01)), 0.0, 1.0);  // the share of the ray below the fog's top
    float tau = uFog.w * dist * inside;
    if (tau <= 0.0) return c;
    float cosT = dot(-uSunDir.xyz, vec3(d) / max(dist, 1e-3));  // the sun's travel against the way to the eye
    const float g = 0.55;
    float phasePi = (1.0 - g * g) / (4.0 * pow(1.0 + g * g - 2.0 * g * cosT, 1.5));
    vec3 inscatter = uFog.rgb * (uSunColor.rgb * uSunDir.w * phasePi + uAmbient.rgb);
    float t = exp(-tau);
    return c * t + inscatter * (1.0 - t);
}
