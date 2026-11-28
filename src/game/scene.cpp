#include "game/scene.h"

#include <cmath>
#include <cstdio>
#include <cstring>

namespace sq {

int Scene::addMesh(const char* name, const MeshView& m, const ClipSet* clips, int gpu) {
    if (meshCount_ >= kMaxMeshes) return -1;
    SceneMesh& s = meshes_[meshCount_];
    s = SceneMesh{};
    std::snprintf(s.name, sizeof s.name, "%s", name);
    s.mesh = m;
    s.gpu = gpu;
    if (clips) {
        s.clips = *clips;
        s.hasClips = true;
        s.clipIdle = clips->find("idle");
        s.clipRun = clips->find("run");
        s.clipAttack = clips->find("attack");
        s.clipWindup = clips->find("windup");
        s.clipSpecial = clips->find("special");
        s.clipBack = clips->find("back");
        s.clipStrafeL = clips->find("strafe_l");
        s.clipStrafeR = clips->find("strafe_r");
    }
    for (int b = 0; b < m.bones; ++b)
        if (!std::strncmp(m.bone[b].name, "torso", 16)) s.torso = b;
    s.grip = m.findAttach("grip");
    s.muzzle = m.findAttach("muzzle");
    s.eject = m.findAttach("eject");
    return meshCount_++;
}

int Scene::meshIndex(const char* name) const {
    for (int i = 0; i < meshCount_; ++i)
        if (!std::strcmp(meshes_[i].name, name)) return i;
    return -1;
}

Actor* Scene::add(const char* mesh, V3 pos, float yaw, float scale) {
    const int m = meshIndex(mesh);
    if (m < 0 || count_ >= kMaxActors) return nullptr;
    Actor& a = actors_[count_];
    a = Actor{};
    a.mesh = m;
    a.pos = pos;
    a.yaw = a.aim = yaw;
    a.scale = scale;
    a.clipTime = rng_.range(0, 3);
    parts_[count_].set = false;
    ++count_;
    return &a;
}

void Scene::remove(int i) {
    if (i < 0 || i >= count_) return;
    actors_[i] = actors_[count_ - 1];
    parts_[i] = parts_[count_ - 1];
    --count_;
}

void Scene::kill(Actor& a, V3 push) {
    if (!a.alive) return;
    a.alive = false;
    a.dead = 0;
    a.tag = -1;
    a.push = push;
}

void Scene::pose(const Actor& a, Pose& p) const {
    const SceneMesh& s = meshes_[a.mesh];
    if (!s.hasClips) {
        restPose(s.mesh, p);
        return;
    }
    // The base: a hero's legs clip (the view picks run, back, strafe or idle, faded over 0.15 s, both at the same point of
    // the cycle), else idle and run by speed, the run's pace set by the stride.
    if (a.loco >= 0) {
        float whole = 0;
        const float frac = a.phase - std::modf(a.phase, &whole);
        sampleClip(s.clips, a.loco, frac * clipSeconds(s.clips, a.loco), p);
        if (a.locoPrev >= 0 && a.locoFade < 1) {
            Pose from;
            sampleClip(s.clips, a.locoPrev, frac * clipSeconds(s.clips, a.locoPrev), from);
            blendPose(from, p, smoothstep(0.0f, 1.0f, a.locoFade), p);
        }
    } else {
        const int base = a.speed > 0.3f && s.clipRun >= 0 ? s.clipRun : (s.clipIdle >= 0 ? s.clipIdle : 0);
        sampleClip(s.clips, base, a.clipTime, p);
    }
    if (a.act >= 0 && a.actTime >= 0) {
        Pose over;
        sampleClip(s.clips, a.act, a.actTime, over);
        const float len = clipSeconds(s.clips, a.act);
        const float w = smoothstep(0.0f, 0.06f, a.actTime) * (1.0f - smoothstep(len - 0.08f, len, a.actTime));
        blendPose(p, over, w, p);
    }
    if (a.seat >= 0 && s.torso >= 0) {
        float d = a.aim - a.yaw;
        while (d > kPi) d -= 2 * kPi;
        while (d < -kPi) d += 2 * kPi;
        aimTurn(s.mesh, p, s.torso, clampv(d, -1.3f, 1.3f));  // the hips twist at most ~75 degrees (the legs follow)
    }
}

void Scene::update(float dt) {
    for (int i = 0; i < count_;) {
        Actor& a = actors_[i];
        const SceneMesh& s = meshes_[a.mesh];
        a.flash = maxv(0.0f, a.flash - dt * 30.0f);
        a.flashWait = maxv(0.0f, a.flashWait - dt);
        if (a.alive) {
            const float pace = a.speed > 0.3f && s.clipRun >= 0 ? a.speed / maxv(a.stride, 0.1f) * clipSeconds(s.clips, s.clipRun) : 1.0f;
            a.clipTime += dt * pace;
            if (a.loco >= 0) {  // cycles a second: the stride's at a run, the clip's own standing
                a.phase += dt * (a.speed > 0.3f ? a.speed / maxv(a.stride, 0.1f) : 1.0f / maxv(clipSeconds(s.clips, a.loco), 0.1f));
                if (a.phase > 1000.0f) a.phase -= 1000.0f;
                a.locoFade = minv(1.0f, a.locoFade + dt / 0.15f);
            }
            if (a.actTime >= 0) {
                a.actTime += dt;
                if (a.act < 0 || a.actTime > clipSeconds(s.clips, a.act)) a.actTime = -1, a.act = -1;
            }
            ++i;
            continue;
        }
        // Death: the parts fly with the push, bounce once and sink (TECH_SPEC 5.3).
        Parts& pt = parts_[i];
        if (!pt.set) {
            Pose p;
            pose(a, p);
            poseToWorld(s.mesh, p, a.pos, a.yaw, a.scale, pt.xf);
            for (int b = 0; b < s.mesh.bones; ++b) {
                pt.vel[b] = a.push * rng_.range(0.6f, 1.3f) + V3{rng_.range(-1.5f, 1.5f), rng_.range(-1.5f, 1.5f), rng_.range(2.0f, 5.0f)};
                pt.spin[b] = V3{rng_.range(-1, 1), rng_.range(-1, 1), rng_.range(-1, 1)} * rng_.range(4.0f, 12.0f);
            }
            pt.set = true;
        }
        a.dead += dt;
        for (int b = 0; b < s.mesh.bones; ++b) {
            BoneXf& x = pt.xf[b];
            if (a.dead < 2.5f) {
                pt.vel[b].z -= 14.0f * dt;
                x.t = x.t + pt.vel[b] * dt;
                if (x.t.z < 0.08f && pt.vel[b].z < 0) {
                    x.t.z = 0.08f;
                    pt.vel[b] = V3{pt.vel[b].x * 0.35f, pt.vel[b].y * 0.35f, -pt.vel[b].z * 0.25f};
                    pt.spin[b] = pt.spin[b] * 0.3f;
                }
                const float w = length(pt.spin[b]);
                if (w > 1e-3f) x.q = qmul(qaxis(pt.spin[b] * (1.0f / w), w * dt), x.q);
            } else {
                x.t.z -= 0.35f * dt;  // sinking
            }
        }
        if (a.dead > 3.6f) {  // gone: the last actor takes its place
            actors_[i] = actors_[count_ - 1];
            parts_[i] = parts_[count_ - 1];
            --count_;
            continue;
        }
        ++i;
    }
}

bool Scene::gripFrame(const Actor& a, V3& pos, Quat& q) const {
    const SceneMesh& s = meshes_[a.mesh];
    if (s.grip < 0) return false;
    Pose p;
    pose(a, p);
    attachToWorld(s.mesh, p, s.grip, a.pos, a.yaw, a.scale, pos, q);
    // The grip is on the torso: the hand's frame turns with the aim (the aim turn already applied), not with the bone's tilt.
    q = qaxis({0, 0, 1}, a.aim);
    return true;
}

bool Scene::muzzle(const Actor& a, V3& pos, V3& dir) const {
    if (a.weapon < 0) return false;
    V3 gp;
    Quat gq;
    if (!gripFrame(a, gp, gq)) return false;
    const SceneMesh& w = meshes_[a.weapon];
    if (w.muzzle < 0) return false;
    SqmAttach m;
    std::memcpy(&m, reinterpret_cast<const u8*>(w.mesh.attach) + 44 * w.muzzle, sizeof m);
    pos = gp + qrot(gq, V3{m.pos[0], m.pos[1], m.pos[2]} * a.scale);
    dir = qrot(gq, V3{m.dir[0], m.dir[1], m.dir[2]});
    return true;
}

bool Scene::ejectPort(const Actor& a, V3& pos, V3& dir) const {
    if (a.weapon < 0) return false;
    V3 gp;
    Quat gq;
    if (!gripFrame(a, gp, gq)) return false;
    const SceneMesh& w = meshes_[a.weapon];
    if (w.eject < 0) return false;
    SqmAttach m;
    std::memcpy(&m, reinterpret_cast<const u8*>(w.mesh.attach) + 44 * w.eject, sizeof m);
    pos = gp + qrot(gq, V3{m.pos[0], m.pos[1], m.pos[2]} * a.scale);
    dir = qrot(gq, V3{m.dir[0], m.dir[1], m.dir[2]});
    return true;
}

int Scene::build(Renderer& r, SkinDraw* out, int cap, V3 eye, const V3* seatColor, int& rows) {
    int n = 0;
    rows = 0;
    BoneXf xf[kMaxBones];
    auto put = [&](const SceneMesh& s, const BoneXf* bones, V3 at, V3 tint, float flash) {
        if (n >= cap || rows >= Renderer::kBoneRows) return;
        BoneXfGpu* row = r.boneRow(rows);
        for (int b = 0; b < s.mesh.bones; ++b) {
            row[b] = {{bones[b].t.x, bones[b].t.y, bones[b].t.z, bones[b].s}, {bones[b].q.x, bones[b].q.y, bones[b].q.z, bones[b].q.w}};
        }
        const V3 d = at - eye;
        const float far = s.mesh.lods > 1 && dot(d, d) > 18.0f * 18.0f + viewDist_ * viewDist_ ? 1.0f : 0.0f;  // beyond 18 m past the view
        out[n++] = {s.gpu, int(far), rows, tint, flash};
        ++rows;
    };
    for (int i = 0; i < count_; ++i) {
        const Actor& a = actors_[i];
        const SceneMesh& s = meshes_[a.mesh];
        const V3 tint = a.seat >= 0 ? seatColor[a.seat] : V3{1, 1, 1};
        if (!a.alive) {
            if (parts_[i].set) put(s, parts_[i].xf, a.pos, tint, 0);
            continue;
        }
        Pose p;
        pose(a, p);
        const V3 at = a.pos + V3{0, 0, a.z};
        // the root turns with the legs (yaw); pose() turns the torso the rest of the way to the aim
        poseToWorld(s.mesh, p, at, a.yaw, a.scale, xf);
        put(s, xf, at, tint, a.flash);
        if (a.weapon >= 0 && s.grip >= 0) {
            const SceneMesh& w = meshes_[a.weapon];
            V3 gp;
            Quat gq;
            attachToWorld(s.mesh, p, s.grip, at, a.yaw, a.scale, gp, gq);
            gq = qaxis({0, 0, 1}, a.aim);
            Pose wp;
            restPose(w.mesh, wp);
            if (w.mesh.bones > 1) wp.q[1] = qaxis({1, 0, 0}, a.spin);  // the Accountant's barrels
            poseUnder(w.mesh, wp, gp, gq, a.scale, xf);
            put(w, xf, a.pos, tint, a.flash);
        }
    }
    return n;
}

}  // namespace sq
