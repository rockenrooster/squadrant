#pragma once
// The std140 "Frame" uniform block (shaders/prelude.glsl), field for field.

#include "core/mathx.h"

namespace sq {

struct FrameUniforms {
    float viewProj[16];
    V4 camPos, time, screen, hdr, sunDir, sunColor, ambient, fog;
};
static_assert(sizeof(FrameUniforms) == 64 + 16 * 8, "std140 layout");

}  // namespace sq
