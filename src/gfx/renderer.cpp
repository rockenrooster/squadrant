#include "gfx/renderer.h"

#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

#include "core/log.h"
#include "gfx/shader.h"

namespace sq {

namespace {

// Units of the lit programs' shared samplers (bindLit), then each program's own.
const char* kGroundSamplers[] = {"uShadow", "uGoboTex", "uLightTiles", "uAlbedo", "uNrh", "uSplat", "uField"};
const char* kMeshSamplers[] = {"uShadow", "uGoboTex", "uLightTiles", "uBones"};
const char* kShadowSamplers[] = {"uBones"};
const char* kFxSamplers[] = {"uAtlas"};

GLuint makeTex2D(const Image8& im, bool srgb, bool mips, bool repeat) {
    GLuint t = 0;
    glGenTextures(1, &t);
    glBindTexture(GL_TEXTURE_2D, t);
    GLenum internal = GL_R8, format = GL_RED;
    if (im.channels == 3) internal = srgb ? GL_SRGB8 : GL_RGB8, format = GL_RGB;
    if (im.channels == 4) internal = srgb ? GL_SRGB8_ALPHA8 : GL_RGBA8, format = GL_RGBA;
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexImage2D(GL_TEXTURE_2D, 0, GLint(internal), im.w, im.h, 0, format, GL_UNSIGNED_BYTE, im.pixels);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 4);
    if (mips) glGenerateMipmap(GL_TEXTURE_2D);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, mips ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, repeat ? GL_REPEAT : GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, repeat ? GL_REPEAT : GL_CLAMP_TO_EDGE);
    return t;
}

GLuint makeArray(const Image8* layers, int n, bool srgb) {
    GLuint t = 0;
    glGenTextures(1, &t);
    glBindTexture(GL_TEXTURE_2D_ARRAY, t);
    // ES 3.0 makes no mipmaps for SRGB8 (not colour-renderable): RGB layers go up as RGBA.
    const int ch = layers[0].channels;
    const bool widen = ch == 3;
    const GLenum internal = srgb ? GL_SRGB8_ALPHA8 : GL_RGBA8;
    glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GLint(internal), layers[0].w, layers[0].h, n, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    u8* wide = widen ? static_cast<u8*>(std::malloc(size_t(layers[0].w) * layers[0].h * 4)) : nullptr;
    for (int i = 0; i < n; ++i) {
        const u8* px = layers[i].pixels;
        if (widen && wide) {
            const size_t count = size_t(layers[i].w) * layers[i].h;
            for (size_t p = 0; p < count; ++p) {
                wide[p * 4] = px[p * 3], wide[p * 4 + 1] = px[p * 3 + 1], wide[p * 4 + 2] = px[p * 3 + 2], wide[p * 4 + 3] = 255;
            }
            px = wide;
        }
        glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, i, layers[i].w, layers[i].h, 1, GL_RGBA, GL_UNSIGNED_BYTE, px);
    }
    std::free(wide);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 4);
    glGenerateMipmap(GL_TEXTURE_2D_ARRAY);
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT);
    return t;
}

}  // namespace

bool Renderer::init(int w, int h, const char* fontText, u32 fontSize, int tier) {
    w_ = w;
    h_ = h;
    tier_ = clampv(tier, 0, 2);
    const HdrFormat fmt = detectHdrFormat();
    SQ_LOG("renderer: HDR target %s, tier %d", fmt.name, tier_);
    // The Frame and Lights blocks first: WebGL refuses any draw while a program's uniform block has no buffer.
    glGenBuffers(1, &ubo_);
    glBindBuffer(GL_UNIFORM_BUFFER, ubo_);
    {
        FrameUniforms zero;
        std::memset(&zero, 0, sizeof zero);
        glBufferData(GL_UNIFORM_BUFFER, sizeof(FrameUniforms), &zero, GL_DYNAMIC_DRAW);
    }
    glBindBufferBase(GL_UNIFORM_BUFFER, kFrameBinding, ubo_);
    glGenBuffers(1, &uboLights_);
    glBindBuffer(GL_UNIFORM_BUFFER, uboLights_);
    std::memset(&lightsBlock_, 0, sizeof lightsBlock_);
    glBufferData(GL_UNIFORM_BUFFER, sizeof lightsBlock_, &lightsBlock_, GL_DYNAMIC_DRAW);
    glBindBufferBase(GL_UNIFORM_BUFFER, kLightsBinding, uboLights_);
    if (!post_.init(w, h, fmt) || !lines_.init() || !font_.init(fontText, fontSize)) return false;

    pGround_ = buildProgram("ground.vert", "ground.frag", kGroundSamplers, 7);
    // the props see through near the line from the camera to the local hero (mesh.frag SQ_SEE_THROUGH; only this program
    // carries its discard)
    pStatic_ = buildProgram("mesh_static.vert", "mesh.frag", kMeshSamplers, 4, "#define SQ_SEE_THROUGH 1\n");
    pSkinned_ = buildProgram("mesh_skinned.vert", "mesh.frag", kMeshSamplers, 4);
    pShadowStatic_ = buildProgram("shadow_static.vert", "shadow.frag");
    pShadowSkinned_ = buildProgram("shadow_skinned.vert", "shadow.frag", kShadowSamplers, 1);
    pFx_ = buildProgram("fx.vert", "fx.frag", kFxSamplers, 1);
    pStamp_ = buildProgram("stamp.vert", "stamp.frag", kFxSamplers, 1);
    if (!pGround_ || !pStatic_ || !pSkinned_ || !pShadowStatic_ || !pShadowSkinned_ || !pFx_ || !pStamp_) return false;
    gRect_ = glGetUniformLocation(pGround_, "uRect");
    sMats_ = glGetUniformLocation(pStatic_, "uMats");
    sFaction_ = glGetUniformLocation(pStatic_, "uFaction");
    sGlow_ = glGetUniformLocation(pStatic_, "uGlowGain");
    kMats_ = glGetUniformLocation(pSkinned_, "uMats");
    kFaction_ = glGetUniformLocation(pSkinned_, "uFaction");
    kGlow_ = glGetUniformLocation(pSkinned_, "uGlowGain");
    ssLight_ = glGetUniformLocation(pShadowStatic_, "uLightVP");
    skLight_ = glGetUniformLocation(pShadowSkinned_, "uLightVP");
    fxAdd_ = glGetUniformLocation(pFx_, "uAdditive");
    fxAtlasSize_ = glGetUniformLocation(pFx_, "uAtlasSize");
    stAtlasSize_ = glGetUniformLocation(pStamp_, "uAtlasSize");
    glGenVertexArrays(1, &vaoEmpty_);

    // The bone texture (TECH_SPEC 5.3) and the light bins (5.5).
    glGenTextures(1, &texBones_);
    glBindTexture(GL_TEXTURE_2D, texBones_);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA32F, kBoneCols, kBoneRows, 0, GL_RGBA, GL_FLOAT, nullptr);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glGenTextures(1, &texTiles_);
    glBindTexture(GL_TEXTURE_2D, texTiles_);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8UI, kTilesX * 2, kTilesY, 0, GL_RGBA_INTEGER, GL_UNSIGNED_BYTE, nullptr);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);

    // The shadow map (a token one on Low: a shadow sampler must always have a depth texture) and the battlefield layer.
    shadowSize_ = tier_ == 0 ? 16 : (tier_ == 1 ? 1024 : 2048);
    if (!shadow_.createShadow(shadowSize_)) return false;
    const int fieldSize = tier_ == 0 ? 1024 : 2048;
    if (!field_.create(fieldSize, fieldSize, false, true)) return false;
    fieldDirty_ = true;

    // Instances: the props' (static), the posed meshes' (each frame), the effects' (each frame).
    glGenBuffers(1, &vboStatic_);
    glGenBuffers(1, &vboSkin_);
    glBindBuffer(GL_ARRAY_BUFFER, vboSkin_);
    glBufferData(GL_ARRAY_BUFFER, sizeof(float) * 8 * kBoneRows, nullptr, GL_STREAM_DRAW);
    glGenBuffers(1, &vboFx_);
    glBindBuffer(GL_ARRAY_BUFFER, vboFx_);
    glBufferData(GL_ARRAY_BUFFER, sizeof(FxInst) * kMaxFx, nullptr, GL_STREAM_DRAW);
    for (GLuint* vao : {&vaoFx_, &vaoStamp_}) {
        glGenVertexArrays(1, vao);
        glBindVertexArray(*vao);
        glBindBuffer(GL_ARRAY_BUFFER, vboFx_);
        for (int i = 0; i < 5; ++i) {
            glEnableVertexAttribArray(GLuint(i));
            glVertexAttribPointer(GLuint(i), 4, GL_FLOAT, GL_FALSE, sizeof(FxInst), (void*)(size_t(i) * 16));
            glVertexAttribDivisor(GLuint(i), 1);
        }
    }
    glBindVertexArray(0);

    // The UI's panels and small text (GLOWTIDE's signed-distance batch).
    const char* atlasSampler[] = {"uAtlas", "uImg0", "uImg1", "uImg2", "uImg3"};
    pText_ = buildProgram("text.vert", "text.frag", atlasSampler, 5);
    if (!pText_) return false;
    uTextSpread_ = glGetUniformLocation(pText_, "uSpread");
    uTextOpacity_ = glGetUniformLocation(pText_, "uOpacity");
    static u16 quadIdx[UiBatch::kMaxQuads * 6];
    for (int q = 0; q < UiBatch::kMaxQuads; ++q) {
        const u16 b = u16(q * 4);
        const u16 idx[6] = {b, u16(b + 1), u16(b + 2), u16(b + 2), u16(b + 1), u16(b + 3)};
        std::memcpy(quadIdx + q * 6, idx, sizeof idx);
    }
    glGenVertexArrays(1, &vaoText_);
    glBindVertexArray(vaoText_);
    glGenBuffers(1, &iboQuads_);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, iboQuads_);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, sizeof quadIdx, quadIdx, GL_STATIC_DRAW);
    glGenBuffers(1, &vboText_);
    glBindBuffer(GL_ARRAY_BUFFER, vboText_);
    glBufferData(GL_ARRAY_BUFFER, sizeof(UiVertex) * UiBatch::kMaxQuads * 4, nullptr, GL_STREAM_DRAW);
    struct A {
        int n;
        GLenum type;
        GLboolean norm;
        size_t off;
    } const attrs[6] = {{2, GL_FLOAT, GL_FALSE, offsetof(UiVertex, x)},          {2, GL_FLOAT, GL_FALSE, offsetof(UiVertex, u)},
                        {4, GL_UNSIGNED_BYTE, GL_TRUE, offsetof(UiVertex, fill)}, {4, GL_UNSIGNED_BYTE, GL_TRUE, offsetof(UiVertex, stroke)},
                        {4, GL_FLOAT, GL_FALSE, offsetof(UiVertex, p0)},         {4, GL_FLOAT, GL_FALSE, offsetof(UiVertex, p1)}};
    for (int i = 0; i < 6; ++i) {
        glEnableVertexAttribArray(GLuint(i));
        glVertexAttribPointer(GLuint(i), attrs[i].n, attrs[i].type, attrs[i].norm, sizeof(UiVertex), (void*)attrs[i].off);
    }
    glBindVertexArray(0);
    int aw = 0, ah = 0;
    const unsigned char* pixels = fontAtlas(aw, ah);
    glGenTextures(1, &atlas_);
    glBindTexture(GL_TEXTURE_2D, atlas_);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, aw, ah, 0, GL_RED, GL_UNSIGNED_BYTE, pixels);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 4);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    checkGl("Renderer::init");
    return true;
}

int Renderer::addMesh(const MeshView& m) {
    if (meshCount_ >= kMaxMeshes) {
        SQ_ERR("renderer: more than %d meshes", kMaxMeshes);
        return -1;
    }
    GpuMesh& g = meshes_[meshCount_];
    g = GpuMesh{};
    glGenVertexArrays(1, &g.vao);
    glBindVertexArray(g.vao);
    glGenBuffers(1, &g.vbo);
    glBindBuffer(GL_ARRAY_BUFFER, g.vbo);
    glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(m.vertexCount) * 24, m.vertices, GL_STATIC_DRAW);
    glGenBuffers(1, &g.ibo);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, g.ibo);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(m.indexCount) * 2, m.indices, GL_STATIC_DRAW);
    // The vertex as the pack holds it (TECH_SPEC 9.3): f32 pos[3], i8 normal[3], u8 bone, u8 rgb[3], u8 ao, u8 material.
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 24, (void*)0);
    glEnableVertexAttribArray(1);
    glVertexAttribPointer(1, 3, GL_BYTE, GL_TRUE, 24, (void*)12);
    glEnableVertexAttribArray(2);
    glVertexAttribPointer(2, 4, GL_UNSIGNED_BYTE, GL_TRUE, 24, (void*)16);
    glEnableVertexAttribArray(3);
    glVertexAttribPointer(3, 1, GL_UNSIGNED_BYTE, GL_FALSE, 24, (void*)20);
    glEnableVertexAttribArray(4);
    glVertexAttribPointer(4, 1, GL_UNSIGNED_BYTE, GL_FALSE, 24, (void*)15);
    // Instance attributes (5, 6, 7): set per draw (WebGL has no base instance: TECH_SPEC 12).
    for (int a = 5; a <= 7; ++a) glVertexAttribDivisor(GLuint(a), 1);
    glBindVertexArray(0);
    g.lods = m.lods;
    for (int l = 0; l < m.lods; ++l) {
        g.first[l] = m.lod[l].first;
        g.count[l] = m.lod[l].count;
    }
    for (int i = 0; i < m.materials; ++i) {
        const SqmMaterial& mt = m.material[i];
        g.mats[i][0] = float(mt.rough) / 255.0f;
        g.mats[i][1] = float(mt.metal) / 255.0f;
        g.mats[i][2] = float(mt.glow) / 16.0f;
        g.mats[i][3] = float((mt.flags & 15) | (int(float(mt.coat) / 255.0f * 15.0f + 0.5f) << 4));
    }
    checkGl("Renderer::addMesh");
    return meshCount_++;
}

bool Renderer::setGround(const Image8* albedo, const Image8* nrh, const Image8& splat, const Image8& gobo, V4 /*arenaRect*/) {
    for (GLuint* t : {&texAlbedo_, &texNrh_, &texSplat_, &texGobo_})
        if (*t) glDeleteTextures(1, t), *t = 0;
    texAlbedo_ = makeArray(albedo, 4, true);
    texNrh_ = makeArray(nrh, 4, false);
    texSplat_ = makeTex2D(splat, false, false, false);
    texGobo_ = makeTex2D(gobo, false, true, true);
    fieldDirty_ = true;
    checkGl("Renderer::setGround");
    return true;
}

bool Renderer::setUiImage(int slot, const Image8& im, bool repeat) {
    if (slot < 0 || slot > 3) return false;
    if (uiImg_[slot]) glDeleteTextures(1, &uiImg_[slot]);
    uiImg_[slot] = makeTex2D(im, false, true, repeat);
    checkGl("Renderer::setUiImage");
    return true;
}

bool Renderer::setAtlas(const Image8& atlas) {
    if (texFx_) glDeleteTextures(1, &texFx_);
    texFx_ = makeTex2D(atlas, false, true, false);
    fxW_ = atlas.w;
    fxH_ = atlas.h;
    return true;
}

void Renderer::setStatic(const StaticInst* inst, const int* mesh, int n) {
    // Sort by mesh into one buffer (a counting pass: no allocation beyond the static scratch).
    static StaticInst sorted[2048];
    n = minv(n, 2048);
    staticBatchCount_ = 0;
    int at = 0;
    for (int m = 0; m < meshCount_ && staticBatchCount_ < kMaxBatches; ++m) {
        const int first = at;
        for (int i = 0; i < n; ++i)
            if (mesh[i] == m) sorted[at++] = inst[i];
        if (at > first) staticBatches_[staticBatchCount_++] = {m, first, at - first};
    }
    glBindBuffer(GL_ARRAY_BUFFER, vboStatic_);
    glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(sizeof(StaticInst)) * maxv(at, 1), sorted, GL_STATIC_DRAW);
}

void Renderer::clearBattlefield() { fieldDirty_ = true; }

void Renderer::destroy() {
    for (GLuint& t : uiImg_)
        if (t) glDeleteTextures(1, &t), t = 0;
    post_.destroy();
    lines_.destroy();
    shadow_.destroy();
    field_.destroy();
    for (int i = 0; i < meshCount_; ++i) {
        GpuMesh& g = meshes_[i];
        if (g.vao) glDeleteVertexArrays(1, &g.vao);
        for (GLuint* b : {&g.vbo, &g.ibo})
            if (*b) glDeleteBuffers(1, b);
        g = GpuMesh{};
    }
    meshCount_ = 0;
    staticBatchCount_ = 0;
    for (GLuint* p : {&pText_, &pGround_, &pStatic_, &pSkinned_, &pShadowStatic_, &pShadowSkinned_, &pFx_, &pStamp_})
        if (*p) glDeleteProgram(*p), *p = 0;
    for (GLuint* b : {&ubo_, &uboLights_, &vboText_, &iboQuads_, &vboStatic_, &vboSkin_, &vboFx_})
        if (*b) glDeleteBuffers(1, b), *b = 0;
    for (GLuint* v : {&vaoText_, &vaoEmpty_, &vaoFx_, &vaoStamp_})
        if (*v) glDeleteVertexArrays(1, v), *v = 0;
    for (GLuint* t : {&atlas_, &texAlbedo_, &texNrh_, &texSplat_, &texGobo_, &texFx_, &texBones_, &texTiles_})
        if (*t) glDeleteTextures(1, t), *t = 0;
}

void Renderer::binLights(const FrameDraw& d, int w, int h) {
    // TECH_SPEC 5.5: each light's sphere projected to the screen; its tiles take its index, at most 8 a tile (Low 4).
    std::memset(tiles_, 255, sizeof tiles_);
    u8 count[kTilesY][kTilesX] = {};
    const int perTile = tier_ == 0 ? 4 : 8;
    const int n = minv(d.lightCount, tier_ == 0 ? 24 : kMaxLights);
    M4 vp;
    std::memcpy(vp.m, d.fu.viewProj, sizeof vp.m);
    const V3 right{d.fu.camRight.x, d.fu.camRight.y, d.fu.camRight.z}, up{d.fu.camUp.x, d.fu.camUp.y, d.fu.camUp.z};
    for (int i = 0; i < n; ++i) {
        const LightIn& L = d.lights[i];
        lightsBlock_.pos[i][0] = L.pos.x, lightsBlock_.pos[i][1] = L.pos.y, lightsBlock_.pos[i][2] = L.pos.z, lightsBlock_.pos[i][3] = L.range;
        lightsBlock_.col[i][0] = L.color.x, lightsBlock_.col[i][1] = L.color.y, lightsBlock_.col[i][2] = L.color.z, lightsBlock_.col[i][3] = 0;
        // The sphere's screen box from its centre and four points on the view plane at its range (behind-camera: all tiles).
        float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
        bool behind = false;
        const V3 pts[5] = {L.pos, L.pos + right * L.range, L.pos - right * L.range, L.pos + up * L.range, L.pos - up * L.range};
        for (const V3& p : pts) {
            const V4 c = mul(vp, V4(p, 1));
            if (c.w <= 0.05f) {
                behind = true;
                break;
            }
            const float sx = (c.x / c.w * 0.5f + 0.5f) * float(w), sy = (c.y / c.w * 0.5f + 0.5f) * float(h);
            x0 = minv(x0, sx), x1 = maxv(x1, sx), y0 = minv(y0, sy), y1 = maxv(y1, sy);
        }
        int tx0 = 0, tx1 = kTilesX - 1, ty0 = 0, ty1 = kTilesY - 1;
        if (!behind) {
            if (x1 < 0 || y1 < 0 || x0 > float(w) || y0 > float(h)) continue;
            tx0 = clampv(int(x0 / float(w) * kTilesX), 0, kTilesX - 1), tx1 = clampv(int(x1 / float(w) * kTilesX), 0, kTilesX - 1);
            ty0 = clampv(int(y0 / float(h) * kTilesY), 0, kTilesY - 1), ty1 = clampv(int(y1 / float(h) * kTilesY), 0, kTilesY - 1);
        }
        for (int ty = ty0; ty <= ty1; ++ty)
            for (int tx = tx0; tx <= tx1; ++tx)
                if (count[ty][tx] < perTile) tiles_[ty][tx * 8 + count[ty][tx]++] = u8(i);
    }
    glBindBuffer(GL_UNIFORM_BUFFER, uboLights_);
    glBufferSubData(GL_UNIFORM_BUFFER, 0, sizeof lightsBlock_, &lightsBlock_);
    glBindTexture(GL_TEXTURE_2D, texTiles_);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, kTilesX * 2, kTilesY, GL_RGBA_INTEGER, GL_UNSIGNED_BYTE, tiles_);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 4);
}

void Renderer::bindLit(GLuint prog) {
    glUseProgram(prog);
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D, shadow_.depth);
    glActiveTexture(GL_TEXTURE1);
    glBindTexture(GL_TEXTURE_2D, texGobo_);
    glActiveTexture(GL_TEXTURE2);
    glBindTexture(GL_TEXTURE_2D, texTiles_);
}

void Renderer::drawMeshes(const FrameDraw& d, bool shadow) {
    // One-bone meshes (props): one instanced draw a mesh from the static buffer.
    if (d.drawStatic && staticBatchCount_ > 0) {
        if (shadow) {
            glUseProgram(pShadowStatic_);
            glUniformMatrix4fv(ssLight_, 1, GL_FALSE, d.lightVP.m);
        } else {
            bindLit(pStatic_);
            glUniform3f(sFaction_, d.faction.x, d.faction.y, d.faction.z);
            glUniform1f(sGlow_, d.glowGain);
        }
        for (int b = 0; b < staticBatchCount_; ++b) {
            const Batch& bt = staticBatches_[b];
            const GpuMesh& g = meshes_[bt.mesh];
            glBindVertexArray(g.vao);
            glBindBuffer(GL_ARRAY_BUFFER, vboStatic_);
            const size_t base = size_t(bt.first) * sizeof(StaticInst);
            for (int a = 0; a < 3; ++a) {
                glEnableVertexAttribArray(GLuint(5 + a));
                glVertexAttribPointer(GLuint(5 + a), 4, GL_FLOAT, GL_FALSE, sizeof(StaticInst), (void*)(base + size_t(a) * 16));
            }
            if (!shadow) glUniform4fv(sMats_, 8, &g.mats[0][0]);
            glDrawElementsInstanced(GL_TRIANGLES, GLsizei(g.count[0]), GL_UNSIGNED_SHORT, (void*)(size_t(g.first[0]) * 2), bt.count);
            ++drawCalls_;
        }
    }
    // Posed meshes: the caller's draws are grouped by mesh and lod; one instanced draw a group.
    if (d.skinCount <= 0) return;
    static float inst[kBoneRows][8];
    static int order[kBoneRows];
    const int n = minv(d.skinCount, kBoneRows);
    // a stable order by (mesh, lod): counting over the few meshes
    int at = 0;
    for (int m = 0; m < meshCount_; ++m)
        for (int l = 0; l < 2; ++l)
            for (int i = 0; i < n; ++i)
                if (d.skins[i].mesh == m && minv(d.skins[i].lod, meshes_[m].lods - 1) == l) order[at++] = i;
    for (int k = 0; k < at; ++k) {
        const SkinDraw& s = d.skins[order[k]];
        inst[k][0] = float(s.row), inst[k][1] = 0, inst[k][2] = 0, inst[k][3] = 0;
        inst[k][4] = s.tint.x, inst[k][5] = s.tint.y, inst[k][6] = s.tint.z, inst[k][7] = s.flash;
    }
    glBindBuffer(GL_ARRAY_BUFFER, vboSkin_);
    glBufferSubData(GL_ARRAY_BUFFER, 0, GLsizeiptr(sizeof(float) * 8 * size_t(at)), inst);
    if (shadow) {
        glUseProgram(pShadowSkinned_);
        glUniformMatrix4fv(skLight_, 1, GL_FALSE, d.lightVP.m);
        glActiveTexture(GL_TEXTURE0);
        glBindTexture(GL_TEXTURE_2D, texBones_);
    } else {
        bindLit(pSkinned_);
        glActiveTexture(GL_TEXTURE3);
        glBindTexture(GL_TEXTURE_2D, texBones_);
        glUniform3f(kFaction_, d.faction.x, d.faction.y, d.faction.z);
        glUniform1f(kGlow_, d.glowGain);
    }
    for (int k = 0; k < at;) {
        const SkinDraw& s0 = d.skins[order[k]];
        const GpuMesh& g = meshes_[s0.mesh];
        const int lod = minv(s0.lod, g.lods - 1);
        int e = k + 1;
        while (e < at && d.skins[order[e]].mesh == s0.mesh && minv(d.skins[order[e]].lod, g.lods - 1) == lod) ++e;
        glBindVertexArray(g.vao);
        glBindBuffer(GL_ARRAY_BUFFER, vboSkin_);
        const size_t base = size_t(k) * 32;
        glEnableVertexAttribArray(5);
        glVertexAttribPointer(5, 4, GL_FLOAT, GL_FALSE, 32, (void*)base);
        glDisableVertexAttribArray(6);
        glVertexAttrib4f(6, 0, 0, 0, 1);
        glEnableVertexAttribArray(7);
        glVertexAttribPointer(7, 4, GL_FLOAT, GL_FALSE, 32, (void*)(base + 16));
        if (!shadow) glUniform4fv(kMats_, 8, &g.mats[0][0]);
        glDrawElementsInstanced(GL_TRIANGLES, GLsizei(g.count[lod]), GL_UNSIGNED_SHORT, (void*)(size_t(g.first[lod]) * 2), e - k);
        ++drawCalls_;
        k = e;
    }
    glBindVertexArray(0);
}

void Renderer::drawFx(const FxInst* inst, int n, bool additive) {
    if (n <= 0 || !texFx_) return;
    n = minv(n, kMaxFx);
    glBindBuffer(GL_ARRAY_BUFFER, vboFx_);
    glBufferData(GL_ARRAY_BUFFER, sizeof(FxInst) * kMaxFx, nullptr, GL_STREAM_DRAW);
    glBufferSubData(GL_ARRAY_BUFFER, 0, GLsizeiptr(sizeof(FxInst) * size_t(n)), inst);
    glUseProgram(pFx_);
    glUniform1f(fxAdd_, additive ? 1.0f : 0.0f);
    glUniform2f(fxAtlasSize_, float(fxW_), float(fxH_));
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D, texFx_);
    glBindVertexArray(vaoFx_);
    glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, n);
    glBindVertexArray(0);
    ++drawCalls_;
}

void Renderer::drawUi(const UiBatch& b, float opacity) {
    if (b.quads() == 0) return;
    glBindBuffer(GL_ARRAY_BUFFER, vboText_);
    glBufferData(GL_ARRAY_BUFFER, sizeof(UiVertex) * UiBatch::kMaxQuads * 4, nullptr, GL_STREAM_DRAW);
    glBufferSubData(GL_ARRAY_BUFFER, 0, GLsizeiptr(sizeof(UiVertex) * size_t(b.quads()) * 4), b.vertices());
    glUseProgram(pText_);
    glUniform1f(uTextSpread_, fontSpread());
    glUniform1f(uTextOpacity_, opacity);
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D, atlas_);
    for (int i = 0; i < 4; ++i) {
        glActiveTexture(GLenum(GL_TEXTURE1 + i));
        glBindTexture(GL_TEXTURE_2D, uiImg_[i]);
    }
    glActiveTexture(GL_TEXTURE0);
    glBindVertexArray(vaoText_);
    glDrawElements(GL_TRIANGLES, b.quads() * 6, GL_UNSIGNED_SHORT, nullptr);
    glBindVertexArray(0);
    ++drawCalls_;
}

void Renderer::draw(const FrameDraw& d, GLuint fbo, int w, int h) {
    lines_.resetCounters();
    drawCalls_ = 0;
    if (w != w_ || h != h_) {
        w_ = w;
        h_ = h;
        post_.resize(w, h);
    }
    FrameUniforms fu = d.fu;
    fu.screen = V4(float(w), float(h), 1.0f / float(w), 1.0f / float(h));
    fu.hdr.x = post_.format().outScale;
    fu.hdr.y = float(tier_);
    fu.tiles = V4(float(kTilesX), float(kTilesY), float(kTilesX) / float(w), float(kTilesY) / float(h));
    fu.sunColor.w = 1.0f / float(shadowSize_);
    glBindBuffer(GL_UNIFORM_BUFFER, ubo_);
    glBufferData(GL_UNIFORM_BUFFER, sizeof(FrameUniforms), &fu, GL_DYNAMIC_DRAW);
    glBindBufferBase(GL_UNIFORM_BUFFER, kFrameBinding, ubo_);
    glBindBufferBase(GL_UNIFORM_BUFFER, kLightsBinding, uboLights_);
    binLights(d, w, h);
    // The bone texture's rows in use.
    if (d.boneRows > 0) {
        glBindTexture(GL_TEXTURE_2D, texBones_);
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, kBoneCols, minv(d.boneRows, kBoneRows), GL_RGBA, GL_FLOAT, bones_);
    }
    glDisable(GL_CULL_FACE);

    // 1. The sun's shadow map (Medium, High).
    if (tier_ > 0) {
        shadow_.bind();
        glEnable(GL_DEPTH_TEST);
        glDepthFunc(GL_LESS);
        glDepthMask(GL_TRUE);
        glClearDepthf(1.0f);
        glClear(GL_DEPTH_BUFFER_BIT);
        // a slope-scaled offset: big, gently curved props (roots, trunks, rocks) shadowed themselves whole without it
        glEnable(GL_POLYGON_OFFSET_FILL);
        glPolygonOffset(2.5f, 8.0f);
        drawMeshes(d, true);
        glDisable(GL_POLYGON_OFFSET_FILL);
    }
    // 2. Stamps into the battlefield layer.
    if (fieldDirty_ || d.stampCount > 0) {
        field_.bind();
        glDisable(GL_DEPTH_TEST);
        if (fieldDirty_) {
            glClearColor(0, 0, 0, 0);
            glClear(GL_COLOR_BUFFER_BIT);
            fieldDirty_ = false;
        }
        if (d.stampCount > 0 && texFx_) {
            const int n = minv(d.stampCount, kMaxFx);
            glBindBuffer(GL_ARRAY_BUFFER, vboFx_);
            glBufferData(GL_ARRAY_BUFFER, sizeof(FxInst) * kMaxFx, nullptr, GL_STREAM_DRAW);
            glBufferSubData(GL_ARRAY_BUFFER, 0, GLsizeiptr(sizeof(FxInst) * size_t(n)), d.stamps);
            glEnable(GL_BLEND);
            glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
            glUseProgram(pStamp_);
            glUniform2f(stAtlasSize_, float(fxW_), float(fxH_));
            glActiveTexture(GL_TEXTURE0);
            glBindTexture(GL_TEXTURE_2D, texFx_);
            glBindVertexArray(vaoStamp_);
            glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, n);
            glBindVertexArray(0);
            glDisable(GL_BLEND);
            ++drawCalls_;
        }
    }

    // 3. The scene, HDR: the ground, the meshes, then the effects.
    post_.scene.bind();
    glDepthMask(GL_TRUE);
    const float s = post_.format().outScale;
    glClearColor(d.clear.x * s, d.clear.y * s, d.clear.z * s, 1.0f);
    glClearDepthf(1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LESS);
    glDisable(GL_BLEND);
    if (d.ground && texAlbedo_) {
        bindLit(pGround_);
        glActiveTexture(GL_TEXTURE3);
        glBindTexture(GL_TEXTURE_2D_ARRAY, texAlbedo_);
        glActiveTexture(GL_TEXTURE4);
        glBindTexture(GL_TEXTURE_2D_ARRAY, texNrh_);
        glActiveTexture(GL_TEXTURE5);
        glBindTexture(GL_TEXTURE_2D, texSplat_);
        glActiveTexture(GL_TEXTURE6);
        glBindTexture(GL_TEXTURE_2D, field_.color);
        glUniform4f(gRect_, d.groundRect.x, d.groundRect.y, d.groundRect.z, d.groundRect.w);
        glBindVertexArray(vaoEmpty_);
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
        ++drawCalls_;
    }
    drawMeshes(d, false);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
    drawFx(d.fxAlpha, d.fxAlphaCount, false);
    glBlendFunc(GL_ONE, GL_ONE);
    drawFx(d.fxAdd, d.fxAddCount, true);
    glDisable(GL_BLEND);
    glDisable(GL_DEPTH_TEST);
    glActiveTexture(GL_TEXTURE0);

    // The lens, into the output.
    post_.finish(fbo, w, h, d.comp, d.frameIndex);

    // The HUD's light and the UI's panels over the tone-mapped image.
    glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    glViewport(0, 0, w, h);
    glEnable(GL_BLEND);
    if (d.ui) {
        glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        drawUi(*d.ui, d.uiOpacity);
    }
    glBlendFunc(GL_ONE, GL_ONE);
    if (d.hudGlows) lines_.drawGlows(*d.hudGlows, true);
    if (d.hudLines) lines_.drawCapsules(*d.hudLines, true);
    if (d.uiTop) {
        glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        drawUi(*d.uiTop, d.uiOpacity);
    }
    glDisable(GL_BLEND);
    drawCalls_ += lines_.drawCalls() + 6;
    checkGl("Renderer::draw");
}

}  // namespace sq
