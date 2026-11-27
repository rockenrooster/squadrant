#include "gfx/renderer.h"

#include <cstddef>
#include <cstring>
#include <initializer_list>

#include "core/log.h"
#include "gfx/shader.h"

namespace sq {

bool Renderer::init(int w, int h, const char* fontText, u32 fontSize) {
    w_ = w;
    h_ = h;
    const HdrFormat fmt = detectHdrFormat();
    SQ_LOG("renderer: HDR target %s", fmt.name);
    // The Frame block first: WebGL refuses any draw while a program's uniform block has no buffer.
    glGenBuffers(1, &ubo_);
    glBindBuffer(GL_UNIFORM_BUFFER, ubo_);
    {
        FrameUniforms zero;
        std::memset(&zero, 0, sizeof zero);
        glBufferData(GL_UNIFORM_BUFFER, sizeof(FrameUniforms), &zero, GL_DYNAMIC_DRAW);
    }
    glBindBufferBase(GL_UNIFORM_BUFFER, kFrameBinding, ubo_);
    if (!post_.init(w, h, fmt) || !lines_.init() || !font_.init(fontText, fontSize)) return false;

    pGround_ = buildProgram("ground.vert", "ground.frag");
    pMesh_ = buildProgram("mesh.vert", "mesh.frag");
    if (!pGround_ || !pMesh_) return false;
    gRect_ = glGetUniformLocation(pGround_, "uRect");
    gBase_ = glGetUniformLocation(pGround_, "uBase");
    mModel_ = glGetUniformLocation(pMesh_, "uModel");
    mMats_ = glGetUniformLocation(pMesh_, "uMats");
    mSeat_ = glGetUniformLocation(pMesh_, "uSeat");
    mFaction_ = glGetUniformLocation(pMesh_, "uFaction");
    glGenVertexArrays(1, &vaoEmpty_);

    // The UI's panels and small text (GLOWTIDE's signed-distance batch).
    const char* atlasSampler[] = {"uAtlas"};
    pText_ = buildProgram("text.vert", "text.frag", atlasSampler, 1);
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
        g.mats[i][3] = float(mt.flags);
    }
    checkGl("Renderer::addMesh");
    return meshCount_++;
}

void Renderer::destroy() {
    post_.destroy();
    lines_.destroy();
    for (int i = 0; i < meshCount_; ++i) {
        GpuMesh& g = meshes_[i];
        if (g.vao) glDeleteVertexArrays(1, &g.vao);
        for (GLuint* b : {&g.vbo, &g.ibo})
            if (*b) glDeleteBuffers(1, b);
        g = GpuMesh{};
    }
    meshCount_ = 0;
    for (GLuint* p : {&pText_, &pGround_, &pMesh_})
        if (*p) glDeleteProgram(*p), *p = 0;
    for (GLuint* b : {&ubo_, &vboText_, &iboQuads_})
        if (*b) glDeleteBuffers(1, b), *b = 0;
    for (GLuint* v : {&vaoText_, &vaoEmpty_})
        if (*v) glDeleteVertexArrays(1, v), *v = 0;
    if (atlas_) glDeleteTextures(1, &atlas_);
    atlas_ = 0;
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
    glBindBuffer(GL_UNIFORM_BUFFER, ubo_);
    glBufferData(GL_UNIFORM_BUFFER, sizeof(FrameUniforms), &fu, GL_DYNAMIC_DRAW);
    glBindBufferBase(GL_UNIFORM_BUFFER, kFrameBinding, ubo_);

    // The scene, HDR.
    post_.scene.bind();
    glDepthMask(GL_TRUE);
    const float s = post_.format().outScale;
    glClearColor(d.clear.x * s, d.clear.y * s, d.clear.z * s, 1.0f);
    glClearDepthf(1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LESS);
    glDisable(GL_BLEND);
    if (d.ground) {
        glUseProgram(pGround_);
        glUniform4f(gRect_, d.groundRect.x, d.groundRect.y, d.groundRect.z, d.groundRect.w);
        glUniform3f(gBase_, d.groundBase.x, d.groundBase.y, d.groundBase.z);
        glBindVertexArray(vaoEmpty_);
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
        ++drawCalls_;
    }
    if (d.meshCount > 0) {
        glUseProgram(pMesh_);
        glUniform3f(mFaction_, d.faction.x, d.faction.y, d.faction.z);
        for (int i = 0; i < d.meshCount; ++i) {
            const MeshDraw& md = d.meshes[i];
            if (md.mesh < 0 || md.mesh >= meshCount_) continue;
            const GpuMesh& g = meshes_[md.mesh];
            const int lod = clampv(md.lod, 0, g.lods - 1);
            glUniformMatrix4fv(mModel_, 1, GL_FALSE, md.model.m);
            glUniform4fv(mMats_, 8, &g.mats[0][0]);
            glUniform3f(mSeat_, md.seat.x, md.seat.y, md.seat.z);
            glBindVertexArray(g.vao);
            glDrawElements(GL_TRIANGLES, GLsizei(g.count[lod]), GL_UNSIGNED_SHORT, (void*)(size_t(g.first[lod]) * 2));
            ++drawCalls_;
        }
        glBindVertexArray(0);
    }
    glDisable(GL_DEPTH_TEST);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE);
    if (d.glows) lines_.drawGlows(*d.glows, false);
    if (d.lines) lines_.drawCapsules(*d.lines, false);
    glDisable(GL_BLEND);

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
    drawCalls_ += lines_.drawCalls() + 8;
    checkGl("Renderer::draw");
}

}  // namespace sq
