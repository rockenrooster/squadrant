#pragma once
// The std140 "Frame" uniform block (shaders/prelude.glsl), field for field.

#include "core/mathx.h"

namespace sq {

struct FrameUniforms {
    float viewProj[16];
    float shadowMat[16];
    V4 camPos, camRight, camUp, time, screen, hdr, sunDir, sunColor, ambient, fog, gobo, arena, tiles;
};
static_assert(sizeof(FrameUniforms) == 128 + 16 * 13, "std140 layout");

}  // namespace sq
