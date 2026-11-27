// Effects (TECH_SPEC 5.7; ART_DIRECTION 6): instanced quads from the effect atlas.
//   iA: position xyz (metres), size (width, metres)
//   iB: colour rgb (linear), alpha
//   iC: the frame's rectangle in the atlas u0, v0, u1, v1
//   iD: xyz by kind, w kind + 8 * lit
//   iE: pivot x, y (fraction of the frame), rotation (radians), unused
// Kinds: 0 a billboard; 1 a streak from the head (the position) back along iD.xyz; 2 standing (from the position up iD.z);
// 3 flat on the ground; 4 a billboard turned so its +u runs along iD.xyz on screen (a muzzle flash).
layout(location = 0) in highp vec4 iA;
layout(location = 1) in vec4 iB;
layout(location = 2) in highp vec4 iC;
layout(location = 3) in highp vec4 iD;
layout(location = 4) in highp vec4 iE;
uniform highp vec2 uAtlasSize;
out highp vec2 vUV;
out vec4 vCol;
flat out int vLit;
out highp vec3 vWorld;
void main() {
    highp vec2 corner = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));  // 0..1, v up
    highp vec2 frame = (iC.zw - iC.xy) * uAtlasSize;
    highp float aspect = abs(frame.y) / max(abs(frame.x), 1.0);
    int kind = int(mod(iD.w, 8.0) + 0.5);
    vLit = int(iD.w / 8.0);
    highp vec3 P = iA.xyz;
    highp vec3 world;
    highp vec2 local = vec2(corner.x - iE.x, (1.0 - corner.y) - iE.y);  // pivot space, v down like the image
    highp vec3 toCam = normalize(uCamPos.xyz - P);
    if (kind == 1) {
        highp vec3 axis = iD.xyz;
        highp vec3 side = normalize(cross(axis, toCam) + vec3(1e-5)) * iA.w;
        world = P + axis * local.x + side * local.y;
    } else if (kind == 2) {
        highp vec3 side = normalize(cross(vec3(0.0, 0.0, 1.0), toCam) + vec3(1e-5)) * iA.w;
        world = P + side * local.x + vec3(0.0, 0.0, iD.z) * (corner.y);
    } else if (kind == 3) {
        highp float c = cos(iE.z), s = sin(iE.z);
        highp vec2 xy = vec2(local.x, -local.y * (iE.w > 0.0 ? iE.w : aspect)) * iA.w;  // iE.w: a stretched decal's length / width
        world = P + vec3(c * xy.x - s * xy.y, s * xy.x + c * xy.y, 0.0);
    } else {
        highp vec3 right = uCamRight.xyz, up = uCamUp.xyz;
        if (kind == 4) {
            highp vec3 fwd = cross(up, right);
            highp vec3 d = iD.xyz - fwd * dot(iD.xyz, fwd);
            right = normalize(d + vec3(1e-5));
            up = cross(right, fwd) * -1.0;
        } else if (iE.z != 0.0) {
            highp float c = cos(iE.z), s = sin(iE.z);
            highp vec3 r2 = right * c + up * s;
            up = up * c - right * s;
            right = r2;
        }
        world = P + right * (local.x * iA.w) - up * (local.y * iA.w * aspect);
    }
    vUV = mix(iC.xy, iC.zw, vec2(corner.x, 1.0 - corner.y));
    vCol = iB;
    vWorld = world;
    gl_Position = uViewProj * vec4(world, 1.0);
}
