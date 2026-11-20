"""
packets_sampling.py  --  21 s vertical (9:16) Manim CE segment
================================================================
Topic: data travels as pulses, the receiver must sample at exactly the
sender's rate, and a tiny timing error turns zeros into ones.

Render:
    preview : manim -r 540,960 --fps 15 -p packets_sampling.py PacketsAndSampling
    final   : manim -r 1080,1920 --fps 30 -p packets_sampling.py PacketsAndSampling

HOW THE TIMING WORKS (read this if you tweak anything)
-------------------------------------------------------
* One master clock (self.T, a ValueTracker) is copied from
  self.renderer.time on every frame by an updater. Almost everything on
  screen is a pure function of that clock, so sync with the voiceover is
  deterministic and cannot drift.
* Every wait / play is "frame snapped": run_until() converts the remaining
  time to a whole number of frames, so each beat ends on exactly
  BEAT_START + DURATION. The elapsed scene time is printed at the end of
  each beat so you can verify it.
* No Tex / MathTex, no audio, no subtitles, no external assets.
"""
from __future__ import annotations

import bisect
import math
import random

import numpy as np
from manim import *  # noqa: F401,F403

# ---------------------------------------------------------------------------
# Frame / format.  9 x 16 units, rendered at 1080x1920 => 120 px per unit.
# ---------------------------------------------------------------------------
config.frame_width = 9
config.frame_height = 16
# Safety net: -ql / -qm are 16:9 presets and would squash a 9:16 frame.
# If a landscape resolution sneaks in, swap it for a vertical one.
if abs(config.pixel_width / config.pixel_height - 9 / 16) > 0.01:
    _short = min(config.pixel_width, config.pixel_height)
    config.pixel_width = _short
    config.pixel_height = 2 * round(_short * 16 / 9 / 2)

# ===========================================================================
# CONSTANTS  (everything you are likely to tweak lives here)
# ===========================================================================
SEED = 7

# ---- Timing: one entry per beat, seconds ----------------------------------
DURATIONS = {
    "beat_1": 4.0,   # packet flood
    "beat_2": 4.0,   # packets are just pulses
    "beat_3": 4.0,   # sampling at the exact same speed
    "beat_4": 4.0,   # drift
    "beat_5": 3.0,   # gibberish
    "beat_6": 2.0,   # reset + metronome
}
BEAT_NAMES = list(DURATIONS)
BEAT_START = {}
_acc = 0.0
for _name, _d in DURATIONS.items():
    BEAT_START[_name] = _acc
    _acc += _d
TOTAL_DURATION = _acc
assert abs(TOTAL_DURATION - 21.0) < 1e-9

# ---- Palette (only these accents are used) --------------------------------
BG = "#0B0F1A"
CYAN = "#00E5FF"         # healthy signal
CYAN_WHITE = "#CFF8FF"   # the "light" tint of the wire in beat 2
TEXT = "#E8EEF7"         # soft white
AMBER = "#FFB800"        # sampler / clock
ERR = "#FF3B6B"          # errors

# ---- Fonts ------------------------------------------------------------------
FONT_CANDIDATES = ["JetBrains Mono", "SF Mono", "Menlo", "Consolas",
                   "DejaVu Sans Mono", "Liberation Mono", "Courier New"]
FONT_FALLBACK = "monospace"
LABEL_SIZE = 30          # small uppercase labels
BIT_SIZE = 40            # received-bit glyphs and message characters
SENT_BIT_SIZE = 32       # little 1/0 above each pulse
COUNTER_SIZE = 70

# ---- Glow: (stroke-width multiplier, opacity) per stacked copy, widest first
GLOW_LAYERS = [(6.0, 0.05), (4.2, 0.09), (2.8, 0.16), (1.8, 0.30)]
GLOW_LAYERS_TEXT = [(5.0, 0.10), (3.0, 0.20)]

# ---- Layout (frame is x:-4.5..4.5, y:-8..8; top 12% & bottom 20% stay quiet)
Y_WAVE = 0.9             # vertical centre of the signal
WAVE_AMP = 0.75          # half-height of the square wave
X_SAMPLER = 0.0          # fixed screen x of the sampler line
Y_LABEL = 4.0            # top label row
Y_LOCK = 3.2             # tiny lock marker
Y_SENT_BITS = Y_WAVE + WAVE_AMP + 1.25   # the 1/0 floating over each pulse
Y_RX_LABEL = -1.45
Y_READOUT = -2.1         # received-bits row
Y_MSG = 1.4              # decoded message row
WIRE_WIDTH = 5.0

# ---- Beat 1 -----------------------------------------------------------------
NUM_PACKETS = 70
PACKET_SPEED_MIN, PACKET_SPEED_MAX = 2.0, 6.5   # scene units / second
LANE_OFFSETS = (1.8, 0.6, -0.6, -1.8)           # relative to Y_WAVE
LANE_X0, LANE_X1 = -3.05, 3.05
HERO_LANE = 1
HERO_ZOOM = 10.0
COUNTER_PEAK = 2.9e6

# ---- Signal / sampler -------------------------------------------------------
BIT_PERIOD = 0.4                       # seconds per bit
BIT_WIDTH = 0.8                        # scene units per bit
SCROLL_SPEED = BIT_WIDTH / BIT_PERIOD  # signal scrolls right -> left
FIRST_SAMPLE_T = BEAT_START["beat_3"] + 0.2   # fires at 8.2, 8.6, ... (every 0.4 s)
NUM_SAMPLES = 20                       # 10 in beat 3, 10 in beat 4

# ---- Drift (beat 4), in fractions of one bit period ------------------------
DRIFT_MAX = 0.72          # |max| offset; |drift| > 0.5 = sample leaves its bit
DRIFT_EARLY_SECS = 1.8    # 0 -> -DRIFT_MAX   (sampling too early)
DRIFT_LATE_SECS = 2.0     # -DRIFT_MAX -> +DRIFT_MAX  (then too late)
DRIFT_NS_PER_BIT = 1.0    # label scale: drift of 1.0 bit shows as 1.0 ns (exaggerated)

# ---- Bits that are sent (index n = bit that reaches the sampler at sample n)
#      n = 0..9 -> beat 3 (clean),  n = 10..19 -> beat 4 (errors appear)
DESIGNED_BITS = [1, 0, 1, 1, 0, 1, 0, 0, 1, 0,
                 1, 0, 1, 0, 1, 0, 1, 1, 0, 1,
                 0, 1]
BIT_INDEX_RANGE = (-24, 44)            # random bits fill everything else

# ---- Beat 5 -----------------------------------------------------------------
MESSAGE = "SEE YOU AT 7 PM"
GLYPH_POOL = list("#@%&?01/\\~") + ["▒"]
CORRUPTION_PEAK = 0.97
MESSAGE_PITCH = 0.52
READOUT_PITCH = 0.5
GLITCH_BURSTS = [(17.2, 17.7), (18.3, 18.8)]   # absolute seconds, 0.5 s each
GLITCH_SPLIT = 0.08                    # RGB split offset (scene units)

# ---- Beat 6 -----------------------------------------------------------------
METRO_Y = 0.9
METRO_SCALE = 1.3                      # overall icon size
METRO_TICK_GLOW_SECS = 0.4             # ring / glow pulse length (ends before 21.0)
METRO_MAX_ANGLE = math.radians(22)
METRO_PERIOD = 1.0                     # one full swing; a tick every 0.5 s
METRO_TICK_ZERO = BEAT_START["beat_6"] + 1.0   # extreme positions at 20.0 +- k*0.5
NOISE_FRAMES = 1200


# ===========================================================================
# Small helpers
# ===========================================================================
def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease(x):
    """rate_functions.smooth on a clamped 0..1 value."""
    return rate_functions.smooth(clamp01(x))


def ramp(t, a, b):
    """Smooth 0 -> 1 as t goes a -> b."""
    return ease((t - a) / (b - a))


def lerp_color(c1, c2, t):
    return interpolate_color(ManimColor(c1), ManimColor(c2), clamp01(t))


def pick_font():
    try:
        import manimpango
        installed = set(manimpango.list_fonts())
    except Exception:
        installed = set()
    for name in FONT_CANDIDATES:
        if name in installed:
            return name
    return FONT_FALLBACK


def fmt_count(v):
    if v < 1e3:
        return f"{int(v)}"
    if v < 1e6:
        return f"{v / 1e3:.1f}K"
    return f"{v / 1e6:.1f}M"


def level(bit):
    """Screen y of a HIGH / LOW level."""
    return Y_WAVE + (WAVE_AMP if bit else -WAVE_AMP)


def bit_center_x(n, T):
    """Screen x of the centre of bit n at scene time T (signal scrolls left)."""
    return X_SAMPLER + (FIRST_SAMPLE_T + n * BIT_PERIOD - T) * SCROLL_SPEED


def readout_x(slot):
    return (slot - 4.5) * READOUT_PITCH


def message_x(i):
    return (i - (len(MESSAGE) - 1) / 2) * MESSAGE_PITCH


def drift_at(T):
    """Sampler timing error in bit periods: 0 -> early (-) -> late (+)."""
    u = T - BEAT_START["beat_4"]
    if u <= 0:
        return 0.0
    if u < DRIFT_EARLY_SECS:
        return -DRIFT_MAX * rate_functions.smooth(u / DRIFT_EARLY_SECS)
    u2 = u - DRIFT_EARLY_SECS
    if u2 < DRIFT_LATE_SECS:
        return -DRIFT_MAX + 2 * DRIFT_MAX * rate_functions.smooth(u2 / DRIFT_LATE_SECS)
    return DRIFT_MAX


def build_bits():
    """Deterministic bit stream (seeded); designed bits override n = 0..21."""
    rng = random.Random(SEED)
    bits, prev = {}, 1
    for n in range(BIT_INDEX_RANGE[0], BIT_INDEX_RANGE[1] + 1):
        if rng.random() < 0.62:
            prev = 1 - prev
        bits[n] = prev
    for n, b in enumerate(DESIGNED_BITS):
        bits[n] = b
    return bits


def build_fires(bits):
    """Pre-compute every sampler event: when, how far off-centre, what it read."""
    fires = []
    for n in range(NUM_SAMPLES):
        t = FIRST_SAMPLE_T + n * BIT_PERIOD
        d = drift_at(t)
        idx = n + math.floor(d + 0.5)       # which bit the sample really lands in
        got, sent = bits[idx], bits[n]
        fires.append(dict(n=n, t=t, drift=d, x_off=d * BIT_WIDTH, sent=sent,
                          idx=idx, got=got, wrong=(got != sent),
                          row=n // 10, slot=n % 10))
    return fires


# ---------------------------------------------------------------------------
# Glow helpers
# ---------------------------------------------------------------------------
def make_glow(mob, color, width=4.0, opacity=1.0, layers=GLOW_LAYERS):
    """
    Fake glow: stack stroked copies (increasing width, decreasing opacity)
    BEHIND the main mobject. Returns a VGroup [wide ... narrow, main].
    The main mobject keeps its own fill.
    """
    group = VGroup()
    for width_mult, op in layers:
        g = mob.copy()
        g.set_fill(opacity=0)
        g.set_stroke(color=color, width=width * width_mult, opacity=op * opacity)
        group.add(g)
    main = mob.copy()
    main.set_stroke(color=color, width=width, opacity=opacity)
    group.add(main)
    return group


class GlowPath(VGroup):
    """A polyline with the same fake glow, re-pointed every frame (cheap)."""

    def __init__(self):
        super().__init__()
        self._layers = [VMobject() for _ in GLOW_LAYERS]
        self._core = VMobject()
        for m in (*self._layers, self._core):
            m.set_fill(opacity=0)
            self.add(m)

    def set_path(self, pts, color, width, opacity=1.0, glow=1.0):
        arr = np.array([[x, y, 0.0] for x, y in pts], dtype=float)
        self._core.set_points_as_corners(arr)
        self._core.set_stroke(color=color, width=width, opacity=opacity)
        for (width_mult, op), layer in zip(GLOW_LAYERS, self._layers):
            layer.set_points(self._core.points.copy())
            layer.set_stroke(color=color, width=width * width_mult,
                             opacity=op * opacity * glow)
        return self


# ===========================================================================
# THE SCENE
# ===========================================================================
class PacketsAndSampling(Scene):

    # ------------------------------------------------------------------ setup
    def construct(self):
        random.seed(SEED)
        np.random.seed(SEED)
        self._init_state()
        self._build_background()
        for name in BEAT_NAMES:
            getattr(self, name)()
        print(f"[done] total scene time = {self.renderer.time:.4f}s "
              f"(target {TOTAL_DURATION:.1f}s)")

    def _init_state(self):
        self.font = pick_font()
        self._txt_cache = {}
        self.bits = build_bits()
        self.fires = build_fires(self.bits)
        self.fire_times = [f["t"] for f in self.fires]
        rng = np.random.default_rng(SEED)
        self.noise = rng.random((NOISE_FRAMES, 40))
        # per-letter corruption thresholds: letters die in a shuffled order
        thr = np.linspace(0.06, 0.92, len(MESSAGE.replace(" ", "")))
        rng.shuffle(thr)
        self.thr = list(thr)

        # ValueTrackers
        self.T = ValueTracker(0.0)            # master clock (seconds)
        self.drift = ValueTracker(0.0)        # sampler error, bit periods
        self.corruption = ValueTracker(0.0)   # 0..1, driven by play() in beat 5

        clock = Mobject()

        # NOTE: the `dt` argument is deliberate. Manim treats a wait() as a frozen
        # still frame unless some updater is "time based" (takes dt); without it
        # nothing would move during our self.wait() calls.
        def tick(_m, dt):
            t = self.renderer.time            # exact time of the frame being drawn
            self.T.set_value(t)
            self.drift.set_value(drift_at(t))

        clock.add_updater(tick)
        self.add(clock)                       # FIRST in the scene => updates first
        self.always_update_mobjects = True    # belt and braces: never freeze frames

    # ---- timing helpers -----------------------------------------------------
    def snap(self, seconds):
        """A run_time that renders exactly round(seconds*fps) frames."""
        fps = config.frame_rate
        frames = max(1, round(seconds * fps))
        return (frames - 0.5) / fps

    def run_until(self, t_abs):
        """self.wait() padded to land on t_abs exactly (frame accurate)."""
        fps = config.frame_rate
        frames = round((t_abs - self.renderer.time) * fps)
        if frames > 0:
            self.wait((frames - 0.5) / fps)

    def report(self, name):
        target = BEAT_START[name] + DURATIONS[name]
        print(f"[{name}] elapsed scene time = {self.renderer.time:.4f}s "
              f"(target {target:.4f}s, err {self.renderer.time - target:+.4f}s)")

    # ---- text helpers -------------------------------------------------------
    def txt(self, s, color=TEXT, size=LABEL_SIZE):
        key = (s, color, size)
        if key not in self._txt_cache:
            self._txt_cache[key] = Text(s, font=self.font, font_size=size, color=color)
        return self._txt_cache[key].copy()

    def _timed_label(self, s, pos, alpha_fn, color=TEXT, size=LABEL_SIZE):
        m = self.txt(s, color, size).move_to(pos)
        m.add_updater(lambda mob: mob.set_opacity(alpha_fn(self.T.get_value())))
        return m

    def noise_at(self, T, k, hold=1):
        f = int(round(T * config.frame_rate)) // hold
        return self.noise[f % NOISE_FRAMES, k % 40]

    # ---- background ---------------------------------------------------------
    def _build_background(self):
        self.camera.background_color = BG
        grid = VGroup()
        for x in np.arange(-4.0, 4.01, 1.0):
            grid.add(Line([x, -8, 0], [x, 8, 0], stroke_width=1,
                          stroke_color=CYAN, stroke_opacity=0.04))
        for y in np.arange(-8.0, 8.01, 1.0):
            grid.add(Line([-4.5, y, 0], [4.5, y, 0], stroke_width=1,
                          stroke_color=CYAN, stroke_opacity=0.04))
        vignette = VGroup()
        for i in range(6):                    # soft dark fade at top & bottom edges
            h = 1.0 + 0.9 * i
            for edge in (UP, DOWN):
                r = Rectangle(width=9.4, height=h, stroke_width=0)
                r.set_fill(BG, opacity=0.13)
                r.move_to(edge * (8 - h / 2))
                vignette.add(r)
        grid.set_z_index(-20)
        vignette.set_z_index(-19)
        self.add(grid, vignette)

    # =======================================================================
    # BEAT 1  (0-4 s)  Packet flood
    # =======================================================================
    def beat_1(self):
        rng = np.random.default_rng(SEED + 1)
        lane_len = LANE_X1 - LANE_X0
        self.lane_ys = [Y_WAVE + d for d in LANE_OFFSETS]

        # --- static scaffolding: lanes + two nodes -------------------------
        self.lanes = VGroup(*[
            Line([LANE_X0, y, 0], [LANE_X1, y, 0], stroke_width=1.5,
                 stroke_color=TEXT, stroke_opacity=0.14) for y in self.lane_ys])
        self.hero_lane = self.lanes[HERO_LANE]
        self.lanes_other = VGroup(*[m for i, m in enumerate(self.lanes) if i != HERO_LANE])

        phone = VGroup(
            make_glow(RoundedRectangle(corner_radius=0.18, width=0.85, height=1.7),
                      TEXT, 3, 0.7, GLOW_LAYERS_TEXT),
            Circle(radius=0.08, stroke_width=0).set_fill(CYAN, 1).shift(DOWN * 0.45),
            Line([-0.14, 0.62, 0], [0.14, 0.62, 0], stroke_width=3,
                 stroke_color=TEXT, stroke_opacity=0.5),
        ).move_to([-3.75, Y_WAVE, 0])
        node = VGroup(
            make_glow(RegularPolygon(n=6, radius=0.72).rotate(PI / 2),
                      TEXT, 3, 0.7, GLOW_LAYERS_TEXT),
            Circle(radius=0.1, stroke_width=0).set_fill(CYAN, 1),
        ).move_to([3.75, Y_WAVE, 0])
        self.devices = VGroup(phone, node)

        # --- flood of packets (pure function of the clock) -----------------
        self.pk = []
        group = VGroup()
        for i in range(NUM_PACKETS):
            s = rng.uniform(0.8, 1.3)
            self.pk.append(dict(
                y=self.lane_ys[i % len(self.lane_ys)],
                dir=1 if rng.random() < 0.6 else -1,
                speed=rng.uniform(PACKET_SPEED_MIN, PACKET_SPEED_MAX),
                x0=rng.uniform(0, lane_len)))
            group.add(RoundedRectangle(corner_radius=0.045, width=0.3 * s, height=0.12 * s))
        self.flood = group

        def flood_update(g):
            T = self.T.get_value()
            fade = ramp(T, 0.0, 0.5) * (1 - ramp(T, 4.0, 4.6))
            for p, m in zip(self.pk, g):
                x = LANE_X0 + (p["x0"] + p["dir"] * p["speed"] * T) % lane_len
                m.move_to([x, p["y"], 0])
                o = fade * clamp01(min(x - LANE_X0, LANE_X1 - x) / 0.6)
                m.set_fill(CYAN, opacity=0.5 * o)
                m.set_stroke(CYAN, width=1.5, opacity=0.9 * o)

        flood_update(group)
        group.add_updater(flood_update)

        # --- hero packet: the one we zoom into later -----------------------
        self.hero = always_redraw(self._draw_hero)

        # --- counter -------------------------------------------------------
        self.counter_label = self._timed_label(
            "PACKETS / SEC", [0, 4.55, 0],
            lambda T: 0.75 * ramp(T, 0.0, 0.4) * (1 - ramp(T, 4.0, 4.5)))
        self.counter = always_redraw(self._draw_counter)

        self.add(self.flood, self.hero, self.counter_label, self.counter)
        self.play(FadeIn(self.lanes), FadeIn(self.devices),
                  run_time=self.snap(0.5), rate_func=rate_functions.smooth)
        self.run_until(BEAT_START["beat_1"] + DURATIONS["beat_1"])
        self.report("beat_1")

    def _draw_counter(self):
        T = self.T.get_value()
        p = clamp01(T / 3.4)
        v = COUNTER_PEAK * (1 - (1 - p) ** 3) + max(0.0, T - 3.4) * 3.0e5
        a = ramp(T, 0.0, 0.4) * (1 - ramp(T, 4.0, 4.5))
        m = self.txt(fmt_count(v), TEXT, COUNTER_SIZE).move_to([0, 3.75, 0])
        m.set_opacity(a)
        return m

    def _draw_hero(self):
        T = self.T.get_value()
        a = ramp(T, 2.6, 2.9) * (1 - ramp(T, 5.9, 6.0))
        if a < 0.003:
            return VGroup()
        # glides in along its lane, decelerating to a stop at screen centre
        xm = -3.4 + 3.4 * rate_functions.ease_out_cubic(clamp01((T - 2.6) / 2.3))
        zp = ramp(T, 4.4, 5.3)            # zoom in
        up = ramp(T, 5.2, 6.0)            # unfold into the wire
        Z = 1 + (HERO_ZOOM - 1) * zp
        cx = xm * (1 - zp)
        cy = lerp(self.lane_ys[HERO_LANE], Y_WAVE, zp)
        w = lerp(0.34 * Z, 10.4, up)
        h = lerp(0.14 * Z, 0.014, up)
        r = max(0.005, min(h / 2, 0.06 * Z))
        rect = RoundedRectangle(corner_radius=r, width=w, height=h).move_to([cx, cy, 0])
        rect.set_fill(CYAN, opacity=0.35 * (1 - up) * a)
        return make_glow(rect, CYAN, 1.5 + 2.5 * zp, a)

    # =======================================================================
    # BEAT 2  (4-8 s)  Packets are just pulses
    # =======================================================================
    def beat_2(self):
        t0 = BEAT_START["beat_2"]
        # other lanes + both nodes fade out (flood/counter fade via their clocks)
        self.play(FadeOut(self.devices), FadeOut(self.lanes_other),
                  run_time=self.snap(0.6), rate_func=rate_functions.smooth)   # 4.0 -> 4.6
        self.remove(self.flood, self.counter_label, self.counter)
        self.run_until(t0 + 1.0)
        self.play(FadeOut(self.hero_lane), run_time=self.snap(0.6),
                  rate_func=rate_functions.smooth)                            # 5.0 -> 5.6
        self.run_until(t0 + 1.9)                                              # 5.9

        # --- the wire / square wave, 1/0 glyphs, ELECTRICITY -> LIGHT label --
        self.wave = GlowPath()
        self.wave.add_updater(self._update_wave)
        self._update_wave(self.wave)
        self.sent_labels = always_redraw(self._draw_sent_labels)
        lab_e = self._timed_label(
            "ELECTRICITY", [0, Y_LABEL, 0],
            lambda T: 0.8 * ramp(T, 6.2, 6.5) * (1 - ramp(T, 6.9, 7.2)))
        lab_l = self._timed_label(
            "LIGHT", [0, Y_LABEL, 0],
            lambda T: 0.8 * ramp(T, 6.9, 7.2) * (1 - ramp(T, 7.6, 7.9)))
        self.add(self.wave, self.sent_labels, lab_e, lab_l)
        self._wave_labels = [lab_e, lab_l]
        self.run_until(t0 + DURATIONS["beat_2"])
        self.remove(*self._wave_labels)
        self.report("beat_2")

    def wire_color(self, T):
        # cyan -> cyan-white (hint of "light") -> back to healthy cyan
        return lerp_color(CYAN, CYAN_WHITE, ramp(T, 6.9, 7.3) * (1 - ramp(T, 7.6, 8.3)))

    def _visible_bits(self, T, half_width=5.0):
        centre = (T - FIRST_SAMPLE_T) / BIT_PERIOD
        n_lo = math.floor(centre - half_width / BIT_WIDTH) - 1
        n_hi = math.ceil(centre + half_width / BIT_WIDTH) + 1
        return range(n_lo, n_hi + 1)

    def _update_wave(self, path):
        T = self.T.get_value()
        front = 6.2 * clamp01((T - 6.0) / 1.0)        # amplitude spreads out from centre

        def amp(x):
            return ease((front - abs(x)) / 1.5)

        pts = []
        for n in self._visible_bits(T):
            c = bit_center_x(n, T)
            xl, xr = c - BIT_WIDTH / 2, c + BIT_WIDTH / 2
            sgn = 1 if self.bits[n] else -1
            pts.append((xl, Y_WAVE + sgn * WAVE_AMP * amp(xl)))
            pts.append((xr, Y_WAVE + sgn * WAVE_AMP * amp(xr)))
        alpha = ramp(T, 5.9, 6.0) * (1 - ramp(T, 16.0, 16.5))
        path.set_path(pts, self.wire_color(T), WIRE_WIDTH, alpha)

    def _draw_sent_labels(self):
        """Small 1/0 floating above every pulse (dims as the story moves on)."""
        T = self.T.get_value()
        front = 6.2 * clamp01((T - 6.0) / 1.0)
        base = (lerp(0.9, 0.55, ramp(T, 8.0, 8.6)) * (1 - ramp(T, 12.0, 12.6) * 0.3)
                * (1 - ramp(T, 16.0, 16.5)))
        g = VGroup()
        for n in self._visible_bits(T):
            x = bit_center_x(n, T)
            if abs(x) > 4.7:
                continue
            a = base * ease((front - abs(x) - 0.4) / 1.5) * clamp01((4.7 - abs(x)) / 0.5)
            if a < 0.02:
                continue
            m = self.txt(str(self.bits[n]), TEXT, SENT_BIT_SIZE).move_to([x, Y_SENT_BITS, 0])
            m.set_opacity(a)
            g.add(m)
        return g

    # =======================================================================
    # BEAT 3  (8-12 s)  Sampling at exactly the sender's speed
    # =======================================================================
    def beat_3(self):
        t0 = BEAT_START["beat_3"]
        T_END_SAMPLER = BEAT_START["beat_5"] + 0.5
        samp_alpha = lambda T: ramp(T, t0, t0 + 0.4) * (1 - ramp(T, 16.0, T_END_SAMPLER))
        y_lo = Y_WAVE - WAVE_AMP - 0.45
        y_hi = Y_WAVE + WAVE_AMP + 0.45

        # bit-boundary guide ticks (faint, scroll with the signal)
        n_ticks = 16
        ticks = VGroup(*[Line(ORIGIN, UP, stroke_width=1.5) for _ in range(n_ticks)])

        def ticks_update(g):
            T = self.T.get_value()
            n_lo = math.floor((T - FIRST_SAMPLE_T) / BIT_PERIOD - 5.2 / BIT_WIDTH)
            a = ramp(T, t0, t0 + 0.5) * (1 - ramp(T, 16.0, 16.4))
            for k, ln in enumerate(g):
                x = bit_center_x(n_lo + k, T) - BIT_WIDTH / 2
                ln.put_start_and_end_on([x, Y_WAVE - WAVE_AMP - 0.2, 0],
                                        [x, Y_WAVE + WAVE_AMP + 0.2, 0])
                ln.set_stroke(CYAN_WHITE, width=1.5,
                              opacity=0.22 * a * clamp01((4.6 - abs(x)) / 0.5))

        ticks_update(ticks)
        ticks.add_updater(ticks_update)
        ticks.set_z_index(-1)

        # sampler line + marker
        self.sampler = GlowPath()
        tri = Triangle().scale(0.13).rotate(PI).set_fill(AMBER, 1).set_stroke(width=0)

        def sampler_update(path):
            T = self.T.get_value()
            x = X_SAMPLER + self.drift.get_value() * BIT_WIDTH
            a = samp_alpha(T)
            flash = self._fire_pulse(T, 0.15)
            path.set_path([(x, y_lo), (x, y_hi)], AMBER, 3.5 * (1 + 0.5 * flash), a,
                          glow=1 + 0.9 * flash)
            tri.move_to([x, y_hi + 0.14, 0])
            tri.set_fill(AMBER, opacity=a)

        sampler_update(self.sampler)
        self.sampler.add_updater(sampler_update)

        self.lock = self._build_lock_marker(samp_alpha)
        self.stamps = always_redraw(self._draw_stamps)
        self.readout = always_redraw(self._draw_readout)
        lab_rate = self._timed_label(
            "SAMPLE RATE = SEND RATE", [0, Y_LABEL, 0],
            lambda T: 0.85 * ramp(T, 8.3, 8.7) * (1 - ramp(T, 12.0, 12.3)))
        lab_rx = self._timed_label(
            "RECEIVED BITS", [0, Y_RX_LABEL, 0],
            lambda T: 0.75 * ramp(T, 8.1, 8.5) * (1 - ramp(T, 16.0, 16.3)))
        self._beat3_labels = [lab_rate, lab_rx]

        self.add(ticks, self.sampler, tri, self.lock, self.stamps, self.readout,
                 lab_rate, lab_rx)
        self._beat3_objs = [ticks, self.sampler, tri, self.lock, self.stamps]
        self.run_until(t0 + DURATIONS["beat_3"])
        self.remove(lab_rate)
        self.report("beat_3")

    def _fire_pulse(self, T, dur):
        """1 right when the sampler fires, decaying to 0 over `dur` seconds."""
        i = bisect.bisect_right(self.fire_times, T + 1e-6) - 1
        if i < 0:
            return 0.0
        dt = T - self.fire_times[i]
        return clamp01(1 - dt / dur) if dt < dur else 0.0

    def _build_lock_marker(self, alpha_fn):
        """Tiny 'locked together' marker: cyan = sender tick, amber = sampler tick."""
        track = Line([-1.1, Y_LOCK, 0], [1.1, Y_LOCK, 0], stroke_width=1.5)
        send_tick = Line(ORIGIN, UP)
        samp_tick = Line(ORIGIN, UP)
        bridge = Line(ORIGIN, RIGHT)
        grp = VGroup(track, bridge, send_tick, samp_tick)

        def upd(_g):
            T = self.T.get_value()
            a = alpha_fn(T)
            d = self.drift.get_value()
            pulse = self._fire_pulse(T, 0.2)
            xs = clamp01(abs(d) / 1.0) * np.sign(d) * 1.0 * 1.4
            bad = abs(d) > 0.5
            track.set_stroke(TEXT, width=1.5, opacity=0.18 * a)
            send_tick.put_start_and_end_on([0, Y_LOCK - 0.2, 0], [0, Y_LOCK + 0.2, 0])
            send_tick.set_stroke(CYAN, width=4 + 4 * pulse, opacity=a)
            samp_tick.put_start_and_end_on([xs, Y_LOCK - 0.12, 0], [xs, Y_LOCK + 0.12, 0])
            samp_tick.set_stroke(ERR if bad else AMBER, width=3 + 4 * pulse, opacity=a)
            if abs(xs) > 0.02:
                bridge.put_start_and_end_on([0, Y_LOCK, 0], [xs, Y_LOCK, 0])
                bridge.set_stroke(ERR if bad else AMBER, width=2, opacity=0.6 * a)
            else:
                bridge.put_start_and_end_on([0, Y_LOCK, 0], [0.001, Y_LOCK, 0])
                bridge.set_stroke(AMBER, width=2, opacity=0)

        upd(grp)
        grp.add_updater(upd)
        return grp

    def _draw_stamps(self):
        """Amber sample dots (red if wrong), pulse rings and error underlines."""
        T = self.T.get_value()
        g = VGroup()
        for f in self.fires:
            dt = T - f["t"]
            if dt < -1e-6:
                break
            x = X_SAMPLER + f["x_off"] - SCROLL_SPEED * dt
            if x < -4.9:
                continue
            edge = clamp01((x + 4.8) / 0.8) * (1 - ramp(T, 16.0, 16.5))
            if edge < 0.01:
                continue
            wrong = f["wrong"]
            col = ERR if wrong else AMBER
            pop = ease(dt / 0.14)
            shake = 0.07 * math.sin(2 * PI * 16 * dt) * math.exp(-dt / 0.16) if wrong else 0.0
            pos = [x + shake, level(f["got"]), 0]
            r = 0.09 * (0.4 + 0.6 * pop)
            for k, op in ((2.9, 0.10), (1.9, 0.22)):          # halo
                g.add(Circle(radius=r * k, stroke_width=0).set_fill(col, op * edge).move_to(pos))
            g.add(Circle(radius=r, stroke_width=0).set_fill(col, edge).move_to(pos))
            if dt < 0.5:                                      # expanding pulse ring
                p = dt / 0.5
                ring = Circle(radius=0.1 + 0.55 * ease(p)).move_to(pos)
                ring.set_fill(opacity=0).set_stroke(col, width=3, opacity=0.8 * (1 - p) * edge)
                g.add(ring)
            if wrong:                                         # red underline under the bit
                cx = bit_center_x(f["n"], T)
                a = ease(dt / 0.2) * edge * clamp01((4.6 - abs(cx)) / 0.5)
                if a > 0.01:
                    y = Y_WAVE - WAVE_AMP - 0.3
                    seg = Line([cx - BIT_WIDTH / 2 + 0.06, y, 0], [cx + BIT_WIDTH / 2 - 0.06, y, 0])
                    g.add(make_glow(seg, ERR, 4, a))
        return g

    def _draw_readout(self):
        """RECEIVED BITS row: one glyph per sampler fire (shifts into message in beat 5)."""
        T = self.T.get_value()
        g = VGroup()
        if T >= BEAT_START["beat_5"]:
            return g
        for f in self.fires:
            dt = T - f["t"]
            if dt < -1e-6:
                break
            a_row = (1 - ramp(T, 12.0, 12.2)) if f["row"] == 0 else 1.0
            if a_row < 0.01:
                continue
            pop = ease(dt / 0.18)
            wrong = f["wrong"]
            shake = 0.07 * math.sin(2 * PI * 14 * dt) * math.exp(-dt / 0.18) if wrong else 0.0
            m = self.txt(str(f["got"]), ERR if wrong else CYAN, BIT_SIZE)
            m.scale(0.5 + 0.5 * pop).move_to([readout_x(f["slot"]) + shake, Y_READOUT, 0])
            m.set_opacity(a_row * pop)
            if wrong:
                g.add(make_glow(m, ERR, 1.5, a_row * pop, GLOW_LAYERS_TEXT))
            else:
                g.add(m)
        return g

    # =======================================================================
    # BEAT 4  (12-16 s)  Drift
    # =======================================================================
    def beat_4(self):
        t0 = BEAT_START["beat_4"]

        def dt_label():
            T = self.T.get_value()
            d = self.drift.get_value()
            ns = d * DRIFT_NS_PER_BIT
            s = f"ΔT = {ns:+.1f} NS" if abs(ns) >= 0.05 else "ΔT = 0.0 NS"
            a = 0.9 * ramp(T, 12.3, 12.6) * (1 - ramp(T, 16.0, 16.3))
            x = max(-2.2, min(2.2, X_SAMPLER + d * BIT_WIDTH))   # label floats with the sampler
            m = self.txt(s, ERR if abs(d) > 0.5 else TEXT, LABEL_SIZE).move_to([x, -0.72, 0])
            m.set_opacity(a)
            return m

        self.dt_label = always_redraw(dt_label)
        self.add(self.dt_label)
        self.run_until(t0 + DURATIONS["beat_4"])
        self.report("beat_4")

    # =======================================================================
    # BEAT 5  (16-19 s)  Gibberish
    # =======================================================================
    def beat_5(self):
        t0 = BEAT_START["beat_5"]
        self.message = always_redraw(self._draw_message)
        self.remove(self.readout)               # readout glyphs hand over to the message row
        self.add(self.message)
        self.run_until(t0 + 0.5)                # wave/sampler/labels finish fading (16.5)
        self.remove(self.wave, self.sent_labels, self.dt_label, *self._beat3_objs,
                    *self._beat3_labels)
        self.run_until(t0 + 1.0)                # 17.0: corruption starts ramping
        self.play(self.corruption.animate.set_value(CORRUPTION_PEAK),
                  run_time=self.snap(1.9), rate_func=rate_functions.smooth)   # -> 18.9
        self.run_until(t0 + DURATIONS["beat_5"])
        self.report("beat_5")

    def _in_burst(self, T):
        return any(a <= T < b for a, b in GLITCH_BURSTS)

    def _draw_message(self):
        """Received bits morph into a message; corruption + RGB-split glitch."""
        T = self.T.get_value()
        mp = ramp(T, 16.15, 17.0)                       # bits -> letters
        c = self.corruption.get_value()
        burst = self._in_burst(T)
        slots = [i for i, ch in enumerate(MESSAGE) if ch != " "]
        jitter = (self.noise_at(T, 38, 2) - 0.5) * 0.16 if burst else 0.0
        main, split_r, split_c = VGroup(), VGroup(), VGroup()

        for k, i in enumerate(slots):
            # bit glyph (k < 10) at its readout slot flying to its letter slot
            sx = readout_x(min(k, 9))
            x = lerp(sx, message_x(i), mp) + jitter
            y = lerp(Y_READOUT, Y_MSG, mp)
            if k < 10:
                f = self.fires[10 + k]
                wrong = f["wrong"]
                a = 1 - ramp(mp, 0.3, 0.6)
                if a > 0.01:
                    b = self.txt(str(f["got"]), ERR if wrong else CYAN, BIT_SIZE).move_to([x, y, 0])
                    b.set_opacity(a)
                    main.add(make_glow(b, ERR, 1.5, a, GLOW_LAYERS_TEXT) if wrong else b)
                a_letter = ramp(mp, 0.35, 0.7)
            else:
                a_letter = ramp(mp, 0.2, 0.8)
            if a_letter < 0.01:
                continue
            # corruption state of this letter
            thr = self.thr[k]
            ch, col, gib = MESSAGE[i], TEXT, False
            if c > thr + 0.06:
                gib = True
            elif c > thr:
                gib = self.noise_at(T, k) < 0.5       # flicker before it dies
            if gib:
                ch = GLYPH_POOL[int(self.noise_at(T, 20 + k, 2) * len(GLYPH_POOL))]
                col = ERR
            m = self.txt(ch, col, BIT_SIZE).move_to([x, y, 0])
            m.set_opacity(a_letter)
            main.add(make_glow(m, ERR, 1.5, a_letter, GLOW_LAYERS_TEXT) if gib else m)
            if burst and self.noise_at(T, 30 + k % 8) < 0.8:     # RGB split copies
                mr = self.txt(ch, ERR, BIT_SIZE).move_to([x + GLITCH_SPLIT, y + 0.012, 0])
                mc = self.txt(ch, CYAN, BIT_SIZE).move_to([x - GLITCH_SPLIT, y - 0.012, 0])
                mr.set_opacity(0.55 * a_letter)
                mc.set_opacity(0.55 * a_letter)
                split_r.add(mr)
                split_c.add(mc)
        return VGroup(split_r, split_c, main)

    # =======================================================================
    # BEAT 6  (19-21 s)  Reset and metronome
    # =======================================================================
    def beat_6(self):
        t0 = BEAT_START["beat_6"]
        self.remove(self.message)               # glitch clears instantly, on the frame boundary
        self.corruption.set_value(0.0)

        cy, S = METRO_Y, METRO_SCALE
        pivot = np.array([0.0, cy - 1.25 * S, 0.0])
        arm_len, weight_dist = 3.3 * S, 2.1 * S
        a_fn = lambda T: ramp(T, t0, t0 + 0.5)

        def theta(T):
            return METRO_MAX_ANGLE * math.cos(2 * PI * (T - METRO_TICK_ZERO) / METRO_PERIOD)

        body = VGroup(
            Polygon([-1.0 * S, cy - 1.7 * S, 0], [1.0 * S, cy - 1.7 * S, 0],
                    [0.34 * S, cy + 1.5 * S, 0], [-0.34 * S, cy + 1.5 * S, 0]
                    ).set_fill(TEXT, 0.04),
            Line([-1.15 * S, cy - 1.7 * S, 0], [1.15 * S, cy - 1.7 * S, 0]),
        )
        body_glow = make_glow(body[0], TEXT, 3.5, 0.8, GLOW_LAYERS_TEXT)
        base_line = body[1].set_stroke(TEXT, 5, 0.8)

        def body_update(_g):
            a = a_fn(self.T.get_value())
            for i, m in enumerate(body_glow):
                m.set_stroke(opacity=[0.1, 0.2, 0.8][i] * a)
            body_glow[-1].set_fill(TEXT, opacity=0.04 * a)
            base_line.set_stroke(opacity=0.8 * a)

        metro_static = VGroup(body_glow, base_line)
        metro_static.add_updater(body_update)

        arm = GlowPath()

        def arm_update(path):
            T = self.T.get_value()
            th = theta(T)
            tip = pivot + arm_len * np.array([math.sin(th), math.cos(th), 0])
            pulse = self._tick_pulse(T, METRO_TICK_GLOW_SECS)
            path.set_path([(pivot[0], pivot[1]), (tip[0], tip[1])], AMBER, 4,
                          a_fn(T), glow=1 + 1.2 * pulse)

        arm_update(arm)
        arm.add_updater(arm_update)

        def draw_weight():
            T = self.T.get_value()
            th = theta(T)
            pos = pivot + weight_dist * np.array([math.sin(th), math.cos(th), 0])
            w = RoundedRectangle(corner_radius=0.07 * S, width=0.44 * S, height=0.3 * S)
            w.rotate(-th).move_to(pos).set_fill(AMBER, a_fn(T))
            pulse = self._tick_pulse(T, METRO_TICK_GLOW_SECS)
            return make_glow(w, AMBER, 2, a_fn(T) * (0.6 + 0.4 * pulse), GLOW_LAYERS_TEXT)

        def draw_pivot_and_ring():
            T = self.T.get_value()
            g = VGroup(Circle(radius=0.11 * S, stroke_width=0).set_fill(AMBER, a_fn(T)).move_to(pivot))
            for k in range(-1, 4):                  # ring pulse on every tick (0.5 s apart)
                tk = METRO_TICK_ZERO + 0.5 * (k - 1)
                dtk = T - tk
                if 0.0 <= dtk < METRO_TICK_GLOW_SECS and tk > t0 + 0.2:
                    p = dtk / METRO_TICK_GLOW_SECS
                    ring = Circle(radius=(1.5 + 1.1 * ease(p)) * S).move_to([0, cy, 0])
                    ring.set_fill(opacity=0)
                    g.add(make_glow(ring, AMBER, 2.5, 0.55 * (1 - p), GLOW_LAYERS_TEXT))
            return g

        self.add(metro_static, arm, always_redraw(draw_weight), always_redraw(draw_pivot_and_ring))
        self.run_until(t0 + DURATIONS["beat_6"])
        self.report("beat_6")

    def _tick_pulse(self, T, dur):
        """1 at each metronome tick (pendulum at an extreme), decaying to 0."""
        k = math.floor((T - METRO_TICK_ZERO) / (METRO_PERIOD / 2) + 1e-9)
        dt = T - (METRO_TICK_ZERO + k * METRO_PERIOD / 2)
        return clamp01(1 - dt / dur) if 0 <= dt < dur else 0.0