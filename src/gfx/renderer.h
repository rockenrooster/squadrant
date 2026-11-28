#pragma once
// The renderer (TECH_SPEC 5): the frame of 5.2: the sun's shadow map, stamps into the battlefield layer, the scene (the
// ground, one-bone meshes by instance, posed meshes through the bone texture, effects lit and additive) with the sun, the
// gobo and the effect lights binned into screen tiles, then the lens (gfx/post) and the HUD. It owns every GL object;
// everything can be rebuilt after a lost context.

#include "content/assets.h"
#include "content/mesh.h"
#include "core/png_decode.h"
#include "gfx/frame.h"
#include "gfx/lines.h"
#include "gfx/post.h"
#include "gfx/text.h"
#include "gfx/vfont.h"

namespace sq {

// fx.vert's instance (see its header).
struct FxInst {
    float a[4], b[4], c[4], d[4], e[4];
};
static_assert(sizeof(FxInst) == 80, "fx instance");

struct LightIn {
    V3 pos;
    float range = 4;
    V3 color{1, 1, 1};  // linear, times intensity (lit.glsl divides by d^2 + 1)
};

// A posed mesh: its bones are row `row` of the bone texture.
struct SkinDraw {
    int mesh = -1;
    int lod = 0;
    int row = 0;
    V3 tint{1, 1, 1};
    float flash = 0;
};

// One bone in the bone texture: translation and scale, then the rotation (mesh_skinned.vert).
struct BoneXfGpu {
    float ts[4];
    float q[4];
};

struct StaticInst {
    float posScale[4];
    float quat[4];
    float tint[4];
};

struct FrameDraw {
    FrameUniforms fu;
    M4 lightVP;                   // world to the shadow map's clip space
    V3 clear{0, 0, 0};
    bool ground = false;
    V4 groundRect;                // x0, y0, x1, y1 metres
    const SkinDraw* skins = nullptr;
    int skinCount = 0;
    int boneRows = 0;             // rows of the bone texture in use this frame
    const FxInst* fxAlpha = nullptr;  // flat decals and lit smoke, blended
    int fxAlphaCount = 0;
    const FxInst* fxAdd = nullptr;    // light
    int fxAddCount = 0;
    const FxInst* stamps = nullptr;   // into the battlefield layer, once
    int stampCount = 0;
    const LightIn* lights = nullptr;
    int lightCount = 0;
    V3 faction{1, 0.03f, 0.25f};      // the world's fauna glow (linear)
    float glowGain = 1.0f;
    bool drawStatic = true;
    const CapsuleList* hudLines = nullptr;  // over the composite (display-linear)
    const GlowList* hudGlows = nullptr;
    const UiBatch* ui = nullptr;
    const UiBatch* uiTop = nullptr;
    float uiOpacity = 1.0f;
    CompositeParams comp;
    int frameIndex = 0;
};

class Renderer {
public:
    static constexpr int kBoneRows = 512, kBoneCols = 64;  // 32 bones x 2 texels
    static constexpr int kTilesX = 16, kTilesY = 9, kMaxLights = 48;

    // `tier`: 0 Low, 1 Medium, 2 High (TECH_SPEC 5.9).
    bool init(int w, int h, const char* fontText, u32 fontSize, int tier);
    void destroy();
    int addMesh(const MeshView& m);
    // The world's ground (four materials, albedo sRGB and nrh), the arena's splat map and the gobo; the arena's rectangle.
    bool setGround(const Image8* albedo, const Image8* nrh, const Image8& splat, const Image8& gobo, V4 arenaRect);
    bool setAtlas(const Image8& atlas);
    // Pack A3's images for UiBatch::image (slot 0 the logo, 1 the icons, 2 the stamps, 3 the paper): raw bytes with mipmaps.
    bool setUiImage(int slot, const Image8& im, bool repeat);
    // The arena's props: instances sorted into one draw a mesh.
    void setStatic(const StaticInst* inst, const int* mesh, int n);
    void clearBattlefield();
    // The bone texture's rows, written by the caller each frame before draw(): row r, bone b at [r][b].
    BoneXfGpu* boneRow(int r) { return bones_ + r * (kBoneCols / 2); }
    void draw(const FrameDraw& d, GLuint fbo, int w, int h);
    int lastDrawCalls() const { return drawCalls_; }
    const char* hdrName() const { return post_.format().name; }
    VectorFont& font() { return font_; }
    int tier() const { return tier_; }
    int shadowSize() const { return shadowSize_; }

private:
    struct GpuMesh {
        GLuint vao = 0, vbo = 0, ibo = 0;
        u32 first[2] = {}, count[2] = {};
        int lods = 1;
        float mats[8][4] = {};
    };
    struct Batch {
        int mesh, first, count;
    };
    void binLights(const FrameDraw& d, int w, int h);
    void drawMeshes(const FrameDraw& d, bool shadow);
    void drawFx(const FxInst* inst, int n, bool additive);
    void drawUi(const UiBatch& b, float opacity);
    void bindLit(GLuint prog);
    int w_ = 0, h_ = 0, tier_ = 1;
    GLuint ubo_ = 0, uboLights_ = 0;
    Post post_;
    LineRenderer lines_;
    VectorFont font_;
    GLuint pText_ = 0, vaoText_ = 0, vboText_ = 0, iboQuads_ = 0, atlas_ = 0;
    GLuint uiImg_[4] = {};
    GLint uTextSpread_ = -1, uTextOpacity_ = -1;
    GLuint pGround_ = 0, pStatic_ = 0, pSkinned_ = 0, pShadowStatic_ = 0, pShadowSkinned_ = 0, pFx_ = 0, pStamp_ = 0;
    GLint gRect_ = -1, sMats_ = -1, sFaction_ = -1, sGlow_ = -1, kMats_ = -1, kFaction_ = -1, kGlow_ = -1;
    GLint ssLight_ = -1, skLight_ = -1, fxAdd_ = -1, fxAtlasSize_ = -1, stAtlasSize_ = -1;
    GLuint vaoEmpty_ = 0, vaoFx_ = 0, vboFx_ = 0, vaoStamp_ = 0;
    GLuint texAlbedo_ = 0, texNrh_ = 0, texSplat_ = 0, texGobo_ = 0, texFx_ = 0, texBones_ = 0, texTiles_ = 0;
    int fxW_ = 1, fxH_ = 1;
    Target shadow_, field_;
    int shadowSize_ = 0;
    bool fieldDirty_ = true;
    static constexpr int kMaxMeshes = 384;  // every mesh of the pack (284 with all ten worlds; game.h and scene.h load as many)
    GpuMesh meshes_[kMaxMeshes];
    int meshCount_ = 0;
    GLuint vboStatic_ = 0, vboSkin_ = 0;
    static constexpr int kMaxBatches = 64;
    Batch staticBatches_[kMaxBatches];
    int staticBatchCount_ = 0;
    BoneXfGpu bones_[kBoneRows * kBoneCols / 2];
    static constexpr int kMaxFx = 4096;
    u8 tiles_[kTilesY][kTilesX * 8];
    struct LightsBlock {
        float pos[kMaxLights][4];
        float col[kMaxLights][4];
    } lightsBlock_;
    int drawCalls_ = 0;
};

}  // namespace sq
