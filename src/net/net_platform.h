#pragma once
// Which platform the net layers are built for (RAVEFORM's core/platform.h, the part they read).

#if defined(__ANDROID__)
#define SQ_MOBILE 1
#else
#define SQ_MOBILE 0
#endif

#if defined(__EMSCRIPTEN__)
#define SQ_WEB 1
#else
#define SQ_WEB 0
#endif
