#pragma once
// The game (TECH_SPEC 11). P1: the content pack, The Clearing (its ground set, splat map, gobo and props), the actors of
// pack A1 posed by their clips, the effects, the look of design/look.json; three ways to run it: `play` (the player's hero
// on the sticks among the cast), the picture `concept` (the target picture's moment, ART_DIRECTION 3) and `bench_horde`
// (PLAN 5's graded scene, scripted: no rules until P2). App drives it.

#include "audio/mixer.h"
#include "content/assets.h"
#include "content/mesh.h"
#include "content/pack.h"
#include "core/args.h"
#include "core/rng.h"
#include "game/fx.h"
#include "game/hud.h"
#include "game/input.h"
#include "game/scene.h"
#include "game/ui.h"
#include "gfx/renderer.h"

namespace sq {

struct GameEnv {
    int frameW = 0, frameH = 0;
    float dpScale = 1;
    SafeArea safe;
    bool android = false;
    float refreshHz = 60;
};

class Game {
public:
    ~Game();
    bool init(const Args& args, const GameEnv& env);
    void setAudio(bool open, float latencySeconds);
    bool initGraphics();
    void destroyGraphics();
    void resize(const GameEnv& env);

    void pointer(const PointerEvent& e);
    void key(Key k, bool down);
    void background() {}
    void foreground() {}

    void advance(double frameSeconds, bool fixedStep);
    void update(float dt, float alpha);
    void frameShown(float intervalSeconds);
    void render(unsigned fbo, int w, int h);

    bool quitRequested() const { return quit_; }
    int exitCode() const { return exitCode_; }
    float lastTickSeconds() const { return 0.0f; }
    int drawCalls() const { return renderer_.lastDrawCalls(); }
    int instances() const { return skinCount_; }
    int particles() const { return fx_.alive(); }
    int lights() const { return fx_.lightCount(); }
    audio::Mixer& mixer() { return mixer_; }
    int lintProblems() const { return 0; }
    bool lintRan() const { return false; }
    int hapticsSent() const { return 0; }
    int hapticPeakPerSecond() const { return 0; }

private:
    struct Stick {
        i64 id = 0;
        bool on = false;
        V2 base, knob;  // frame pixels
    };
    enum class Mode { Play, Concept, Horde };
    bool loadPack();
    void readLook();
    void setupScene();
    template <class Prop>
    void conceptFlora(Prop&& prop);
    void scriptConcept(float dt);
    void scriptHorde(float dt);
    void scriptPlay(float dt);
    void heroFire(Actor& a, float dt, bool firing);
    void spawnEnemy(float radius);
    void killNear(V3 at, float radius, int limit);
    void camera(V3& eye, V3& target, M4& view, M4& proj) const;
    M4 shadowFit(V3 eye, V3 target) const;
    void drawHud();

    Args args_;
    GameEnv env_;
    Layout layout_;
    bool quit_ = false;
    int exitCode_ = 0;
    bool graphicsReady_ = false;
    Mode mode_ = Mode::Play;
    int tier_ = 2;

    // The content pack.
    u8* packData_ = nullptr;
    Pack pack_;
    PackEntry font_;
    ArenaView arena_;
    FxSprite sprites_[64];
    int spriteCount_ = 0;
    static constexpr int kMaxMeshes = 48;
    char meshName_[kMaxMeshes][40] = {};
    MeshView mesh_[kMaxMeshes];
    ClipSet clips_[kMaxMeshes];
    bool hasClips_[kMaxMeshes] = {};
    int meshCount_ = 0;
    LightIn fixedLights_[24];
    int fixedLightCount_ = 0;

    // The look (design/look.json through the tuning table), read once.
    float pitch_ = 1.0f, fovX_ = 0.85f, distance_ = 27.5f, lookAhead_ = 2.5f, targetZ_ = 0.4f;
    V3 sunTo_, sunColor_, ambient_, fogColor_, seat_[4], faction_;
    float sunStrength_ = 1, fogDensity_ = 0, goboStrength_ = 0, goboTile_ = 24, rim_ = 0.35f;
    V2 goboDrift_;
    CompositeParams grade_;
    FxLook fxLook_;
    float runSpeed_ = 6, accelSeconds_ = 0.08f, stickRadiusDp_ = 56, deadZone_ = 0.12f;

    // The scene.
    Scene scene_;
    Fx fx_;
    Rng rng_{2026};
    V2 heroVel_;
    bool keys_[4] = {};  // up, down, left, right
    Stick move_, aim_;
    float time_ = 0;
    float frameMs_ = 16.7f;
    bool debugReadout_ = true;
    int frame_ = 0;
    float boomCd_ = 0, sweepCd_ = 0, boltCd_ = 0;
    V3 shake_;
    float shakeAmt_ = 0;
    float shock_[4][4] = {};

    Renderer renderer_;
    audio::Mixer mixer_;
    static constexpr int kMaxSkins = Renderer::kBoneRows;
    SkinDraw skins_[kMaxSkins];
    int skinCount_ = 0, boneRows_ = 0;
    CapsuleList hudLines_;
    GlowList hudGlows_;
    UiBatch ui_;
};

}  // namespace sq
