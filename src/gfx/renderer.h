#pragma once
// The renderer (TECH_SPEC 5): the Frame block, the scene into the HDR target, the lens (gfx/post), then the HUD's stroke text
// and the UI's panels over the tone-mapped image. It owns every GL object; everything can be rebuilt after a lost context.
// P0: the debug ground and meshes in their rest pose, one draw each; P1 brings the frame of TECH_SPEC 5.2.

#include "content/mesh.h"
#include "gfx/frame.h"
#include "gfx/lines.h"
#include "gfx/post.h"
#include "gfx/text.h"
#include "gfx/vfont.h"

namespace sq {

struct MeshDraw {
    int mesh = -1;      // Renderer::addMesh's id
    M4 model;           // model to world
    V3 seat{1, 1, 1};   // the seat's colour (linear) for seat-tint and seat-glow materials
    int lod = 0;
};

struct FrameDraw {
    FrameUniforms fu;
    V3 clear{0, 0, 0};            // the scene's clear colour (linear)
    bool ground = false;
    V4 groundRect;                // x0, y0, x1, y1 metres
    V3 groundBase{0.2f, 0.2f, 0.2f};
    const MeshDraw* meshes = nullptr;
    int meshCount = 0;
    V3 faction{1, 0.03f, 0.25f};  // the world's fauna glow (linear)
    const CapsuleList* lines = nullptr;   // scene light, added after the solid pass
    const GlowList* glows = nullptr;
    const CapsuleList* hudLines = nullptr;  // over the composite (display-linear)
    const GlowList* hudGlows = nullptr;
    const UiBatch* ui = nullptr;     // panels under the HUD's light
    const UiBatch* uiTop = nullptr;  // panels and text over it
    float uiOpacity = 1.0f;
    CompositeParams comp;
    int frameIndex = 0;
};

class Renderer {
public:
    bool init(int w, int h, const char* fontText, u32 fontSize);
    void destroy();
    // Uploads a mesh (its vertex and index bytes as the pack holds them); returns its id, -1 on failure.
    int addMesh(const MeshView& m);
    void draw(const FrameDraw& d, GLuint fbo, int w, int h);
    int lastDrawCalls() const { return drawCalls_; }
    const char* hdrName() const { return post_.format().name; }
    VectorFont& font() { return font_; }

private:
    struct GpuMesh {
        GLuint vao = 0, vbo = 0, ibo = 0;
        u32 first[2] = {}, count[2] = {};
        int lods = 1;
        float mats[8][4] = {};
    };
    void drawUi(const UiBatch& b, float opacity);
    int w_ = 0, h_ = 0;
    GLuint ubo_ = 0;
    Post post_;
    LineRenderer lines_;
    VectorFont font_;
    GLuint pText_ = 0, vaoText_ = 0, vboText_ = 0, iboQuads_ = 0, atlas_ = 0;
    GLint uTextSpread_ = -1, uTextOpacity_ = -1;
    GLuint pGround_ = 0, pMesh_ = 0, vaoEmpty_ = 0;
    GLint gRect_ = -1, gBase_ = -1, mModel_ = -1, mMats_ = -1, mSeat_ = -1, mFaction_ = -1;
    static constexpr int kMaxMeshes = 64;
    GpuMesh meshes_[kMaxMeshes];
    int meshCount_ = 0;
    int drawCalls_ = 0;
};

}  // namespace sq
