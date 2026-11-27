// The shadow pass (TECH_SPEC 5.2 pass 1) for one-bone meshes: depth only, from the sun.
layout(location = 0) in highp vec3 aPos;
layout(location = 5) in highp vec4 iPosScale;
layout(location = 6) in highp vec4 iQuat;
uniform highp mat4 uLightVP;
highp vec3 qrot(highp vec4 q, highp vec3 v) {
    highp vec3 t = 2.0 * cross(q.xyz, v);
    return v + q.w * t + cross(q.xyz, t);
}
void main() { gl_Position = uLightVP * vec4(iPosScale.xyz + qrot(iQuat, aPos * iPosScale.w), 1.0); }
