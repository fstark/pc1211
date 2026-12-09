// The PC-1211 front end: the C version (c/pc1211.h) as fast as the
// computer goes, or at the PC-1211's own speed (F2), its host answered here: the display, the beep, the files
// of the tape (kept for the session, lost at the end). The PC-1211 is
// drawn: the keys can be clicked, or typed on the computer's keyboard
// (see kHelp).
#define SDL_MAIN_USE_CALLBACKS 1
#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>

#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <map>
#include <string>
#include <vector>

#include "imgui.h"
#include "imgui_impl_sdlrenderer3.h"
#include "imgui_internal.h"
#include "lcd_font.hpp"

extern "C" {
#include "pc1211.h"
}

extern const unsigned char kFont[];
extern const std::size_t kFontSize;
extern const unsigned char kBold[];
extern const std::size_t kBoldSize;

namespace {

// ------------------------------------------------------------ keys

constexpr uint8_t K_ENTER = 0xF0, K_CL = 0xF1, K_MODE = 0xF2, K_SHIFT = 0xF3,
                  K_UP = 0xF4, K_DOWN = 0xF5, K_LEFT = 0xF6, K_RIGHT = 0xF7,
                  K_ON = 0xF8, K_OFF = 0xF9;

enum class Style { Light, Dark, Shift, Clear };
enum class Mark { None, ArrowDown, ArrowUp, Left, Right };

struct Key {
    const char* label;
    uint8_t code;
    float x, y, w, h;
    Style style;
    const char* second = nullptr;     // the second function, above the key
    Mark mark = Mark::None;
};

// Laid out in the coordinates of a photo of the machine (1890 x 760 for
// the whole PC-1211): key centres and sizes as measured there.
constexpr float LKW = 92, LKH = 52;               // the grey keys
constexpr float PITCH = 120.8f;
constexpr float LX = 98;                          // Q's centre
constexpr float LROW[4] = {380, 462, 545, 627};   // their rows' centres
constexpr float RKW = 94, RKH = 64;               // the brown keys
constexpr float RXC[5] = {1315, 1435, 1557, 1677, 1798};
constexpr float RROW[4] = {355, 462, 567, 673};

Key at(const char* label, uint8_t code, float cx, float cy, float w, float h, Style st,
       const char* second = nullptr, Mark m = Mark::None) {
    return {label, code, cx - w / 2, cy - h / 2, w, h, st, second, m};
}

std::vector<Key> make_keys() {
    std::vector<Key> k;
    auto lx = [](int i) { return LX + i * PITCH; };
    k.push_back(at("OFF", K_OFF, lx(0), LROW[0], LKW, LKH, Style::Light));
    k.push_back(at("ON", K_ON, lx(1), LROW[0], LKW, LKH, Style::Light));
    k.push_back(at("", K_DOWN, lx(4), LROW[0], LKW, LKH, Style::Light, nullptr, Mark::ArrowDown));
    k.push_back(at("", K_UP, lx(5), LROW[0], LKW, LKH, Style::Light, "π", Mark::ArrowUp));
    k.push_back(at("√", 0x1A, lx(6), LROW[0], LKW, LKH, Style::Light, "^"));
    k.push_back(at("(", 0x30, lx(7), LROW[0], LKW, LKH, Style::Light, "<"));
    k.push_back(at(")", 0x31, lx(8), LROW[0], LKW, LKH, Style::Light, ">"));
    k.push_back(at("SHFT", K_SHIFT, lx(9), LROW[0], LKW, LKH, Style::Shift));
    const char* row1 = "QWERTYUIOP";
    const char* seconds[] = {"!", "\"", "#", "$", "%", "¥", "?", ":", ",", ";"};
    for (int i = 0; i < 10; ++i)
        k.push_back(at(nullptr, uint8_t(0x51 + row1[i] - 'A'), lx(i), LROW[1], LKW, LKH,
                       Style::Light, seconds[i]));
    const char* row2 = "ASDFGHJKL";
    for (int i = 0; i < 9; ++i)
        k.push_back(at(nullptr, uint8_t(0x51 + row2[i] - 'A'), lx(i), LROW[2], LKW, LKH,
                       Style::Light));
    k.push_back(at("=", 0x34, lx(9), LROW[2], LKW, LKH, Style::Light));
    const char* row3 = "ZXCVBNM";
    for (int i = 0; i < 7; ++i)
        k.push_back(at(nullptr, uint8_t(0x51 + row3[i] - 'A'), lx(i), LROW[3], LKW, LKH,
                       Style::Light));
    k.push_back(at("SPC", 0x11, lx(7), LROW[3], LKW, LKH, Style::Light));
    k.push_back(at("ENTER", K_ENTER, (lx(8) + lx(9)) / 2 + 4, LROW[3], 210, LKH, Style::Light));
    const char* pad[4][4] = {{"7", "8", "9", "/"}, {"4", "5", "6", "*"},
                             {"1", "2", "3", "−"}, {"0", "•", "Exp", "+"}};
    const uint8_t padc[4][4] = {{0x47, 0x48, 0x49, 0x38}, {0x44, 0x45, 0x46, 0x37},
                                {0x41, 0x42, 0x43, 0x36}, {0x40, 0x4A, 0x4B, 0x35}};
    for (int r = 0; r < 4; ++r)
        for (int c = 0; c < 4; ++c)
            k.push_back(at(pad[r][c], padc[r][c], RXC[c], RROW[r], RKW, RKH, Style::Dark));
    k.push_back(at("CL", K_CL, RXC[4], RROW[0], RKW, RKH, Style::Clear));
    k.push_back(at("MODE", K_MODE, RXC[4], RROW[1], RKW, RKH, Style::Dark));
    k.push_back(at("", K_LEFT, RXC[4], RROW[2], RKW, RKH, Style::Dark, "DEL", Mark::Left));
    k.push_back(at("", K_RIGHT, RXC[4], RROW[3], RKW, RKH, Style::Dark, "INS", Mark::Right));
    return k;
}

const std::vector<Key> kKeys = make_keys();

int key_of(uint8_t code) {
    for (size_t i = 0; i < kKeys.size(); ++i)
        if (kKeys[i].code == code) return int(i);
    return -1;
}

// What a typed character presses: its key, after SHFT for a second function.
std::vector<uint8_t> keys_for(char32_t ch) {
    if (ch >= 'a' && ch <= 'z') ch -= 32;
    if (ch >= 'A' && ch <= 'Z') return {uint8_t(0x51 + ch - 'A')};
    if (ch >= '0' && ch <= '9') return {uint8_t(0x40 + ch - '0')};
    switch (ch) {
    case '.': return {0x4A};
    case '+': return {0x35};
    case '-': return {0x36};
    case '*': return {0x37};
    case '/': return {0x38};
    case '=': return {0x34};
    case '(': return {0x30};
    case ')': return {0x31};
    case ' ': return {0x11};
    case '`': return {0x4B};                                    // Exp
    case '\\': case U'√': return {0x1A};
    case '~': case U'π': return {K_SHIFT, K_UP};
    case '^': return {K_SHIFT, 0x1A};
    case '<': return {K_SHIFT, 0x30};
    case '>': return {K_SHIFT, 0x31};
    case '!': return {K_SHIFT, 0x61};
    case '"': return {K_SHIFT, 0x67};
    case '#': return {K_SHIFT, 0x55};
    case '$': return {K_SHIFT, 0x62};
    case '%': return {K_SHIFT, 0x64};
    case U'¥': return {K_SHIFT, 0x69};
    case '?': return {K_SHIFT, 0x65};
    case ':': return {K_SHIFT, 0x59};
    case ',': return {K_SHIFT, 0x5F};
    case ';': return {K_SHIFT, 0x60};
    default: return {};
    }
}

constexpr const char* kHelp =
    "Type as on the PC-1211   Return ENTER   Esc CL   Tab MODE   arrows   "
    "Backspace/Delete/Insert   F1 BREAK   Alt+key SHFT key (DEF)   ` Exp   ~ π   \\ √   F2 ";

// ------------------------------------------------------------ machine

struct Pending {
    uint8_t code;
    bool down;
};

struct App {
    SDL_Window* window = nullptr;
    SDL_Renderer* renderer = nullptr;
    SDL_AudioStream* audio = nullptr;
    ImFont* font = nullptr;           // Roboto: the panel's small print
    ImFont* bold = nullptr;           // Liberation Sans Bold: the keys
    pc1211 m{};
    pc1211_host host{};
    std::deque<Pending> queue;        // keys not yet given to the machine
    std::vector<bool> down = std::vector<bool>(kKeys.size());
    std::vector<uint64_t> flash = std::vector<uint64_t>(kKeys.size());
    int mouse_key = -1;
    std::array<uint8_t, 24> cells{};
    uint8_t annun = 0, cur_col = 0xFF, cur_kind = 0;
    bool power = true;
    bool real_speed = false;          // F2: the PC-1211's speed, not the computer's
    double credit = 0;                // at its speed: ms not yet given as work
    uint64_t last_ns = 0;
    const char* shot = nullptr;       // PC1211_SHOT: save a frame, quit
    int frames = 0;
    float scale = 1, ox = 0, oy = 0;  // drawing units to pixels
    SDL_Texture* grain = nullptr;     // the aluminium's (make_grain)
    std::map<std::array<uint8_t, 8>, std::vector<uint8_t>> files;  // by header
};

std::array<uint8_t, 8> header_key(const uint8_t header[8]) {
    std::array<uint8_t, 8> k{};
    std::copy(header, header + 8, k.begin());
    return k;
}

void beep(App& a) {
    if (!a.audio) return;
    constexpr int rate = 44100;
    std::vector<float> s(rate * 12 / 100);
    for (size_t i = 0; i < s.size(); ++i) {
        bool on = i < size_t(rate * 8 / 100);
        s[i] = on ? ((i * 2 * 2000 / rate) % 2 ? 0.12f : -0.12f) : 0.f;
    }
    SDL_PutAudioStreamData(a.audio, s.data(), int(s.size() * sizeof(float)));
}

// The host's routines (c/pc1211.h, machine/Machine.md section 1).
void host_show(void* ctx, const uint8_t cells[24], uint8_t annunciators,
               int cursor_column, int cursor_kind) {
    App& a = *static_cast<App*>(ctx);
    std::copy(cells, cells + 24, a.cells.begin());
    a.annun = annunciators;
    a.cur_col = cursor_column < 0 ? 0xFF : uint8_t(cursor_column);
    a.cur_kind = uint8_t(cursor_kind);
}

void host_beep(void* ctx) { beep(*static_cast<App*>(ctx)); }

int host_load(void* ctx, const uint8_t header[8], uint8_t* to, uint16_t size,
              uint16_t* length) {
    App& a = *static_cast<App*>(ctx);
    auto it = a.files.find(header_key(header));
    if (it == a.files.end()) return PC1211_NO_FILE;
    if (it->second.size() > size) return PC1211_FAILED;
    std::copy(it->second.begin(), it->second.end(), to);
    *length = uint16_t(it->second.size());
    return PC1211_OK;
}

int host_save(void* ctx, const uint8_t header[8], const uint8_t* from, uint16_t length) {
    App& a = *static_cast<App*>(ctx);
    a.files[header_key(header)].assign(from, from + length);
    return PC1211_OK;
}

int host_remove(void* ctx, const uint8_t header[8]) {
    static_cast<App*>(ctx)->files.erase(header_key(header));
    return PC1211_OK;
}

// The keys go to the machine as they come, but no more than its queue
// holds (typed text, a paste): the rest wait here for the next frame.
void give_keys(App& a, uint32_t now) {
    while (!a.queue.empty() && a.m.nkeys < sizeof a.m.keyq) {
        Pending p = a.queue.front();
        a.queue.pop_front();
        pc1211_key(&a.m, now, p.code, p.down);
    }
}

// A frame's work. As fast as it goes, but no more than about 12 ms of it,
// so the drawing goes on while a program runs. At the PC-1211's speed, a
// work unit a millisecond passed (c/basic.h's BASIC_COST_); a statement
// that costs more than a frame is paid in the frames after it.
void run_machine(App& a, double dt) {
    uint64_t start = SDL_GetTicksNS();
    uint32_t budget = 100000;
    if (a.real_speed) {
        a.credit += dt * 1000;
        budget = uint32_t(a.credit);
        a.credit -= budget;
    }
    for (;;) {
        uint32_t now = uint32_t(SDL_GetTicks()), wake = 0;
        give_keys(a, now);
        int st = pc1211_run(&a.m, now, budget, &wake);
        if (a.real_speed) budget = 0;   // spent, or not needed: no run
        if (st != PC1211_BUSY && (a.queue.empty() || a.m.nkeys)) break;
        if (st == PC1211_BUSY && a.real_speed) break;
        if (SDL_GetTicksNS() - start > 12000000) break;
    }
}

void press(App& a, uint8_t code) {
    if (!a.power) {
        if (code != K_ON) return;
        a.power = true;
    }
    if (code == K_OFF) {
        a.power = false;
        return;
    }
    a.queue.push_back({code, true});
}

void release(App& a, uint8_t code) {
    if (a.power) a.queue.push_back({code, false});
}

void type_keys(App& a, const std::vector<uint8_t>& codes) {
    uint64_t now = SDL_GetTicks();
    for (uint8_t c : codes) {
        int k = key_of(c);
        if (k >= 0) a.flash[size_t(k)] = now + 140;
        press(a, c);
        release(a, c);
    }
}

// ------------------------------------------------------------ drawing

constexpr float MW = 1890, MH = 760;    // the machine (photo coordinates)
constexpr float DW = MW, DH = 820;      // and the help line under it

ImU32 rgb(int r, int g, int b, int al = 255) { return IM_COL32(r, g, b, al); }

struct Draw {
    App& a;
    ImDrawList* dl;
    ImVec2 p(float x, float y) const { return {a.ox + x * a.scale, a.oy + y * a.scale}; }
    float d(float v) const { return v * a.scale; }
    void rect(float x, float y, float w, float h, ImU32 c, float r = 0) const {
        dl->AddRectFilled(p(x, y), p(x + w, y + h), c, d(r));
    }
    void frame(float x, float y, float w, float h, ImU32 c, float r = 0, float t = 1) const {
        dl->AddRect(p(x, y), p(x + w, y + h), c, d(r), 0, d(t));
    }
    void vgrad(float x, float y, float w, float h, ImU32 top, ImU32 bottom) const {
        dl->AddRectFilledMultiColor(p(x, y), p(x + w, y + h), top, top, bottom, bottom);
    }
    void line(float x0, float y0, float x1, float y1, ImU32 c, float t = 1) const {
        dl->AddLine(p(x0, y0), p(x1, y1), c, d(t));
    }
    // A chamfered frame w wide inside the rectangle, its four faces
    // mitered at the corners (a picture frame), each in its own shade.
    void bevel(float x, float y, float w, float h, float bw, ImU32 top, ImU32 left,
               ImU32 right, ImU32 bottom) const {
        bevel4(x, y, w, h, bw, bw, bw, bw, top, left, right, bottom);
    }
    // The same, each face its own width (left, top, right, bottom).
    void bevel4(float x, float y, float w, float h, float bl, float bt, float br, float bb,
                ImU32 top, ImU32 left, ImU32 right, ImU32 bottom) const {
        ImVec2 o0 = p(x, y), o1 = p(x + w, y), o2 = p(x + w, y + h), o3 = p(x, y + h);
        ImVec2 i0 = p(x + bl, y + bt), i1 = p(x + w - br, y + bt), i2 = p(x + w - br, y + h - bb),
               i3 = p(x + bl, y + h - bb);
        dl->AddQuadFilled(o0, o1, i1, i0, top);
        dl->AddQuadFilled(o1, o2, i2, i1, right);
        dl->AddQuadFilled(o2, o3, i3, i2, bottom);
        dl->AddQuadFilled(o3, o0, i0, i3, left);
    }
    ImVec2 size(const char* t, float sz) const {
        ImVec2 s = a.font->CalcTextSizeA(d(sz), FLT_MAX, 0, t);
        return {s.x / a.scale, s.y / a.scale};
    }
    void text(float x, float y, const char* t, float sz, ImU32 c) const {
        dl->AddText(a.font, d(sz), p(x, y), c, t);
    }
    void centre(float cx, float y, const char* t, float sz, ImU32 c) const {
        text(cx - size(t, sz).x / 2, y, t, sz, c);
    }
    // text centred on a point
    void at(float cx, float cy, const char* t, float sz, ImU32 c) const {
        ImVec2 s = size(t, sz);
        text(cx - s.x / 2, cy - s.y / 2, t, sz, c);
    }
    // The ink of text in font f at size sz (units): its box, from the
    // line's top-left.
    struct Ink { float x0, y0, x1, y1; };
    Ink ink(ImFont* f, const char* t, float sz) const {
        ImFontBaked* b = f->GetFontBaked(d(sz));
        Ink r{1e9f, 1e9f, -1e9f, -1e9f};
        float x = 0;
        for (const char* q = t; *q;) {
            unsigned int ch;
            q += ImTextCharFromUtf8(&ch, q, nullptr);
            const ImFontGlyph* g = b->FindGlyph(ImWchar(ch));
            if (!g) continue;
            if (g->Visible) {
                r.x0 = std::min(r.x0, x + g->X0);
                r.x1 = std::max(r.x1, x + g->X1);
                r.y0 = std::min(r.y0, g->Y0);
                r.y1 = std::max(r.y1, g->Y1);
            }
            x += g->AdvanceX;
        }
        return {r.x0 / a.scale, r.y0 / a.scale, r.x1 / a.scale, r.y1 / a.scale};
    }
    // Text whose capitals run from y0 to y1 and whose ink runs from x0 to x1:
    // sized by its capitals, then stretched sideways to the width. Optional
    // vertical gradient (top, bottom colours).
    void boxed(ImFont* f, const char* t, float x0, float x1, float y0, float y1, ImU32 top,
               ImU32 bottom = 0) const {
        Ink h = ink(f, "H", 100);
        float sz = 100 * (y1 - y0) / (h.y1 - h.y0);
        Ink i = ink(f, t, sz), hb = ink(f, "H", sz);
        int v0 = dl->VtxBuffer.Size;
        dl->AddText(f, d(sz), p(x0 - i.x0, y0 - hb.y0), top, t);
        int v1 = dl->VtxBuffer.Size;
        float k = (x1 - x0) / (i.x1 - i.x0), ax = p(x0, 0).x;
        for (int v = v0; v < v1; ++v) {
            ImDrawVert& vx = dl->VtxBuffer[v];
            vx.pos.x = ax + (vx.pos.x - ax) * k;
        }
        if (bottom)
            ImGui::ShadeVertsLinearColorGradientKeepAlpha(dl, v0, v1, p(0, y0), p(0, y1), top,
                                                          bottom);
    }
    // Text in the bold font, its capitals cap units high, centred on its
    // ink at (cx, cy), made smaller if its ink would pass maxw x maxh.
    void legend(float cx, float cy, const char* t, float cap, ImU32 c, float maxw = 1e9f,
                float maxh = 1e9f, ImFont* font = nullptr, bool baseline = false) const {
        ImFont* f0 = font ? font : a.bold;
        Ink h = ink(f0, "H", 100);
        float sz = 100 * cap / (h.y1 - h.y0);
        Ink i = ink(f0, t, sz);
        float f = std::min({1.0f, maxw / (i.x1 - i.x0), maxh / (i.y1 - i.y0)});
        if (f < 1) {
            sz *= f;
            i = ink(f0, t, sz);
        }
        // letters and digits sit on a baseline: centred as capitals are
        // (Q's tail hangs below); symbols on their own ink
        bool word = true;
        for (const char* q = t; *q; ++q)
            if (!std::isalnum(static_cast<unsigned char>(*q))) word = false;
        word = word || baseline;
        float y0 = i.y0, y1 = i.y1;
        if (word) {
            Ink hb = ink(f0, "H", sz);
            y0 = hb.y0;
            y1 = hb.y1;
        }
        dl->AddText(f0, d(sz), p(cx - (i.x0 + i.x1) / 2, cy - (y0 + y1) / 2), c, t);
    }
};

// The faceplate's aluminium at a brightness (its green, 0..255): a little
// warm, brownish. On photos, against the grey keys (which cancel the
// lighting), its blue is 1 to 3% under its green; how much more is the eye's,
// on the real machine.
constexpr float kAluRed = 1.01f, kAluBlue = 0.955f;
ImU32 alu(int g) {
    return rgb(std::min(255, int(g * kAluRed + 0.5f)), g, int(g * kAluBlue + 0.5f));
}

const ImU32 kOrange = rgb(216, 92, 38);
const ImU32 kInk = rgb(46, 44, 44);

// The brushed aluminium's grain, measured on a photo of the user's PC-1211
// (between POWER and the ↓ key, the dust left out): short horizontal
// streaks 2 to 17 units tall, alike for about 10 units along and unrelated
// by about 100, the brightness a few percent either way. One texture over
// the whole machine (so the grain runs on across the panels), half a texel
// a unit across and two down; grey, drawn in a blend that multiplies what
// is under it by twice its value (128: unchanged).
constexpr int kGrainW = int(MW / 2), kGrainH = int(MH * 2);

float lattice(int x, int y, uint32_t seed) {     // -1 .. 1
    uint32_t h = uint32_t(x) * 0x8DA6B343u ^ uint32_t(y) * 0xD8163841u ^ seed * 0xCB1AB31Fu;
    h ^= h >> 15;
    h *= 0x2C1B3C6Du;
    h ^= h >> 12;
    h *= 0x297A2D39u;
    h ^= h >> 15;
    return float(h & 0xFFFFFF) / float(0x800000) - 1;
}

// Value noise along a row of the lattice, each row shifted by its own
// random amount (so the streaks do not all end on the same columns).
float row_noise(float x, int iy, float lx, uint32_t seed) {
    float fx = x / lx + lattice(0x7FFF, iy, seed) * 8;
    int ix = int(std::floor(fx));
    float t = fx - ix;
    t = t * t * (3 - 2 * t);
    float a = lattice(ix, iy, seed), b = lattice(ix + 1, iy, seed);
    return a + (b - a) * t;
}

// Value noise: a cell lx by ly units, smoothly from row to row.
float noise(float x, float y, float lx, float ly, uint32_t seed) {
    float fy = y / ly;
    int iy = int(std::floor(fy));
    float t = fy - iy;
    t = t * t * (3 - 2 * t);
    float a = row_noise(x, iy, lx, seed), b = row_noise(x, iy + 1, lx, seed);
    return a + (b - a) * t;
}

SDL_Texture* make_grain(SDL_Renderer* r) {
    // the streaks, (length, height, weight) in units: mostly hairlines,
    // a unit tall and tens long, over softer, longer bands (photo)
    struct Layer { float lx, ly, w; };
    const Layer layers[] = {{30, 0.5f, 1}, {60, 1, 0.6f}, {150, 3, 0.35f}};
    const float strength = 0.035f;              // their spread (sd)
    std::vector<float> v(size_t(kGrainW) * kGrainH);
    double sum = 0, sum2 = 0;
    for (int j = 0; j < kGrainH; ++j)
        for (int i = 0; i < kGrainW; ++i) {
            float x = (i + 0.5f) * MW / kGrainW, y = (j + 0.5f) * MH / kGrainH, n = 0;
            uint32_t seed = 1;
            for (const Layer& l : layers) n += l.w * noise(x, y, l.lx, l.ly, seed++);
            v[size_t(j) * kGrainW + size_t(i)] = n;
            sum += n;
            sum2 += double(n) * n;
        }
    double count = double(v.size()), mean = sum / count;
    float k = strength / float(std::sqrt(sum2 / count - mean * mean));
    std::vector<uint8_t> px(v.size() * 4);
    for (size_t t = 0; t < v.size(); ++t) {
        // the brightness factor 1 + n as twice the texel; dithered, 8 bits
        // being only steps of 0.8%
        float dither = (lattice(int(t), 0, 99) + 1) / 2;
        float grey = 128 * (1 + float(v[t] - mean) * k) + dither;
        uint8_t q = uint8_t(std::clamp(grey, 0.0f, 255.0f));
        px[t * 4] = px[t * 4 + 1] = px[t * 4 + 2] = q;
        px[t * 4 + 3] = 255;
    }
    SDL_Texture* tex = SDL_CreateTexture(r, SDL_PIXELFORMAT_ABGR8888, SDL_TEXTUREACCESS_STATIC,
                                         kGrainW, kGrainH);
    if (!tex) return nullptr;
    SDL_UpdateTexture(tex, nullptr, px.data(), kGrainW * 4);
    SDL_SetTextureScaleMode(tex, SDL_SCALEMODE_LINEAR);
    // colour = dst * src + src * dst; alpha kept
    SDL_BlendMode mul2 = SDL_ComposeCustomBlendMode(
        SDL_BLENDFACTOR_DST_COLOR, SDL_BLENDFACTOR_SRC_COLOR, SDL_BLENDOPERATION_ADD,
        SDL_BLENDFACTOR_ZERO, SDL_BLENDFACTOR_ONE, SDL_BLENDOPERATION_ADD);
    if (!SDL_SetTextureBlendMode(tex, mul2)) {  // a renderer without it: no grain
        SDL_DestroyTexture(tex);
        return nullptr;
    }
    return tex;
}

void brushed(const Draw& g, float x, float y, float w, float h, float r = 0,
             ImDrawFlags corners = 0) {
    if (!g.a.grain) return;
    g.dl->AddImageRounded(ImTextureRef(ImTextureID(intptr_t(g.a.grain))), g.p(x, y),
                          g.p(x + w, y + h), {x / MW, y / MH}, {(x + w) / MW, (y + h) / MH},
                          IM_COL32_WHITE, g.d(r), corners);
}

void draw_body(const Draw& g) {
    // the aluminium body: a chamfered rim, mitered at the corners, the top
    // face catching the light
    // (20 wide at the sides, 15 at the top and bottom, as photographed)
    g.bevel4(0, 0, MW, MH, 20, 15, 20, 15, rgb(236, 233, 220), rgb(230, 231, 230),
             rgb(176, 178, 181), rgb(188, 190, 193));
    g.frame(0, 0, MW, MH, rgb(150, 152, 156), 0, 1.5f);
    g.vgrad(20, 15, MW - 40, MH - 30, alu(211), alu(199));
    brushed(g, 20, 15, MW - 40, MH - 30);
    // the display panel, bronze, the width of the machine, set in: its top
    // face in shadow, the others lit; its corners a little rounded
    // (its side faces half the way to the LCD frame, the rest flat; the top
    // and bottom faces narrow; the corners rounded, as photographed)
    // (measured: from x 38 and y 31, its side faces 44 wide, the top and
    // bottom 13, then flat bronze to the LCD frame at 102)
    const ImU32 ptop = rgb(124, 111, 93), pbot = rgb(184, 172, 152);
    const float px0 = 38, py0 = 31, pw = MW - 2 * px0, ph = 240;
    g.bevel4(px0, py0, pw, ph, 44, 13, 44, 13, ptop, rgb(178, 165, 144), rgb(170, 157, 136),
             pbot);
    g.vgrad(px0 + 44, py0 + 13, pw - 88, ph - 26, rgb(158, 145, 124), rgb(148, 135, 115));
    // round the corners: the sliver between each corner and its arc in the
    // faceplate's silver
    const float pr = 6;
    const float xs[2] = {px0, px0 + pw}, ys[2] = {py0, py0 + ph};
    for (int cy = 0; cy < 2; ++cy)
        for (int cx = 0; cx < 2; ++cx) {
            float x = xs[cx], y = ys[cy], dx = cx ? -1.f : 1.f, dy = cy ? -1.f : 1.f;
            float ccx = x + dx * pr, ccy = y + dy * pr;             // the arc's centre
            ImVec2 pts[18];
            pts[0] = g.p(x, y);
            for (int i = 0; i <= 16; ++i) {
                float t = float(i) / 16 * 1.5707963f;               // corner arc
                pts[i + 1] = g.p(ccx - dx * pr * std::cos(t), ccy - dy * pr * std::sin(t));
            }
            g.dl->AddConcavePolyFilled(pts, 18, cy ? alu(204) : alu(210));
        }
    // the stripe under it
    g.rect(35, 288, 1825, 10, rgb(98, 106, 122));
    g.rect(35, 288, 1825, 2, rgb(130, 138, 152));
    // the letter keys' panel: the reservable keys' part a shade darker
    g.vgrad(40, 320, 1204, 182, alu(191), alu(185));
    g.rect(40, 502, 1204, 2, alu(215));
    g.vgrad(40, 504, 1204, 204, alu(181), alu(175));
    brushed(g, 40, 320, 1204, 388);
    // ENTER is not reservable: it sits in a notch of the faceplate's silver
    // that the reservable keys' zone goes around (photos)
    const Key& enter = kKeys[size_t(key_of(K_ENTER))];
    g.dl->AddRectFilled(g.p(enter.x - 11, enter.y - 11), g.p(1246, enter.y + enter.h + 11),
                        alu(203), g.d(10), ImDrawFlags_RoundCornersLeft);
    brushed(g, enter.x - 11, enter.y - 11, 1246 - enter.x + 11, enter.h + 22, 10,
            ImDrawFlags_RoundCornersLeft);
}

const char* kAnnun[8] = {"SHFT", "DEG", "RAD", "GRAD", "DEF", "RUN", "PRO", "RESERVE"};
// The centre of each, in character cells from the left edge of the first
// (cell i spans i .. i + 1, its gap column included), measured on photos
// of the user's PC-1211 against a full line of digits
// (manuals/PC-1211-IND*.jpg); RAD and GRAD are two separate words.
const float kAnnunAt[8] = {2.73f, 6.63f, 8.49f, 10.58f, 14.50f, 16.35f, 18.20f, 20.67f};

void draw_display(const Draw& g, App& a) {
    // the LCD in its chamfered silver frame, the glass's corners round
    const float gx = 115, gy = 97, gw = 1230, gh = 123;
    g.rect(102, 79, 1252, 155, rgb(120, 116, 108), 3);
    g.bevel(103, 80, 1250, 153, 9, rgb(222, 222, 218), rgb(212, 212, 208), rgb(168, 168, 164),
            rgb(156, 156, 152));
    g.vgrad(112, 89, 1232, 135, rgb(198, 198, 194), rgb(186, 186, 182));
    // the glass straight in the frame's opening, nothing around it; its
    // corners well rounded
    const float gr = 22;
    g.rect(gx, gy, gw, gh, rgb(170, 167, 66), gr);
    for (int i = 0; i < 6; ++i)                                 // a soft sheen
        g.rect(gx + 6, gy + 3, gw - 12, gh * (0.62f - i * 0.07f), rgb(196, 193, 88, 30), gr - 4);
    g.rect(gx + gr, gy, gw - 2 * gr, 3, rgb(0, 0, 0, 30));
    // the 24 characters across the whole glass, edge to edge, in its lower
    // part (photos: about 44% of its height, 12% left below)
    const float margin = 14;
    const float pitch = (gw - 2 * margin) / (24 * 6 - 1), vpitch = 8.1f;
    const float dot = pitch * 0.8f, vdot = vpitch * 0.8f, cell = 6 * pitch;
    const float x0 = gx + margin, y0 = gy + 54;
    uint64_t now = SDL_GetTicks();
    bool blink = (now / 420) % 2 == 0;
    // every element of the LCD shows faintly when unlit: the annunciators
    // and the battery dot as the character dots do
    const ImU32 lit = rgb(30, 32, 12, 230), unlit = rgb(0, 0, 0, 16);
    // the words centred 3 dot rows above the characters' top, the battery
    // dot over the middle of the last cell, a little higher (photos)
    for (int i = 0; i < 8; ++i)
        g.legend(x0 + kAnnunAt[i] * cell, gy + 29, kAnnun[i], 19,
                 a.power && (a.annun >> i & 1) ? lit : unlit);
    const float bat = 13, bx = x0 + 23.40f * cell, by = y0 - 3.3f * pitch;
    g.rect(bx - bat / 2, by - bat / 2, bat, bat, a.power ? rgb(64, 66, 34, 200) : unlit, bat / 2);
    for (int c = 0; c < 24; ++c) {
        uint8_t code = a.power ? a.cells[size_t(c)] : 0x11;
        // the cursor (Machine.md section 1): only the block blinks,
        // alternating with the character under it; the underscore and the
        // insertion frame (already in its cell) steady (the user's PC-1211)
        if (a.power && c == a.cur_col) {
            if (a.cur_kind == 0) code = 0x4E;
            else if (a.cur_kind == 1 && blink) code = 0x4C;
        }
        auto rows = lcd::dots(code);
        for (int r = 0; r < 7; ++r)
            for (int col = 0; col < 5; ++col) {
                float x = x0 + c * cell + col * pitch, y = y0 + r * vpitch;
                bool on = rows[size_t(r)] >> (4 - col) & 1;
                g.rect(x, y, dot, vdot, on ? rgb(32, 34, 14, 235) : rgb(0, 0, 0, 13));
            }
    }
    // the Sharp mark, SHARP, PC-1211, measured on a photo of the panel:
    // all right-aligned at 1737
    const ImU32 blue = rgb(34, 54, 176), back = rgb(168, 170, 172);
    auto ix = [](float nx) { return 1375 + nx * 0.155f; };   // the mark's own
    auto iy = [](float ny) { return 130 + ny * 0.146f; };    // 400 x 410 grid
    auto box = [&](float x0, float y0, float x1, float y1, ImU32 c) {
        g.rect(ix(x0), iy(y0), ix(x1) - ix(x0), iy(y1) - iy(y0), c);
    };
    box(0, 80, 400, 410, back);                                 // a grey "d"
    box(260, 0, 400, 80, back);
    for (int r = 0; r < 3; ++r) {
        float y0 = 110 + r * 95, y1 = y0 + 70;
        box(30, y0, 110, y1, blue);                             // hollow squares
        box(46, y0 + 15, 94, y1 - 15, back);
        box(130, y0, 205, y1, blue);                            // solid squares
    }
    box(290, 30, 370, 370, blue);                               // the bracket
    box(225, 110, 290, 180, blue);
    box(225, 300, 290, 370, blue);
    const ImU32 print = rgb(44, 38, 32);
    g.boxed(a.bold, "SHARP", 1516, 1739, 113, 143, rgb(250, 250, 248), rgb(206, 206, 204));
    g.boxed(a.font, "PC-1211", 1576, 1676, 153, 168, print);
    g.boxed(a.font, "POCKET COMPUTER", 1516, 1737, 173, 191, print);
    g.boxed(a.font, "MEMORY SAFE GUARD / AUTO POWER OFF", 1401, 1737, 225, 237, print);
}

void draw_mark(const Draw& g, Mark m, float cx, float cy, ImU32 c) {
    ImDrawList* dl = g.dl;
    switch (m) {
    case Mark::ArrowDown:
    case Mark::ArrowUp: {
        bool down = m == Mark::ArrowDown;
        float tip = down ? cy + 9 : cy - 9, tail = down ? cy - 9 : cy + 9;
        g.line(cx, tail, cx, tip, c, 3);
        dl->AddTriangleFilled(g.p(cx, tip + (down ? 3 : -3)), g.p(cx - 7, tip - (down ? 6 : -6)),
                              g.p(cx + 7, tip - (down ? 6 : -6)), c);
        g.line(cx - 9, tail, cx + 9, tail, c, 3);                  // the bar
        break;
    }
    case Mark::Left:
        dl->AddTriangleFilled(g.p(cx - 14, cy), g.p(cx + 10, cy - 12), g.p(cx + 10, cy + 12), c);
        break;
    case Mark::Right:
        dl->AddTriangleFilled(g.p(cx + 14, cy), g.p(cx - 10, cy - 12), g.p(cx - 10, cy + 12), c);
        break;
    default:
        break;
    }
}

void draw_key(const Draw& g, App& a, size_t i) {
    const Key& k = kKeys[i];
    bool pressed = a.down[i] || a.flash[i] > SDL_GetTicks();
    ImU32 rim, top, bottom, ink;
    switch (k.style) {
    case Style::Light: rim = rgb(72, 58, 48); top = rgb(212, 212, 210); bottom = rgb(192, 192, 190);
                       ink = kInk; break;
    case Style::Dark: rim = rgb(48, 36, 30); top = rgb(104, 86, 74); bottom = rgb(84, 68, 58);
                      ink = rgb(246, 242, 236); break;
    case Style::Shift: rim = rgb(150, 70, 18); top = rgb(252, 150, 52); bottom = rgb(240, 124, 30);
                       ink = rgb(255, 246, 232); break;
    case Style::Clear: rim = rgb(90, 10, 14); top = rgb(190, 30, 36); bottom = rgb(160, 18, 26);
                       ink = rgb(255, 248, 246); break;
    }
    if (pressed) {
        top = IM_COL32((top & 0xFF) * 85 / 100, (top >> 8 & 0xFF) * 85 / 100,
                       (top >> 16 & 0xFF) * 85 / 100, 255);
        bottom = top;
    }
    float sink = pressed ? 2 : 0;
    float y = k.y + sink;
    // a thick brown plastic rim, a dark line, then the face, itself a
    // little bevelled: lit at the top and left, shaded at the bottom
    g.rect(k.x + 1, k.y + 3, k.w, k.h, rgb(0, 0, 0, 60), 9);       // shadow
    g.rect(k.x, y, k.w, k.h, rim, 9);
    g.frame(k.x + 0.5f, y + 0.5f, k.w - 1, k.h - 1,
            IM_COL32(std::min(255, int(rim & 0xFF) + 40), std::min(255, int(rim >> 8 & 0xFF) + 34),
                     std::min(255, int(rim >> 16 & 0xFF) + 30), 255), 9, 1.5f);
    const float rx = 7, rt = 7, rb = 8.5f;
    g.rect(k.x + rx - 1, y + rt - 1, k.w - 2 * rx + 2, k.h - rt - rb + 2, rgb(26, 18, 14), 2);
    g.vgrad(k.x + rx, y + rt, k.w - 2 * rx, k.h - rt - rb, top, bottom);
    g.rect(k.x + rx, y + rt, k.w - 2 * rx, 2, rgb(255, 255, 255, 90));
    g.rect(k.x + rx, y + rt, 2, k.h - rt - rb, rgb(255, 255, 255, 60));
    g.rect(k.x + rx, y + k.h - rb - 1.5f, k.w - 2 * rx, 1.5f, rgb(0, 0, 0, 55));
    g.rect(k.x + k.w - rx - 1.5f, y + rt, 1.5f, k.h - rt - rb, rgb(0, 0, 0, 40));
    float cx = k.x + k.w / 2, cy = y + (k.h + rt - rb) / 2;
    bool dark = k.style != Style::Light;
    if (k.mark != Mark::None) {
        draw_mark(g, k.mark, cx, cy, ink);
    } else {
        char buf[2] = {0, 0};
        const char* t = k.label;
        if (!t) {
            buf[0] = char('A' + k.code - 0x51);
            t = buf;
        }
        size_t n = std::strlen(t);
        float facew = k.w - 2 * rx, faceh = k.h - rt - rb;
        float cap = dark ? (n > 1 ? 23 : 31) : 21;          // as measured on photos
        if (k.code == K_ENTER)                              // smaller, lighter
            g.legend(cx, cy, t, 16, ink, facew, faceh, a.font);
        else
            g.legend(cx, cy, t, cap, ink, facew * 0.84f, faceh * 0.8f);
    }
    if (k.second) {
        bool word = std::strlen(k.second) > 2;
        if (std::strcmp(k.second, "^") == 0) {                     // a full-height ∧
            float b = k.y - 6, t = b - 15;
            g.line(cx - 8, b, cx, t, kOrange, 3.4f);
            g.line(cx, t, cx + 8, b, kOrange, 3.4f);
        } else if (std::strcmp(k.second, "\"") == 0) {            // two bold ticks
            g.rect(cx - 7, k.y - 21, 4.5f, 10, kOrange, 1);
            g.rect(cx + 2.5f, k.y - 21, 4.5f, 10, kOrange, 1);
        } else {
            // printed on a baseline just above the key (photos)
            if (word)                                   // DEL, INS: larger, regular
                g.legend(cx, k.y - 7 - 8.5f, k.second, 17, kOrange, 1e9f, 1e9f, a.font, true);
            else
                g.legend(cx, k.y - 6 - 8.5f, k.second, 17, kOrange, 1e9f, 1e9f, nullptr, true);
        }
    }
}

void draw_keyboard(const Draw& g, App& a) {
    float off = LX, on = LX + PITCH;
    // the printed labels in a regular weight (photos)
    g.legend(on, LROW[0] - LKH / 2 - 15, "CA/BREAK", 14, kInk, 1e9f, 1e9f, a.font);
    g.line(off + LKW / 2, LROW[0], on - LKW / 2, LROW[0], kInk, 2.5f);  // OFF—ON—POWER
    g.line(on + LKW / 2, LROW[0], on + LKW / 2 + 24, LROW[0], kInk, 2.5f);
    {                                                           // after its line
        Draw::Ink h = g.ink(a.font, "H", 100), w = g.ink(a.font, "POWER", 100);
        float width = (w.x1 - w.x0) * 14 / (h.y1 - h.y0);
        g.legend(on + LKW / 2 + 30 + width / 2, LROW[0], "POWER", 14, kInk, 1e9f, 1e9f, a.font);
    }
    g.legend(1122, 690, "RESERVABLE KEYS", 12.5f, kInk, 1e9f, 1e9f, a.font);
    for (size_t i = 0; i < kKeys.size(); ++i) draw_key(g, a, i);
}

void draw_help(const Draw& g, const App& a) {
    std::string help = std::string(kHelp) + (a.real_speed ? "PC-1211 speed" : "full speed");
    g.centre(MW / 2, MH + 24, help.c_str(), 19, rgb(150, 150, 156));
}

void layout(App& a) {
    int w, h;
    SDL_GetCurrentRenderOutputSize(a.renderer, &w, &h);
    constexpr float margin = 40;                    // around the machine
    a.scale = std::min(w / (DW + 2 * margin), h / (DH + 2 * margin));
    a.ox = (w - DW * a.scale) / 2;
    a.oy = (h - DH * a.scale) / 2;
}

int hit(const App& a, float px, float py) {
    float x = (px - a.ox) / a.scale, y = (py - a.oy) / a.scale;
    for (size_t i = 0; i < kKeys.size(); ++i) {
        const Key& k = kKeys[i];
        if (x >= k.x && x < k.x + k.w && y >= k.y && y < k.y + k.h) return int(i);
    }
    return -1;
}

// UTF-8 to code points.
std::u32string decode(const char* s) {
    std::u32string out;
    const auto* u = reinterpret_cast<const unsigned char*>(s);
    while (*u) {
        char32_t c = *u++;
        int extra = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : c >= 0xC0 ? 1 : 0;
        if (extra) c &= 0x3F >> extra;
        while (extra-- && (*u & 0xC0) == 0x80) c = c << 6 | (*u++ & 0x3F);
        out.push_back(c);
    }
    return out;
}

int key_for_scancode(SDL_Scancode sc) {
    switch (sc) {
    case SDL_SCANCODE_LEFT: return key_of(K_LEFT);
    case SDL_SCANCODE_RIGHT: return key_of(K_RIGHT);
    case SDL_SCANCODE_UP: return key_of(K_UP);
    case SDL_SCANCODE_DOWN: return key_of(K_DOWN);
    case SDL_SCANCODE_RETURN: case SDL_SCANCODE_KP_ENTER: return key_of(K_ENTER);
    case SDL_SCANCODE_ESCAPE: return key_of(K_CL);
    case SDL_SCANCODE_TAB: return key_of(K_MODE);
    case SDL_SCANCODE_F1: return key_of(K_ON);
    default: return -1;
    }
}

// Alt + a key: SHFT and that key (the reservable keys, DEF programs).
int key_for_alt(SDL_Keycode kc) {
    if (kc >= SDLK_A && kc <= SDLK_Z) return key_of(uint8_t(0x51 + (kc - SDLK_A)));
    if (kc == SDLK_EQUALS) return key_of(0x34);
    if (kc == SDLK_SPACE) return key_of(0x11);
    return -1;
}

}  // namespace

// ------------------------------------------------------------ SDL

SDL_AppResult SDL_AppInit(void** state, int, char**) {
    SDL_SetAppMetadata("PC-1211", "1.0", "pc1211");
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO)) return SDL_APP_FAILURE;
    auto* a = new App;
    *state = a;
    SDL_WindowFlags flags = SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY;
#ifdef __EMSCRIPTEN__
    flags |= SDL_WINDOW_FILL_DOCUMENT;              // the whole page, scaled with it
#endif
    if (!SDL_CreateWindowAndRenderer("PC-1211", 1200, 521, flags, &a->window, &a->renderer))
        return SDL_APP_FAILURE;
    SDL_SetRenderVSync(a->renderer, 1);
    SDL_StartTextInput(a->window);
    SDL_AudioSpec spec{SDL_AUDIO_F32, 1, 44100};
    a->audio = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, nullptr, nullptr);
    if (a->audio) SDL_ResumeAudioStreamDevice(a->audio);

    IMGUI_CHECKVERSION();
    ImGui::CreateContext();
    ImGuiIO& io = ImGui::GetIO();
    io.IniFilename = nullptr;
    ImFontConfig cfg;
    cfg.FontDataOwnedByAtlas = false;
    a->font = io.Fonts->AddFontFromMemoryTTF(const_cast<unsigned char*>(kFont), int(kFontSize),
                                             16, &cfg);
    a->bold = io.Fonts->AddFontFromMemoryTTF(const_cast<unsigned char*>(kBold), int(kBoldSize),
                                             16, &cfg);
    ImGui_ImplSDLRenderer3_Init(a->renderer);
    a->grain = make_grain(a->renderer);

    a->host = {a, host_show, host_beep, host_load, host_save, host_remove};
    pc1211_power_on(&a->m, &a->host);
    a->last_ns = SDL_GetTicksNS();
    // For checking the drawing: PC1211_KEYS typed at start, PC1211_SHOT the
    // frame saved (BMP) after about two seconds.
    a->shot = SDL_getenv("PC1211_SHOT");
    a->real_speed = SDL_getenv("PC1211_SLOW") != nullptr;   // starts as F2 sets it
    if (const char* keys = SDL_getenv("PC1211_KEYS")) {
        for (char32_t ch : decode(keys)) {
            if (ch == '|') type_keys(*a, {K_ENTER});
            else if (ch == '@') type_keys(*a, {K_MODE});
            else type_keys(*a, keys_for(ch));
        }
    }
    return SDL_APP_CONTINUE;
}

SDL_AppResult SDL_AppEvent(void* state, SDL_Event* e) {
    App& a = *static_cast<App*>(state);
    SDL_ConvertEventToRenderCoordinates(a.renderer, e);
    switch (e->type) {
    case SDL_EVENT_QUIT:
        return SDL_APP_SUCCESS;
    case SDL_EVENT_KEY_DOWN: {
        if (e->key.repeat) break;
        SDL_Keymod mod = e->key.mod;
        if (mod & SDL_KMOD_ALT) {
            int k = key_for_alt(e->key.key);
            if (k >= 0) {
                type_keys(a, {K_SHIFT, kKeys[size_t(k)].code});
                break;
            }
        }
        if (e->key.scancode == SDL_SCANCODE_F2) {
            a.real_speed = !a.real_speed;
            a.credit = 0;
            break;
        }
        if ((mod & SDL_KMOD_CTRL) && e->key.key == SDLK_C) {
            type_keys(a, {K_ON});
            break;
        }
        switch (e->key.scancode) {
        case SDL_SCANCODE_BACKSPACE: type_keys(a, {K_LEFT, K_SHIFT, K_LEFT}); break;
        case SDL_SCANCODE_DELETE: type_keys(a, {K_SHIFT, K_LEFT}); break;
        case SDL_SCANCODE_INSERT: type_keys(a, {K_SHIFT, K_RIGHT}); break;
        default: {
            int k = key_for_scancode(e->key.scancode);
            if (k >= 0) {
                a.down[size_t(k)] = true;
                press(a, kKeys[size_t(k)].code);
            }
        }
        }
        break;
    }
    case SDL_EVENT_KEY_UP: {
        int k = key_for_scancode(e->key.scancode);
        if (k >= 0 && a.down[size_t(k)]) {
            a.down[size_t(k)] = false;
            release(a, kKeys[size_t(k)].code);
        }
        break;
    }
    case SDL_EVENT_TEXT_INPUT:
        if (SDL_GetModState() & (SDL_KMOD_ALT | SDL_KMOD_CTRL)) break;
        for (char32_t ch : decode(e->text.text)) type_keys(a, keys_for(ch));
        break;
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
        if (e->button.button == SDL_BUTTON_LEFT) {
            int k = hit(a, e->button.x, e->button.y);
            if (k >= 0) {
                a.mouse_key = k;
                a.down[size_t(k)] = true;
                press(a, kKeys[size_t(k)].code);
            }
        }
        break;
    case SDL_EVENT_MOUSE_BUTTON_UP:
        if (a.mouse_key >= 0) {
            a.down[size_t(a.mouse_key)] = false;
            release(a, kKeys[size_t(a.mouse_key)].code);
        }
        a.mouse_key = -1;
        break;
    default:
        break;
    }
    return SDL_APP_CONTINUE;
}

SDL_AppResult SDL_AppIterate(void* state) {
    App& a = *static_cast<App*>(state);
    uint64_t now = SDL_GetTicksNS();
    double dt = std::min(double(now - a.last_ns) / 1e9, 0.1);
    a.last_ns = now;
    if (a.power) run_machine(a, dt);

    layout(a);
    ImGuiIO& io = ImGui::GetIO();
    int w, h;
    SDL_GetCurrentRenderOutputSize(a.renderer, &w, &h);
    io.DisplaySize = ImVec2(float(w), float(h));
    io.DeltaTime = float(std::max(dt, 1e-4));
    ImGui_ImplSDLRenderer3_NewFrame();
    ImGui::NewFrame();
    Draw g{a, ImGui::GetBackgroundDrawList()};
    draw_body(g);
    draw_display(g, a);
    draw_keyboard(g, a);
    draw_help(g, a);
    ImGui::Render();
    SDL_SetRenderDrawColor(a.renderer, 40, 40, 44, 255);
    SDL_RenderClear(a.renderer);
    ImGui_ImplSDLRenderer3_RenderDrawData(ImGui::GetDrawData(), a.renderer);
    if (a.shot && ++a.frames > 30) {
        if (SDL_Surface* s = SDL_RenderReadPixels(a.renderer, nullptr)) {
            SDL_SaveBMP(s, a.shot);
            SDL_DestroySurface(s);
        }
        return SDL_APP_SUCCESS;
    }
    SDL_RenderPresent(a.renderer);
    return SDL_APP_CONTINUE;
}

void SDL_AppQuit(void* state, SDL_AppResult) {
    auto* a = static_cast<App*>(state);
    if (!a) return;
    if (a->grain) SDL_DestroyTexture(a->grain);
    ImGui_ImplSDLRenderer3_Shutdown();
    ImGui::DestroyContext();
    if (a->audio) SDL_DestroyAudioStream(a->audio);
    delete a;
}
