// A mesh from the pack (TECH_SPEC 5.3, 9.3): rigid parts, vertex colour, baked occlusion, a material index. P0 draws the
// rest pose with one model matrix a draw; P1 adds the bone texture and instancing.
layout(location = 0) in highp vec3 aPos;
layout(location = 1) in vec3 aNrm;       // i8, normalised
layout(location = 2) in vec4 aColAo;     // rgb sRGB, a occlusion (u8, normalised)
layout(location = 3) in highp float aMat; // material index (u8)
uniform highp mat4 uModel;
out highp vec3 vWorld;
out vec3 vNrm;
out vec4 vColAo;
flat out int vMat;
void main() {
    highp vec4 w = uModel * vec4(aPos, 1.0);
    vWorld = w.xyz;
    vNrm = mat3(uModel) * aNrm;
    vColAo = aColAo;
    vMat = int(aMat + 0.5);
    gl_Position = uViewProj * w;
}
