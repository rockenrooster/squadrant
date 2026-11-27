// Per-frame values shared by every program (TECH_SPEC 5; src/gfx/frame.h mirrors it field for field). Members are highp so
// both stages agree on precision.
layout(std140) uniform Frame {
    highp mat4 uViewProj;
    highp vec4 uCamPos;      // xyz eye (metres), w unused
    highp vec4 uTime;        // x seconds (wrapped to 1000), y tick interpolation alpha, zw unused
    highp vec4 uScreen;      // w, h, 1/w, 1/h of the target drawn into
    highp vec4 uHdr;         // x scene output scale (1, or 1/8 on an 8-bit target), y tier, z reduce flashing, w unused
    highp vec4 uSunDir;      // xyz toward the sun (unit), w its strength
    highp vec4 uSunColor;    // rgb linear, w unused
    highp vec4 uAmbient;     // rgb linear times strength, w unused
    highp vec4 uFog;         // rgb linear, w density per metre
};

#ifdef SQ_FRAG
// The scene's output: HDR linear light, scaled for an 8-bit fallback target.
vec4 sceneOut(vec3 c, float a) { return vec4(c * uHdr.x, a); }
#endif
