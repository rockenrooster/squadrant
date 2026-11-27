// A rigid-part mesh posed by the bone texture (TECH_SPEC 5.3): two RGBA32F texels a bone on the instance's row, the bone's
// world translation and scale, then its rotation; a vertex is drawn at t + rotate(q, s * v).
layout(location = 0) in highp vec3 aPos;
layout(location = 1) in vec3 aNrm;
layout(location = 2) in vec4 aColAo;
layout(location = 3) in highp float aMat;
layout(location = 4) in highp float aBone;
layout(location = 5) in highp vec4 iRow;  // x the row, y glow pulse, zw unused
layout(location = 7) in vec4 iTint;       // rgb the seat's colour, a hit flash
uniform highp sampler2D uBones;
out highp vec3 vWorld;
out vec3 vNrm;
out vec4 vColAo;
out vec4 vTint;
flat out int vMat;
highp vec3 qrot(highp vec4 q, highp vec3 v) {
    highp vec3 t = 2.0 * cross(q.xyz, v);
    return v + q.w * t + cross(q.xyz, t);
}
void main() {
    ivec2 at = ivec2(int(aBone + 0.5) * 2, int(iRow.x + 0.5));
    highp vec4 ts = texelFetch(uBones, at, 0);
    highp vec4 q = texelFetch(uBones, at + ivec2(1, 0), 0);
    vWorld = ts.xyz + qrot(q, aPos * ts.w);
    vNrm = vec3(qrot(q, aNrm));
    vColAo = aColAo;
    vTint = iTint;
    vMat = int(aMat + 0.5);
    gl_Position = uViewProj * vec4(vWorld, 1.0);
}
