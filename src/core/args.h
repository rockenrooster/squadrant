#pragma once
// Command-line arguments (TECH_SPEC 2). Desktop argv; on Android the `args` intent extra (debuggable builds only); in a
// browser the page's ?args= query.

#include "core/types.h"

namespace sq {

struct Args {
    char scenario[24] = "play";    // play | bench_idle | bench_horde | bench_play | sim_hash
    char pack[260] = "";           // the content pack; default: beside the program (Android: the APK's assets)
    i64 seed = -1;                 // -1: from the clock (play) or 1 (tests, benchmarks)
    char bot[12] = "";             // careful | novice | reckless (P2)
    char picture[40] = "";
    char screenshot[260] = "";
    int frames = 0;
    int strip = 0;
    int stripStep = 1;
    float seconds = 10.0f;
    float warmup = 2.0f;
    bool fixedStep = false;
    float speed = 1.0f;
    int resW = 2400, resH = 1080;
    bool resGiven = false;
    float dpScale = 0.0f;          // 0: from the matrix or the display
    float safeTop = 32.0f, safeBottom = 16.0f;  // dp, desktop only
    bool silent = false;
    bool noAudio = false;
    bool offscreen = false;
    bool noHud = false;
    bool reduceFlashing = false;
    int rebuildGlAt = -1;
    bool flowTest = false;
    float fps = 0.0f;
    bool tone = false;
    bool lint = false;             // layout lint on this run's screens (exit 7 on failure)
    bool fresh = false;            // ignore the save file (pictures and tests)
    int tier = -1;                 // -1: the saved or probed tier; 0 Low, 1 Medium, 2 High
    float fastForward = 0.0f;      // seconds of play before the first frame (pictures)
    char script[160] = "";         // --script: scripted placements for pictures
    char mute[160] = "";           // --mute: analysis pictures (hall, shaft, wall, floor, cells, lines, debris, bloom, hud)
    char coop[48] = "";          // host | join:<ip> | join:<code> | join:list (the co-op screens from the command line)
    int coopStart = 0;             // the host starts once this many are seated
    char renderAudio[160] = "";    // --render-audio x.wav: the mix into a file, frame by frame, no device (P6's measures)
    int musicSong = -1, musicLayer = -1;  // --music S,L: the band held on song S (0 the theme) and layer L (0..3) (measures)
    int volumes[3] = {-1, -1, -1};        // --volumes M,U,E: master, music and effects in percent over the saved ones (measures)
    char contract[8] = "";
    bool tierProbe = false;        // --tier-probe: the first launch's tier probe on any platform (a test)         // --contract 4.3: the contract a --frames run plays (pictures of each world)
    int setCount = 0;
    char sets[24][64] = {};
};

// Returns false (and logs why) on a bad argument.
bool parseArgs(int argc, char** argv, Args& out);

}  // namespace sq
