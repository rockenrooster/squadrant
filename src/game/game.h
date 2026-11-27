#pragma once
// The game (TECH_SPEC 11). P0: the content pack, the debug arena (a metre grid, the heroes and the Skitterkind of pack A1 in
// their rest pose, the camera of GAME_DESIGN 2) and a hero moved by the left stick or WASD and turned by the right stick.
// App drives it.

#include "audio/mixer.h"
#include "content/mesh.h"
#include "content/pack.h"
#include "core/args.h"
#include "game/hud.h"
#include "game/input.h"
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
    int instances() const { return drawCount_; }
    int particles() const { return 0; }
    int lights() const { return 0; }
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
        V2 value() const;  // -1..1 each, y up the screen
    };
    bool loadPack();
    int meshIndex(const char* name) const;
    void buildFrame(FrameDraw& d);
    void drawHud();

    Args args_;
    GameEnv env_;
    Layout layout_;
    bool quit_ = false;
    int exitCode_ = 0;
    bool graphicsReady_ = false;

    // The content pack and what P0 reads from it.
    u8* packData_ = nullptr;
    Pack pack_;
    static constexpr int kMaxMeshes = 48;
    char meshName_[kMaxMeshes][40] = {};
    MeshView mesh_[kMaxMeshes];
    int meshGpu_[kMaxMeshes] = {};
    int meshCount_ = 0;
    PackEntry font_;

    // The look (design/look.json through the tuning table), read once.
    float pitch_ = 1.0f, fovX_ = 0.85f, distance_ = 27.5f, lookAhead_ = 2.5f, targetZ_ = 0.4f;
    V3 sunTo_, sunColor_, ambient_, fogColor_, seat_[4], faction_;
    float sunStrength_ = 1, fogDensity_ = 0, exposure_ = 1, runSpeed_ = 6, accelSeconds_ = 0.08f;

    // The debug arena.
    V2 heroPos_, heroVel_;
    float heroYaw_ = 0.3f;
    bool keys_[4] = {};  // up, down, left, right
    Stick move_, aim_;
    float time_ = 0;
    float frameMs_ = 16.7f;
    bool debugReadout_ = true;
    int frame_ = 0;
    int drawCount_ = 0;

    Renderer renderer_;
    audio::Mixer mixer_;
    static constexpr int kMaxDraws = 64;
    MeshDraw draws_[kMaxDraws];
    CapsuleList hudLines_;
    GlowList hudGlows_;
    UiBatch ui_;
};

}  // namespace sq
