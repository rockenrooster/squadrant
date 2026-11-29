#pragma once
// Clips on rigid-part skeletons (TECH_SPEC 5.3): sampling and blending in model space, the hero's upper-body aim turn, and
// the bones placed in the world as the renderer's bone texture wants them: a vertex v of bone b is drawn at
// t_b + rotate(q_b, s * v).

#include "content/mesh.h"

namespace sq {

struct Quat {
    float x = 0, y = 0, z = 0, w = 1;
};
Quat qmul(Quat a, Quat b);
V3 qrot(Quat q, V3 v);
Quat qaxis(V3 axis, float angle);  // axis must be unit
Quat qnlerp(Quat a, Quat b, float t);

// Model space, as the .sqa stores it: where each bone's pivot is, and its rotation.
struct Pose {
    int bones = 0;
    V3 pos[kMaxBones];
    Quat q[kMaxBones];
};

struct BoneXf {
    V3 t;
    Quat q;
    float s = 1;
};

void restPose(const MeshView& m, Pose& out);
// `clip` from the set at `seconds` (looping clips wrap, the others hold their last frame), frames lerped.
void sampleClip(const ClipSet& c, int clip, float seconds, Pose& out);
float clipSeconds(const ClipSet& c, int clip);
// A hero's legs clip `phase` cycles in: the clip's time at that point of its cycle.
float phaseSeconds(const ClipSet& c, int clip, float phase);
// The ground a hero's legs clips cover in a cycle, in metres: tools/art/make_actors.py hero() plants the feet for these.
inline constexpr float kStrideRun = 2.2f, kStrideBack = 1.7f, kStrideStep = 1.6f;
void blendPose(const Pose& a, const Pose& b, float t, Pose& out);
// Turns the upper-body bones (flag 1) about the vertical axis through `pivotBone` by `angle` (the aim against the run).
void aimTurn(const MeshView& m, Pose& p, int pivotBone, float angle);
// The bones in the world for an instance at `at`, turned by `yaw` about z, scaled by `s`.
void poseToWorld(const MeshView& m, const Pose& p, V3 at, float yaw, float s, BoneXf* out);
// An attach point in the world: where it is and the frame it turns with (its bone's).
void attachToWorld(const MeshView& m, const Pose& p, int attach, V3 at, float yaw, float s, V3& pos, Quat& q);
// A mesh's bones carried by a parent frame (a weapon in a hand): the mesh's own pose, then the parent's position and turn.
void poseUnder(const MeshView& m, const Pose& p, V3 parentPos, Quat parentQ, float s, BoneXf* out);

}  // namespace sq
