// Stamps into the battlefield layer (TECH_SPEC 5.6): flat quads (fx.vert's iA, iB, iC, iE) drawn straight down onto the
// arena's rectangle.
layout(location = 0) in highp vec4 iA;
layout(location = 1) in vec4 iB;
layout(location = 2) in highp vec4 iC;
layout(location = 4) in highp vec4 iE;
uniform highp vec2 uAtlasSize;
out highp vec2 vUV;
out vec4 vCol;
void main() {
    highp vec2 corner = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));
    highp vec2 frame = (iC.zw - iC.xy) * uAtlasSize;
    highp float aspect = abs(frame.y) / max(abs(frame.x), 1.0);
    highp vec2 local = vec2(corner.x - iE.x, (1.0 - corner.y) - iE.y);
    highp float c = cos(iE.z), s = sin(iE.z);
    highp vec2 xy = vec2(local.x, -local.y * aspect) * iA.w;
    highp vec2 w = iA.xy + vec2(c * xy.x - s * xy.y, s * xy.x + c * xy.y);
    highp vec2 a = (w - uArena.xy) * uArena.zw;  // 0..1 over the arena
    vUV = mix(iC.xy, iC.zw, vec2(corner.x, 1.0 - corner.y));
    vCol = iB;
    gl_Position = vec4(a * 2.0 - 1.0, 0.0, 1.0);
}
