// P0's ground: one quad on z = 0 (TECH_SPEC 5.4 replaces it in P1). uRect: x0, y0, x1, y1 in metres.
uniform highp vec4 uRect;
out highp vec2 vWorld;
void main() {
    vec2 c = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));
    vWorld = mix(uRect.xy, uRect.zw, c);
    gl_Position = uViewProj * vec4(vWorld, 0.0, 1.0);
}
