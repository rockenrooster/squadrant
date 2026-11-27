// The shadow pass (TECH_SPEC 5.2 pass 1) for posed meshes: depth only, from the sun.
layout(location = 0) in highp vec3 aPos;
layout(location = 4) in highp float aBone;
layout(location = 5) in highp vec4 iRow;
uniform highp sampler2D uBones;
uniform highp mat4 uLightVP;
highp vec3 qrot(highp vec4 q, highp vec3 v) {
    highp vec3 t = 2.0 * cross(q.xyz, v);
    return v + q.w * t + cross(q.xyz, t);
}
void main() {
    ivec2 at = ivec2(int(aBone + 0.5) * 2, int(iRow.x + 0.5));
    highp vec4 ts = texelFetch(uBones, at, 0);
    highp vec4 q = texelFetch(uBones, at + ivec2(1, 0), 0);
    gl_Position = uLightVP * vec4(ts.xyz + qrot(q, aPos * ts.w), 1.0);
}
