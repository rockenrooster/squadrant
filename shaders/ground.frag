// The ground (TECH_SPEC 5.4): four tiling materials mixed by the arena's splat map (sharpened by their heights), wetness
// from its alpha (darker, smooth: the puddles mirror the lights), the battlefield layer's stains on top, then the light.
#pragma sq_lit
in highp vec3 vWorld;
uniform mediump sampler2DArray uAlbedo;  // sRGB, decoded by the sampler
uniform mediump sampler2DArray uNrh;     // r, g the normal's x, y; b roughness; a height
uniform sampler2D uSplat;                // r moss, g mud, b litter over earth; a wetness
uniform sampler2D uField;                // the battlefield layer: premultiplied stain colour, a coverage
layout(location = 0) out vec4 oColor;

void main() {
    highp vec2 auv = (vWorld.xy - uArena.xy) * uArena.zw;
    vec4 s = texture(uSplat, vec2(auv.x, 1.0 - auv.y));  // the splat map's top row is the arena's far side (+y)
    highp vec2 uv = vWorld.xy * 0.25;                     // a material tiles over 4 m
    vec4 n0 = texture(uNrh, vec3(uv, 0.0)), n1 = texture(uNrh, vec3(uv, 1.0)), n2 = texture(uNrh, vec3(uv, 2.0)), n3 = texture(uNrh, vec3(uv, 3.0));
    vec4 w = vec4(clamp(1.0 - s.r - s.g - s.b, 0.0, 1.0), s.r, s.g, s.b);
    // height blend: where two meet, the higher one wins
    vec4 h = w + vec4(n0.a, n1.a, n2.a, n3.a) * 0.5;
    float hm = max(max(h.x, h.y), max(h.z, h.w)) - 0.25;
    w = max(h - vec4(hm), vec4(0.0));
    w /= max(dot(w, vec4(1.0)), 1e-4);
    vec3 albedo = texture(uAlbedo, vec3(uv, 0.0)).rgb * w.x + texture(uAlbedo, vec3(uv, 1.0)).rgb * w.y +
                  texture(uAlbedo, vec3(uv, 2.0)).rgb * w.z + texture(uAlbedo, vec3(uv, 3.0)).rgb * w.w;
    vec4 nrh = n0 * w.x + n1 * w.y + n2 * w.z + n3 * w.w;
    vec2 nxy = nrh.rg * 2.0 - 1.0;
    vec3 N = normalize(vec3(nxy.x, -nxy.y, sqrt(max(1.0 - dot(nxy, nxy), 0.05))));
    float rough = nrh.b;
    // wetness: darker, smooth, the normal flattened
    float wet = clamp(s.a + uHdr.w, 0.0, 1.0);
    albedo *= 1.0 - 0.5 * wet;
    rough = mix(rough, 0.05, wet);
    N = normalize(mix(N, vec3(0.0, 0.0, 1.0), wet));
    // the battlefield layer: goo is glossy, scorch is not
    vec4 f = texture(uField, vec2(auv));
    albedo = albedo * (1.0 - f.a) + f.rgb;
    float gloss = f.a * smoothstep(0.03, 0.15, max(f.r, max(f.g, f.b)));
    rough = mix(rough, 0.12, gloss);
    // the edge of the field (the owner, 2026-11-27: the edge could not be seen; the look is Fable's, pack A6's report):
    // survey tape 0.25 m wide from exactly where a hero's body stops (the arena's rectangle less 1 m; World::pushOut),
    // hazard yellow #FFD21E and ink #0A0C14 in 1 m dashes; beyond it the ground falls to 0.5 of its brightness and 0.6 of
    // its saturation over 2 m and stays there; nothing changes inside the line
    highp vec2 q = abs(vWorld.xy) + uArena.xy + 1.0;  // the arena is centred on 0: x0 = -width / 2
    float outside = max(q.x, q.y);
    float beyond = clamp((outside - 0.25) / 2.0, 0.0, 1.0);
    float luma = dot(albedo, vec3(0.2126, 0.7152, 0.0722));
    albedo = mix(vec3(luma), albedo, 1.0 - 0.4 * beyond) * (1.0 - 0.5 * beyond);
    if (outside >= 0.0 && outside < 0.25) {
        highp float along = q.x > q.y ? vWorld.y : vWorld.x;
        albedo = fract(float(along) * 0.5) < 0.5 ? vec3(1.0, 0.644, 0.0129) : vec3(0.003, 0.0037, 0.007);  // linear
        rough = 0.6;
    }
    vec3 c = shade(vWorld, N, albedo, 1.0, rough, 0.0, 0.0, 1.0);
    oColor = sceneOut(fogged(c, vWorld), 1.0);
}
