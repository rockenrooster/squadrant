#pragma once
// The game (TECH_SPEC 11): the content pack, the simulation (src/sim) and its view (TECH_SPEC 6), the screens and the HUD.
// Files: game.cpp (start, the flow, input), view.cpp (the simulation into actors, effects, lights, sounds, the camera),
// hud.cpp (the HUD and the screens), pictures.cpp (the picture `concept`). App drives it.

#include "audio/mixer.h"
#include "content/assets.h"
#include "content/mesh.h"
#include "content/pack.h"
#include "core/args.h"
#include "core/rng.h"
#include "game/coop.h"
#include "game/fx.h"
#include "game/save.h"
#include "game/hud.h"
#include "game/input.h"
#include "game/scene.h"
#include "game/ui.h"
#include "gfx/renderer.h"
#include "sim/bot.h"
#include "sim/world.h"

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
    void mouseMove(float x, float y);
    void key(Key k, bool down);
    // Leaving the app (a call, HOME): the event watch may run on any thread, so it only sets a flag; the next update puts a
    // fight on the pause screen (P9: pause-on-leave).
    void background() { leaving_.store(true); }
    void foreground() {}

    void advance(double frameSeconds, bool fixedStep);
    void update(float dt, float alpha);
    void frameShown(float intervalSeconds);
    // A tier change (the setting, the first launch's probe) rebuilds every GL object between frames (App).
    bool takeRebuild() {
        const bool r = rebuild_;
        rebuild_ = false;
        return r;
    }
    void render(unsigned fbo, int w, int h);

    bool quitRequested() const { return quit_; }
    int exitCode() const { return exitCode_; }
    float lastTickSeconds() const { return tickSeconds_; }
    int drawCalls() const { return renderer_.lastDrawCalls(); }
    int instances() const { return skinCount_; }
    int particles() const { return fx_.alive(); }
    int lights() const { return fx_.lightCount(); }
    audio::Mixer& mixer() { return mixer_; }
    int lintProblems() const { return lintProblems_; }
    bool lintRan() const { return lintRan_; }
    int hapticsSent() const { return hapticsSent_; }
    int hapticPeakPerSecond() const { return 0; }

private:
    struct Stick {
        i64 id = 0;
        bool on = false;
        V2 base, knob;  // frame pixels
    };
    enum class Mode { Play, Concept };
    enum class Screen { Notice, Title, Board, Briefing, Locker, Crew, Settings, Coop, Lobby, Fight, Pause, PayStub, Requisition };
    struct PayStub {  // GAME_DESIGN 1.6, 9: what a finished contract paid
        bool won = false;
        long long base = 0, scrap = 0, deduction = 0, total = 0;
        const char* deductionText = nullptr;
        int stars = 0, newStars = 0, parts = 0, rankBefore = 1, rankAfter = 1;
        long long best = 0;  // OVERTIME's best beat, the DAILY's best pay
        int typed = -1;      // the rows whose sound has played (-1: not even the paper's)
        float t = 0;
    };
    struct Offer {  // a requisition crate's item
        int kind = 0;       // 0 a weapon (new, or a rarity up), 1 scrap, 2 parts
        int weapon = -1;
        long long amount = 0;
    };
    struct Number {  // a damage number in the world
        V3 pos;
        int value;
        bool crit;
        float age;
    };

    // game.cpp
    bool loadPack();
    void readLook(int world);  // 0..9
    int world_ = 0;
    // GAME_DESIGN 9's other modes: OVERTIME (endless beats on a cleared world) and the DAILY CONTRACT (the date's seed)
    enum class Run { Contract, Overtime, Daily };
    void startContract(int contract, Run run = Run::Contract);
    Run run_ = Run::Contract;
    int overtimeContract(int world) const;  // the world's first SWEEP contract, -1 if none
    static int todayUtc();                  // yyyymmdd
    int dailyContract(int date) const;
    void tickWorld();
    sim::Input localInput();
    void toScreen(Screen s);
    // view.cpp
    void resetView();
    void viewEvents();
    void ambientSounds(float dt);
    float stepClock_ = 0, fauna_ = 0;
    void viewFrame(float dt, float alpha);
    void syncActors(float alpha, float dt);
    void drawZones();
    void hazardsFrame();  // the arena's hazards between their events, the storms, the cave's lamps (view.cpp)
    // Feedback (the owner, 2026-11-29: "make sure everything has an effect or visual feedback"): a pickup taken; what changed
    // since the last tick that no event tells; the states that last, on an enemy and on a hero
    void pickupTaken(const sim::Event& e);
    void viewChanges();
    void enemyLooks(const sim::Enemy& e, V3 at, bool moving);
    void heroLooks(const sim::Player& p, int seat, V3 at);
    void label(V3 pos, V3 color, const char* text, int kind = 0);
    void note(const char* text, u32 hex, float seconds);  // a line across the middle (WAVE CLEAR, a boss's name)
    void drawFeedback();  // hud.cpp: the labels, the elites' bars, the arrows at the screen's edge, the low-health pulse
    float storm_ = 0;     // a storm's or blizzard's strength now, 0..1
    float cloud_ = 0;     // the local hero inside a Sporeling's cloud, 0..1
    float inkTime_ = 0, inkShare_ = 0;  // an Inker's ink on the local hero's screen: seconds left, the screen's share, its side
    bool inkLeft_ = true;
    u32 capsSeen_ = 0;    // the spent puff caps already taken out of the props
    u32 fixedDim_ = 0;    // BLACKOUT: the fixed lights darkened at unlit lamps
    V3 lampColor_{1.0f, 0.81f, 0.53f};  // a cave's lamp on each hero (readLook)
    float lampCone_ = 14, lampDegrees_ = 70, lampPool_ = 3, lampStrength_ = 1;
    void camera(V3& eye, V3& target, M4& view, M4& proj) const;
    M4 shadowFit(V3 eye, V3 target) const;
    V3 simPos(i32 x, i32 y, float z = 0) const;
    bool worldToScreen(V3 p, V2& out) const;
    u32 sound(int ev, V3 at, float gain = 1, int seat = -1, float pitch = 1);
    // the band (AUDIO_DIRECTION 5): the theme on the screens, the world's song in a contract, its layer from the fight
    void music(float dt);
    void shake(float amount, V3 at);
    void haptic(float strength);
    // hud.cpp
    void drawHud();
    void drawSticks();
    V2 stickBase(const Stick* s) const;
    // screens.cpp (P5)
    void loadProgress();
    void persist();
    int rank() const;
    long long rankThreshold(int r) const;
    bool contractOpen(int world, int number, int rnk) const;
    int worldStars(int world) const;
    int contractAt(int world, int number) const;
    void finishContract();
    void rollRequisition();
    void screenHeader(const char* title, bool back);
    void drawTitle();
    void drawNotice();
    void drawBoard();
    void drawBriefing();
    void drawLocker();
    void drawCrew();
    void drawSettings();
    void drawPause();
    void drawPayStub();
    void drawRequisition();
    void applySettings();
    void goBack();
    bool updateAsked_ = false;
    bool rebuild_ = false, reduceFlashingArg_ = false;
    // TECH_SPEC 5.9: on a phone's first launch bench_horde's scene runs a second a tier from High down behind a card; the
    // first tier with under 2% of its frames late is kept (LIGHTWELL's probe)
    int probeTier_ = -1, probeFrames_ = 0, probeLate_ = 0;
    void setTier(int tier);
    void drawProbeCard();
    // pack A3 (assets/ui): the logo, an icon of icons.json, a stamp of stamps.json, by name; false if the pack lacks it
    int uiImgW_[4] = {}, uiImgH_[4] = {};
    bool uiImage(int slot, float u0, float v0, float u1, float v1, float cx, float cy, float w, float h, u32 tint, bool colour,
                 float angle = 0);
    bool uiIcon(const char* name, float cx, float cy, float size, u32 tint);
    bool uiStamp(const char* name, float cx, float cy, float height, u32 tint, float angle);
    int updateOverride_ = 0;  // --picture screen_title_update: the pill without a release
    void drawCoop();
    void drawLobby();
    void openCoop();
    bool coopJoin(u32 ip);
    void coopFrame(float dt);
    void coopLeave(const char* why);
    CoopKit myKit() const;
    void startWorld(const sim::WorldConfig& cfg, int localSeat, bool client);
    CoopSession coop_;
    net::BeaconBrowser browser_;
    char codeTyped_[5] = {};
    int codeLen_ = 0;
    char coopMsg_[72] = {};
    bool coopClient_ = false, hostLeft_ = false, boardForCoop_ = false;
    bool pageJoining_ = false;
    u16 pageJoinCode_ = 0;
    void flowStep(float dt);
    int flowStep_ = 0;
    float flowWait_ = 0, flowHoldT_ = 0;
    bool flowHeld_ = false;
    Rect buttonRect(int i) const;
    // pictures.cpp
    void setupConcept();
    void scriptConcept(float dt);
    void conceptFlora();
    void conceptFire(Actor& a, float dt);

    Args args_;
    GameEnv env_;
    Layout layout_;
    bool quit_ = false;
    int exitCode_ = 0;
    bool graphicsReady_ = false;
    Mode mode_ = Mode::Play;
    Screen screen_ = Screen::Title;
    Screen settingsFrom_ = Screen::Title;
    // progress (P5): the save, the board's choice, the pay stub, the requisition
    SaveData save_;
    char savePath_[600] = {};
    bool saveEnabled_ = true;
    int boardWorld_ = 1, boardNumber_ = 1, boardRank_ = 0;
    int lockerSel_ = 0, lockerSlot_ = 0, crewSel_ = 0;
    PayStub stub_;
    Offer offers_[3];
    float screenTime_ = 0;
    int playedRank_ = 0;
    bool worldActive_ = false;
    int tier_ = 2;
    int lintProblems_ = 0;
    bool lintRan_ = false;
    int hapticsSent_ = 0;

    // The content pack.
    u8* packData_ = nullptr;
    Pack pack_;
    PackEntry font_;
    ArenaView arena_;
    // The stage (P7, P8): the contract's arena (props, pod, fixed lights, splat) on its world's ground set and gobo (a world
    // without its own files would stand on world 1's; every world has them since pack A13). Reloaded when a contract needs another.
    char stageArena_[24] = "w01_clearing";
    int stageWorld_ = 1;
    bool loadStage();
    void setStage(int contract);
    // a written contract's light (contracts.N.light: the arena's second use at another hour): the sun's colour, the sun,
    // sky and fixed lights scaled, wetness added, its weather
    void applyLight(int contract);
    float wetnessAdd_ = 0;
    char weather_[16] = "";
    FxSprite sprites_[64];
    int spriteCount_ = 0;
    static constexpr int kMaxMeshes = 384;  // was 48, then 256: the pack grew to 284 with world 10 and the last by name (w10_*, wpn_*) fell off
    char meshName_[kMaxMeshes][40] = {};
    MeshView mesh_[kMaxMeshes];
    ClipSet clips_[kMaxMeshes];
    bool hasClips_[kMaxMeshes] = {};
    int meshCount_ = 0;
    LightIn fixedLights_[24];
    static constexpr int kMaxProps = 1024;
    StaticInst props_[kMaxProps];
    int propMesh_[kMaxProps] = {};
    int propCount_ = 0;
    void addProp(const char* mesh, float x, float y, float yaw, float scale);
    int fixedLightCount_ = 0;

    // The look (design/look.json through the tuning table), read once.
    float pitch_ = 1.0f, fovX_ = 0.85f, distance_ = 27.5f, lookAhead_ = 2.5f, targetZ_ = 0.4f, followSeconds_ = 0.12f;
    float lookAheadSeconds_ = 0.8f;
    V3 camLead_;
    V3 sunTo_, sunColor_, ambient_, fogColor_, seat_[4], faction_;
    float sunStrength_ = 1, fogDensity_ = 0, goboStrength_ = 0, goboTile_ = 24, rim_ = 0.35f;
    float pulseSeconds_ = 0, pulseDepth_ = 0;  // world 9's heart: the ambient and the glow overhead beat (look.json ambient.pulse*)
    V2 goboDrift_;
    CompositeParams grade_;
    FxLook fxLook_;
    float stickRadiusDp_ = 56, deadZone_ = 0.12f;

    // The simulation and its seats.
    int contract_ = 0;
    int localSeat_ = 0;
    int players_ = 1;
    bool botSeat_[4] = {};
    sim::Bot bots_[4];
    double tickAcc_ = 0;
    float alpha_ = 1;
    float tickSeconds_ = 0;
    float hitStop_ = 0;
    int musicLayer_ = 0, musicLogged_ = -1, musicSongLogged_ = -1;
    std::atomic<bool> leaving_{false};
    float musicCalm_ = 0;
    float resultsAt_ = -1;

    // The view.
    Scene scene_;
    Fx fx_;
    Rng rng_{2026};
    float time_ = 0, frameMs_ = 16.7f;
    bool debugReadout_ = false;
    int frame_ = 0;
    V3 camTarget_;
    bool camInit_ = false;
    V3 shake_;
    float shakeAmt_ = 0;
    float shock_[4][4] = {};
    float hurtEdge_ = 0;
    float waveBanner_ = 0;
    int bannerWave_ = 0;
    float sweepFlash_ = 0;
    u32 streamHandle_[4][2] = {};
    u32 windHandle_[4][2] = {};  // a spin-up's wind-up sound, cut short when the trigger lets go
    int heroActor_[4] = {-1, -1, -1, -1};
    float lastShot_[4] = {};
    static constexpr int kMaxNumbers = 48;
    Number numbers_[kMaxNumbers];
    int numberCount_ = 0;
    struct Mound {
        V3 pos;
        float life, total;
    } mounds_[64];
    int moundCount_ = 0;
    // what viewChanges saw at the last tick
    struct Seen {
        bool set = false;
        u32 tick = 0;
        i32 health[4] = {}, ammo[4] = {}, scrap[4] = {}, bubble[4] = {}, gadgetCd[4] = {};
        int active[4] = {}, dash[4] = {}, state[4] = {};
        int mult = 0, phase = 0, gate = -1;
        bool gateOpen = false;
        u32 lamps = 0;
        int eKind[sim::kMaxEnemies] = {};
        i32 eHealth[sim::kMaxEnemies] = {}, eBubble[sim::kMaxEnemies] = {};
        bool eWeak[sim::kMaxEnemies] = {};  // its weak point open (a boss stuck, a Geode open)
    } seen_;
    u32 podLandTick_ = 0;  // LAST CALL, RUSH: the tick the pod lands (its fall's sound and streak start before)
    V3 podSite_;
    int heartIn_ = 0;      // low health: ticks to the next heartbeat; the HUD's edge beats with it
    float heartAt_ = -10;
    u32 grenadeDown_[4] = {};  // a grenade zone at rest (its clink played): bit a zone
    // the HUD's pulses (1 at the change, down to 0), per seat where a plate shows it
    struct Pops {
        float heal[4] = {}, shield[4] = {}, shieldBack[4] = {}, shown[4] = {1, 1, 1, 1};  // shown: the health bar's white trail
        float ammo = 0, empty = 0, scrap = 0, mult = 0, multDrop = 0, gadget = 0, swap = 0;
        float dash[4] = {}, lit[4] = {};
        float multSince = 0;  // seconds since the pay multiplier changed (its bar)
    } pops_;
    float healCd_[4] = {};
    struct Label {  // a word over whoever took a pickup (kind 1: scrap, which adds up)
        V3 pos, color;
        char text[24];
        float age;
        int kind, value;
    };
    static constexpr int kMaxLabels = 16;
    Label labels_[kMaxLabels];
    int labelCount_ = 0;
    char note_[32] = {};
    u32 noteHex_ = 0;
    float noteTime_ = 0;
    float pickupLight_[3] = {0.9f, 1.0f, 3.5f};  // look.json effectLights.pickupPillar: strength, at, range
    int ev_[96];  // the sound events the view posts, by name once at start
    float boomCd_ = 0, boltCd_ = 0;  // the picture's script

    // Input.
    bool keys_[4] = {};  // up, down, left, right
    u8 keyButtons_ = 0, buttonsHeld_ = 0;
    Stick move_, aim_;
    bool mouseAim_ = false, mouseFire_ = false;
    V2 mouse_;
    float lastKeyTime_ = -100;

    Renderer renderer_;
    audio::Mixer mixer_;
    static constexpr int kMaxSkins = Renderer::kBoneRows;
    SkinDraw skins_[kMaxSkins];
    int skinCount_ = 0, boneRows_ = 0;
    CapsuleList hudLines_;
    GlowList hudGlows_;
    UiBatch uiBatch_;
    Ui ui_;
};

}  // namespace sq
