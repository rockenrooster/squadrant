#pragma once
// The view's actors (TECH_SPEC 5.3, 6): meshes with clips, the hero's aim turn, a weapon in each hero's hand, and deaths in
// which the parts fly apart with the last hit's push. P1 drives them by script (the picture `concept`, `bench_horde`) and the
// player's hero by the sticks; from P2 the simulation's events drive them.

#include "game/anim.h"
#include "game/fx.h"

namespace sq {

struct SceneMesh {
    char name[32];
    MeshView mesh;
    ClipSet clips;
    bool hasClips = false;
    int gpu = -1;  // the renderer's id
    int clipIdle = -1, clipRun = -1, clipAttack = -1, clipWindup = -1, clipSpecial = -1, torso = -1, grip = -1, muzzle = -1, eject = -1;
    int clipBack = -1, clipStrafeL = -1, clipStrafeR = -1;  // the hero's backpedal and side steps
};

struct Actor {
    int mesh = -1;
    V3 pos;
    float yaw = 0, aim = 0, scale = 1;
    int seat = -1;         // 0..3 a hero's seat; -1 fauna
    int weapon = -1;       // the mesh in hand
    float speed = 0;       // m/s: picks the run clip over idle and its pace
    float clipTime = 0, actTime = -1;  // seconds into the base clip; into the attack or windup (-1 none)
    int act = -1;          // the clip played over the base (attack, windup, special)
    float flash = 0;
    float flashWait = 0;  // a hit's flash waits this long after the last (a boss under the Accountant stayed white)
    bool alive = true;
    float dead = -1;       // seconds since death
    V3 push;               // the killing hit's push
    float stride = 1;      // the run clip's metres a cycle (so feet keep pace)
    V3 target;             // a scripted walk's goal
    float life = 1e9f;     // scripted: seconds until it dies
    float fireCd = 0;      // scripted: seconds to the next shot
    float spin = 0;        // the Accountant's barrels
    int tag = -1;          // the simulation's thing it shows (kind * 1024 + index); -1 none
    float z = 0;           // height above the ground (a leap)
    int lastState = -1;    // the simulation state last seen (clips start on a change)
    // a hero's legs (the view picks them): the base clip (run, back, strafe or idle; -1: idle and run by speed), the one
    // it fades from, the fade, the cycle's phase shared by both, the sector it is in and the legs' facing
    int loco = -1, locoPrev = -1, sector = 0;
    float locoFade = 1, phase = 0, legYaw = 0;
    float eggPhase = 0;  // an Egg Cluster's beat (the view)
};

class Scene {
public:
    static constexpr int kMaxActors = 400, kMaxMeshes = 384;  // (game.h kMaxMeshes)
    void reset() { count_ = 0; }
    void clearMeshes() { meshCount_ = count_ = 0; }
    int addMesh(const char* name, const MeshView& m, const ClipSet* clips, int gpu);
    int meshIndex(const char* name) const;
    const SceneMesh& meshAt(int i) const { return meshes_[i]; }
    Actor* add(const char* mesh, V3 pos, float yaw, float scale = 1);
    int count() const { return count_; }
    Actor& actor(int i) { return actors_[i]; }
    const Actor& actorAt(int i) const { return actors_[i]; }
    void kill(Actor& a, V3 push);
    void remove(int i);    // gone at once (a pickup taken): the last actor takes its place
    void update(float dt);
    // Poses everything into the renderer's bone rows and the draw list; the camera's position picks LODs. Returns draws.
    int build(Renderer& r, SkinDraw* out, int cap, V3 eye, const V3* seatColor, int& rowsUsed);
    void setViewDistance(float metres) { viewDist_ = metres; }  // the camera's, for the far LOD
    // Where a hero's weapon's muzzle is, and the way it points (after build or update).
    bool muzzle(const Actor& a, V3& pos, V3& dir) const;
    bool ejectPort(const Actor& a, V3& pos, V3& dir) const;

private:
    void pose(const Actor& a, Pose& p) const;
    bool gripFrame(const Actor& a, V3& pos, Quat& q) const;
    SceneMesh meshes_[kMaxMeshes];
    int meshCount_ = 0;
    Actor actors_[kMaxActors];
    int count_ = 0;
    // A dying actor's parts: each bone's world frame, flying.
    struct Parts {
        BoneXf xf[kMaxBones];
        V3 vel[kMaxBones], spin[kMaxBones];
        bool set = false;
    };
    Parts parts_[kMaxActors];
    Rng rng_{91};
    float viewDist_ = 27.5f;
};

}  // namespace sq
