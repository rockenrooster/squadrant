// The ground (TECH_SPEC 5.4): one quad the size of the arena and its apron, on z = 0. uRect: x0, y0, x1, y1 in metres.
uniform highp vec4 uRect;
out highp vec3 vWorld;
void main() {
    vec2 c = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));
    vWorld = vec3(mix(uRect.xy, uRect.zw, c), 0.0);
    gl_Position = uViewProj * vec4(vWorld, 1.0);
}
