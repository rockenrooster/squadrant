// Per-frame values shared by every program (TECH_SPEC 5; src/gfx/frame.h mirrors it field for field). Members are highp so
// both stages agree on precision.
layout(std140) uniform Frame {
    highp mat4 uViewProj;
    highp mat4 uShadowMat;   // world -> shadow map (xy uv, z depth), already in [0, 1]
    highp vec4 uCamPos;      // xyz eye (metres), w the see-through's focus x (the local hero's chest; mesh.frag)
    highp vec4 uCamRight;    // xyz the camera's right in the world; w the focus y
    highp vec4 uCamUp;       // xyz the camera's up in the world; w the focus z (below -50: no see-through)
    highp vec4 uTime;        // x seconds (wrapped to 1000), y tick interpolation alpha, zw unused
    highp vec4 uScreen;      // w, h, 1/w, 1/h of the target drawn into
    highp vec4 uHdr;         // x scene output scale (1, or 1/8 on an 8-bit target), y tier (0 low, 1 medium, 2 high), z reduce flashing, w the ground's added wetness (a contract's rain)
    highp vec4 uSunDir;      // xyz toward the sun (unit), w its strength
    highp vec4 uSunColor;    // rgb linear, w shadow map texel size
    highp vec4 uAmbient;     // rgb linear times strength, w rim strength
    highp vec4 uFog;         // rgb linear, w density per metre
    highp vec4 uGobo;        // xy drift (metres), z 1 / tile metres, w strength (0: none)
    highp vec4 uArena;       // x0, y0, 1 / width, 1 / height: the arena's rectangle (the splat map, the battlefield layer)
    highp vec4 uTiles;       // x tiles across, y tiles down, z 1 / tile width px, w 1 / tile height px (the light bins)
};

#ifdef SQ_FRAG
// The scene's output: HDR linear light, scaled for an 8-bit fallback target.
vec4 sceneOut(vec3 c, float a) { return vec4(c * uHdr.x, a); }
#endif
