#pragma once
// Effects (TECH_SPEC 5.7, 6; ART_DIRECTION 6): a pool of particles drawn from the effect atlas, the effect lights they make,
// and the stamps they leave in the battlefield layer. The view owns it; nothing the rules read lives here. No allocation:
// fixed pools sized by the tier (TECH_SPEC 5.9).

#include "content/assets.h"
#include "core/rng.h"
#include "gfx/renderer.h"

namespace sq {

enum class FxKind : u8 { Billboard = 0, Streak = 1, Standing = 2, Flat = 3, Oriented = 4 };

struct FxLook {
    // design/look.json's effect lights: strength (times the sun at `at` metres), range, seconds
    float muzzle = 2, muzzleAt = 1, muzzleRange = 4;
    float heavy = 3, heavyRange = 6;
    float explosion = 8, explosionAt = 3, explosionRange = 12, explosionSeconds = 0.25f;
    float fire = 1.6f, fireAt = 1.5f, fireRange = 5;
    float bolt = 2.2f, boltRange = 5;
    float spark = 0.8f, sparkRange = 2.5f;
    float sun = 1;  // the world's sun strength (lights are measured against it)
    float addGain = 6, tracerGain = 9, boltGain = 14, flashGain = 12;
};

class Fx {
public:
    static constexpr int kMaxParticles = 4096, kMaxLights = 48, kMaxStamps = 256, kMaxDecals = 512;
    // The atlas's sprites (by name) and its size; the tier's particle budget.
    bool init(const FxSprite* sprites, int n, int atlasW, int atlasH, int budget, const FxLook& look);
    void clear();
    void update(float dt, V3 camTarget);

    // Emitters.
    void muzzle(V3 pos, V3 dir, float scale, V3 tint, bool heavy);
    void tracer(V3 from, V3 to, V3 color, float speed);
    void fireStream(V3 origin, V3 dir, float length, float dt);
    void explosion(V3 pos, float radius);
    void sparks(V3 pos, int n, V3 color, float speed);
    void splash(V3 pos, V3 color, float size);
    void bolt(V3 a, V3 b, V3 color, bool lit = true);  // (an arc on a shocked enemy: no light of its own)
    void glow(V3 pos, float size, V3 color, float life, V3 vel = {});  // (a mote: drifting at vel)
    void flame(V3 pos, float size);  // a lick of fire going up (a burning enemy)
    void comet(V3 from, V3 to, float seconds, V3 color, float size);  // a glow and its streak from `from` to `to` (a pod falling)
    void smoke(V3 pos, float size, float life, V3 vel);
    void casing(V3 pos, V3 dir);
    void ring(V3 pos, float radius, V3 color, float life);
    void light(V3 pos, float strengthTimesSun, float at, float range, V3 color, float life);
    void stampGoo(V3 pos, float size, V3 color);
    void stampScorch(V3 pos, float size);
    void weather(int count, V3 color, V3 drift = {}, float size = 0.11f);  // the world's motes (spores, snow, dust) round the camera

    // Each frame's decals (drawn once, not kept): flat on the ground, blended under the particles.
    void decal(const char* sprite, int frame, V3 pos, float size, float rot, V3 color, float alpha, bool additive);
    void standing(const char* sprite, V3 pos, float width, float height, V3 color, float alpha);  // a pillar or a sun shaft
    void spot(const char* sprite, V3 pos, float size, V3 color, float alpha);  // facing the camera (a status pip)
    // A flat decal stretched to `length` along its rotation's +v (a telegraph's line); pos is its centre pivot.
    void decalRect(const char* sprite, V3 pos, float width, float length, float rot, V3 color, float alpha, bool additive);

    // What the renderer takes this frame (after build()).
    void build(const LightIn* fixedLights, int fixedCount);
    const FxInst* alpha() const { return alpha_; }
    int alphaCount() const { return alphaCount_; }
    const FxInst* add() const { return add_; }
    int addCount() const { return addCount_; }
    const FxInst* stamps() const { return stampOut_; }
    int stampCount() const { return stampOutCount_; }
    const LightIn* lights() const { return lightOut_; }
    int lightCount() const { return lightOutCount_; }
    int alive() const { return count_; }
    int sprite(const char* name) const;

private:
    struct Sprite {
        char name[24];
        float u0, v0, du, dv;  // the first frame's corner and one frame's size (uv)
        int cols, frames;
        float fps, px, py;
        bool additive;
    };
    struct Particle {
        V3 pos, vel, dir;
        float size, grow, alpha, age, life, rot, spin, gravity, drag, streak;
        V3 color;
        u8 sprite, kind, frame;  // frame 255: animate over the life
        bool additive, lit, stampOnLand;
    };
    struct TimedLight {
        V3 pos, color;
        float intensity, range, age, life;
    };
    Particle* spawn();
    void emit(FxInst& o, int sprite, int frame, V3 pos, float size, V3 color, float alpha, FxKind kind, V3 dir, float rot, bool lit) const;
    void stamp(int sprite, int frame, V3 pos, float size, float rot, V3 color, float alpha);
    Sprite sprites_[64];
    int spriteCount_ = 0;
    int sFire_ = -1, sSmoke_ = -1, sExplosion_ = -1, sSplash_ = -1, sFlash_ = -1, sGlow_ = -1, sRing_ = -1, sSpark_ = -1, sTracer_ = -1,
        sBolt_ = -1, sGoo_ = -1, sScorch_ = -1, sCasing_ = -1, sSpore_ = -1, sShard_ = -1;
    FxLook look_;
    int budget_ = kMaxParticles;
    Particle parts_[kMaxParticles];
    int count_ = 0;
    TimedLight lights_[kMaxLights];
    int lightCount_ = 0;
    FxInst stampsPending_[kMaxStamps];
    int stampsPendingCount_ = 0;
    FxInst decals_[kMaxDecals];
    int decalCount_ = 0;
    FxInst decalsAdd_[kMaxDecals];
    int decalAddCount_ = 0;
    FxInst alpha_[kMaxParticles + kMaxDecals];
    int alphaCount_ = 0;
    FxInst add_[kMaxParticles + kMaxDecals];
    int addCount_ = 0;
    FxInst stampOut_[kMaxStamps];
    int stampOutCount_ = 0;
    LightIn lightOut_[kMaxLights];
    int lightOutCount_ = 0;
    Rng rng_{77};
    float fireCarry_ = 0;
    V3 camTarget_;
};

}  // namespace sq
