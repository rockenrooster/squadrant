#include "game/fx.h"

#include <cmath>
#include <cstring>

#include "core/log.h"

namespace sq {

namespace {
V3 randUnit(Rng& r) {
    for (;;) {
        const V3 v{r.range(-1, 1), r.range(-1, 1), r.range(-1, 1)};
        const float l = dot(v, v);
        if (l > 1e-3f && l <= 1.0f) return v * (1.0f / std::sqrt(l));
    }
}
}  // namespace

int Fx::sprite(const char* name) const {
    for (int i = 0; i < spriteCount_; ++i)
        if (!std::strcmp(sprites_[i].name, name)) return i;
    return -1;
}

bool Fx::init(const FxSprite* s, int n, int atlasW, int atlasH, int budget, const FxLook& look) {
    look_ = look;
    budget_ = clampv(budget, 64, kMaxParticles);
    spriteCount_ = 0;
    for (int i = 0; i < n && spriteCount_ < 64; ++i) {
        Sprite& o = sprites_[spriteCount_++];
        std::memcpy(o.name, s[i].name, sizeof o.name);
        const float fw = float(s[i].w) / float(s[i].cols), fh = float(s[i].h) / float(s[i].rows);
        o.u0 = float(s[i].x) / float(atlasW);
        o.v0 = float(s[i].y) / float(atlasH);
        o.du = fw / float(atlasW);
        o.dv = fh / float(atlasH);
        o.cols = s[i].cols;
        o.frames = s[i].frames;
        o.fps = s[i].fps;
        o.px = s[i].pivotX;
        o.py = s[i].pivotY;
        o.additive = s[i].blend == 0;
    }
    sFire_ = sprite("fire"), sSmoke_ = sprite("smoke"), sExplosion_ = sprite("explosion"), sSplash_ = sprite("splash");
    sFlash_ = sprite("flash"), sGlow_ = sprite("glow"), sRing_ = sprite("ring"), sSpark_ = sprite("spark"), sTracer_ = sprite("tracer");
    sBolt_ = sprite("bolt"), sGoo_ = sprite("goo"), sScorch_ = sprite("scorch"), sCasing_ = sprite("casing_decal");
    sSpore_ = sprite("spore"), sShard_ = sprite("shard");
    const bool ok = sFire_ >= 0 && sSmoke_ >= 0 && sExplosion_ >= 0 && sSplash_ >= 0 && sFlash_ >= 0 && sGlow_ >= 0 && sRing_ >= 0 &&
                    sSpark_ >= 0 && sTracer_ >= 0 && sBolt_ >= 0 && sGoo_ >= 0 && sScorch_ >= 0 && sCasing_ >= 0 && sSpore_ >= 0;
    if (!ok) SQ_ERR("fx: the atlas lacks a sprite the effects use");
    clear();
    return ok;
}

void Fx::clear() {
    count_ = 0;
    lightCount_ = 0;
    stampsPendingCount_ = 0;
    decalCount_ = decalAddCount_ = 0;
}

Fx::Particle* Fx::spawn() {
    if (count_ >= budget_) return nullptr;  // the tier's budget: count goes, never kind (ART_DIRECTION 6)
    Particle& p = parts_[count_++];
    p = Particle{};
    p.frame = 255;
    p.alpha = 1;
    p.color = {1, 1, 1};
    return &p;
}

void Fx::light(V3 pos, float strength, float at, float range, V3 color, float life) {
    if (lightCount_ >= kMaxLights) return;
    // "strength times the sun at `at` metres": lit.glsl's attenuation is 1 / (d^2 + 1) (the window is near 1 there).
    lights_[lightCount_++] = {pos, color, strength * look_.sun * (at * at + 1.0f), range, 0, life};
}

void Fx::muzzle(V3 pos, V3 dir, float scale, V3 tint, bool heavy) {
    if (Particle* p = spawn()) {
        p->pos = pos;
        p->dir = dir;
        p->size = 0.9f * scale;
        p->life = heavy ? 0.05f : 0.034f;
        p->sprite = u8(sFlash_);
        p->kind = u8(FxKind::Oriented);
        p->frame = u8(rng_.rangei(0, 3));
        p->additive = true;
        p->color = lerp(V3{1, 0.9f, 0.7f}, tint, 0.25f) * look_.flashGain;
    }
    light(pos + dir * 0.4f + V3{0, 0, 0.25f}, heavy ? look_.heavy : look_.muzzle, look_.muzzleAt, heavy ? look_.heavyRange : look_.muzzleRange,
          lerp(V3{1, 0.72f, 0.35f}, tint, 0.2f), heavy ? 0.05f : 0.034f);
}

void Fx::tracer(V3 from, V3 to, V3 color, float speed) {
    Particle* p = spawn();
    if (!p) return;
    const V3 d = to - from;
    const float len = length(d);
    if (len < 1e-3f) return;
    p->pos = from;
    p->vel = d * (speed / len);
    p->life = len / speed;
    p->size = 0.07f;
    p->streak = minv(2.0f, len * 0.5f);
    p->sprite = u8(sTracer_);
    p->kind = u8(FxKind::Streak);
    p->frame = 0;
    p->additive = true;
    p->color = color * look_.tracerGain;
}

void Fx::fireStream(V3 origin, V3 dir, float length, float dt) {
    // ~30 puffs a second (TECH_SPEC 9: the Leaf Blower's streamPuffsPerSecond), riding the jet and growing; lights along it.
    fireCarry_ += dt * 34.0f;
    const V3 side = normalize(cross(dir, {0, 0, 1}));
    while (fireCarry_ >= 1.0f) {
        fireCarry_ -= 1.0f;
        if (Particle* p = spawn()) {
            const float speed = rng_.range(11.0f, 14.0f);
            p->pos = origin + dir * rng_.range(0.0f, 0.3f);
            p->vel = (dir + side * rng_.range(-0.12f, 0.12f) + V3{0, 0, rng_.range(0.0f, 0.08f)}) * speed;
            p->life = length / speed;
            p->size = rng_.range(0.45f, 0.65f);
            p->grow = 3.2f;
            p->drag = 0.6f;
            p->rot = rng_.range(0, 6.28f);
            p->spin = rng_.range(-3.0f, 3.0f);
            p->sprite = u8(sFire_);
            p->kind = u8(FxKind::Billboard);
            p->additive = true;
            p->color = V3{1, 0.85f, 0.7f} * (look_.addGain * 0.9f);
        }
        if (rng_.f01() < 0.25f) smoke(origin + dir * length * rng_.range(0.75f, 1.0f) + V3{0, 0, 0.8f}, 1.0f, 1.4f, V3{0, 0, 0.9f} + dir * 1.5f);
    }
    for (int k = 0; k < 3; ++k)
        light(origin + dir * (length * (0.15f + 0.35f * float(k))) + V3{0, 0, 0.7f}, look_.fire, look_.fireAt, look_.fireRange,
              {1.0f, 0.45f, 0.1f}, 0.0f);
}

void Fx::smoke(V3 pos, float size, float life, V3 vel) {
    if (Particle* p = spawn()) {
        p->pos = pos;
        p->vel = vel;
        p->life = life;
        p->size = size;
        p->grow = size * 0.8f;
        p->drag = 0.5f;
        p->rot = rng_.range(0, 6.28f);
        p->spin = rng_.range(-0.6f, 0.6f);
        p->sprite = u8(sSmoke_);
        p->kind = u8(FxKind::Billboard);
        p->alpha = 0.85f;
        p->lit = true;
        p->color = {1, 1, 1};
    }
}

void Fx::explosion(V3 pos, float radius) {
    if (Particle* p = spawn()) {
        p->pos = pos + V3{0, 0, radius * 0.35f};
        p->life = 16.0f / 30.0f;
        p->size = radius * 2.0f;
        p->rot = rng_.range(0, 6.28f);
        p->sprite = u8(sExplosion_);
        p->kind = u8(FxKind::Billboard);
        p->additive = true;
        p->color = V3{1, 1, 1} * (look_.addGain * 1.3f);
    }
    sparks(pos + V3{0, 0, 0.4f}, 22, {1, 0.75f, 0.35f}, 9.0f);
    for (int k = 0; k < 5; ++k)
        smoke(pos + randUnit(rng_) * radius * 0.4f + V3{0, 0, radius * 0.5f}, radius * 0.7f, rng_.range(1.6f, 2.4f),
              V3{rng_.range(-0.6f, 0.6f), rng_.range(-0.6f, 0.6f), rng_.range(0.6f, 1.4f)});
    ring(pos + V3{0, 0, 0.05f}, radius * 1.4f, {1, 0.6f, 0.25f}, 0.35f);
    light(pos + V3{0, 0, 1.0f}, look_.explosion, look_.explosionAt, look_.explosionRange, {1.0f, 0.55f, 0.18f}, look_.explosionSeconds);
    stampScorch(pos, radius * 1.4f);
}

void Fx::sparks(V3 pos, int n, V3 color, float speed) {
    for (int i = 0; i < n; ++i) {
        Particle* p = spawn();
        if (!p) return;
        V3 d = randUnit(rng_);
        d.z = std::fabs(d.z) * 0.8f + 0.1f;
        p->pos = pos;
        p->vel = normalize(d) * (speed * rng_.range(0.4f, 1.0f));
        p->life = rng_.range(0.18f, 0.45f);
        p->size = 0.045f;
        p->streak = 0.045f;  // seconds of travel the streak shows
        p->gravity = 14.0f;
        p->drag = 1.2f;
        p->sprite = u8(sSpark_);
        p->kind = u8(FxKind::Streak);
        p->frame = 0;
        p->additive = true;
        p->color = color * (look_.addGain * 1.5f);
    }
    light(pos, look_.spark, 1.0f, look_.sparkRange, color, 0.034f);
}

void Fx::splash(V3 pos, V3 color, float size) {
    if (Particle* p = spawn()) {
        p->pos = pos;
        p->life = 8.0f / 24.0f;
        p->size = size;
        p->rot = rng_.range(0, 6.28f);
        p->sprite = u8(sSplash_);
        p->kind = u8(FxKind::Billboard);
        p->color = color;
    }
    glow(pos, size * 0.8f, color * 0.6f, 0.12f);
}

void Fx::bolt(V3 a, V3 b, V3 color, bool lit) {
    if (Particle* p = spawn()) {
        p->pos = b;
        p->dir = a - b;  // the streak runs from the head back along this
        p->life = 0.034f;
        p->size = (rng_.f01() < 0.5f ? 1.0f : -1.0f) * 0.32f;  // mirrored every other: the jag changes each redraw
        p->streak = -1;  // fixed length: dir
        p->sprite = u8(sBolt_);
        p->kind = u8(FxKind::Streak);
        p->frame = 0;
        p->additive = true;
        p->color = color * look_.boltGain;
    }
    if (lit) light(b + V3{0, 0, 0.3f}, look_.bolt, 1.0f, look_.boltRange, color, 0.034f);
}

void Fx::flame(V3 pos, float size) {
    if (Particle* p = spawn()) {
        p->pos = pos;
        p->vel = {rng_.range(-0.3f, 0.3f), rng_.range(-0.3f, 0.3f), rng_.range(1.2f, 2.2f)};
        p->life = rng_.range(0.3f, 0.5f);
        p->size = size;
        p->grow = -size;  // (it narrows as it climbs: half its size at the end at most)
        p->rot = rng_.range(0, 6.28f);
        p->spin = rng_.range(-2.0f, 2.0f);
        p->sprite = u8(sFire_);
        p->kind = u8(FxKind::Billboard);
        p->additive = true;
        p->color = V3{1, 0.85f, 0.7f} * (look_.addGain * 0.8f);
    }
}

void Fx::comet(V3 from, V3 to, float seconds, V3 color, float size) {
    const float len = length(to - from);
    if (len < 1e-3f || seconds <= 0) return;
    if (Particle* p = spawn()) {
        p->pos = from;
        p->vel = (to - from) * (1.0f / seconds);  // (no drag: it arrives on time)
        p->life = seconds;
        p->size = size;
        p->sprite = u8(sGlow_);
        p->kind = u8(FxKind::Billboard);
        p->frame = 0;
        p->additive = true;
        p->color = color * look_.addGain;
    }
    tracer(from, to, color * 0.6f, len / seconds);
}

void Fx::glow(V3 pos, float size, V3 color, float life, V3 vel) {
    if (Particle* p = spawn()) {
        p->pos = pos;
        p->vel = vel;
        p->drag = vel.x != 0 || vel.y != 0 || vel.z != 0 ? 1.0f : 0.0f;
        p->life = life;
        p->size = size;
        p->sprite = u8(sGlow_);
        p->kind = u8(FxKind::Billboard);
        p->frame = 0;
        p->additive = true;
        p->color = color * look_.addGain;
    }
}

void Fx::casing(V3 pos, V3 dir) {
    if (Particle* p = spawn()) {
        p->pos = pos;
        p->vel = dir * rng_.range(2.0f, 3.5f) + V3{0, 0, rng_.range(2.5f, 4.0f)};
        p->life = 1.2f;
        p->size = 0.11f;
        p->gravity = 14.0f;
        p->rot = rng_.range(0, 6.28f);
        p->spin = rng_.range(-18.0f, 18.0f);
        p->sprite = u8(sCasing_);
        p->kind = u8(FxKind::Billboard);
        p->frame = 0;
        p->lit = true;
        p->stampOnLand = true;
        p->color = {1, 1, 1};
    }
}

void Fx::ring(V3 pos, float radius, V3 color, float life) {
    if (Particle* p = spawn()) {
        p->pos = pos;
        p->life = life;
        p->size = radius * 0.4f;
        p->grow = radius * 1.6f / maxv(life, 0.01f);
        p->sprite = u8(sRing_);
        p->kind = u8(FxKind::Flat);
        p->frame = 0;
        p->additive = true;
        p->color = color * look_.addGain;
    }
}

void Fx::stamp(int sprite, int frame, V3 pos, float size, float rot, V3 color, float alpha) {
    if (stampsPendingCount_ >= kMaxStamps || sprite < 0) return;
    emit(stampsPending_[stampsPendingCount_++], sprite, frame, pos, size, color, alpha, FxKind::Flat, {}, rot, false);
}

void Fx::stampGoo(V3 pos, float size, V3 color) { stamp(sGoo_, rng_.rangei(0, 3), pos, size, rng_.range(0, 6.28f), color, 0.9f); }
void Fx::stampScorch(V3 pos, float size) { stamp(sScorch_, rng_.rangei(0, 1), pos, size, rng_.range(0, 6.28f), {1, 1, 1}, 0.85f); }

void Fx::weather(int count, V3 color, V3 drift, float size) {
    // Motes in a box round the camera's target: kept at `count`, each lives a few seconds, carried by `drift` (m/s); a
    // falling kind starts higher so it reaches the ground.
    int have = 0;
    for (int i = 0; i < count_; ++i)
        if (parts_[i].sprite == sSpore_) ++have;
    const float top = drift.z < -0.5f ? 9.0f : 4.5f;
    for (int k = have; k < count; ++k) {
        Particle* p = spawn();
        if (!p) return;
        p->pos = camTarget_ + V3{rng_.range(-16, 16), rng_.range(-10, 12), rng_.range(0.3f, top)};
        p->vel = drift + V3{rng_.range(-0.25f, 0.25f), rng_.range(-0.25f, 0.25f), rng_.range(0.0f, 0.18f)};
        p->life = rng_.range(3.0f, 6.0f);
        p->size = rng_.range(0.5f, 1.0f) * size;
        p->sprite = u8(sSpore_);
        p->kind = u8(FxKind::Billboard);
        p->frame = 0;
        p->additive = true;
        p->color = color * (look_.addGain * 0.5f);
    }
}

void Fx::update(float dt, V3 camTarget) {
    camTarget_ = camTarget;
    for (int i = 0; i < count_;) {
        Particle& p = parts_[i];
        p.age += dt;
        if (p.age >= p.life) {
            if (p.stampOnLand) stamp(p.sprite, 0, {p.pos.x, p.pos.y, 0}, p.size, p.rot, {0.9f, 0.85f, 0.75f}, 1.0f);
            p = parts_[--count_];
            continue;
        }
        p.vel.z -= p.gravity * dt;
        p.vel = p.vel * maxv(0.0f, 1.0f - p.drag * dt);
        p.pos = p.pos + p.vel * dt;
        if (p.gravity > 0 && p.pos.z < 0.03f) {  // a bounce, then rest
            p.pos.z = 0.03f;
            p.vel = V3{p.vel.x * 0.4f, p.vel.y * 0.4f, -p.vel.z * 0.3f};
            p.spin *= 0.3f;
        }
        p.size += p.grow * dt;
        p.rot += p.spin * dt;
        ++i;
    }
    for (int i = 0; i < lightCount_;) {
        lights_[i].age += dt;
        if (lights_[i].age > lights_[i].life) {
            lights_[i] = lights_[--lightCount_];
            continue;
        }
        ++i;
    }
}

void Fx::emit(FxInst& o, int si, int frame, V3 pos, float size, V3 color, float alpha, FxKind kind, V3 dir, float rot, bool lit) const {
    const Sprite& s = sprites_[si];
    frame = clampv(frame, 0, s.frames - 1);
    const float u0 = s.u0 + s.du * float(frame % s.cols), v0 = s.v0 + s.dv * float(frame / s.cols);
    o.a[0] = pos.x, o.a[1] = pos.y, o.a[2] = pos.z, o.a[3] = size;
    o.b[0] = color.x, o.b[1] = color.y, o.b[2] = color.z, o.b[3] = alpha;
    o.c[0] = u0, o.c[1] = v0, o.c[2] = u0 + s.du, o.c[3] = v0 + s.dv;
    o.d[0] = dir.x, o.d[1] = dir.y, o.d[2] = dir.z, o.d[3] = float(int(kind) + (lit ? 8 : 0));
    o.e[0] = s.px, o.e[1] = s.py, o.e[2] = rot, o.e[3] = 0;
}

void Fx::decal(const char* name, int frame, V3 pos, float size, float rot, V3 color, float alpha, bool additive) {
    const int si = sprite(name);
    if (si < 0) return;
    if (additive) {
        if (decalAddCount_ < kMaxDecals) emit(decalsAdd_[decalAddCount_++], si, frame, pos, size, color, alpha, FxKind::Flat, {}, rot, false);
    } else if (decalCount_ < kMaxDecals) {
        emit(decals_[decalCount_++], si, frame, pos, size, color, alpha, FxKind::Flat, {}, rot, false);
    }
}

void Fx::decalRect(const char* name, V3 pos, float width, float length, float rot, V3 color, float alpha, bool additive) {
    const int si = sprite(name);
    if (si < 0) return;
    FxInst* o = nullptr;
    if (additive && decalAddCount_ < kMaxDecals) o = &decalsAdd_[decalAddCount_++];
    else if (!additive && decalCount_ < kMaxDecals) o = &decals_[decalCount_++];
    if (!o) return;
    emit(*o, si, 0, pos, width, color, alpha, FxKind::Flat, {}, rot, false);
    o->e[3] = length / maxv(width, 1e-3f);
}

void Fx::standing(const char* name, V3 pos, float width, float height, V3 color, float alpha) {
    const int si = sprite(name);
    if (si < 0 || decalAddCount_ >= kMaxDecals) return;
    emit(decalsAdd_[decalAddCount_++], si, 0, pos, width, color * look_.addGain, alpha, FxKind::Standing, {0, 0, height}, 0, false);
}

void Fx::spot(const char* name, V3 pos, float size, V3 color, float alpha) {
    const int si = sprite(name);
    if (si < 0 || decalAddCount_ >= kMaxDecals) return;
    emit(decalsAdd_[decalAddCount_++], si, 0, pos, size, color * look_.addGain, alpha, FxKind::Billboard, {}, 0, false);
}

void Fx::build(const LightIn* fixedLights, int fixedCount) {
    // Decals first (under), then the particles; each to its blend's list.
    alphaCount_ = addCount_ = 0;
    for (int i = 0; i < decalCount_; ++i) alpha_[alphaCount_++] = decals_[i];
    for (int i = 0; i < decalAddCount_; ++i) add_[addCount_++] = decalsAdd_[i];
    decalCount_ = decalAddCount_ = 0;
    for (int i = 0; i < count_; ++i) {
        const Particle& p = parts_[i];
        const Sprite& s = sprites_[p.sprite];
        const float t = p.age / p.life;
        const int frame = p.frame != 255 ? p.frame : minv(s.frames - 1, int(t * float(s.frames)));
        float alpha = p.alpha;
        if (p.sprite == sSpore_ || p.sprite == sGlow_ || p.sprite == sRing_) alpha *= minv(1.0f, (p.life - p.age) * 3.0f) * minv(1.0f, p.age * 4.0f);
        if (p.sprite == sTracer_ || p.sprite == sSpark_) alpha *= 1.0f - t * t;
        V3 dir = p.dir;
        FxKind kind = FxKind(p.kind);
        if (kind == FxKind::Streak && p.streak > 0) {
            // a streak of the travel over `streak` seconds (sparks) or of a fixed length (tracers: streak metres)
            const float sp = length(p.vel);
            const float len = p.sprite == sTracer_ ? p.streak : sp * p.streak;
            dir = sp > 1e-4f ? p.vel * (-len / sp) : V3{};
        }
        FxInst& o = p.additive ? add_[addCount_++] : alpha_[alphaCount_++];
        emit(o, p.sprite, frame, p.pos, p.size, p.color, alpha, kind, dir, p.rot, p.lit);
    }
    stampOutCount_ = stampsPendingCount_;
    std::memcpy(stampOut_, stampsPending_, sizeof(FxInst) * size_t(stampsPendingCount_));
    stampsPendingCount_ = 0;
    lightOutCount_ = 0;
    for (int i = 0; i < fixedCount && lightOutCount_ < kMaxLights; ++i) lightOut_[lightOutCount_++] = fixedLights[i];
    for (int i = 0; i < lightCount_ && lightOutCount_ < kMaxLights; ++i) {
        const TimedLight& L = lights_[i];
        const float fade = L.life > 0.06f ? 1.0f - L.age / L.life : 1.0f;
        lightOut_[lightOutCount_++] = {L.pos, L.range, L.color * (L.intensity * maxv(fade, 0.0f))};
    }
    // Lights that live one frame (a fire stream's) are emitted again by their owner each frame.
    for (int i = 0; i < lightCount_;) {
        if (lights_[i].life <= 0.0f) {
            lights_[i] = lights_[--lightCount_];
            continue;
        }
        ++i;
    }
}

}  // namespace sq
