// Interface: every control is a pre-rendered Blender Cycles object moved by spring physics,
// and touching one plays its own Cycles scene in the main window.
#include "DistrhoUI.hpp"
#include "Assets.hpp"
#include "Params.hpp"
#include "Roller.hpp"
#include "UserPresets.hpp"
#include "nanovg.h"

#include <array>
#include <chrono>

START_NAMESPACE_DISTRHO

namespace {

using lofi::clampf;
using lofi::lerp;
using Pix = std::shared_ptr<const assets::Pixels>;

constexpr float kPi_ = 3.14159265f;
constexpr float kArc0 = 0.75f * kPi_, kArcSpan = 1.5f * kPi_;      // knob sweep: 270 degrees

double nowSec() {
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}
float approach(float y, float target, float dt, float tau) { return target + (y - target) * std::exp(-dt / tau); }
Color rgba(int r, int g, int b, int a) { return Color(r, g, b, float(a) / 255.f); }
float smoothstep(float x) { x = clampf(x, 0.f, 1.f); return x * x * (3.f - 2.f * x); }

struct Spring {
    float x = 0, v = 0;
    void step(float target, float dt, float k, float c) {
        for (int i = 0; i < 4; ++i) {                              // sub-steps keep stiff springs stable
            const float h = dt * 0.25f;
            v += (k * (target - x) - c * v) * h;
            x += v * h;
        }
    }
    bool still(float target) const { return std::fabs(target - x) < 2e-4f && std::fabs(v) < 2e-3f; }
};

constexpr uint32_t kKnobParam[] = {pDrop, pSustain, pDrive, pTone, pOvertones, pBowed, pChorus, pSpace, pMix,
                                   pLowpass, pWarmth, pRoom, pWow, pVinyl, pTape, pOutput,
                                   pTouch, pDouble, pWhammy, pEcho, pEchoTime, pEchoRepeats, pBurst, pGhost, pGlue};
constexpr int kKnobSwitch[] = {-1, -1, -1, -1, -1, -1, -1, -1, -1, pLowpassOn, pWarmthOn, pRoomOn, pWowOn, pVinylOn, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1};
static_assert(sizeof(kKnobSwitch) / sizeof(kKnobSwitch[0]) == sizeof(kKnobParam) / sizeof(kKnobParam[0]), "every knob needs a switch entry");
constexpr bool isRockKnob(int k) { return k < 9 || k >= 16; }          // the rest belong to the lofi row
enum Btn { bLowpass, bWarmth, bRoom, bWow, bVinyl, bPhone, bMode0, bMode1, bMode2, bPower, bPrev, bNext, bSync, bSwell, bDrift, bBig, kBtnTotal };
static_assert(sizeof(kKnobParam) / sizeof(kKnobParam[0]) == layout::kKnobCount, "knob table out of step with art/layout.py");
static_assert(bBig == layout::kButtonCount, "button table out of step with art/layout.py");

float toNorm(uint32_t p, float v) {
    const ParamDef& d = kParams[p];
    if (d.kind == Kind::Hertz) return std::log(v / d.min) / std::log(d.max / d.min);
    return (v - d.min) / (d.max - d.min);
}
float fromNorm(uint32_t p, float n) {
    const ParamDef& d = kParams[p];
    n = clampf(n, 0.f, 1.f);
    if (d.kind == Kind::Hertz) return d.min * std::pow(d.max / d.min, n);
    return d.min + n * (d.max - d.min);
}
float snapValue(uint32_t p, float v, bool fine) {
    if (fine) return v;
    switch (kParams[p].kind) {
        case Kind::Percent: return std::round(v);
        case Kind::Semis:   return p == pDrop || p == pGrainPitch ? std::round(v) : p == pWhammy ? v : std::round(v * 20.f) / 20.f;
        case Kind::Db:      return std::round(v * 2.f) / 2.f;
        default:            return v;
    }
}

} // namespace

class LofiUI : public UI {
public:
    LofiUI() : UI(DISTRHO_UI_DEFAULT_WIDTH, DISTRHO_UI_DEFAULT_HEIGHT) {
        const assets::Blob f = assets::find("font.ttf"), b = assets::find("bold.ttf");
        createFontFromMemory("ui", f.data, uint(f.size), false);
        createFontFromMemory("bold", b.data, uint(b.size), false);

        upload(panel, *assets::decode("panel.jpg"), IMAGE_GENERATE_MIPMAPS);
        for (int i = 0; i < layout::kKnobSheets; ++i) {
            char a[24], c[24];
            std::snprintf(a, sizeof a, "knob%d.jpg", i);
            std::snprintf(c, sizeof c, "knob%d.a.jpg", i);
            upload(knobSheet[i], *assets::decodeAlpha(a, c), IMAGE_GENERATE_MIPMAPS | IMAGE_PREMULTIPLIED);
        }
        upload(scratched, *assets::decode("glass.jpg"), IMAGE_GENERATE_MIPMAPS);
        upload(btnSheet, *assets::decodeAlpha("btn.jpg", "btn.a.jpg"), IMAGE_GENERATE_MIPMAPS | IMAGE_PREMULTIPLIED);
        upload(bigSheet, *assets::decodeAlpha("big.jpg", "big.a.jpg"), IMAGE_GENERATE_MIPMAPS | IMAGE_PREMULTIPLIED);

        for (uint32_t i = 0; i < kParamCount; ++i) values[i] = kParams[i].def;
        for (int i = 0; i < layout::kKnobCount; ++i) {
            knob[i].target = toNorm(kKnobParam[i], values[kKnobParam[i]]);
            knob[i].s.x = 0;                                       // sweep up from zero when the window opens
            knob[i].delay = 0.15f + 0.02f * float(i % 9);
        }
        mine = user::load();
        findPreset();
        for (auto& s : slotAB) s = sound();
        scene = sceneWanted = idleScene();
        last = nowSec();

        setGeometryConstraints(uint(layout::W * 0.55), uint(layout::H * 0.55), true);
        const double sf = getScaleFactor();
        if (sf > 1.0) setSize(uint(layout::W * sf), uint(layout::H * sf));
    }

protected:
    // ------------------------------------------------------------ host -> interface
    void parameterChanged(uint32_t i, float v) override {
        if (i >= kParamCount) return;
        if (isOutput(i)) { values[i] = v; return; }
        if (dragging >= 0 && kKnobParam[dragging] == i) return;     // the mouse wins while it holds the knob
        if (values[i] == v) return;
        values[i] = v;
        syncKnob(i);
        findPreset();
        dirty = true;
    }
    void programLoaded(uint32_t n) override { if (n < kPresetCount) applyPreset(int(n), false); }

    // ------------------------------------------------------------ animation clock
    void uiIdle() override {
        const double t = nowSec();
        if (drawStart > 0) { drawCost = std::min(t - drawStart, 0.25); drawEnd = t; drawStart = 0; }
        if (drawCost > 0.025 && t - drawEnd < drawCost * 0.7) return;   // slow or missing GPU: leave the host some time
        const float dt = float(std::min(t - last, 0.1));
        if (dt < 0.010f) return;
        last = t;
        if (animate(dt, t) || dirty) { dirty = false; repaint(); }
    }

    // ------------------------------------------------------------ mouse
    bool onMouse(const MouseEvent& ev) override {
        const float x = float(ev.pos.getX()) / scale(), y = float(ev.pos.getY()) / scale();
        if (ev.button != 1 && ev.button != 3) return false;
        dirty = true;
        if (!ev.press) return release();

        if (menuOpen) {
            const int row = menuRow(x, y);
            if (row == kSaveRow) { menuOpen = false; dying = -1; startNaming(); return true; }
            if (row >= int(kPresetCount) && ev.button == 3) {        // right-click twice deletes one of your own
                if (dying == row) { user::remove(mine[size_t(row) - kPresetCount]); mine = user::load(); dying = -1; hoverRow = -1; findPreset(); }
                else dying = row;
                return true;
            }
            menuOpen = false; dying = -1;
            if (row >= 0) applyPreset(row, true);
            return true;
        }
        if (inGrip(x, y)) { sizing = true; return true; }
        const int chip = chipAt(x, y);
        if (naming && chip != layout::kChip_save) { naming = false; if (chip < 0) return true; }

        if (candyOpen && inside(layout::kHero, x, y)) { pressCandy(x, y, ev.button == 3 || (ev.mod & kModifierControl)); return true; }
        if (fourOpen && inside(layout::kHero, x, y)) { pressFour(x, y, ev.button == 3 || (ev.mod & kModifierControl)); return true; }
        if (analogOpen && inside(layout::kHero, x, y)) { pressAnalog(x, y, ev.button == 3 || (ev.mod & kModifierControl)); return true; }
        if (grainsOpen && inside(layout::kHero, x, y)) { pressGrains(x, y, ev.button == 3 || (ev.mod & kModifierControl)); return true; }
        const int b = buttonAt(x, y);
        if (b >= 0) { pressButton(b); return true; }
        if (chip >= 0) { pressChip(chip, x, ev.button == 3 || (ev.mod & kModifierControl)); return true; }

        const int k = knobAt(x, y);
        if (k >= 0) {
            const uint32_t p = kKnobParam[k];
            const double t = nowSec();
            const bool twice = k == lastKnob && t - lastPress < 0.35;
            lastKnob = k; lastPress = t;
            if (twice || ev.button == 3 || (ev.mod & kModifierControl)) {
                editParameter(p, true);
                setValue(p, kParams[p].def);
                editParameter(p, false);
                lastPress = 0;
                touch(k, 1.f);
                return true;
            }
            dragging = k;
            dragNorm = toNorm(p, values[p]);
            dragX = x; dragY = y;
            editParameter(p, true);
            touch(k, 0.35f);
            return true;
        }
        if (inside(layout::kDisplay, x, y)) { menuOpen = true; hoverRow = dying = -1; scrollRow = 0; mine = user::load(); findPreset(); return true; }
        if (inside(layout::kHero, x, y)) { kick(1.f); return true; }   // tap the picture: pluck it
        return false;
    }

    bool onMotion(const MotionEvent& ev) override {
        const float x = float(ev.pos.getX()) / scale(), y = float(ev.pos.getY()) / scale();
        if (sizing) {
            const float want = clampf(std::max(x / layout::W, y / layout::H) * scale(), 0.55f, 3.f);
            pendingScale = want;
            return true;
        }
        if (grainDrag >= 0) { dragGrains(x, y); return true; }
        if (partDrag >= 0) { dragAnalog(x); return true; }
        if (fourDrag >= 0) { dragFour(x); return true; }
        if (candyDrag >= 0) { dragCandy(x); return true; }
        if (dragging >= 0) {
            const bool fine = (ev.mod & kModifierShift) != 0;
            const float d = ((dragY - y) + (x - dragX) * 0.6f) / (fine ? 1400.f : 190.f);
            dragX = x; dragY = y;
            const uint32_t p = kKnobParam[dragging];
            const float before = toNorm(p, values[p]);
            dragNorm = clampf(dragNorm + d, 0.f, 1.f);
            setValue(p, snapValue(p, fromNorm(p, dragNorm), fine));
            scrub += (toNorm(p, values[p]) - before) * 14.f;
            touch(dragging, 0.f);
            return true;
        }
        const int hk = menuOpen ? -1 : knobAt(x, y), hb = menuOpen ? -1 : buttonAt(x, y);
        if (hk != hoverKnob || hb != hoverBtn) { hoverKnob = hk; hoverBtn = hb; dirty = true; }
        if (menuOpen) { const int r = menuRow(x, y); if (r != hoverRow) { hoverRow = r; dirty = true; } }
        const int hg = grainsOpen && !menuOpen ? grainAt(x, y) : -1;
        if (hg != hoverGrain) { hoverGrain = hg; dirty = true; }
        const int ha = analogOpen && !menuOpen ? partAt(x, y) : -1;
        if (ha != hoverPart) { hoverPart = ha; dirty = true; }
        const int hf = fourOpen && !menuOpen ? fourAt(x, y) : -1;
        if (hf != hoverFour) { hoverFour = hf; dirty = true; }
        const int hy = candyOpen && !menuOpen ? candyAt(x, y) : -1;
        if (hy != hoverCandy) { hoverCandy = hy; dirty = true; }
        const int hc = menuOpen ? -1 : chipAt(x, y);
        if (hc != hoverChip) { hoverChip = hc; dirty = true; if (hc == layout::kChip_random || hc == layout::kChip_vary) roller.warm(values); }      // a head start
        const MouseCursor c = inGrip(x, y) ? kMouseCursorUpLeftDownRight : hk >= 0 ? kMouseCursorUpDown
                            : (hb >= 0 || hc >= 0 || hg >= 0 || hoverRow >= 0 || inside(layout::kDisplay, x, y)) ? kMouseCursorHand : kMouseCursorArrow;
        if (c != cursor) { cursor = c; setCursor(c); }
        return false;
    }

    bool onScroll(const ScrollEvent& ev) override {
        const float x = float(ev.pos.getX()) / scale(), y = float(ev.pos.getY()) / scale();
        const float dy = float(ev.delta.getY());
        if (dy == 0.f) return false;
        if (menuOpen) {
            scrollRow = std::max(0, std::min(int(mine.size()) - kMenuRows + 2, scrollRow - (dy > 0 ? 1 : -1)));
            dirty = true;
            return true;
        }
        if (analogOpen && scrollAnalog(x, y, dy)) return true;
        if (fourOpen && scrollFour(x, y, dy)) return true;
        if (candyOpen && scrollCandy(x, y, dy)) return true;
        if (grainsOpen && scrollGrains(x, y, dy, (ev.mod & kModifierShift) != 0)) return true;
        const int k = knobAt(x, y);
        if (k < 0) {
            if (!inside(layout::kDisplay, x, y)) return false;
            stepPreset(dy > 0 ? -1 : 1);
            return true;
        }
        const uint32_t p = kKnobParam[k];
        const bool fine = (ev.mod & kModifierShift) != 0;
        const float before = values[p];
        float step = p == pDrop && !fine ? 1.f / 12.f : fine ? 0.004f : 0.025f;
        float v = snapValue(p, fromNorm(p, toNorm(p, before) + dy * step), fine);
        editParameter(p, true);
        setValue(p, v);
        editParameter(p, false);
        scrub += (toNorm(p, values[p]) - toNorm(p, before)) * 14.f;
        touch(k, 0.25f);
        return true;
    }

    // ------------------------------------------------------------ drawing
    void onNanoDisplay() override {
        drawStart = nowSec();
        const float s = scale();
        NanoVG::scale(s, s);
        drawImage(panel, 0, 0, layout::W, layout::H, 1.f);
        drawHero();
        drawMeter();
        drawDisplay();
        for (int i = 0; i < layout::kKnobCount; ++i) drawKnob(i);
        for (int i = 0; i < kBtnTotal; ++i) drawButton(i);
        drawChips();
        drawTools();
        if (menuFade > 0.01f) drawMenu();
        drawGrip();
    }

private:
    struct KnobState { Spring s; float target = 0, delay = 0, hover = 0, touch = 0, live = 1; };
    struct BtnState { Spring press; float lamp = 0, hover = 0, ring = 1; bool down = false; };
    struct Slot { NanoImage img; int scene = -1, frame = -1; };

    float values[kParamCount] = {};
    KnobState knob[layout::kKnobCount];
    BtnState btn[kBtnTotal];
    NanoImage panel, scratched, knobSheet[layout::kKnobSheets], btnSheet, bigSheet, meterTex;
    int meterFrame = -1;
    Pix meterCache[layout::kMeterFrames];
    Slot slot[5];                                                  // current a/b, previous a/b, strings at rest
    assets::FrameBank bank;

    int scene = 0, sceneWanted = 0, prevScene = -1;
    float sceneFade = 1, phase = 0, prevPhase = 0, vib = 0, scrub = 0, speed = 0, zoom = 0;
    Spring needle, zoomSpring;
    float power = 0, rockLamp = 0, level = 0, inLevel = 0, flash = 0;
    float caption = 0, menuFade = 0;
    char capTitle[32] = "", capValue[32] = "";
    double drawStart = 0, drawEnd = 0, drawCost = 0;
    double last = 0, lastTouch = -100, lastPress = 0, clock = 0;
    int dragging = -1, lastKnob = -1, hoverKnob = -1, hoverBtn = -1, hoverRow = -1, hoverChip = -1;
    float chipHover[layout::kChipCount] = {}, matchLamp = 0, voicePulse = 0, learnBar = 0;
    double learnStart = 0;
    float dragNorm = 0, dragX = 0, dragY = 0, pendingScale = 0;
    bool sizing = false, menuOpen = false, dirty = true;
    int preset = -1;
    bool presetEdited = false;
    std::vector<user::Preset> mine;                                // the player's own presets
    std::vector<float> slotAB[2];
    int ab = 0, dying = -1, scrollRow = 0;
    bool naming = false, untouched = true, usedB = false;
    std::string newName;
    Spring cents;
    Roller roller;
    int rolling = 0, pastAt = -1;                                  // 1 a new sound is on its way, 2 a variation
    std::string diceName;
    float tunerFade = 0, tunerHeard = 0;
    bool grainsOpen = false;                                       // the granular screen over the picture
    float grainFade = 0, grainDue = 0, freezeLamp = 0;
    int grainDrag = -1, hoverGrain = -1;
    bool analogOpen = false;                                       // the overtone screen over the picture
    float analogFade = 0, barsFor[4] = {-1, -1, -1, -1};
    double barsAt = 0;
    int partDrag = -1, hoverPart = -1, partLast = -1;
    static constexpr int kBars = 11;                               // overtones 2 to 12
    Spring bar[2][kBars];
    float barTo[2][kBars] = {};
    lofi::Analog bench;
    bool fourOpen = false;                                         // the four-track over the picture
    float fourFade = 0, fourLamp[3] = {}, reel = 0, curve[64] = {}, curveFor[4] = {-99, -99, -99, -99}, lights = 0;
    int fourDrag = -1, hoverFour = -1, fourLast = -1;
    bool candyOpen = false;                                        // the nine textures over the picture
    float candyFade = 0, candyGlow[9] = {}, candyBeat = 0;
    int candyDrag = -1, hoverCandy = -1, candyLast = -1;
    struct Speck { float x = 0, y = 0, vx = 0, vy = 0, r = 0, age = 1, life = 1; bool back = false; } specks[72];
    lofi::Noise dice;
    int tunerNote = 0;
    MouseCursor cursor = kMouseCursorArrow;

    float scale() const { return float(getWidth()) / float(layout::W); }
    static bool inside(const layout::Rect& r, float x, float y) { return x >= r.x && y >= r.y && x < r.x + r.w && y < r.y + r.h; }
    static bool inGrip(float x, float y) { return x > layout::W - 24 && y > layout::H - 24; }

    void upload(NanoImage& img, const assets::Pixels& p, int flags) {
        img = createImageFromRawMemory(uint(p.w), uint(p.h), p.rgba.data(), flags, kImageFormatRGBA);
    }

    // ------------------------------------------------------------ hit testing
    static void btnPos(int b, float& x, float& y, float& r) {
        if (b == bBig) { x = layout::kBigX; y = layout::kBigY; r = layout::kBigD * 0.5f; }
        else { x = layout::kButtons[b].x; y = layout::kButtons[b].y; r = layout::kBtnD * 0.5f; }
    }
    int buttonAt(float x, float y) const {
        for (int b = 0; b < kBtnTotal; ++b) {
            float bx, by, r;
            btnPos(b, bx, by, r);
            if (std::hypot(x - bx, y - by) < r + (b == bBig ? 2.f : 6.f)) return b;
        }
        return -1;
    }
    int knobAt(float x, float y) const {
        for (int k = 0; k < layout::kKnobCount; ++k)
            if (std::hypot(x - layout::kKnobs[k].x, y - layout::kKnobs[k].y) < layout::kKnobD * 0.5f + 7.f) return k;
        return -1;
    }

    // ------------------------------------------------------------ state changes
    void setValue(uint32_t p, float v) {
        v = clampf(v, kParams[p].min, kParams[p].max);
        if (values[p] == v) return;
        values[p] = v;
        setParameterValue(p, v);
        syncKnob(p);
        findPreset();
        dirty = true;
    }
    void syncKnob(uint32_t p) {
        for (int i = 0; i < layout::kKnobCount; ++i)
            if (kKnobParam[i] == p) knob[i].target = clampf(toNorm(p, values[p]), 0.f, 1.f);
    }
    void toggle(uint32_t p) {
        editParameter(p, true);
        setValue(p, values[p] > 0.5f ? 0.f : 1.f);
        editParameter(p, false);
    }
    bool on(uint32_t p) const { return values[p] > 0.5f; }

    void say(const char* title, const char* value) {
        std::snprintf(capTitle, sizeof capTitle, "%s", title);
        std::snprintf(capValue, sizeof capValue, "%s", value);
        caption = 1.6f;
    }
    void show(int s) { lastTouch = clock; sceneWanted = s; }
    void kick(float a) { vib = std::min(1.2f, vib + a); scrub += a * 1.5f; zoomSpring.v += a * 0.5f; lastTouch = clock; dirty = true; }
    void touch(int k, float a) {
        char v[32];
        valueText(kKnobParam[k], v, sizeof v);
        say(layout::kKnobs[k].label, v);
        knob[k].touch = 1.f;
        show(layout::kKnobs[k].hero);
        kick(a);
        vib = std::max(vib, 0.45f);
    }
    bool release() {
        bool used = false;
        if (sizing) { sizing = false; used = true; }
        if (grainDrag >= 0) { for (uint32_t p : {grainParam(grainDrag, 0), grainParam(grainDrag, 1)}) if (p != kParamCount) editParameter(p, false); grainDrag = -1; used = true; }
        if (candyDrag >= 0) { editParameter(kCandy + uint32_t(candyDrag), false); candyDrag = -1; used = true; }
        if (fourDrag >= 0) { editParameter(fourParam(fourDrag), false); fourDrag = -1; used = true; }
        if (partDrag >= 0) { editParameter(kAnalog + uint32_t(partDrag), false); partDrag = -1; used = true; }
        if (dragging >= 0) {
            const uint32_t p = kKnobParam[dragging];
            if (p == pWhammy) { setValue(p, 0.f); touch(dragging, 0.8f); }        // let go of the bar and it springs back
            editParameter(p, false); dragging = -1; used = true;
        }
        for (auto& b : btn) { used |= b.down; b.down = false; }
        return used;
    }
    void pressButton(int b) {
        btn[b].down = true;
        btn[b].ring = 0;
        const char* state = nullptr;
        const char* title = "";
        const auto flip = [&](uint32_t p, const char* n) { toggle(p); title = n; state = on(p) ? "ON" : "OFF"; };
        switch (b) {
            case bLowpass: flip(pLowpassOn, "LOW-PASS"); break;
            case bWarmth:  flip(pWarmthOn, "WARMTH"); break;
            case bRoom:    flip(pRoomOn, "ROOM"); break;
            case bWow:     flip(pWowOn, "WOW / FLUTTER"); break;
            case bVinyl:   flip(pVinylOn, "VINYL NOISE"); break;
            case bPhone:   flip(pPhoneOn, "PHONE"); break;
            case bPower:   toggle(pBypass); title = "POWER"; state = on(pBypass) ? "BYPASSED" : "ON"; break;
            case bBig:     flip(pRockOn, "ROCKMAN"); flash = 1.f; break;
            case bMode0: case bMode1: case bMode2: {
                editParameter(pMode, true);
                setValue(pMode, float(b - bMode0));
                editParameter(pMode, false);
                static const char* n[] = {"CLEAN", "EDGE", "DISTORTION"};
                title = "ROCKMAN MODE"; state = n[b - bMode0];
                break;
            }
            case bSync:    flip(pEchoSync, "ECHO SYNC"); break;
            case bSwell:   flip(pSwell, "SWELL"); break;
            case bDrift: flip(pDrift, "DRIFT"); break;
            case bPrev: stepPreset(-1); return;
            case bNext: stepPreset(1); return;
        }
        if (state) say(title, state);
        show(b == bBig ? int(layout::kHero_strings) : int(layout::kButtons[b].hero));
        kick(b == bBig ? 1.f : 0.6f);
    }

    // ------------------------------------------------------------ keyboard: only while naming a preset
    bool onCharacterInput(const CharacterInputEvent& ev) override {
        if (!naming) return false;
        if (ev.character >= 32 && ev.character < 127) {
            if (untouched) newName.clear();                          // typing replaces the suggestion
            untouched = false;
            if (newName.size() < 28) newName += char(ev.character);
        }
        dirty = true;
        return true;
    }
    bool onKeyboard(const KeyboardEvent& ev) override {
        if (!naming) return false;
        if (!ev.press) return true;
        if (ev.key == kKeyBackspace) { untouched = false; if (!newName.empty()) newName.pop_back(); }
        else if (ev.key == kKeyEnter || ev.key == 13) finishNaming();
        else if (ev.key == kKeyEscape) { naming = false; caption = 0.4f; }
        dirty = true;
        return true;
    }

    // ------------------------------------------------------------ tools: compare, save, tune
    void pressChip(int c, float x, bool alt) {
        switch (c) {
            case layout::kChip_voice: stepVoice(alt || x < kVoiceChip.x + kVoiceChip.w * 0.5f ? -1 : 1); break;
            case layout::kChip_match: pressMatch(alt); break;
            case layout::kChip_ab:
                slotAB[ab] = sound();
                if (!usedB) slotAB[1] = slotAB[0];                       // B starts as a copy of A
                usedB = true;
                ab ^= 1;
                applySound(slotAB[ab]);
                findPreset();
                say("COMPARE", ab ? "B" : "A");
                show(idleScene()); kick(0.6f);
                break;
            case layout::kChip_copy:
                slotAB[ab ^ 1] = sound();
                usedB = true;
                say("COPIED", ab ? "B to A" : "A to B");
                show(idleScene()); kick(0.4f);
                break;
            case layout::kChip_save:
                if (naming) finishNaming(); else startNaming();
                break;
            case layout::kChip_tuner:
                editParameter(pTunerOn, true); setValue(pTunerOn, on(pTunerOn) ? 0.f : 1.f); editParameter(pTunerOn, false);
                tunerHeard = 0;
                grainsOpen = analogOpen = fourOpen = candyOpen = false;
                show(layout::kHero_strings);
                break;
            case layout::kChip_random: {
                const layout::Rect& r = layout::kChips[c];
                if (x < r.x + 24.f) travel(-1); else if (x > r.x + r.w - 24.f) travel(1); else roll(1);
                break;
            }
            case layout::kChip_vary: roll(2); break;
            case layout::kChip_grains:
                grainsOpen = !grainsOpen; analogOpen = fourOpen = candyOpen = false;
                if (grainsOpen) tunerOff();
                show(layout::kHero_ripple); kick(0.5f);
                break;
            case layout::kChip_candy:
                candyOpen = !candyOpen; grainsOpen = analogOpen = fourOpen = false;
                if (candyOpen) tunerOff();
                show(layout::kHero_ripple); kick(0.5f);
                break;
            case layout::kChip_four:
                fourOpen = !fourOpen; grainsOpen = analogOpen = candyOpen = false;
                if (fourOpen) tunerOff();
                show(layout::kHero_cassette); kick(0.5f);
                break;
            case layout::kChip_analog:
                analogOpen = !analogOpen; grainsOpen = fourOpen = candyOpen = false;
                if (analogOpen) { tunerOff(); barsFor[0] = -1; }
                show(layout::kHero_leds); kick(0.5f);
                break;
        }
    }
    // ------------------------------------------------------------ the dice
    using Sound = std::vector<float>;                              // one value for each of soundParams()
    struct Past { Sound s; std::string name; int preset; bool edited; };
    std::vector<Past> past;                                        // everything rolled while the window is open, and what came before it
    void keepPast() {                                                // the sound now, before it changes
        const Past p{sound(), diceName, preset, presetEdited};
        if (pastAt >= 0 && pastAt < int(past.size())) past[size_t(pastAt)] = p;
        else { past.push_back(p); pastAt = int(past.size()) - 1; }
    }
    void roll(int kind) {
        if (rolling) return;
        roller.warm(values);
        if (kind == 2) roller.askVariation(values);
        rolling = kind;
        lastTouch = clock;
        kick(0.7f);
        pollDice();
    }
    void pollDice() {
        if (!rolling) return;
        dice::Roll r;
        if (rolling == 2) {
            const int got = roller.takeVariation(r);
            if (got == 0) return;
            if (got < 0) { rolling = 0; say("VARY", "Nothing close enough"); return; }
            const std::string was = preset >= 0 || !diceName.empty() ? presetName(preset) : "My Sound";
            r.name = nextOf(was);
        } else if (!roller.take(r)) return;
        keepPast();
        const bool rockWasOff = values[pRockOn] < 0.5f;
        for (uint32_t i = 0; i < kParamCount; ++i) if (dice::touches(i) || (i == pDrop && rockWasOff && rolling == 1)) put(i, r.v[i], true);
        put(pGrainFreeze, 0.f, true);
        landed(rolling == 2 ? "VARIATION" : "RANDOM", r.name, -1, false);
        past.resize(size_t(pastAt + 1));
        past.push_back({sound(), diceName, preset, presetEdited});
        if (past.size() > 100) past.erase(past.begin());
        pastAt = int(past.size()) - 1;
        Roller::remember(r.print);
        rolling = 0;
        roller.warm(values);
    }
    void travel(int d) {
        if (rolling || past.empty() || pastAt + d < 0 || pastAt + d >= int(past.size())) return;
        keepPast();
        pastAt += d;
        const Past p = past[size_t(pastAt)];
        applySound(p.s);
        landed(d < 0 ? "BACK" : "FORWARD", p.name, p.preset, p.edited);
    }
    void landed(const char* title, const std::string& name, int which, bool edited) {
        for (int k = 0; k < layout::kKnobCount; ++k) knob[k].delay = 0.018f * float(k < 9 ? k : k < 16 ? k - 9 : k - 16);
        diceName = name; preset = which; presetEdited = edited;
        say(title, presetName(which));
        show(idleScene());
        flash = 0.5f; kick(0.9f);
    }
    // "Amber Dust" -> "Amber Dust 2" -> "Amber Dust 3"
    static std::string nextOf(const std::string& s) {
        const size_t gap = s.find_last_of(' ');
        if (gap != std::string::npos && gap + 1 < s.size() && s.find_first_not_of("0123456789", gap + 1) == std::string::npos && s.size() - gap < 5) return s.substr(0, gap + 1) + std::to_string(std::atoi(s.c_str() + gap + 1) + 1);
        return s.substr(0, 25) + " 2";
    }

    void startNaming() {
        grainsOpen = analogOpen = fourOpen = candyOpen = false;
        const bool rolled = preset < 0 && !diceName.empty();
        const std::string base = (preset >= int(kPresetCount) && presetEdited) || rolled ? "" : preset >= 0 ? presetName(preset) : "My Sound";
        if (base.empty()) newName = presetName(preset);              // editing one of your own: suggest overwriting it
        else for (int n = 2; n < 1000; ++n) {
            newName = base + " " + std::to_string(n);
            bool taken = false;
            for (const auto& p : mine) taken |= p.name == newName;
            if (!taken) break;
        }
        naming = untouched = true;
        getWindow().focus();
        show(idleScene());
        dirty = true;
    }
    void finishNaming() {
        naming = false;
        while (!newName.empty() && newName.back() == ' ') newName.pop_back();
        if (newName.empty()) { say("SAVE PRESET", "Needs a name"); return; }
        if (!user::save(newName, values)) { say("SAVE PRESET", "Could not write the file"); return; }
        mine = user::load();
        for (size_t i = 0; i < mine.size(); ++i) if (mine[i].name == newName) { preset = int(kPresetCount + i); presetEdited = false; }
        say("SAVED", newName.c_str());
        flash = 0.7f; kick(0.8f);
    }
    void valueText(uint32_t p, char* v, size_t n) const {
        if (p == pEchoTime) {
            if (on(pEchoSync)) std::snprintf(v, n, "%s", kEchoSteps[echoStep(values[p])].name);
            else std::snprintf(v, n, "%.0f ms", double(echoMs(values[p])));
        } else if (p == pTouch || p == pDouble) {
            const float d = values[p] - 50.f;
            if (std::fabs(d) < 0.5f) std::snprintf(v, n, "%s", p == pTouch ? "AS PLAYED" : "AS VOICED");
            else if (p == pDouble && values[p] < 0.5f) std::snprintf(v, n, "MONO");
            else std::snprintf(v, n, "%+.0f", double(d * 2.f));
        } else formatValue(p, values[p], v, n);
    }
    void drawTools() {
        static const char* names[] = {"", "", "", "", "SAVE", "TUNER", "GRAINS", "RANDOM", "VARY", "ANALOG", "4-TRACK", "CANDY"};
        save();
        fontFace("bold"); fontSize(10.f); textAlign(ALIGN_CENTER | ALIGN_MIDDLE);
        for (int c = layout::kChip_ab; c < layout::kChipCount; ++c) {
            const layout::Rect& r = layout::kChips[c];
            const bool lit = (c == layout::kChip_tuner && on(pTunerOn)) || (c == layout::kChip_save && naming) || (c == layout::kChip_grains && (grainsOpen || values[pGrains] > 0.f)) || (c == layout::kChip_analog && (analogOpen || values[pTube] + values[pTapeHeat] + values[pIron] > 0.f)) || (c == layout::kChip_four && (fourOpen || on(pFour))) || (c == layout::kChip_candy && (candyOpen || anyCandy()));
            const float cx = r.x + r.w * 0.5f, cy = r.y + r.h * 0.5f + 0.5f, h = chipHover[c];
            const float unsaved = c == layout::kChip_save && presetEdited && !naming ? 0.55f : 0.f;      // glows once there is something to keep
            drawChip(r, h, lit ? 1.f : unsaved);
            const int a = int(255 * (0.62f + 0.38f * std::max(h, lit ? 1.f : unsaved)));
            if (c == layout::kChip_ab) {
                for (int k = 0; k < 2; ++k) {
                    const float q = r.w * 0.25f, x = cx + (k ? q : -q);
                    if (k == ab) { beginPath(); roundedRect(x - q + 2, r.y + 2.5f, 2 * q - 4, r.h - 5, 7); fillColor(rgba(255, 112, 44, 170)); fill(); }
                    fillColor(k == ab ? Color(255, 236, 218) : rgba(255, 196, 150, a * 2 / 3));
                    text(x, cy, k ? "B" : "A", nullptr);
                }
                continue;
            }
            if (c == layout::kChip_random) {                         // arrows through what was rolled so far
                for (int d = -1; d <= 1; d += 2) {
                    const bool can = d < 0 ? pastAt > 0 : pastAt + 1 < int(past.size());
                    const float ax = cx + float(d) * (r.w * 0.5f - 12.f);
                    beginPath(); moveTo(ax - float(d) * 2.5f, cy - 4.5f); lineTo(ax + float(d) * 2.5f, cy); lineTo(ax - float(d) * 2.5f, cy + 4.5f);
                    strokeColor(rgba(255, 150, 95, can ? int(150 + 105 * h) : 45)); strokeWidth(1.6f); lineCap(ROUND); stroke();
                }
            }
            if ((c == layout::kChip_random && rolling == 1) || (c == layout::kChip_vary && rolling == 2)) {
                for (int k = 0; k < 3; ++k) { beginPath(); circle(cx + float(k - 1) * 11.f, cy, 2.f + 1.4f * std::max(0.f, float(std::sin(clock * 9.0 - k * 0.9)))); fillColor(rgba(255, 190, 140, 255)); fill(); }
                continue;
            }
            fillColor(rgba(255, 214, 180, a));
            text(cx, cy, c == layout::kChip_copy ? (ab ? "COPY B>A" : "COPY A>B") : c == layout::kChip_save && naming ? "DONE" : names[c], nullptr);
        }
        restore();
    }
    void drawNaming(const layout::Rect& r) {
        beginPath(); rect(r.x, r.y, r.w, r.h); fillColor(rgba(8, 6, 10, 170)); fill();
        textAlign(ALIGN_CENTER | ALIGN_MIDDLE); fontFace("bold");
        fontSize(12.5f); textLetterSpacing(2.2f); fillColor(Color(255, 158, 104));
        text(r.x + r.w * 0.5f, r.y + r.h * 0.5f - 46, "NAME THIS SOUND", nullptr);
        textLetterSpacing(0.f); fontSize(32.f); fillColor(Color(246, 236, 222));
        const std::string s = newName + (std::fmod(clock, 1.0) < 0.55 ? "|" : " ");
        if (untouched) {                                             // shown selected, like in any text field
            Rectangle<float> b;
            const float w = textBounds(0, 0, newName.c_str(), nullptr, b);
            beginPath(); roundedRect(r.x + (r.w - w) * 0.5f - 8, r.y + r.h * 0.5f - 22, w + 14, 42, 5); fillColor(rgba(255, 112, 44, 110)); fill();
            fillColor(Color(246, 236, 222));
        }
        text(r.x + r.w * 0.5f, r.y + r.h * 0.5f, s.c_str(), nullptr);
        fontFace("ui"); fontSize(13.f); fillColor(rgba(236, 226, 214, 170));
        text(r.x + r.w * 0.5f, r.y + r.h * 0.5f + 44, "Type a name, then press Enter or click Done. Esc cancels.", nullptr);
    }
    // ------------------------------------------------------------ the granular screen
    // 0 the cloud itself (size across, density up), 1-4 sliders, 5 freeze, 6 close
    enum { gCloud, gAmount, gPitch, gScatter, gReverse, gFreeze, gClose, gTotal };
    static layout::Rect grainRect(int g) {
        const layout::Rect& h = layout::kHero;
        const float w = (h.w - 52) * 0.5f, x0 = h.x + 18, x1 = x0 + w + 16;
        switch (g) {
            case gCloud:   return {h.x + 18, h.y + 40, h.w - 36, 142};
            case gAmount:  return {x0, h.y + 196, w, 28};
            case gPitch:   return {x1, h.y + 196, w, 28};
            case gScatter: return {x0, h.y + 232, w, 28};
            case gReverse: return {x1, h.y + 232, w, 28};
            case gFreeze:  return {x0, h.y + 270, h.w - 36, 30};
            default:       return {h.x + h.w - 46, h.y + 8, 30, 26};
        }
    }
    static uint32_t grainParam(int g, int axis) {
        if (g == gCloud) return axis ? uint32_t(pGrainRate) : uint32_t(pGrainSize);
        return axis || g < 0 ? uint32_t(kParamCount) : g == gAmount ? uint32_t(pGrains) : g == gPitch ? uint32_t(pGrainPitch) : g == gScatter ? uint32_t(pGrainScatter) : g == gReverse ? uint32_t(pGrainReverse) : uint32_t(kParamCount);
    }
    static int grainAt(float x, float y) { for (int g = 0; g < gTotal; ++g) if (inside(grainRect(g), x, y)) return g; return -1; }
    void pressGrains(float x, float y, bool resetIt) {
        const int g = grainAt(x, y);
        lastTouch = clock;
        if (g < 0) return;
        if (g == gClose) { grainsOpen = false; return; }
        if (g == gFreeze) {
            toggle(pGrainFreeze);
            if (on(pGrainFreeze) && values[pGrains] < 5.f) { editParameter(pGrains, true); setValue(pGrains, 60.f); editParameter(pGrains, false); }     // or there would be nothing to hear
            return;
        }
        const double t = nowSec();
        const bool twice = t - lastPress < 0.35 && grainLast == g;
        grainLast = g; lastPress = t;
        for (int a = 0; a < 2; ++a) {
            const uint32_t p = grainParam(g, a);
            if (p == kParamCount) continue;
            editParameter(p, true);
            if (twice || resetIt) { setValue(p, kParams[p].def); editParameter(p, false); }
        }
        if (twice || resetIt) { lastPress = 0; return; }
        grainDrag = g;
        dragGrains(x, y);
    }
    int grainLast = -1;
    void dragGrains(float x, float y) {
        const layout::Rect r = grainRect(grainDrag);
        lastTouch = clock;
        const float nx = clampf((x - r.x - 6) / (r.w - 12), 0.f, 1.f), ny = clampf(1.f - (y - r.y - 6) / (r.h - 12), 0.f, 1.f);
        setValue(grainParam(grainDrag, 0), snapValue(grainParam(grainDrag, 0), fromNorm(grainParam(grainDrag, 0), nx), false));
        if (grainDrag == gCloud) setValue(pGrainRate, fromNorm(pGrainRate, ny));
    }
    bool scrollGrains(float x, float y, float dy, bool fine) {
        const int g = grainAt(x, y);
        if (g < 0 || grainParam(g, 0) == kParamCount) return inside(layout::kHero, x, y);
        const uint32_t p = grainParam(g, g == gCloud && !fine ? 1 : 0);
        const float step = p == pGrainPitch ? 1.f / 24.f : 0.03f;
        editParameter(p, true); setValue(p, snapValue(p, fromNorm(p, toNorm(p, values[p]) + (dy > 0 ? step : -step)), false)); editParameter(p, false);
        return true;
    }
    void moveSpecks(float dt) {
        const layout::Rect r = grainRect(gCloud);
        const bool alive = on(pGrainFreeze) || inLevel > 0.004f || level > 0.004f;
        const float rate = grainRate(values[pGrainRate]), sec = 0.001f * grainMs(values[pGrainSize]), sc = values[pGrainScatter] * 0.01f;
        grainDue += dt * rate * (alive ? 1.f : 0.25f);                // idles gently when nothing plays
        for (Speck& s : specks) {
            if (s.age < 1.f) { s.age += dt / s.life; s.x += s.vx * dt; s.y += s.vy * dt; continue; }
            if (grainDue < 1.f) continue;
            grainDue -= 1.f;
            s.age = 0.f; s.life = clampf(0.25f + sec * 1.6f, 0.25f, 1.3f);
            s.back = dice.uni() * 100.f < values[pGrainReverse];
            const float hx = r.x + 6 + toNorm(pGrainSize, values[pGrainSize]) * (r.w - 12), hy = r.y + 6 + (1.f - toNorm(pGrainRate, values[pGrainRate])) * (r.h - 12);
            s.x = clampf(hx + dice.bi() * (10.f + sc * r.w * 0.55f), r.x + 4, r.x + r.w - 4);
            s.y = clampf(hy + dice.bi() * (8.f + sc * r.h * 0.55f), r.y + 4, r.y + r.h - 4);
            s.vx = (s.back ? -1.f : 1.f) * (on(pGrainFreeze) ? 6.f : 26.f); s.vy = -values[pGrainPitch] * 3.2f;
            s.r = 2.5f + 15.f * toNorm(pGrainSize, values[pGrainSize]);
        }
        grainDue = std::min(grainDue, 3.f);
    }
    void drawSlider(const layout::Rect& r, const char* name, const char* value, float n, float zero, bool live, float a) {
        const auto warm = [&](int alpha) { return rgba(255, 158, 104, int(float(alpha) * a)); };
        const auto pale = [&](int alpha) { return rgba(246, 236, 222, int(float(alpha) * a)); };
        const float x0 = r.x + 6, w = r.w - 12, yb = r.y + r.h - 6;
        fontFace("bold"); fontSize(10.5f); textAlign(ALIGN_LEFT | ALIGN_TOP); textLetterSpacing(1.2f); fillColor(warm(live ? 255 : 200)); text(x0, r.y + 2, name, nullptr);
        textLetterSpacing(0.f); textAlign(ALIGN_RIGHT | ALIGN_TOP); fontSize(12.f); fillColor(pale(230)); text(x0 + w, r.y + 1, value, nullptr);
        beginPath(); roundedRect(x0, yb - 1.5f, w, 3, 1.5f); fillColor(pale(50)); fill();
        beginPath(); roundedRect(x0 + w * std::min(zero, n), yb - 1.5f, std::max(1.f, w * std::fabs(n - zero)), 3, 1.5f); fillColor(warm(255)); fill();
        beginPath(); circle(x0 + w * n, yb, live ? 6.5f : 5.f); fillColor(pale(245)); fill();
    }
    void drawClose(const layout::Rect& q, bool live, float a) {
        const float qx = q.x + q.w * 0.5f, qy = q.y + q.h * 0.5f;
        beginPath(); moveTo(qx - 6, qy - 6); lineTo(qx + 6, qy + 6); moveTo(qx + 6, qy - 6); lineTo(qx - 6, qy + 6); strokeColor(rgba(246, 236, 222, int((live ? 255.f : 160.f) * a))); strokeWidth(2.f); lineCap(ROUND); stroke();
    }

    void drawGrains(const layout::Rect& h) {
        const float a = smoothstep(grainFade), mix = values[pGrains] * 0.01f;
        const auto warm = [&](int alpha) { return rgba(255, 158, 104, int(float(alpha) * a)); };
        const auto pale = [&](int alpha) { return rgba(246, 236, 222, int(float(alpha) * a)); };
        save();
        beginPath(); rect(h.x, h.y, h.w, h.h); fillColor(rgba(8, 6, 10, int(196 * a))); fill();
        char v[24], u[24];
        fontFace("bold"); textAlign(ALIGN_LEFT | ALIGN_MIDDLE); fontSize(12.5f); textLetterSpacing(2.2f); fillColor(warm(255));
        text(h.x + 20, h.y + 22, "GRAINS", nullptr);
        textLetterSpacing(0.f); fontSize(12.f); fillColor(pale(190));
        formatValue(pGrainSize, values[pGrainSize], v, sizeof v); formatValue(pGrainRate, values[pGrainRate], u, sizeof u);
        char line[64]; std::snprintf(line, sizeof line, "%s long      %s", v, u);
        textAlign(ALIGN_CENTER | ALIGN_MIDDLE); text(h.x + h.w * 0.5f, h.y + 22, line, nullptr);

        const layout::Rect c = grainRect(gCloud);
        const Color cold(150, 205, 255), hot(255, 138, 70);
        beginPath(); roundedRect(c.x, c.y, c.w, c.h, 7); fillColor(rgba(0, 0, 0, int(120 * a))); fill();
        strokeColor(warm(hoverGrain == gCloud || grainDrag == gCloud ? 130 : 60)); strokeWidth(1.f); stroke();
        save(); intersectScissor(c.x + 1, c.y + 1, c.w - 2, c.h - 2);
        for (const Speck& s : specks) {
            if (s.age >= 1.f) continue;
            const float e = std::sin(3.14159f * s.age);
            Color k = freezeLamp > 0.5f ? cold : hot; if (s.back) k = Color(255, 92, 128);
            glow(s.x, s.y, 0.5f, s.r * (0.7f + 0.5f * e), k, e * a * (0.25f + 0.75f * mix));
            k.alpha = e * a * (0.35f + 0.65f * mix);
            beginPath(); circle(s.x, s.y, 1.4f + 0.10f * s.r); fillColor(k); fill();
        }
        const float hx = c.x + 6 + toNorm(pGrainSize, values[pGrainSize]) * (c.w - 12), hy = c.y + 6 + (1.f - toNorm(pGrainRate, values[pGrainRate])) * (c.h - 12);
        beginPath(); moveTo(hx, c.y); lineTo(hx, c.y + c.h); moveTo(c.x, hy); lineTo(c.x + c.w, hy); strokeColor(pale(36)); strokeWidth(1.f); stroke();
        beginPath(); circle(hx, hy, 8.f); strokeColor(pale(235)); strokeWidth(2.f); stroke();
        restore();
        fontFace("ui"); fontSize(10.5f); fillColor(pale(120));
        textAlign(ALIGN_RIGHT | ALIGN_BASELINE); text(c.x + c.w - 8, c.y + c.h - 7, "longer grains", nullptr);
        textAlign(ALIGN_LEFT | ALIGN_TOP); text(c.x + 8, c.y + 6, "more grains", nullptr);

        static const char* names[] = {"", "AMOUNT", "PITCH", "SCATTER", "REVERSE"};
        for (int g = gAmount; g <= gReverse; ++g) {
            const layout::Rect r = grainRect(g);
            const uint32_t p = grainParam(g, 0);
            if (g == gPitch) std::snprintf(v, sizeof v, std::fabs(values[p]) < 0.05f ? "as played" : "%+.3g st", double(values[p])); else formatValue(p, values[p], v, sizeof v);
            drawSlider(r, names[g], v, toNorm(p, values[p]), g == gPitch ? 0.5f : 0.f, hoverGrain == g || grainDrag == g, a);
        }
        const layout::Rect f = grainRect(gFreeze);
        const float z = freezeLamp;
        beginPath(); roundedRect(f.x, f.y, f.w, f.h, 7); fillColor(rgba(int(40 + 60 * z), int(34 + 110 * z), int(44 + 160 * z), int((120 + 60 * z) * a))); fill();
        strokeColor(z > 0.5f ? rgba(170, 215, 255, int(220 * a)) : pale(hoverGrain == gFreeze ? 130 : 70)); strokeWidth(1.2f); stroke();
        glow(f.x + f.w * 0.5f, f.y + f.h * 0.5f, 8, f.w * 0.5f, cold, 0.35f * z * a);
        fontFace("bold"); fontSize(13.f); textLetterSpacing(2.f); textAlign(ALIGN_CENTER | ALIGN_MIDDLE); fillColor(pale(245));
        text(f.x + f.w * 0.5f, f.y + f.h * 0.5f + 0.5f, z > 0.5f ? "FROZEN" : "FREEZE", nullptr);
        drawClose(grainRect(gClose), hoverGrain == gClose, a);
        restore();
    }

    // ------------------------------------------------------------ the overtone screen
    // 0-3 sliders: tube, tape, iron, life; 4 close. The bars are measured, not drawn by feel: two notes go through the real thing.
    void tunerOff() { if (on(pTunerOn)) { editParameter(pTunerOn, true); setValue(pTunerOn, 0.f); editParameter(pTunerOn, false); } }
    static layout::Rect partRect(int g) {
        const layout::Rect& h = layout::kHero;
        const float w = (h.w - 52) * 0.5f, x0 = h.x + 18, x1 = x0 + w + 16;
        return g == 4 ? layout::Rect{h.x + h.w - 46, h.y + 8, 30, 26} : layout::Rect{g & 1 ? x1 : x0, h.y + (g < 2 ? 228.f : 268.f), w, 28};
    }
    static int partAt(float x, float y) { for (int g = 0; g < 5; ++g) { const layout::Rect r = partRect(g); if (inside({r.x - 4, r.y - 2, r.w + 8, r.h + 8}, x, y)) return g; } return -1; }      // a little slack around the rails
    void pressAnalog(float x, float y, bool resetIt) {
        const int g = partAt(x, y);
        lastTouch = clock;
        if (g < 0) return;
        if (g == 4) { analogOpen = false; return; }
        const uint32_t p = kAnalog + uint32_t(g);
        const double t = nowSec();
        const bool twice = t - lastPress < 0.35 && partLast == g;
        partLast = g; lastPress = t;
        editParameter(p, true);
        if (twice || resetIt) { setValue(p, kParams[p].def); editParameter(p, false); lastPress = 0; return; }
        partDrag = g;
        dragAnalog(x);
    }
    void dragAnalog(float x) {
        const layout::Rect r = partRect(partDrag);
        lastTouch = clock;
        setValue(kAnalog + uint32_t(partDrag), std::round(100.f * clampf((x - r.x - 6) / (r.w - 12), 0.f, 1.f)));
    }
    bool scrollAnalog(float x, float y, float dy) {
        const int g = partAt(x, y);
        if (g < 0 || g > 3) return inside(layout::kHero, x, y);
        const uint32_t p = kAnalog + uint32_t(g);
        editParameter(p, true); setValue(p, clampf(values[p] + (dy > 0 ? 3.f : -3.f), 0.f, 100.f)); editParameter(p, false);
        return true;
    }
    void measureBars() {
        constexpr double rate = 48000; constexpr int skip = 4800, len = 4800;      // whole periods of both notes
        for (int n = 0; n < 2; ++n) {
            const double f = n ? 440 : 110;
            bench.prepare(rate); bench.set({values[pTube] * 0.01f, values[pTapeHeat] * 0.01f, values[pIron] * 0.01f, 0.f}); bench.snap();
            double c[kBars + 1] = {}, s[kBars + 1] = {};
            for (int i = 0; i < skip + len; ++i) {
                float l = 0.3f * lofi::sinTurn(std::fmod(f * i / rate, 1.0)), r = l;
                bench.process(l, r);
                if (i >= skip) for (int k = 0; k <= kBars; ++k) { const double t = std::fmod(f * (k + 1) * i / rate, 1.0); c[k] += double(l * lofi::cosTurn(t)); s[k] += double(l * lofi::sinTurn(t)); }
            }
            const double one = std::sqrt(c[0] * c[0] + s[0] * s[0]) + 1e-12;
            for (int k = 1; k <= kBars; ++k) barTo[n][k - 1] = clampf(float(1.0 + 20.0 * std::log10(std::sqrt(c[k] * c[k] + s[k] * s[k]) / one + 1e-9) / 66.0), 0.f, 1.f);      // full height is as loud as the note, empty 66 dB under it
        }
    }
    void moveBars(float dt) {
        bool changed = false;
        for (int i = 0; i < 3; ++i) changed |= barsFor[i] != values[kAnalog + uint32_t(i)];
        if (changed && clock - barsAt > 0.05) { barsAt = clock; for (int i = 0; i < 3; ++i) barsFor[i] = values[kAnalog + uint32_t(i)]; measureBars(); }
        for (int n = 0; n < 2; ++n) for (int k = 0; k < kBars; ++k) bar[n][k].step(barTo[n][k], dt, 260.f, 22.f);
    }
    void drawAnalog(const layout::Rect& h) {
        const float a = smoothstep(analogFade), life = values[pLife] * 0.01f, drive = clampf(level * 2.2f, 0.f, 1.f);
        const auto warm = [&](int alpha) { return rgba(255, 158, 104, int(float(alpha) * a)); };
        const auto pale = [&](int alpha) { return rgba(246, 236, 222, int(float(alpha) * a)); };
        save();
        beginPath(); rect(h.x, h.y, h.w, h.h); fillColor(rgba(8, 6, 10, int(196 * a))); fill();
        fontFace("bold"); textAlign(ALIGN_LEFT | ALIGN_MIDDLE); fontSize(12.5f); textLetterSpacing(2.2f); fillColor(warm(255)); text(h.x + 20, h.y + 22, "ANALOG", nullptr); textLetterSpacing(0.f);
        fontFace("ui"); fontSize(12.f); fillColor(pale(190)); textAlign(ALIGN_CENTER | ALIGN_MIDDLE); text(h.x + h.w * 0.5f, h.y + 22, "overtones added to a low A, and to an A two octaves up", nullptr);

        const layout::Rect c{h.x + 18, h.y + 40, h.w - 36, 172};
        beginPath(); roundedRect(c.x, c.y, c.w, c.h, 7); fillColor(rgba(0, 0, 0, int(120 * a))); fill(); strokeColor(warm(60)); strokeWidth(1.f); stroke();
        save(); intersectScissor(c.x + 1, c.y + 1, c.w - 2, c.h - 2);
        const float floor = c.y + c.h - 24, tall = c.h - 42, pitch = (c.w - 24) / float(kBars), wide = pitch * 0.30f;
        const Color even(255, 158, 84), odd(255, 86, 120);
        for (int k = 0; k < kBars; ++k) {
            const float mid = c.x + 12 + pitch * (float(k) + 0.5f);
            for (int n = 0; n < 2; ++n) {
                const float sway = 1.f + 0.05f * life * float(std::sin(clock * (1.3 + 0.37 * k) + 2.1 * k + n)), t = clampf(bar[n][k].x * sway, 0.f, 1.f), x = mid + (n ? 1.5f : -wide - 1.5f), top = floor - tall * t;
                beginPath(); roundedRect(x, floor - tall, wide, tall, 3); fillColor(pale(10)); fill();
                if (t < 0.01f) continue;
                Color q = k & 1 ? odd : even; q.alpha = a * (n ? 0.45f : 0.95f);
                Color q2 = q; q2.alpha *= 0.25f;
                glow(x + wide * 0.5f, top + 3, 1.f, 16.f + 14.f * drive, q, (0.25f + 0.55f * drive) * a * t);
                beginPath(); roundedRect(x, top, wide, tall * t, 3); fillPaint(linearGradient(0, top, 0, floor, q, q2)); fill();
            }
            char s[4]; std::snprintf(s, sizeof s, "%d", k + 2);
            fontFace("bold"); fontSize(10.5f); textAlign(ALIGN_CENTER | ALIGN_MIDDLE); { Color q = k & 1 ? odd : even; q.alpha = 0.85f * a; fillColor(q); } text(mid, c.y + c.h - 12, s, nullptr);
        }
        beginPath(); moveTo(c.x + 10, floor + 1); lineTo(c.x + c.w - 10, floor + 1); strokeColor(pale(50)); strokeWidth(1.f); stroke();
        restore();
        if (values[pTube] + values[pTapeHeat] + values[pIron] < 0.5f) { fontFace("ui"); fontSize(13.f); textAlign(ALIGN_CENTER | ALIGN_MIDDLE); fillColor(pale(170)); text(c.x + c.w * 0.5f, c.y + c.h * 0.5f - 6, "Turn up a machine below", nullptr); }

        static const char* names[] = {"TUBE", "TAPE", "IRON", "LIFE"};
        for (int g = 0; g < 4; ++g) { char v[24]; const uint32_t p = kAnalog + uint32_t(g); formatValue(p, values[p], v, sizeof v); drawSlider(partRect(g), names[g], v, toNorm(p, values[p]), 0.f, hoverPart == g || partDrag == g, a); }
        drawClose(partRect(4), hoverPart == 4, a);
        restore();
    }

    // ------------------------------------------------------------ the four-track
    // 0-4 and 10 sliders: trim, low, high, fader, tape, master; 5 on, 6 speed, 7 noise reduction, 8 guitar jack; 9 close
    static constexpr int kFourParts = 11;
    static bool fourSlider(int g) { return (g >= 0 && g < 5) || g == 10; }
    static layout::Rect fourRect(int g) {
        const layout::Rect& h = layout::kHero;
        const float w = (h.w - 52) * 0.5f, x0 = h.x + 18, x1 = x0 + w + 16, b = (h.w - 36 - 24) * 0.25f;
        switch (g) {
            case 0: return {x0, h.y + 152, w, 28}; case 3: return {x1, h.y + 152, w, 28};
            case 1: return {x0, h.y + 190, w, 28}; case 2: return {x1, h.y + 190, w, 28};
            case 10: return {x0, h.y + 228, w, 28}; case 4: return {x1, h.y + 228, w, 28};
            case 5: case 6: case 7: case 8: return {x0 + float(g - 5) * (b + 8), h.y + 272, b, 28};
            default: return {h.x + h.w - 46, h.y + 8, 30, 26};
        }
    }
    static uint32_t fourParam(int g) { static const uint32_t p[] = {pFourTrim, pFourLow, pFourHigh, pFourFader, pFourTape, pFour, pFourSpeed, pFourDbx, pFourJack, kParamCount, pFourMaster}; return g >= 0 && g < kFourParts ? p[g] : uint32_t(kParamCount); }
    static int fourAt(float x, float y) { for (int g = 0; g < kFourParts; ++g) { layout::Rect r = fourRect(g); if (fourSlider(g)) r = {r.x - 4, r.y - 2, r.w + 8, r.h + 7}; if (inside(r, x, y)) return g; } return -1; }
    void pressFour(float x, float y, bool resetIt) {
        const int g = fourAt(x, y);
        lastTouch = clock;
        if (g < 0) return;
        if (g == 9) { fourOpen = false; return; }
        const uint32_t p = fourParam(g);
        if (!fourSlider(g)) {
            editParameter(p, true); setValue(p, g == 6 ? float((int(values[p] + 0.5f) + 1) % 3) : on(p) ? 0.f : 1.f); editParameter(p, false);
            kick(0.5f);
            return;
        }
        if (!on(pFour)) { editParameter(pFour, true); setValue(pFour, 1.f); editParameter(pFour, false); }      // touching it switches it on
        const double t = nowSec();
        const bool twice = t - lastPress < 0.35 && fourLast == g;
        fourLast = g; lastPress = t;
        editParameter(p, true);
        if (twice || resetIt) { setValue(p, kParams[p].def); editParameter(p, false); lastPress = 0; return; }
        fourDrag = g;
        dragFour(x);
    }
    void dragFour(float x) {
        const layout::Rect r = fourRect(fourDrag);
        const uint32_t p = fourParam(fourDrag);
        lastTouch = clock;
        setValue(p, snapValue(p, fromNorm(p, clampf((x - r.x - 6) / (r.w - 12), 0.f, 1.f)), false));
    }
    bool scrollFour(float x, float y, float dy) {
        const int g = fourAt(x, y);
        if (!fourSlider(g)) return inside(layout::kHero, x, y);
        const uint32_t p = fourParam(g);
        editParameter(p, true); setValue(p, snapValue(p, fromNorm(p, toNorm(p, values[p]) + (dy > 0 ? 0.03f : -0.03f)), false)); editParameter(p, false);
        return true;
    }
    void moveFour(float dt) {
        const bool run = on(pFour) && values[pFourTape] > 0.5f;
        static const float turn[3] = {1.5f, 0.75f, 0.38f};
        fourLamp[0] = approach(fourLamp[0], on(pFour) ? 1.f : 0.f, dt, 0.08f); fourLamp[1] = approach(fourLamp[1], on(pFourDbx) ? 1.f : 0.f, dt, 0.08f); fourLamp[2] = approach(fourLamp[2], on(pFourJack) ? 1.f : 0.f, dt, 0.08f);
        if (run) reel = std::fmod(reel + dt * turn[std::max(0, std::min(2, int(values[pFourSpeed] + 0.5f)))], 6.2831853f);
        lights = approach(lights, on(pFour) ? level : 0.f, dt, 0.05f);
        const float now[4] = {values[pFourLow], values[pFourHigh], values[pFourJack], values[pFourSpeed]};
        if (!std::equal(now, now + 4, curveFor)) { std::copy(now, now + 4, curveFor); for (int i = 0; i < 64; ++i) curve[i] = lofi::FourTrack::response(40.0 * std::pow(400.0, i / 63.0), values[pFourLow] * 0.1, values[pFourHigh] * 0.1, on(pFourJack)); }
    }
    void drawFour(const layout::Rect& h) {
        const float a = smoothstep(fourFade), lit = fourLamp[0];
        const auto warm = [&](int alpha) { return rgba(255, 158, 104, int(float(alpha) * a)); };
        const auto pale = [&](int alpha) { return rgba(246, 236, 222, int(float(alpha) * a)); };
        save();
        beginPath(); rect(h.x, h.y, h.w, h.h); fillColor(rgba(8, 6, 10, int(200 * a))); fill();
        fontFace("bold"); textAlign(ALIGN_LEFT | ALIGN_MIDDLE); fontSize(12.5f); textLetterSpacing(2.2f); fillColor(warm(255)); text(h.x + 20, h.y + 22, "4-TRACK", nullptr); textLetterSpacing(0.f);
        fontFace("ui"); fontSize(12.f); fillColor(pale(190)); textAlign(ALIGN_CENTER | ALIGN_MIDDLE); text(h.x + h.w * 0.5f, h.y + 22, "a 1990 cassette recorder, played too loud", nullptr);

        // the cassette window, reels turning at the chosen speed
        const layout::Rect c{h.x + 18, h.y + 40, 196, 98};
        beginPath(); roundedRect(c.x, c.y, c.w, c.h, 7); fillColor(rgba(0, 0, 0, int(140 * a))); fill(); strokeColor(warm(60)); strokeWidth(1.f); stroke();
        const float cy = c.y + c.h * 0.5f - 4, lx = c.x + 52, rx = c.x + c.w - 52;
        const Color tapeC = rgba(74, 46, 36, int(255 * a));
        for (int k = 0; k < 2; ++k) {
            const float cx = k ? rx : lx, full = k ? 27.f : 37.f;
            beginPath(); circle(cx, cy, full); fillColor(tapeC); fill(); strokeColor(rgba(130, 84, 62, int(150 * a))); strokeWidth(1.f); stroke();
            beginPath(); circle(cx, cy, 15); fillColor(rgba(232, 222, 206, int((120.f + 90.f * lit) * a))); fill();
            beginPath(); circle(cx, cy, 8.5f); fillColor(rgba(14, 10, 14, int(255 * a))); fill();
            for (int t = 0; t < 6; ++t) { const float u = reel + 1.0471976f * float(t); beginPath(); moveTo(cx + 8.5f * std::cos(u), cy + 8.5f * std::sin(u)); lineTo(cx + 5.f * std::cos(u), cy + 5.f * std::sin(u)); strokeColor(rgba(232, 222, 206, int(230 * a))); strokeWidth(2.2f); lineCap(ROUND); stroke(); }
        }
        beginPath(); moveTo(lx - 30, cy + 22); lineTo(c.x + 14, c.y + c.h - 9); lineTo(c.x + c.w - 14, c.y + c.h - 9); lineTo(rx + 21, cy + 17); strokeColor(rgba(120, 76, 58, int(220 * a))); strokeWidth(1.6f); stroke();
        for (int i = 0; i < 12; ++i) {                               // the row of lights
            const float db = -22.f + 2.5f * float(i), now = 20.f * std::log10(lights + 1e-5f) + 12.f; const bool hot = db > 0.f, glowing = now > db;
            Color q = hot ? Color(255, 74, 60) : Color(255, 170, 90); q.alpha = a * (glowing ? 1.f : 0.16f);
            if (glowing) glow(c.x + 25 + 13.3f * float(i), c.y + 7.5f, 1.f, 8.f, q, 0.5f * a);
            beginPath(); roundedRect(c.x + 20 + 13.3f * float(i), c.y + 5.5f, 10, 4, 1.5f); fillColor(q); fill();
        }
        // what jack, EQ and tape do to the tone
        const layout::Rect g{c.x + c.w + 10, c.y, h.x + h.w - 18 - (c.x + c.w + 10), c.h};
        beginPath(); roundedRect(g.x, g.y, g.w, g.h, 7); fillColor(rgba(0, 0, 0, int(140 * a))); fill(); strokeColor(warm(60)); strokeWidth(1.f); stroke();
        save(); intersectScissor(g.x + 1, g.y + 1, g.w - 2, g.h - 2);
        const auto yOf = [&](float db) { return g.y + g.h * (0.42f - db / 52.f); };
        for (float hz : {100.f, 1000.f, 10000.f}) { const float x = g.x + g.w * std::log(hz / 40.f) / std::log(400.f); beginPath(); moveTo(x, g.y); lineTo(x, g.y + g.h); strokeColor(pale(22)); strokeWidth(1.f); stroke(); fontFace("ui"); fontSize(9.5f); textAlign(ALIGN_LEFT | ALIGN_BASELINE); fillColor(pale(90)); text(x + 3, g.y + g.h - 4, hz < 500 ? "100" : hz < 5000 ? "1k" : "10k", nullptr); }
        beginPath(); moveTo(g.x, yOf(0)); lineTo(g.x + g.w, yOf(0)); strokeColor(pale(40)); strokeWidth(1.f); stroke();
        beginPath(); for (int i = 0; i < 64; ++i) { const float x = g.x + g.w * float(i) / 63.f, y = clampf(yOf(curve[i]), g.y - 4, g.y + g.h + 4); if (i) lineTo(x, y); else moveTo(x, y); }
        strokeColor(rgba(255, 158, 104, int((110.f + 145.f * lit) * a))); strokeWidth(2.2f); lineJoin(ROUND); stroke();
        restore();

        static const char* names[] = {"TRIM", "LOW  100 Hz", "HIGH  10 kHz", "FADER", "TAPE", "", "", "", "", "", "MASTER"};
        for (int i = 0; i < kFourParts; ++i) { if (!fourSlider(i)) continue; char v[24]; const uint32_t p = fourParam(i); if (i == 0) std::snprintf(v, sizeof v, "%+.0f dB", double(values[p] * 0.4f)); else if (i == 4 && values[p] < 0.5f) std::snprintf(v, sizeof v, "no tape"); else formatValue(p, values[p], v, sizeof v); drawSlider(fourRect(i), names[i], v, toNorm(p, values[p]), i == 1 || i == 2 ? 0.5f : 0.f, hoverFour == i || fourDrag == i, a * (0.55f + 0.45f * lit)); }
        for (int i = 5; i < 9; ++i) {
            const layout::Rect r = fourRect(i);
            const float z = i == 5 ? fourLamp[0] : i == 7 ? fourLamp[1] : i == 8 ? fourLamp[2] : 0.6f, k = a * (i == 5 ? 1.f : 0.55f + 0.45f * lit);
            char v[24], t[40]; if (i == 6) { formatValue(pFourSpeed, values[pFourSpeed], v, sizeof v); std::snprintf(t, sizeof t, "SPEED %s", v); }
            beginPath(); roundedRect(r.x, r.y, r.w, r.h, 6); fillColor(rgba(int(40 + 190 * z * 0.6f), int(34 + 62 * z * 0.6f), int(40 + 10 * z), int((110 + 90 * z) * k))); fill();
            strokeColor(rgba(246, 236, 222, int((hoverFour == i ? 150.f : 60.f) * k))); strokeWidth(1.f); stroke();
            fontFace("bold"); fontSize(10.5f); textLetterSpacing(0.6f); textAlign(ALIGN_CENTER | ALIGN_MIDDLE); fillColor(rgba(246, 236, 222, int((150.f + 105.f * z) * k)));
            text(r.x + r.w * 0.5f, r.y + r.h * 0.5f + 0.5f, i == 5 ? (on(pFour) ? "ON" : "OFF") : i == 6 ? t : i == 7 ? "NOISE RED." : "GUITAR JACK", nullptr); textLetterSpacing(0.f);
        }
        drawClose(fourRect(9), hoverFour == 9, a);
        restore();
    }

    // ------------------------------------------------------------ ear candy
    // Nine cells, 9 is close. Drag anywhere in a cell; each holds a small picture of what it does, and the pictures follow the playing.
    bool anyCandy() const { for (uint32_t i = 0; i < kCandyCount; ++i) if (values[kCandy + i] > 0.f) return true; return false; }
    static layout::Rect candyRect(int g) {
        const layout::Rect& h = layout::kHero;
        const float w = (h.w - 36 - 16) / 3.f, t = 84.f;
        return g == 9 ? layout::Rect{h.x + h.w - 46, h.y + 8, 30, 26} : layout::Rect{h.x + 18 + float(g % 3) * (w + 8), h.y + 40 + float(g / 3) * (t + 7), w, t};
    }
    static int candyAt(float x, float y) { for (int g = 0; g < 10; ++g) if (inside(candyRect(g), x, y)) return g; return -1; }
    void pressCandy(float x, float y, bool resetIt) {
        const int g = candyAt(x, y);
        lastTouch = clock;
        if (g < 0) return;
        if (g == 9) { candyOpen = false; return; }
        const uint32_t p = kCandy + uint32_t(g);
        const double t = nowSec();
        const bool twice = t - lastPress < 0.35 && candyLast == g;
        candyLast = g; lastPress = t;
        editParameter(p, true);
        if (twice || resetIt) { setValue(p, 0.f); editParameter(p, false); lastPress = 0; return; }
        candyDrag = g;
        dragCandy(x);
    }
    void dragCandy(float x) {
        const layout::Rect r = candyRect(candyDrag);
        lastTouch = clock;
        setValue(kCandy + uint32_t(candyDrag), std::round(100.f * clampf((x - r.x - 12) / (r.w - 24), 0.f, 1.f)));
    }
    bool scrollCandy(float x, float y, float dy) {
        const int g = candyAt(x, y);
        if (g < 0 || g > 8) return inside(layout::kHero, x, y);
        const uint32_t p = kCandy + uint32_t(g);
        editParameter(p, true); setValue(p, clampf(values[p] + (dy > 0 ? 3.f : -3.f), 0.f, 100.f)); editParameter(p, false);
        return true;
    }
    static float noiseAt(int i) { const float v = std::sin(float(i) * 127.1f + 311.7f) * 43758.55f; return v - std::floor(v); }
    void candyPicture(int g, const layout::Rect& r, float on_, float a) {       // on_: 0..1, how far it is turned up
        const float t = float(std::fmod(clock, 1000.0)), cx = r.x + r.w * 0.5f, cy = r.y + r.h * 0.5f, hit = candyBeat * on_, k = a * (0.22f + 0.78f * std::min(1.f, on_ * 2.f)), run = on_ > 0.005f ? 1.f : 0.15f;
        const auto ink = [&](const Color& c, float al) { Color q = c; q.alpha = clampf(al, 0.f, 1.f) * k; return q; };
        const Color gold(255, 190, 110), rose(255, 110, 140), ice(160, 215, 255), cream(246, 236, 222);
        strokeWidth(1.5f); lineCap(ROUND); lineJoin(ROUND);
        switch (g) {
            case 0: for (int i = 0; i < 4; ++i) { const float u = std::fmod(t * 0.35f * run + 0.25f * float(i), 1.f); beginPath(); ellipse(cx, cy + 12 - 22 * u, 10 + 26 * u, 3.5f + 7 * u); strokeColor(ink(gold, (1 - u) * (0.6f + 0.6f * hit))); stroke(); } break;
            case 1: for (int i = 0; i < 11; ++i) { const float u = std::fmod(t * run * (0.5f + 0.5f * noiseAt(i)) + noiseAt(i + 40), 1.f), s = std::sin(3.14159f * u) * (2.2f + 3.2f * noiseAt(i + 80)) * (0.8f + 0.7f * hit), x = r.x + 8 + (r.w - 16) * noiseAt(i + 7 * int(t * run * (0.5f + 0.5f * noiseAt(i)) + noiseAt(i + 40))), y = r.y + 4 + (r.h - 8) * noiseAt(i * 3 + 11); beginPath(); moveTo(x - s, y); lineTo(x + s, y); moveTo(x, y - s); lineTo(x, y + s); strokeColor(ink(i & 1 ? gold : cream, 0.95f)); stroke(); } break;
            case 2: for (int i = 0; i < 4; ++i) { beginPath(); for (int n = 0; n <= 20; ++n) { const float u = float(n) / 20.f, x = r.x + 10 + (r.w - 20) * u, y = cy + (float(i) - 1.5f) * 8 + std::sin(u * 7 + t * 2.1f * run + float(i)) * (2 + 5 * hit) * std::sin(3.14159f * u); if (n) lineTo(x, y); else moveTo(x, y); } strokeColor(ink(cream, 0.28f + 0.12f * float(i) + 0.3f * hit)); stroke(); } break;
            case 3: { const float u = std::fmod(t * 0.4f * run, 1.f), turn = 9.f * (u - u * u * 0.5f) * 2.f; for (int c = -1; c <= 1; c += 2) { const float x = cx + 20.f * float(c); beginPath(); circle(x, cy, 14); strokeColor(ink(gold, 0.9f - 0.5f * u)); stroke(); for (int i = 0; i < 3; ++i) { const float q = turn + 2.0944f * float(i); beginPath(); moveTo(x + 4 * std::cos(q), cy + 4 * std::sin(q)); lineTo(x + 11 * std::cos(q), cy + 11 * std::sin(q)); stroke(); } } break; }
            case 4: { const int step = int(t * 8 * run) % 9; for (int i = 0; i < 6; ++i) { const float w = i < 2 ? 15.f : i < 4 ? 9.f : 5.f, x = r.x + 12 + (i < 2 ? 19.f * float(i) : i < 4 ? 38 + 13.f * float(i - 2) : 64 + 9.f * float(i - 4)), q = step == i ? 1.f : 0.35f; beginPath(); roundedRect(x + (r.w - 106) * 0.5f, cy - 9 - 4 * q * (0.3f + hit), w, 18 + 8 * q * (0.3f + hit), 2); fillColor(ink(step == i ? rose : gold, q)); fill(); } break; }
            case 5: for (int i = 0; i < 5; ++i) { const float u = std::fmod(t * run * (0.55f + 0.2f * noiseAt(i)) + noiseAt(i + 5), 1.f), x = r.x + 14 + (r.w - 28) * (0.1f + 0.2f * float(i)), y = r.y + 2 + (r.h - 12) * std::min(1.f, u * 1.5f) * std::min(1.f, u * 1.5f); if (u < 0.667f) { beginPath(); moveTo(x, y - 6); bezierTo(x + 4.5f, y + 1, x + 3.2f, y + 4, x, y + 4); bezierTo(x - 3.2f, y + 4, x - 4.5f, y + 1, x, y - 6); fillColor(ink(ice, 0.9f)); fill(); } else { const float q = (u - 0.667f) * 3; beginPath(); ellipse(x, r.y + r.h - 8, 3 + 13 * q, 1 + 3.6f * q); strokeColor(ink(ice, (1 - q) * 0.9f)); stroke(); } } break;
            case 6: { const int step = int(t * 2.6f * run) % 5; for (int i = 0; i < 4; ++i) { const float x = r.x + 22 + (r.w - 62) * float(i) / 3.f, y = r.y + r.h - 9 - (r.h - 20) * float(i) / 3.f, q = step == i ? 1.f : 0.3f; beginPath(); moveTo(x - 4, y + 6); lineTo(x + 20, y + 6); strokeColor(ink(cream, 0.35f)); stroke(); beginPath(); circle(x + 8, y - (step == i ? 3.f : 0.f), 4.2f - 0.6f * float(i) + 1.5f * q * hit); fillColor(ink(i & 1 ? rose : gold, q)); fill(); } break; }
            case 7: for (int i = 0; i < 3; ++i) { const float x = cx - 34 + 22.f * float(i) + 2 * std::sin(t * 0.5f * run + float(i)), y0 = r.y + 5 + 3.f * float(i), y1 = r.y + r.h - 9 + 2.f * float(i); beginPath(); moveTo(x, y0 + 7); lineTo(x + 22, y0); lineTo(x + 22, y1 - 7); lineTo(x, y1); closePath(); fillPaint(linearGradient(x, y0, x + 22, y1, ink(ice, 0.42f + 0.3f * hit), ink(rose, 0.10f))); fill(); strokeColor(ink(ice, 0.55f)); strokeWidth(1.f); stroke(); } break;
            default: { const float open = 2.5f + 12 * std::max(hit, on_ > 0.005f ? 0.25f + 0.25f * std::sin(t * 3.1f) : 0.08f), wide = 26 - 6 * std::sin(t * 1.7f * run); beginPath(); ellipse(cx, cy, wide, open + 4); fillColor(ink(rose, 0.85f)); fill(); beginPath(); ellipse(cx, cy, wide - 6, open); fillColor(rgba(20, 8, 14, int(255 * k))); fill(); if (open > 6) { beginPath(); ellipse(cx, cy + open * 0.55f, wide * 0.42f, open * 0.35f); fillColor(ink(Color(255, 150, 160), 0.7f)); fill(); } break; }
        }
    }
    void drawCandy(const layout::Rect& h) {
        static const char* names[] = {"HALO", "GLITTER", "WHISPER", "TAPE STOP", "STUTTER", "DROPLETS", "CLIMB", "GLASS", "TALK"};
        static const char* hints[] = {"An octave-up glow behind each note", "Tiny bells tuned to your notes, on every pick", "Breath that follows what you play", "Stop the strings and the sound winds down", "Now and then a note trips over itself", "Water dripping in tune", "Echoes that climb an octave at a time", "Each chord leaves a still pane of itself", "The guitar says a vowel on every note"};
        const float a = smoothstep(candyFade);
        const auto warm = [&](int alpha) { return rgba(255, 158, 104, int(float(alpha) * a)); };
        const auto pale = [&](int alpha) { return rgba(246, 236, 222, int(float(alpha) * a)); };
        save();
        beginPath(); rect(h.x, h.y, h.w, h.h); fillColor(rgba(8, 6, 10, int(200 * a))); fill();
        fontFace("bold"); textAlign(ALIGN_LEFT | ALIGN_MIDDLE); fontSize(12.5f); textLetterSpacing(2.2f); fillColor(warm(255)); text(h.x + 20, h.y + 22, "EAR CANDY", nullptr); textLetterSpacing(0.f);
        const int about = candyDrag >= 0 ? candyDrag : hoverCandy >= 0 && hoverCandy < 9 ? hoverCandy : -1;
        fontFace("ui"); fontSize(12.f); fillColor(pale(190)); textAlign(ALIGN_CENTER | ALIGN_MIDDLE); text(h.x + h.w * 0.5f + 20, h.y + 22, about >= 0 ? hints[about] : "Drag in a box to add a little", nullptr);
        for (int g = 0; g < 9; ++g) {
            const layout::Rect c = candyRect(g);
            const float n = candyGlow[g], lit = std::min(1.f, n * 2.5f);
            const bool live = about == g;
            beginPath(); roundedRect(c.x, c.y, c.w, c.h, 7); fillColor(rgba(int(20 + 34 * lit), int(14 + 12 * lit), int(20 + 10 * lit), int(190 * a))); fill();
            strokeColor(lit > 0.02f ? warm(int(70 + 130 * lit)) : pale(live ? 110 : 40)); strokeWidth(1.f); stroke();
            save(); intersectScissor(c.x + 1, c.y + 1, c.w - 2, c.h - 2);
            candyPicture(g, {c.x + 4, c.y + 20, c.w - 8, c.h - 38}, n, a);
            restore();
            char v[16]; if (values[kCandy + uint32_t(g)] < 0.5f) std::snprintf(v, sizeof v, "off"); else std::snprintf(v, sizeof v, "%.0f%%", double(values[kCandy + uint32_t(g)]));
            fontFace("bold"); fontSize(10.5f); textLetterSpacing(1.1f); textAlign(ALIGN_LEFT | ALIGN_TOP); fillColor(warm(live || lit > 0.02f ? 255 : 190)); text(c.x + 10, c.y + 7, names[g], nullptr); textLetterSpacing(0.f);
            textAlign(ALIGN_RIGHT | ALIGN_TOP); fontSize(11.5f); fillColor(pale(lit > 0.02f ? 235 : 120)); text(c.x + c.w - 10, c.y + 6, v, nullptr);
            const float x0 = c.x + 12, w = c.w - 24, yb = c.y + c.h - 10;
            beginPath(); roundedRect(x0, yb - 1.5f, w, 3, 1.5f); fillColor(pale(45)); fill();
            beginPath(); roundedRect(x0, yb - 1.5f, std::max(1.f, w * n), 3, 1.5f); fillColor(warm(255)); fill();
            beginPath(); circle(x0 + w * n, yb, live ? 5.5f : 4.2f); fillColor(pale(245)); fill();
        }
        drawClose(candyRect(9), hoverCandy == 9, a);
        restore();
    }

    void drawTuner(const layout::Rect& r) {
        static const char* n12[] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
        const float a = smoothstep(tunerFade), cx = r.x + r.w * 0.5f, y = r.y + r.h - 62;
        beginPath(); rect(r.x, r.y, r.w, r.h); fillColor(rgba(8, 6, 10, int(165 * a))); fill();
        const bool heard = tunerHeard > 0.f, good = heard && std::fabs(cents.x) < 3.f;
        const Color c = good ? Color(150, 255, 170) : Color(255, 150, 84);
        textAlign(ALIGN_CENTER | ALIGN_MIDDLE); fontFace("bold"); fontSize(96.f);
        char s[24];
        if (heard) std::snprintf(s, sizeof s, "%s", n12[((tunerNote % 12) + 12) % 12]); else std::snprintf(s, sizeof s, "-");
        Color k(c); k.alpha = a * (heard ? 1.f : 0.35f);
        fillColor(k); text(cx, r.y + r.h * 0.5f - 34, s, nullptr);
        for (int i = -5; i <= 5; ++i) {                              // scale: 10 cents a tick
            const float x = cx + float(i) * 38.f, h = i == 0 ? 17.f : 9.f;
            beginPath(); moveTo(x, y - h); lineTo(x, y + h); strokeColor(rgba(255, 224, 196, int((i == 0 ? 200 : 90) * a))); strokeWidth(i == 0 ? 2.4f : 1.4f); lineCap(ROUND); stroke();
        }
        if (heard) {
            const float x = cx + clampf(cents.x, -50.f, 50.f) * 3.8f;
            glow(x, y, 2, 34, c, 0.55f * a);
            beginPath(); moveTo(x, y - 26); lineTo(x, y + 26); k = c; k.alpha = a; strokeColor(k); strokeWidth(4.f); stroke();
            std::snprintf(s, sizeof s, "%+.0f cents", double(cents.x));
        } else std::snprintf(s, sizeof s, "Play one string");
        fontFace("ui"); fontSize(14.f); fillColor(rgba(246, 236, 222, int(200 * a)));
        text(cx, y + 42, s, nullptr);
    }
    bool followTuner(float dt) {
        const float hz = values[pTunerHz];
        if (!on(pTunerOn)) return false;
        if (hz > 20.f) {
            const float m = 69.f + 12.f * std::log2(hz / 440.f);
            const int note = int(std::lround(m));
            if (note != tunerNote || tunerHeard <= 0.f) { tunerNote = note; cents.x = 100.f * (m - float(note)); cents.v = 0; }
            cents.step(100.f * (m - float(note)), dt, 160.f, 24.f);
            tunerHeard = 1.2f;
        } else tunerHeard = std::max(0.f, tunerHeard - dt);
        return true;
    }

    // ------------------------------------------------------------ voice and guitar matching
    static constexpr layout::Rect kVoiceChip = layout::kChips[layout::kChip_voice], kMatchChip = layout::kChips[layout::kChip_match];
    static int chipAt(float x, float y) { for (int i = 0; i < layout::kChipCount; ++i) if (inside(layout::kChips[i], x, y)) return i; return -1; }
    void setParam(uint32_t p, float v) { editParameter(p, true); setValue(p, v); editParameter(p, false); }
    void stepVoice(int d) {
        const int n = lofi::kVoiceCount;
        setParam(pVoice, float((int(values[pVoice] + 0.5f) + d + n) % n));
        if (!on(pRockOn)) toggle(pRockOn);
        say("VOICE", lofi::kVoiceNames[int(values[pVoice] + 0.5f)]);
        voicePulse = 1.f;
        show(layout::kHero_strings);
        kick(0.8f);
    }
    bool matched() const { for (uint32_t i = 0; i < kGuitarSlots; ++i) if (std::fabs(values[pGuitar0 + i]) > 0.05f) return true; return false; }
    void pressMatch(bool clear) {
        if (clear) {
            if (on(pLearn)) setParam(pLearn, 0.f);
            for (uint32_t i = 0; i < kGuitarSlots; ++i) setParam(pGuitar0 + i, 0.f);
            say("MATCH MY GUITAR", "Cleared");
        } else if (on(pLearn)) {
            setParam(pLearn, 0.f);
            say("MATCH MY GUITAR", "Stopped");
        } else {
            if (!on(pRockOn)) toggle(pRockOn);
            values[pLearned] = 0.f; learnBar = 0.f;
            learnStart = clock;
            setParam(pLearn, 1.f);
        }
        show(layout::kHero_strings);
        kick(0.5f);
    }
    void followLearning() {                                         // runs while the plugin listens
        if (!on(pLearn)) return;
        show(layout::kHero_strings);
        if (values[pLearned] >= 1.f && clock - learnStart > 1.0) {
            for (uint32_t i = 0; i < kGuitarSlots; ++i) setParam(pGuitar0 + i, values[pHeard0 + i]);
            setParam(pLearn, 0.f);
            char v[32];
            std::snprintf(v, sizeof v, "Matched, level %+.0f dB", double(values[pGuitar0]));
            say("MATCH MY GUITAR", v);
            flash = 0.8f;
            kick(1.f);
            return;
        }
        std::snprintf(capTitle, sizeof capTitle, "%s", "MATCH MY GUITAR");
        std::snprintf(capValue, sizeof capValue, "%s", inLevel < 0.003f ? "Play something" : "Keep playing");
        caption = 1.6f;
    }
    void drawChip(const layout::Rect& r, float hover, float lamp) {
        beginPath(); roundedRect(r.x + .5f, r.y + .5f, r.w - 1, r.h - 1, 9);
        fillColor(rgba(0, 0, 0, 95)); fill();
        strokeColor(rgba(255, 170, 120, int(38 + 90 * hover + 90 * lamp))); strokeWidth(1.f); stroke();
        glow(r.x + r.w * 0.5f, r.y + r.h * 0.5f, 6, r.w * 0.5f, Color(255, 120, 50), 0.05f * hover + 0.10f * lamp);
    }
    void drawChips() {
        const float cy = kVoiceChip.y + kVoiceChip.h * 0.5f + .5f, e = 0.35f + 0.65f * rockLamp;
        save();
        fontFace("bold");
        fontSize(11.5f);
        drawChip(kVoiceChip, chipHover[layout::kChip_voice], voicePulse);
        textAlign(ALIGN_CENTER | ALIGN_MIDDLE);
        char v[48];
        std::snprintf(v, sizeof v, "VOICE   %s", lofi::kVoiceNames[clampi(int(values[pVoice] + 0.5f), 0, lofi::kVoiceCount - 1)]);
        fillColor(rgba(255, 196, 150, int(255 * e)));
        text(kVoiceChip.x + kVoiceChip.w * 0.5f, cy, v, nullptr);
        for (int d = -1; d <= 1; d += 2) {                          // arrows
            const float ax = kVoiceChip.x + kVoiceChip.w * 0.5f + float(d) * (kVoiceChip.w * 0.5f - 13.f);
            beginPath(); moveTo(ax - float(d) * 2.5f, cy - 4.f); lineTo(ax + float(d) * 2.5f, cy); lineTo(ax - float(d) * 2.5f, cy + 4.f);
            strokeColor(rgba(255, 150, 95, int(150 + 105 * chipHover[layout::kChip_voice]))); strokeWidth(1.6f); lineCap(ROUND); stroke();
        }
        drawChip(kMatchChip, chipHover[layout::kChip_match], matchLamp);
        if (on(pLearn)) {
            const float w = (kMatchChip.w - 4) * clampf(learnBar, 0.f, 1.f);
            if (w > 1.f) { beginPath(); roundedRect(kMatchChip.x + 2, kMatchChip.y + 2, std::max(w, 15.f), kMatchChip.h - 4, 7.5f); fillColor(rgba(255, 112, 44, 150)); fill(); }
        }
        const float lx = kMatchChip.x + 15;
        beginPath(); circle(lx, cy, 3.4f); fillColor(rgba(255, int(70 + 80 * matchLamp), 40, int(70 + 185 * matchLamp))); fill();
        glow(lx, cy, 1, 11, Color(255, 120, 50), 0.6f * matchLamp);
        textAlign(ALIGN_LEFT | ALIGN_MIDDLE);
        fillColor(rgba(255, 214, 180, int(255 * (0.55f + 0.45f * std::max(chipHover[layout::kChip_match], matchLamp)))));
        text(lx + 11, cy, on(pLearn) ? "LISTENING..." : "MATCH MY GUITAR", nullptr);
        restore();
    }

    // ------------------------------------------------------------ presets
    void findPreset() {
        int exact = -1;
        for (uint32_t n = 0; n < kPresetCount && exact < 0; ++n) {
            bool same = true;
            eachOf(kPresets[n], [&](uint32_t i, float v) { same = same && (i == pWhammy || std::fabs(values[i] - v) <= 1e-3f * (kParams[i].max - kParams[i].min)); });
            if (same) exact = int(n);
        }
        for (size_t n = 0; n < mine.size() && exact < 0; ++n) if (user::same(mine[n], values)) exact = int(kPresetCount + n);
        if (exact >= 0) { preset = exact; presetEdited = false; }
        else presetEdited = true;
    }
    void stepPreset(int d) {
        const int n = int(kPresetCount + mine.size());
        applyPreset(((preset < 0 ? (d > 0 ? -1 : 0) : preset) + d + n) % n, true);
    }
    const char* presetName(int n) const { return n < 0 ? (diceName.empty() ? "Custom" : diceName.c_str()) : n < int(kPresetCount) ? kPresets[n].name : size_t(n) < kPresetCount + mine.size() ? mine[size_t(n) - kPresetCount].name.c_str() : "Custom"; }
    void put(uint32_t i, float v, bool tellHost) {
        if (values[i] == v) return;
        values[i] = v;
        if (tellHost) { editParameter(i, true); setParameterValue(i, v); editParameter(i, false); }
        syncKnob(i);
    }
    // Everything a preset holds: the sound, not bypass, the guitar match or the tuner.
    static const std::vector<uint32_t>& soundParams() { static const std::vector<uint32_t> all = [] { std::vector<uint32_t> v; for (uint32_t i = 0; i < kParamCount; ++i) if (user::stored(i)) v.push_back(i); return v; }(); return all; }
    Sound sound() const { Sound s; for (uint32_t i : soundParams()) s.push_back(values[i]); return s; }
    void applySound(const Sound& s) { for (size_t k = 0; k < s.size() && k < soundParams().size(); ++k) put(soundParams()[k], s[k], true); }
    void applyPreset(int n, bool tellHost) {
        if (n < int(kPresetCount)) {
            eachOf(kPresets[n], [&](uint32_t i, float v) { put(i, v, tellHost); });
        } else {
            const user::Preset& pr = mine[size_t(n) - kPresetCount];
            for (uint32_t i = 0; i < kParamCount; ++i) if (user::stored(i) && std::isfinite(pr.v[i])) put(i, clampf(pr.v[i], kParams[i].min, kParams[i].max), tellHost);
        }
        for (int k = 0; k < layout::kKnobCount; ++k)                // the knobs turn in a wave, left to right
            knob[k].delay = 0.018f * float(k < 9 ? k : k < 16 ? k - 9 : k - 16);
        preset = n;
        presetEdited = false;
        diceName.clear();
        say("PRESET", presetName(n));
        show(idleScene());
        kick(0.8f);
        dirty = true;
    }
    int idleScene() const {
        if (on(pRockOn)) return values[pBowed] > 45.f ? layout::kHero_bow : layout::kHero_strings;
        if (on(pVinylOn) && values[pVinyl] > 35.f) return layout::kHero_vinyl;
        return layout::kHero_cassette;
    }

    // ------------------------------------------------------------ one animation step
    bool animate(float dt, double t) {
        clock = t;
        bool moving = false;
        const auto ease = [&](float& y, float target, float tau) {
            if (std::fabs(y - target) > 0.002f) { y = approach(y, target, dt, tau); moving = true; } else y = target;
        };
        if (pendingScale > 0.f) {
            const float ps = pendingScale;
            pendingScale = 0;
            if (std::fabs(ps - scale()) > 0.002f) setSize(uint(layout::W * ps + 0.5f), uint(layout::H * ps + 0.5f));
        }

        const float out = values[pMeterOut], in = values[pMeterIn];
        level = out > level ? approach(level, out, dt, 0.012f) : approach(level, out, dt, 0.16f);
        inLevel = in > inLevel ? approach(inLevel, in, dt, 0.012f) : approach(inLevel, in, dt, 0.16f);
        const bool sound = level > 0.002f;
        const bool powered = !on(pBypass);
        ease(power, powered ? 1.f : 0.f, 0.16f);
        ease(rockLamp, on(pRockOn) && powered ? 1.f : 0.f, 0.07f);
        ease(flash, 0.f, 0.16f);
        ease(menuFade, menuOpen ? 1.f : 0.f, 0.05f);
        if (rolling) { pollDice(); moving = true; }
        followLearning();
        if (followTuner(dt) || naming) moving = true;
        ease(tunerFade, on(pTunerOn) ? 1.f : 0.f, 0.08f);
        ease(grainFade, grainsOpen ? 1.f : 0.f, 0.07f);
        ease(analogFade, analogOpen ? 1.f : 0.f, 0.07f);
        ease(fourFade, fourOpen ? 1.f : 0.f, 0.07f);
        if (fourFade > 0.01f) { moveFour(dt); moving = true; }
        ease(candyFade, candyOpen ? 1.f : 0.f, 0.07f);
        if (candyFade > 0.01f) { candyBeat = std::max(candyBeat * std::exp(-dt * 5.f), clampf(level * 2.4f, 0.f, 1.f)); for (int i = 0; i < 9; ++i) candyGlow[i] = approach(candyGlow[i], values[kCandy + uint32_t(i)] * 0.01f, dt, 0.06f); moving = true; }
        if (analogFade > 0.01f) { moveBars(dt); moving = true; }
        ease(freezeLamp, on(pGrainFreeze) ? 1.f : 0.f, 0.09f);
        if (grainFade > 0.01f) { moveSpecks(dt); moving = true; }
        if (caption > 0.f) { caption -= dt; moving = true; }
        for (int i = 0; i < layout::kChipCount; ++i) ease(chipHover[i], hoverChip == i ? 1.f : 0.f, 0.06f);
        ease(voicePulse, 0.f, 0.25f);
        ease(learnBar, on(pLearn) ? values[pLearned] : 0.f, 0.12f);
        ease(matchLamp, on(pLearn) ? 0.5f + 0.5f * std::sin(float(std::fmod(t, 1000.0)) * 6.f) : matched() ? 1.f : 0.f, 0.08f);

        for (int i = 0; i < layout::kKnobCount; ++i) {
            KnobState& k = knob[i];
            if (k.delay > 0.f) { k.delay -= dt; moving = true; }
            else if (!k.s.still(k.target)) {
                const bool held = dragging == i;
                k.s.step(k.target, dt, held ? 3600.f : 520.f, held ? 105.f : 27.f);
                if (k.s.x < 0.f) { k.s.x = 0.f; k.s.v *= -0.35f; }  // bounce off the end stops
                if (k.s.x > 1.f) { k.s.x = 1.f; k.s.v *= -0.35f; }
                moving = true;
            } else { k.s.x = k.target; k.s.v = 0; }
            ease(k.hover, hoverKnob == i || dragging == i ? 1.f : 0.f, 0.06f);
            ease(k.touch, dragging == i ? 1.f : 0.f, 0.35f);
            const bool active = isRockKnob(i) ? on(pRockOn) && (kKnobParam[i] < pEchoTime || kKnobParam[i] > pEchoRepeats || values[pEcho] > 0.f || (kKnobParam[i] == pEchoTime && values[pGhost] > 0.f)) : (kKnobSwitch[i] < 0 || on(uint32_t(kKnobSwitch[i])));
            ease(k.live, active && powered ? 1.f : 0.f, 0.10f);
        }
        for (int i = 0; i < kBtnTotal; ++i) {
            BtnState& b = btn[i];
            const float target = b.down ? 1.f : 0.f;
            if (!b.press.still(target)) { b.press.step(target, dt, 2600.f, 52.f); moving = true; }
            else { b.press.x = target; b.press.v = 0; }
            ease(b.lamp, lampOn(i) ? 1.f : 0.f, lampOn(i) ? 0.035f : 0.11f);
            ease(b.hover, hoverBtn == i ? 1.f : 0.f, 0.06f);
            if (b.ring < 1.f) { b.ring = std::min(1.f, b.ring + dt * 2.2f); moving = true; }
        }

        // VU needle: -20..+3 on the scale, 0 VU = -18 dBFS RMS-ish, slightly under-damped like the real thing.
        const float vu = 20.f * std::log10(std::max(level, 1e-4f)) + 9.f;
        const float want = powered ? clampf(vuPosition(vu), 0.f, 1.f) : 0.f;
        if (!needle.still(want)) { needle.step(want, dt, 230.f, 22.f); moving = true; }
        needle.x = clampf(needle.x, 0.f, 1.f);

        // Main window
        const bool busy = dragging >= 0 || clock - lastTouch < 3.2;
        if (!busy && sceneWanted != idleScene()) sceneWanted = idleScene();
        if (sceneWanted != scene && (sceneFade >= 1.f || prevScene == sceneWanted)) {
            if (prevScene == sceneWanted) { std::swap(scene, prevScene); std::swap(phase, prevPhase); sceneFade = 1.f - sceneFade; swapSlots(); }
            else { prevScene = scene; prevPhase = phase; scene = sceneWanted; phase = 0; sceneFade = 0; swapSlots(); }
        }
        if (sceneFade < 1.f) { sceneFade = std::min(1.f, sceneFade + dt / 0.22f); moving = true; if (sceneFade >= 1.f) prevScene = -1; }

        vib = approach(vib, clampf(level * 1.8f, 0.f, 1.f), dt, vib > level * 1.8f ? 0.55f : 0.03f);
        const float runTarget = powered && (sound || busy || clock - lastTouch < 8.0) ? 1.f : 0.f;
        ease(speed, runTarget, runTarget > speed ? 0.12f : 0.8f);
        scrub = approach(scrub, 0.f, dt, 0.16f);
        if (!zoomSpring.still(0.f)) { zoomSpring.step(0.f, dt, 160.f, 15.f); moving = true; }
        advance(scene, phase, dt);
        if (prevScene >= 0) advance(prevScene, prevPhase, dt);
        if (speed > 0.01f || std::fabs(scrub) > 0.01f || vib > 0.01f) moving = true;

        bank.want(scene, prevScene, int(phase));
        return moving;
    }

    bool lampOn(int b) const {
        if (on(pBypass)) return false;
        switch (b) {
            case bLowpass: return on(pLowpassOn);
            case bWarmth:  return on(pWarmthOn);
            case bRoom:    return on(pRoomOn);
            case bWow:     return on(pWowOn);
            case bVinyl:   return on(pVinylOn);
            case bPhone:   return on(pPhoneOn);
            case bSwell:   return on(pSwell) && on(pRockOn);
            case bDrift: return on(pDrift) && on(pRockOn);
            case bSync:    return on(pEchoSync) && on(pRockOn) && (values[pEcho] > 0.f || values[pGhost] > 0.f);
            case bMode0: case bMode1: case bMode2: return on(pRockOn) && int(values[pMode] + 0.5f) == b - bMode0;
            case bPower:   return true;
            case bBig:     return on(pRockOn);
            default:       return btn[b].down;
        }
    }
    static float vuPosition(float vu) {                             // printed scale: position of each mark, 0..1
        static const float db[] = {-40, -20, -10, -7, -5, -3, -2, -1, 0, 1, 2, 3, 6}, at[] = {0, .045f, .20f, .29f, .365f, .465f, .525f, .595f, .67f, .75f, .84f, .945f, 1.f};
        if (vu <= db[0]) return 0;
        for (int i = 1; i < 13; ++i) if (vu <= db[i]) return lerp(at[i - 1], at[i], (vu - db[i - 1]) / (db[i] - db[i - 1]));
        return 1;
    }
    void advance(int s, float& ph, float dt) {
        const int n = layout::kHeroes[s].frames;
        const float v01[] = {values[pDrop], values[pSustain] * .01f, values[pDrive] * .01f};
        float fps = 0;
        switch (s) {
            case layout::kHero_strings:  fps = 34.f * std::pow(2.f, -v01[0] / 24.f) * clampf(vib * 4.f, 0.f, 1.f); break;
            case layout::kHero_cassette: fps = 22.f * std::pow(2.f, values[pTape] / 6.f) * (1.f + (on(pWowOn) ? values[pWow] * 0.0035f : 0.f) * std::sin(float(std::fmod(clock, 1000.0)) * 4.2f)); break;
            case layout::kHero_vinyl:    fps = 26.7f; break;        // 33 1/3 rpm at 48 frames a turn
            case layout::kHero_springs:  fps = 30.f * clampf(0.12f + vib * 1.6f, 0.f, 1.f); break;
            case layout::kHero_bow:      fps = 20.f; break;
            case layout::kHero_ripple:   fps = 10.f + values[pChorus] * 0.16f; break;
            case layout::kHero_leds: {                              // brightness follows the knobs, then the playing
                const float set = std::max(v01[1] * 0.75f, v01[2]);
                const float target = clampf(set * (0.55f + 0.45f * clampf(vib * 1.4f, 0.f, 1.f)) + inLevel * 0.5f, 0.f, 1.f) * float(n - 1) * power;
                ph = approach(ph, target, dt, 0.05f);
                return;
            }
            case layout::kHero_speaker: {                           // the cone pumps with the signal
                const float w = 5.5f + 6.f * toNorm(pLowpass, values[pLowpass]);
                const float amp = clampf(vib * 1.1f, 0.f, 1.f);
                const float target = (0.5f + 0.5f * std::sin(float(std::fmod(clock, 1000.0)) * w * 2.f) * amp) * float(n - 1);
                ph = approach(ph, target, dt, 0.02f);
                return;
            }
        }
        ph += (fps * speed + scrub * 26.f) * dt;
        ph = std::fmod(ph, float(n));
        if (ph < 0.f) ph += float(n);
        if (ph >= float(n)) ph = 0.f;
    }

    // ------------------------------------------------------------ drawing helpers
    void drawImage(const NanoImage& img, float x, float y, float w, float h, float a) {
        beginPath();
        rect(x, y, w, h);
        fillPaint(imagePattern(x, y, w, h, 0.f, img, a));
        fill();
    }
    void sheetCell(const NanoImage& img, int cols, int rows, int idx, float cx, float cy, float cell, float a, float discRadius = 0.f) {
        const float x = cx - cell * 0.5f, y = cy - cell * 0.5f;
        beginPath();
        if (discRadius > 0.f) circle(cx, cy, discRadius); else rect(x, y, cell, cell);
        fillPaint(imagePattern(x - float(idx % cols) * cell, y - float(idx / cols) * cell, cell * float(cols), cell * float(rows), 0.f, img, a));
        fill();
    }
    void glow(float x, float y, float r0, float r1, const Color& c, float a) {
        if (a <= 0.003f) return;
        Color i(c), o(c);
        i.alpha = clampf(a, 0.f, 1.f);
        o.alpha = 0.f;
        nvgGlobalCompositeOperation(getContext(), NVG_LIGHTER);
        beginPath();
        circle(x, y, r1);
        fillPaint(radialGradient(x, y, r0, r1, i, o));
        fill();
        nvgGlobalCompositeOperation(getContext(), NVG_SOURCE_OVER);
    }
    void swapSlots() { std::swap(slot[0].scene, slot[2].scene); std::swap(slot[0].frame, slot[2].frame); std::swap(slot[1].scene, slot[3].scene); std::swap(slot[1].frame, slot[3].frame); for (auto& s : slot) s.scene = -1; }

    bool fillSlot(Slot& s, int sc, int frame) {
        if (s.scene == sc && s.frame == frame) return true;
        int got = -1;
        const Pix p = bank.get(sc, frame, got);
        if (!p) return s.scene == sc;
        if (s.scene == sc && s.frame == got) return true;
        if (s.img.isValid() && s.img.getSize().getWidth() == uint(p->w) && s.img.getSize().getHeight() == uint(p->h)) s.img.update(p->rgba.data());
        else upload(s.img, *p, 0);
        s.scene = sc; s.frame = got;
        return true;
    }
    void drawScene(int sc, float ph, int first, float alpha) {
        const layout::Rect& r = layout::kHero;
        const bool loop = layout::kHeroes[sc].loop;
        const int n = layout::kHeroes[sc].frames;
        const int a = clampi(int(ph), 0, n - 1), b = loop ? (a + 1) % n : std::min(a + 1, n - 1);
        const float z = 1.f + 0.035f * zoomSpring.x, w = r.w * z, h = r.h * z, x = r.x - (w - r.w) * 0.5f, y = r.y - (h - r.h) * 0.5f;
        float mix = 1.f;
        if (sc == layout::kHero_strings && bank.count(sc) > n) {    // strings settle to a still frame as the note dies
            mix = clampf(vib * 1.6f, 0.f, 1.f);
            if (mix < 1.f && fillSlot(slot[4], sc, n)) drawImage(slot[4].img, x, y, w, h, alpha);
            else if (mix < 1.f) mix = 1.f;
        }
        if (mix <= 0.01f) return;
        if (fillSlot(slot[first], sc, a)) drawImage(slot[first].img, x, y, w, h, alpha * mix);
        const float f = ph - float(a);
        if (f > 0.02f && fillSlot(slot[first + 1], sc, b)) drawImage(slot[first + 1].img, x, y, w, h, alpha * mix * f);
    }
    static int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

    void drawHero() {
        const layout::Rect& r = layout::kHero;
        save();
        scissor(r.x, r.y, r.w, r.h);
        if (prevScene >= 0) drawScene(prevScene, prevPhase, 2, 1.f);
        drawScene(scene, phase, 0, prevScene >= 0 ? smoothstep(sceneFade) : 1.f);

        if (flash > 0.01f) glow(r.x + r.w * 0.5f, r.y + r.h * 0.5f, 10.f, r.w * 0.7f, Color(255, 120, 50), flash * 0.45f);
        if (power < 0.99f) { beginPath(); rect(r.x, r.y, r.w, r.h); fillColor(rgba(6, 5, 8, int(228 * (1.f - power)))); fill(); }

        nvgGlobalCompositeOperation(getContext(), NVG_LIGHTER);      // decades of cloths and fingernails on the glass
        drawImage(scratched, r.x, r.y, r.w, r.h, 0.34f);
        nvgGlobalCompositeOperation(getContext(), NVG_SOURCE_OVER);

        const float c = smoothstep(caption / 0.45f) * (1.f - std::max({grainFade, analogFade, fourFade, candyFade}));
        if (c > 0.01f) {
            beginPath();
            rect(r.x, r.y + r.h - 104, r.w, 104);
            fillPaint(linearGradient(0, r.y + r.h - 104, 0, r.y + r.h, rgba(8, 6, 10, 0), rgba(8, 6, 10, int(215 * c))));
            fill();
            textAlign(ALIGN_LEFT | ALIGN_BASELINE);
            fontFace("bold");
            fontSize(12.5f);
            textLetterSpacing(2.2f);
            fillColor(rgba(255, 158, 104, int(255 * c)));
            text(r.x + 20, r.y + r.h - 52, capTitle, nullptr);
            textLetterSpacing(0.f);
            fontSize(33.f);
            fillColor(rgba(246, 236, 222, int(255 * c)));
            text(r.x + 19, r.y + r.h - 19, capValue, nullptr);
        }
        if (grainFade > 0.01f) drawGrains(r);
        if (analogFade > 0.01f) drawAnalog(r);
        if (fourFade > 0.01f) drawFour(r);
        if (candyFade > 0.01f) drawCandy(r);
        if (tunerFade > 0.01f) drawTuner(r);
        if (naming) drawNaming(r);
        glass(r);
        restore();
    }
    void glass(const layout::Rect& r) {                             // seats the picture behind the frame
        beginPath();
        rect(r.x, r.y, r.w, r.h);
        fillPaint(boxGradient(r.x + 1, r.y + 4, r.w - 2, r.h - 2, 5, 14, rgba(0, 0, 0, 0), rgba(0, 0, 0, 175)));
        fill();
        beginPath();
        moveTo(r.x, r.y); lineTo(r.x + r.w * 0.44f, r.y); lineTo(r.x + r.w * 0.24f, r.y + r.h); lineTo(r.x, r.y + r.h);
        closePath();
        fillPaint(linearGradient(r.x, r.y, r.x + r.w * 0.22f, r.y + r.h, rgba(255, 248, 240, 15), rgba(255, 248, 240, 3)));
        fill();
    }

    void drawMeter() {
        const int f = clampi(int(needle.x * float(layout::kMeterFrames - 1) + 0.5f), 0, layout::kMeterFrames - 1);
        if (f != meterFrame) {
            if (!meterCache[f]) {
                char nm[24];
                std::snprintf(nm, sizeof nm, "meter_%03d.jpg", f);
                meterCache[f] = assets::decode(nm);
            }
            if (meterTex.isValid()) meterTex.update(meterCache[f]->rgba.data()); else upload(meterTex, *meterCache[f], 0);
            meterFrame = f;
        }
        const layout::Rect& r = layout::kMeter;
        drawImage(meterTex, r.x, r.y, r.w, r.h, 1.f);
        if (power < 0.99f) { beginPath(); rect(r.x, r.y, r.w, r.h); fillColor(rgba(10, 8, 10, int(170 * (1.f - power)))); fill(); }
        if (level > 0.98f) glow(r.x + r.w - 26, r.y + 22, 1, 15, Color(255, 50, 24), 0.95f);     // clip lamp
        nvgGlobalCompositeOperation(getContext(), NVG_LIGHTER);
        drawImage(scratched, r.x, r.y, r.w, r.h, 0.20f);
        nvgGlobalCompositeOperation(getContext(), NVG_SOURCE_OVER);
        glass(r);
    }

    void drawDisplay() {
        const layout::Rect& r = layout::kDisplay;
        char name[40];
        std::snprintf(name, sizeof name, "%s%s", presetName(preset), presetEdited && (preset >= 0 || !diceName.empty()) ? " *" : "");
        save();
        scissor(r.x, r.y, r.w, r.h);
        glow(r.x + r.w * 0.5f, r.y + r.h * 0.5f, 4, 90, Color(255, 130, 60), 0.10f * power);
        fontFace("bold");
        fontSize(16.f);
        Rectangle<float> b;
        textAlign(ALIGN_CENTER | ALIGN_MIDDLE);
        const float w = textBounds(0, 0, name, nullptr, b);
        if (w > r.w - 18) fontSize(16.f * (r.w - 18) / w);
        const int a = int(70 + 185 * power);
        fontBlur(5.f);
        fillColor(rgba(255, 128, 56, a / 2));
        text(r.x + r.w * 0.5f, r.y + r.h * 0.5f, name, nullptr);
        fontBlur(0.f);
        fillColor(rgba(255, 186, 128, a));
        text(r.x + r.w * 0.5f, r.y + r.h * 0.5f, name, nullptr);
        restore();
    }

    void drawKnob(int i) {
        const layout::Knob& d = layout::kKnobs[i];
        const KnobState& k = knob[i];
        const uint32_t p = kKnobParam[i];
        const float x = clampf(k.s.x, 0.f, 1.f), lit = k.live * power;
        const Color hot = d.style == 0 ? Color(255, 112, 44) : Color(255, 190, 96);

        // LED ring from the parameter's neutral point to its value
        const float zero = p == pTape || p == pOutput || p == pWhammy ? toNorm(p, 0.f) : p == pTouch || p == pDouble ? 0.5f : 0.f;
        const float a0 = kArc0 + kArcSpan * std::min(x, zero), a1 = kArc0 + kArcSpan * std::max(x, zero);
        const float R = layout::kKnobD * 0.5f + 5.2f;
        beginPath(); arc(d.x, d.y, R, kArc0, kArc0 + kArcSpan, CW);
        strokeColor(rgba(0, 0, 0, 120)); strokeWidth(2.6f); lineCap(ROUND); stroke();
        if (a1 - a0 > 0.01f) {
            const float e = 0.22f + 0.78f * lit, boost = 0.55f * k.touch + 0.25f * k.hover;
            Color halo(hot), core(hot);
            halo.alpha = (0.10f + 0.20f * boost) * e;
            nvgGlobalCompositeOperation(getContext(), NVG_LIGHTER);
            beginPath(); arc(d.x, d.y, R, a0, a1, CW); strokeColor(halo); strokeWidth(9.f); stroke();
            beginPath(); arc(d.x, d.y, R, a0, a1, CW); strokeWidth(5.f); stroke();
            nvgGlobalCompositeOperation(getContext(), NVG_SOURCE_OVER);
            core.alpha = e;
            beginPath(); arc(d.x, d.y, R, a0, a1, CW); strokeColor(core); strokeWidth(2.2f); stroke();
        }

        const float fr = x * float(layout::kKnobFrames - 1);
        const int f = int(fr);
        constexpr int cols = 16, rows = (layout::kKnobFrames + cols - 1) / cols;
        sheetCell(knobSheet[d.sheet], cols, rows, f, d.x, d.y, layout::kKnobCell, 1.f);
        if (fr - float(f) > 0.02f) sheetCell(knobSheet[d.sheet], cols, rows, std::min(f + 1, layout::kKnobFrames - 1), d.x, d.y, layout::kKnobCell, fr - float(f), layout::kKnobD * 0.5f - 1.f);
        glow(d.x, d.y, 4, layout::kKnobD * 0.62f, Color(255, 220, 190), 0.10f * k.hover + 0.10f * k.touch);

        const float show = std::max(k.hover, k.touch);
        if (show > 0.02f) {
            char v[32];
            valueText(p, v, sizeof v);
            fontFace("bold");
            fontSize(12.5f);
            textAlign(ALIGN_CENTER | ALIGN_MIDDLE);
            Color c(hot);
            c.alpha = show;
            fillColor(c);
            text(d.x, d.y + 70.f, v, nullptr);
        }
    }

    void drawButton(int i) {
        float x, y, r;
        btnPos(i, x, y, r);
        const BtnState& b = btn[i];
        const bool big = i == bBig;
        const NanoImage& sheet = big ? bigSheet : btnSheet;
        const int n = big ? layout::kBigFrames : layout::kBtnFrames;
        const float cell = big ? layout::kBigCell : layout::kBtnCell;
        const int f = clampi(int(clampf(b.press.x, 0.f, 1.f) * float(n - 1) + 0.5f), 0, n - 1);
        const float l = b.lamp;
        const Color c = big ? Color(255, 58, 30) : Color(255, 132, 52);
        const float pulse = big ? 0.72f + 0.55f * clampf(vib, 0.f, 1.f) : 1.f;
        glow(x, y, r * 0.7f, r * (big ? 1.75f : 2.3f), c, 0.42f * l * pulse);
        if (l < 0.995f) sheetCell(sheet, n, 2, f, x, y, cell, 1.f - l * l * l * l);
        if (l > 0.005f) sheetCell(sheet, n, 2, n + f, x, y, cell, l);
        glow(x, y, r * 0.05f, r * 0.95f, c, (big ? 0.20f : 0.16f) * l * pulse + 0.10f * b.hover);
        if (b.ring < 1.f) {                                         // a light ripple leaves the button when it is pressed
            const float q = 1.f - (1.f - b.ring) * (1.f - b.ring);
            Color rc(c);
            rc.alpha = 0.55f * (1.f - b.ring);
            nvgGlobalCompositeOperation(getContext(), NVG_LIGHTER);
            beginPath();
            circle(x, y, r + q * (big ? 46.f : 22.f));
            strokeColor(rc);
            strokeWidth((big ? 5.f : 3.f) * (1.f - b.ring) + 0.4f);
            stroke();
            nvgGlobalCompositeOperation(getContext(), NVG_SOURCE_OVER);
        }
    }

    // ------------------------------------------------------------ preset menu
    static constexpr int kSaveRow = 1 << 20;
    static constexpr float kRow = 18.f, kMenuW = 226.f, kMenuX = 62.f, kMenuY = 338.f;
    static constexpr int kMenuRows = int(kPresetCount + 1) / 2;       // the factory's fill two columns, the player's own a third
    int menuRow(float x, float y) const {
        const int r = int(std::floor((y - kMenuY - 8.f) / kRow)), col = int(std::floor((x - kMenuX) / (kMenuW + 8)));
        if (r < 0 || r >= kMenuRows || col < 0 || col > 2 || x > kMenuX + float(col) * (kMenuW + 8) + kMenuW) return -1;
        if (col < 2) { const int n = col * kMenuRows + r; return n < int(kPresetCount) ? n : -1; }
        if (r < 2) return r == 1 ? kSaveRow : -1;                     // heading, "save this sound", then the player's own
        const int m = r - 2 + scrollRow;
        return m < int(mine.size()) ? int(kPresetCount) + m : -1;
    }
    void drawMenu() {
        const float a = smoothstep(menuFade), h = kRow * float(kMenuRows) + 16.f, y0 = kMenuY - 8.f * (1.f - a), W2 = 3 * kMenuW + 16;
        save();
        globalAlpha(a);
        beginPath(); rect(kMenuX - 30, y0 - 30, W2 + 60, h + 70);
        fillPaint(boxGradient(kMenuX, y0 + 8, W2, h, 12, 30, rgba(0, 0, 0, 190), rgba(0, 0, 0, 0))); fill();
        fontSize(13.5f);
        for (int col = 0; col < 3; ++col) {
            const float x0 = kMenuX + float(col) * (kMenuW + 8);
            beginPath(); roundedRect(x0, y0, kMenuW, h, 9); fillColor(Color(27, 22, 30)); fill();
            beginPath(); roundedRect(x0 + .5f, y0 + .5f, kMenuW - 1, h - 1, 9); strokeColor(rgba(255, 214, 180, 38)); strokeWidth(1.f); stroke();
            textAlign(ALIGN_LEFT | ALIGN_MIDDLE);
            if (col == 2) {
                fontFace("bold"); fontSize(11.f); textLetterSpacing(1.6f); fillColor(Color(255, 146, 84));
                text(x0 + 20, y0 + 8 + kRow * 0.5f, "YOUR PRESETS", nullptr);
                textLetterSpacing(0.f); fontSize(13.5f);
                if (hoverRow == kSaveRow) { beginPath(); roundedRect(x0 + 6, y0 + 9 + kRow, kMenuW - 12, kRow - 2, 5); fillColor(rgba(255, 122, 52, 52)); fill(); }
                fontFace("bold"); fillColor(Color(255, 190, 140)); text(x0 + 20, y0 + 8 + kRow * 1.5f, "+  Save this sound", nullptr);
            }
            const bool own = col == 2;
            const int first = own ? int(kPresetCount) + scrollRow : col * kMenuRows, count = own ? std::min(int(mine.size()) - scrollRow, kMenuRows - 2) : std::min(kMenuRows, int(kPresetCount) - first);
            for (int k = 0; k < count; ++k) {
                const int i = first + k;
                const float y = y0 + 8 + kRow * float(k + (own ? 2 : 0));
                if (i == hoverRow) { beginPath(); roundedRect(x0 + 6, y + 1, kMenuW - 12, kRow - 2, 5); fillColor(rgba(255, 122, 52, 52)); fill(); }
                const bool cur = i == preset;
                fontFace(cur ? "bold" : "ui");
                fillColor(cur ? Color(255, 160, 100) : Color(236, 226, 214));
                text(x0 + 20, y + kRow * 0.5f, i == dying ? "Right-click again to delete" : presetName(i), nullptr);
                const float rock = own ? mine[size_t(i) - kPresetCount].v[pRockOn] : kPresets[i].v[pRockOn];
                if (rock > 0.5f) { beginPath(); circle(x0 + kMenuW - 20, y + kRow * 0.5f, 3.2f); fillColor(Color(255, 74, 38)); fill(); }
            }
        }
        restore();
    }
    void drawGrip() {
        strokeColor(rgba(255, 235, 215, 80));
        strokeWidth(1.2f);
        for (int i = 1; i <= 3; ++i) {
            beginPath();
            moveTo(float(layout::W) - 3.f - 4.5f * float(i), float(layout::H) - 3.f);
            lineTo(float(layout::W) - 3.f, float(layout::H) - 3.f - 4.5f * float(i));
            stroke();
        }
    }

    DISTRHO_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(LofiUI)
};

UI* createUI() { return new LofiUI(); }

END_NAMESPACE_DISTRHO
