// A one-bone mesh placed by an instance (props, pickups; TECH_SPEC 5.3): position and scale, a rotation, a tint.
layout(location = 0) in highp vec3 aPos;
layout(location = 1) in vec3 aNrm;
layout(location = 2) in vec4 aColAo;
layout(location = 3) in highp float aMat;
layout(location = 5) in highp vec4 iPosScale;  // xyz, scale
layout(location = 6) in highp vec4 iQuat;      // the instance's rotation
layout(location = 7) in vec4 iTint;            // rgb the seat's colour (seat materials), a flash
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
    vWorld = iPosScale.xyz + qrot(iQuat, aPos * iPosScale.w);
    vNrm = vec3(qrot(iQuat, aNrm));
    vColAo = aColAo;
    vTint = iTint;
    vMat = int(aMat + 0.5);
    gl_Position = uViewProj * vec4(vWorld, 1.0);
}
