#include "game/anim.h"

#include <cmath>
#include <cstring>

namespace sq {

Quat qmul(Quat a, Quat b) {
    return {a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
            a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w, a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z};
}

V3 qrot(Quat q, V3 v) {
    const V3 u{q.x, q.y, q.z};
    const V3 t = cross(u, v) * 2.0f;
    return v + t * q.w + cross(u, t);
}

Quat qaxis(V3 a, float angle) {
    const float s = std::sin(angle * 0.5f);
    return {a.x * s, a.y * s, a.z * s, std::cos(angle * 0.5f)};
}

Quat qnlerp(Quat a, Quat b, float t) {
    const float d = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;
    const float k = d < 0 ? -1.0f : 1.0f;
    Quat r{a.x + (b.x * k - a.x) * t, a.y + (b.y * k - a.y) * t, a.z + (b.z * k - a.z) * t, a.w + (b.w * k - a.w) * t};
    const float l = std::sqrt(r.x * r.x + r.y * r.y + r.z * r.z + r.w * r.w);
    const float inv = l > 0 ? 1.0f / l : 1.0f;
    return {r.x * inv, r.y * inv, r.z * inv, r.w * inv};
}

void restPose(const MeshView& m, Pose& out) {
    out.bones = m.bones;
    for (int b = 0; b < m.bones; ++b) {
        const SqmBone& bn = m.bone[b];
        out.pos[b] = {bn.pivot[0], bn.pivot[1], bn.pivot[2]};
        out.q[b] = Quat{};
    }
}

float clipSeconds(const ClipSet& c, int clip) {
    if (clip < 0 || clip >= c.clips) return 0;
    const SqaClip k = c.readClip(clip);
    return float(k.frames) / float(k.fps);
}

float phaseSeconds(const ClipSet& c, int clip, float phase) {
    float whole = 0;
    return std::modf(phase, &whole) * clipSeconds(c, clip);
}

namespace {
void readFrame(const ClipSet& c, u32 frame, int b, V3& pos, Quat& q) {
    const u8* p = c.frames + (u64(frame) * u64(c.bones) + u64(b)) * 20;
    float f[3];
    i16 s[4];
    std::memcpy(f, p, sizeof f);
    std::memcpy(s, p + 12, sizeof s);
    pos = {f[0], f[1], f[2]};
    q = {float(s[0]) / 32767.0f, float(s[1]) / 32767.0f, float(s[2]) / 32767.0f, float(s[3]) / 32767.0f};
}
}  // namespace

void sampleClip(const ClipSet& c, int clip, float seconds, Pose& out) {
    out.bones = c.bones;
    if (clip < 0 || clip >= c.clips) clip = 0;
    const SqaClip k = c.readClip(clip);
    const bool loops = k.flags & 1;
    float f = seconds * float(k.fps);
    int f0, f1;
    float t;
    if (loops) {
        f = std::fmod(f, float(k.frames));
        if (f < 0) f += float(k.frames);
        f0 = int(f);
        f1 = (f0 + 1) % k.frames;
        t = f - float(f0);
    } else {
        f = clampv(f, 0.0f, float(k.frames - 1));
        f0 = int(f);
        f1 = minv(f0 + 1, int(k.frames) - 1);
        t = f - float(f0);
    }
    for (int b = 0; b < c.bones; ++b) {
        V3 p0, p1;
        Quat q0, q1;
        readFrame(c, k.first + u32(f0), b, p0, q0);
        readFrame(c, k.first + u32(f1), b, p1, q1);
        out.pos[b] = lerp(p0, p1, t);
        out.q[b] = qnlerp(q0, q1, t);
    }
}

void blendPose(const Pose& a, const Pose& b, float t, Pose& out) {
    out.bones = a.bones;
    for (int i = 0; i < a.bones; ++i) {
        out.pos[i] = lerp(a.pos[i], b.pos[i], t);
        out.q[i] = qnlerp(a.q[i], b.q[i], t);
    }
}

void aimTurn(const MeshView& m, Pose& p, int pivotBone, float angle) {
    if (pivotBone < 0 || pivotBone >= p.bones || angle == 0) return;
    const Quat r = qaxis({0, 0, 1}, angle);
    const V3 c = p.pos[pivotBone];
    for (int b = 0; b < m.bones; ++b) {
        if (!(m.bone[b].flags & 1)) continue;
        p.pos[b] = c + qrot(r, p.pos[b] - c);
        p.q[b] = qmul(r, p.q[b]);
    }
}

void poseUnder(const MeshView& m, const Pose& p, V3 at, Quat parent, float s, BoneXf* out) {
    for (int b = 0; b < m.bones; ++b) {
        const SqmBone& bn = m.bone[b];
        const V3 pivot{bn.pivot[0], bn.pivot[1], bn.pivot[2]};
        // v -> at + parent * s * (pos_b + q_b * (v - pivot_b))  =  t + q * (s v)
        const V3 local = p.pos[b] - qrot(p.q[b], pivot);
        out[b].t = at + qrot(parent, local * s);
        out[b].q = qmul(parent, p.q[b]);
        out[b].s = s;
    }
}

void poseToWorld(const MeshView& m, const Pose& p, V3 at, float yaw, float s, BoneXf* out) {
    poseUnder(m, p, at, qaxis({0, 0, 1}, yaw), s, out);
}

void attachToWorld(const MeshView& m, const Pose& p, int attach, V3 at, float yaw, float s, V3& pos, Quat& q) {
    SqmAttach a;
    std::memcpy(&a, reinterpret_cast<const u8*>(m.attach) + 44 * attach, sizeof a);
    const SqmBone& bn = m.bone[a.bone];
    const V3 pivot{bn.pivot[0], bn.pivot[1], bn.pivot[2]};
    const V3 model = p.pos[a.bone] + qrot(p.q[a.bone], V3{a.pos[0], a.pos[1], a.pos[2]} - pivot);
    const Quat yq = qaxis({0, 0, 1}, yaw);
    pos = at + qrot(yq, model * s);
    q = qmul(yq, p.q[a.bone]);
}

}  // namespace sq
