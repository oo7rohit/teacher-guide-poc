"""
packets_sampling.py
===================
Vertical (9:16) Manim Community Edition scene — "Packets & Sampling".

21.0 s segment, six beats, no audio, no subtitles.
Render with:
    manim -r 1080,1920 --fps 30 -p packets_sampling.py PacketsAndSampling
"""

import random
import numpy as np
from manim import *

# ---------------------------------------------------------------------------
# 0.  FRAME / RENDER CONFIG  (vertical 9:16)
#     NOTE: deliberately NOT setting pixel_width/height here so that the
#     `-r WxH` CLI flag (and low-quality previews) still work.
# ---------------------------------------------------------------------------
config.frame_width = 9.0
config.frame_height = 16.0
config.background_color = "#0B0F1A"

# ---------------------------------------------------------------------------
# 1.  TIMING  — must sum to exactly 21.0 s
# ---------------------------------------------------------------------------
DURATIONS = {
    "beat_1": 4.0,   # packet flood
    "beat_2": 4.0,   # packets are pulses
    "beat_3": 4.0,   # sampling at the exact rate
    "beat_4": 4.0,   # drift
    "beat_5": 3.0,   # gibberish
    "beat_6": 2.0,   # metronome
}
assert abs(sum(DURATIONS.values()) - 21.0) < 1e-9, "Beats must total 21.0 s"

# ---------------------------------------------------------------------------
# 2.  PALETTE + FONT  (tweakable)
# ---------------------------------------------------------------------------
BG_COLOR      = "#0B0F1A"     # deep navy
C_CYAN        = "#00E5FF"     # healthy signal
C_CYAN_LIGHT  = "#A8F4FF"     # "light" variant used in beat 2
C_WHITE       = "#E8EEF7"     # soft white text
C_AMBER       = "#FFB800"     # sampler / clock
C_RED         = "#FF3B6B"     # errors

MONO = "monospace"            # safe fallback if the family is missing
FONT_SCALE = 2.0              # frame is 16 units tall -> double point sizes

# ---------------------------------------------------------------------------
# 3.  LAYOUT / MOTION CONSTANTS  (all tweakable)
# ---------------------------------------------------------------------------
SEED = 1234

# --- beat 1 -----------------------------------------------------------------
ACTION_Y   = 0.70
LANE_DY    = [-1.5, -0.5, 0.5, 1.5]
LANE_YS    = [ACTION_Y + d for d in LANE_DY]
LANE_X0    = -2.55
LANE_X1    =  2.55
PACKET_COUNT = 72                 # 60–80 keeps render fast
PACKET_SPEED_RANGE = (0.55, 1.55)  # lane-lengths / second
COUNTER_Y  = 3.85

# --- beat 2/3 : the wire ----------------------------------------------------
WAVE_Y     = 1.60                 # centre line of the square wave
WAVE_AMP   = 0.55                 # half height of the wave
PERIOD     = 1.35                 # scene units per bit
BIT_RATE   = 2.0                  # bits per second  (bit period = 0.5 s)
WIRE_W     = 8.40
WIRE_H     = 1.95

# --- beat 3/4 : sampling ----------------------------------------------------
DRIFT_EPS      = -0.32            # receiver frequency error used in beat 4
NS_PER_BIT     = 0.40             # how many "ns" one bit of drift represents
RECV_Y         = -0.90            # y of the received-bits readout
MAX_RECV_SHOWN = 12

# --- beat 5 : message -------------------------------------------------------
MSG_CLEAN = "SEE YOU AT 7 PM"
MSG_POS   = np.array([0.0, WAVE_Y, 0.0])
GLYPHS    = ["#", "@", "%", "&", "?", "0", "1", "/", "\\", "~", "=", "+"]

# --- beat 6 : metronome -----------------------------------------------------
METRO_Y      = 0.90
SWING_AMP    = 0.55               # radians
SWING_FREQ   = 1.30               # Hz

# ---------------------------------------------------------------------------
# 4.  FIXED-RANDOM TABLES
# ---------------------------------------------------------------------------
random.seed(SEED)
np.random.seed(SEED)

BIT_PATTERN = [1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0,
               0, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0, 1]

_rng_thresh = random.Random(99)
CORRUPT_THRESH = [_rng_thresh.uniform(0.0, 0.92) for _ in MSG_CLEAN]

# ---------------------------------------------------------------------------
# 5.  SMALL HELPERS
# ---------------------------------------------------------------------------
def T(s, size=22, color=C_WHITE, **kw):
    """Monospace Text with the vertical-frame font multiplier applied."""
    return Text(s, font=MONO, font_size=int(size * FONT_SCALE), color=color, **kw)


def mix(c1, c2, a):
    """Linear colour blend, robust to string inputs."""
    return interpolate_color(ManimColor(c1), ManimColor(c2), float(np.clip(a, 0, 1)))


def glow(mob, color, widths=(16, 10, 6, 3), opacities=(0.05, 0.09, 0.14, 0.22),
         scale=1.0):
    """Fake a glow by stacking blurred-looking stroke copies behind `mob`."""
    layers = VGroup()
    for w, o in zip(widths, opacities):
        c = mob.copy()
        c.set_stroke(color=color, width=w, opacity=o * scale)
        layers.add(c)
    layers.add(mob)
    return layers


def fmt_count(v):
    """2 400 000 -> '2.40M'."""
    if v >= 1_000_000:
        return f"{v / 1_000_000:.2f}M"
    if v >= 1_000:
        return f"{v / 1_000:.1f}K"
    return f"{int(v)}"


def square_wave_points(phase, period, y0, amp, x_min, x_max, bits):
    """Points of a scrolling square wave (corners, not Bezier)."""
    offset = -phase * period
    k0 = int(np.floor((x_min - offset) / period)) - 1
    k1 = int(np.ceil((x_max - offset) / period)) + 1
    pts, prev_y = [], None
    for k in range(k0, k1 + 1):
        b = bits[k % len(bits)]
        y = y0 + (amp if b else -amp)
        xa = offset + k * period
        xb = xa + period
        if prev_y is None:
            pts.append([xa, y, 0.0])
        elif prev_y != y:
            pts.append([xa, y, 0.0])        # vertical edge
        pts.append([xb, y, 0.0])            # horizontal top/bottom
        prev_y = y
    return [np.array(p) for p in pts]


def glitch_amount(t):
    """Binary burst envelope: 0.4 s of glitch every 1.0 s."""
    return 1.0 if (t % 1.0) < 0.40 else 0.0


# ---------------------------------------------------------------------------
# 6.  THE SCENE
# ---------------------------------------------------------------------------
class PacketsAndSampling(Scene):

    # -- construction -------------------------------------------------------
    def construct(self):
        self.camera.background_color = BG_COLOR
        random.seed(SEED)
        np.random.seed(SEED)

        # master clock: everything that scrolls reads from this
        self.clock = ValueTracker(0.0)
        self.clock.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(self.clock)

        # shared state
        self.wire_hue  = ValueTracker(0.0)
        self.wave_op   = ValueTracker(0.0)
        self.bits_op   = ValueTracker(0.0)
        self.ticks_op  = ValueTracker(0.0)
        self.eps       = ValueTracker(0.0)
        self.corrupt   = ValueTracker(0.0)
        self.msg_op    = ValueTracker(0.0)
        self.metro_op  = ValueTracker(0.0)
        self.samples   = []
        self.sampling_on = False

        # pre-baked glyph mobjects (copies are far cheaper than new Text())
        self._bit_one  = T("1", 20, C_WHITE)
        self._bit_zero = T("0", 20, C_WHITE)
        self._dig_one  = T("1", 24, C_WHITE)
        self._dig_zero = T("0", 24, C_WHITE)

        self._build_backdrop()

        self.beat_1()
        self.beat_2()
        self.beat_3()
        self.beat_4()
        self.beat_5()
        self.beat_6()

        print(f"[TOTAL] scene time = {self.renderer.time:.3f}s")

    # -- quiet backdrop -----------------------------------------------------
    def _build_backdrop(self):
        lines = VGroup(*[
            Line([-4.5, y, 0], [4.5, y, 0],
                 stroke_color=C_CYAN, stroke_width=1.0, stroke_opacity=0.025)
            for y in np.linspace(-6.0, 6.0, 9)
        ])
        self.add(lines)

    # -- timing helper ------------------------------------------------------
    def _pad(self, t0, duration, name):
        remaining = duration - (self.renderer.time - t0)
        if remaining > 0:
            self.wait(remaining)
        print(f"[{name}] elapsed = {self.renderer.time:.3f}s "
              f"(target {duration:.2f}s)")

    def _kill(self, *mobs, run_time=0.4):
        for m in mobs:
            m.clear_updaters()
        self.play(*[FadeOut(m) for m in mobs], run_time=run_time)

    # =======================================================================
    # BEAT 1 — 0.0 → 4.0  : packet flood
    # =======================================================================
    def beat_1(self):
        t0 = self.renderer.time

        # ---- abstract devices -------------------------------------------
        def device(x):
            body = RoundedRectangle(
                width=1.05, height=3.55, corner_radius=0.24,
                stroke_color=C_CYAN, stroke_width=2.2,
                fill_color=C_CYAN, fill_opacity=0.045,
            ).move_to([x, ACTION_Y, 0])
            halo = Circle(radius=0.24, stroke_color=C_CYAN,
                          stroke_width=1.6, fill_opacity=0.0
                          ).move_to([x, ACTION_Y, 0])
            halo.set_stroke(opacity=0.22)
            dot = Dot(point=[x, ACTION_Y, 0], radius=0.075, color=C_CYAN)
            return VGroup(body, halo, dot)

        dev_l = device(-3.35)
        dev_r = device(3.35)

        # ---- lanes -------------------------------------------------------
        lanes = VGroup(*[
            Line([LANE_X0 - 0.15, y, 0], [LANE_X1 + 0.15, y, 0],
                 stroke_color=C_CYAN, stroke_width=1.4, stroke_opacity=0.16)
            for y in LANE_YS
        ])

        # ---- packets -----------------------------------------------------
        specs = [{
            "lane":  random.randrange(len(LANE_YS)),
            "dir":   random.choice((-1, 1)),
            "speed": random.uniform(*PACKET_SPEED_RANGE),
            "off":   random.random(),
            "w":     random.uniform(0.26, 0.42),
        } for _ in range(PACKET_COUNT)]

        packets = VGroup(*[
            RoundedRectangle(width=s["w"], height=0.17, corner_radius=0.06,
                             stroke_color=C_CYAN, stroke_width=1.3,
                             fill_color=C_CYAN, fill_opacity=0.40)
            for s in specs
        ])

        def update_packets(mob):
            t = self.renderer.time - t0
            span = LANE_X1 - LANE_X0
            for m, s in zip(mob, specs):
                u = (s["off"] + t * s["speed"]) % 1.0
                x = LANE_X0 + u * span if s["dir"] > 0 else LANE_X1 - u * span
                m.move_to([x, LANE_YS[s["lane"]], 0.0])

        packets.add_updater(update_packets)
        update_packets(packets)

        # ---- counter -----------------------------------------------------
        self.pkt_count = ValueTracker(0.0)
        self.counter_label = T("PACKETS / SEC", 20, C_WHITE
                               ).move_to([0, COUNTER_Y + 0.52, 0])
        self.counter_num = always_redraw(lambda: T(
            fmt_count(self.pkt_count.get_value()), 34, C_CYAN
        ).move_to([0, COUNTER_Y, 0]))
        self.add(self.counter_num)

        self.b1_group = VGroup(dev_l, dev_r, lanes, packets)

        # ---- timeline ----------------------------------------------------
        self.play(                                          # 0.0 → 0.9
            FadeIn(dev_l, shift=RIGHT * 0.25),
            FadeIn(dev_r, shift=LEFT * 0.25),
            LaggedStart(*[Create(l) for l in lanes], lag_ratio=0.12),
            FadeIn(self.counter_label),
            run_time=0.9,
        )
        self.play(                                          # 0.9 → 2.5
            FadeIn(packets),
            self.pkt_count.animate(rate_func=rush_from).set_value(2_400_000),
            run_time=1.6,
        )
        self.wait(1.5)                                      # 2.5 → 4.0

        self._pad(t0, DURATIONS["beat_1"], "beat_1")

    # =======================================================================
    # BEAT 2 — 4.0 → 8.0  : packets are just pulses
    # =======================================================================
    def beat_2(self):
        t0 = self.renderer.time

        hero = RoundedRectangle(width=0.36, height=0.17, corner_radius=0.06,
                                stroke_color=C_CYAN, stroke_width=1.6,
                                fill_color=C_CYAN, fill_opacity=0.55)
        hero.move_to([1.9, ACTION_Y, 0])

        # ---- 0.0 → 0.7 : flood out, hero in ------------------------------
        self.counter_num.clear_updaters()
        self.play(
            FadeOut(self.b1_group),
            FadeOut(self.counter_label),
            FadeOut(self.counter_num),
            FadeIn(hero, shift=LEFT * 0.3),
            run_time=0.7,
        )

        # ---- 0.7 → 1.2 : hero slides to centre ---------------------------
        self.play(hero.animate.move_to([0, WAVE_Y, 0]), run_time=0.5)

        # ---- 1.2 → 2.0 : unfolds into the wire ---------------------------
        wire_band = RoundedRectangle(width=WIRE_W, height=WIRE_H,
                                     corner_radius=0.28,
                                     stroke_color=C_CYAN, stroke_width=1.2,
                                     fill_color=C_CYAN, fill_opacity=0.05)
        wire_band.move_to([0, WAVE_Y, 0])
        wire_band.set_stroke(opacity=0.22)

        self.phase = ValueTracker(0.0)
        self.phase.add_updater(lambda m, dt: m.increment_value(dt * BIT_RATE))
        self.add(self.phase)

        self.wave = always_redraw(self._make_wave)
        self.add(self.wave)

        self.play(
            Transform(hero, wire_band),
            self.wave_op.animate.set_value(1.0),
            run_time=0.8,
        )
        self.wire_band = hero        # `hero` now *is* the band in the scene

        # ---- 2.0 → 2.5 : bit labels --------------------------------------
        self.bits = always_redraw(self._make_bit_labels)
        self.add(self.bits)
        self.play(self.bits_op.animate.set_value(1.0), run_time=0.5)

        # ---- 2.5 → 3.5 : ELECTRICITY → LIGHT ------------------------------
        self.elec = T("ELECTRICITY", 20, C_WHITE
                      ).move_to([0, WAVE_Y - 1.75, 0])
        self.light = T("LIGHT", 20, C_WHITE
                       ).move_to([0, WAVE_Y - 1.75, 0])

        self.play(FadeIn(self.elec, shift=UP * 0.15), run_time=0.4)
        self.play(
            Transform(self.elec, self.light),
            self.wire_hue.animate(rate_func=smooth).set_value(1.0),
            run_time=0.6,
        )
        self.wait(0.5)                                       # 3.5 → 4.0

        self._pad(t0, DURATIONS["beat_2"], "beat_2")

    # -- wave / label builders ---------------------------------------------
    def _make_wave(self):
        a = self.wave_op.get_value()
        if a < 0.002:
            return VGroup()
        col = mix(C_CYAN, C_CYAN_LIGHT, self.wire_hue.get_value())
        vm = VMobject()
        vm.set_points_as_corners(
            square_wave_points(self.phase.get_value(), PERIOD,
                               WAVE_Y, WAVE_AMP,
                               -WIRE_W / 2, WIRE_W / 2, BIT_PATTERN)
        )
        vm.set_stroke(color=col, width=4.2, opacity=a)
        vm.set_fill(opacity=0)
        return glow(vm, col, scale=a)

    def _make_bit_labels(self):
        a = self.bits_op.get_value()
        grp = VGroup()
        if a < 0.01:
            return grp
        offset = -self.phase.get_value() * PERIOD
        k0 = int(np.floor((-WIRE_W / 2 - offset) / PERIOD))
        k1 = int(np.ceil((WIRE_W / 2 - offset) / PERIOD))
        for k in range(k0, k1 + 1):
            b = BIT_PATTERN[k % len(BIT_PATTERN)]
            xc = offset + (k + 0.5) * PERIOD
            if xc < -WIRE_W / 2 + 0.30 or xc > WIRE_W / 2 - 0.30:
                continue
            m = (self._bit_one if b else self._bit_zero).copy()
            m.move_to([xc, WAVE_Y + WAVE_AMP + 0.42, 0])
            m.set_opacity(a * (0.85 if b else 0.50))
            grp.add(m)
        return grp

    # =======================================================================
    # BEAT 3 — 8.0 → 12.0  : sampling at exactly the sender's rate
    # =======================================================================
    def beat_3(self):
        t0 = self.renderer.time

        # ---- 0.0 → 0.3 : clear the "LIGHT" label --------------------------
        self.play(FadeOut(self.elec), run_time=0.3)

        # ---- sampler line (amber, glowing) --------------------------------
        line = Line([0, WAVE_Y - WAVE_AMP - 0.45, 0],
                    [0, WAVE_Y + WAVE_AMP + 0.55, 0],
                    stroke_color=C_AMBER, stroke_width=3.0)
        self.sampler_group = glow(line, C_AMBER)

        # ---- bit-boundary guide ticks -------------------------------------
        self.ticks = always_redraw(self._make_bit_ticks)
        self.add(self.ticks)

        # ---- readout / labels ---------------------------------------------
        self.recv_label = T("RECEIVED BITS", 18, C_WHITE
                            ).move_to([0, RECV_Y + 0.62, 0])
        self.rate_label = T("SAMPLE RATE = SEND RATE", 18, C_WHITE
                            ).move_to([0, -2.15, 0])

        self.dots = always_redraw(self._make_sample_dots)
        self.recv = always_redraw(self._make_received)
        self.add(self.dots, self.recv)

        # ---- receiver clock ------------------------------------------------
        self.rx_phase = ValueTracker(self.phase.get_value())
        self._next_sample_idx = int(
            np.floor(self.phase.get_value() - 0.5)) + 1
        self.rx_phase.add_updater(self._rx_update)
        self.add(self.rx_phase)

        # ---- 0.3 → 0.7 : everything in ------------------------------------
        self.play(
            FadeIn(self.sampler_group),
            self.ticks_op.animate.set_value(1.0),
            FadeIn(self.recv_label),
            FadeIn(self.rate_label),
            run_time=0.4,
        )

        # ---- 0.7 → 4.0 : locked sampling ----------------------------------
        self.sampling_on = True
        self.wait(3.3)

        self._pad(t0, DURATIONS["beat_3"], "beat_3")

    # -- sampling machinery -------------------------------------------------
    def _rx_update(self, m, dt):
        if not self.sampling_on:
            return
        m.increment_value(dt * BIT_RATE * (1.0 + self.eps.get_value()))
        self._fire_samples()

    def _fire_samples(self):
        p = self.rx_phase.get_value()
        while True:
            n = self._next_sample_idx
            target = n + 0.5
            if p < target:
                break
            S = self.phase.get_value()          # sender phase right now
            idx = int(np.floor(S))
            bit = BIT_PATTERN[idx % len(BIT_PATTERN)]
            expected = BIT_PATTERN[n % len(BIT_PATTERN)]
            self.samples.append({
                "n": n,
                "y": WAVE_Y + (WAVE_AMP if bit else -WAVE_AMP),
                "bit": bit,
                "ok": (bit == expected),
                "t": self.renderer.time,
                "delta": S - target,            # drift in bit-periods
            })
            self._next_sample_idx += 1

    def _make_bit_ticks(self):
        a = self.ticks_op.get_value()
        grp = VGroup()
        if a < 0.01:
            return grp
        offset = -self.phase.get_value() * PERIOD
        k0 = int(np.floor((-WIRE_W / 2 - offset) / PERIOD))
        k1 = int(np.ceil((WIRE_W / 2 - offset) / PERIOD))
        for k in range(k0, k1 + 1):
            x = offset + k * PERIOD
            if x < -WIRE_W / 2 + 0.02 or x > WIRE_W / 2 - 0.02:
                continue
            grp.add(Line(
                [x, WAVE_Y - WAVE_AMP - 0.30, 0],
                [x, WAVE_Y + WAVE_AMP + 0.30, 0],
                stroke_color=C_CYAN, stroke_width=1.2,
                stroke_opacity=0.18 * a,
            ))
        return grp

    def _make_sample_dots(self):
        now = self.renderer.time
        grp = VGroup()
        for s in self.samples[-14:]:
            age = now - s["t"]
            col = C_AMBER if s["ok"] else C_RED
            if age < 0.45:                       # expanding pulse ring
                ring = Circle(radius=0.10 + age * 2.0,
                              stroke_color=col, stroke_width=2.6,
                              fill_opacity=0.0)
                ring.set_stroke(opacity=max(0.0, 0.9 * (1 - age / 0.45)))
                ring.move_to([0, s["y"], 0])
                grp.add(ring)
            if not s["ok"]:                      # error halo
                halo = Circle(radius=0.22, stroke_color=C_RED,
                              stroke_width=7, fill_opacity=0.0
                              ).move_to([0, s["y"], 0])
                halo.set_stroke(opacity=0.22)
                grp.add(halo)
            grp.add(Dot(point=[0, s["y"], 0], radius=0.075, color=col))
        return grp

    def _make_received(self):
        grp = VGroup()
        show = self.samples[-MAX_RECV_SHOWN:]
        if not show:
            return grp
        step = 0.36
        x0 = -0.5 * (len(show) - 1) * step
        for i, s in enumerate(show):
            base = (self._dig_one if s["bit"] else self._dig_zero).copy()
            base.set_color(C_CYAN if s["ok"] else C_RED)
            base.move_to([x0 + i * step, RECV_Y, 0])
            grp.add(base)
        return grp

    # =======================================================================
    # BEAT 4 — 12.0 → 16.0  : drift
    # =======================================================================
    def beat_4(self):
        t0 = self.renderer.time

        # ---- 0.0 → 0.3 : the old claim no longer holds --------------------
        self.play(FadeOut(self.rate_label), run_time=0.3)

        # ---- 0.3 → 0.6 : Δt readout ---------------------------------------
        self.dt_label = always_redraw(self._make_dt_label)
        self.add(self.dt_label)
        self.play(FadeIn(self.dt_label), run_time=0.3)

        # ---- 0.6 → 3.8 : the receiver clock drifts ------------------------
        self.play(
            self.eps.animate(rate_func=smooth).set_value(DRIFT_EPS),
            run_time=3.2,
        )
        self.wait(0.2)

        self._pad(t0, DURATIONS["beat_4"], "beat_4")

    def _make_dt_label(self):
        if not self.samples:
            return T("Δt = 0.0 ns", 20, C_AMBER)
        d = max(abs(s["delta"]) for s in self.samples[-6:])
        return T(f"Δt = {d * NS_PER_BIT:.1f} ns", 20,
                 C_AMBER if d < 0.5 else C_RED
                 ).move_to([0, 3.25, 0])

    # =======================================================================
    # BEAT 5 — 16.0 → 19.0  : gibberish
    # =======================================================================
    def beat_5(self):
        t0 = self.renderer.time

        # ---- 0.0 → 0.4 : wipe the technical view --------------------------
        self._kill(self.wave, self.bits, self.ticks, self.dots, self.recv,
                   self.recv_label, self.dt_label, self.sampler_group,
                   self.wire_band, run_time=0.4)

        # ---- 0.4 → 0.8 : clean decoded message ----------------------------
        self.msg_group = always_redraw(self._make_message)
        self.add(self.msg_group)
        self.play(self.msg_op.animate.set_value(1.0), run_time=0.4)

        # ---- 0.8 → 2.8 : corruption ramps --------------------------------
        self.play(
            self.corrupt.animate(rate_func=smooth).set_value(0.95),
            run_time=2.0,
        )
        self.wait(0.2)

        self._pad(t0, DURATIONS["beat_5"], "beat_5")

    def _make_message(self):
        a = self.msg_op.get_value()
        if a < 0.002:
            return VGroup()

        lvl = self.corrupt.get_value()
        now = self.renderer.time
        rr = random.Random(int(now * 15))     # 15 fps corruption flicker

        chars = list(MSG_CLEAN)
        for i, ch in enumerate(chars):
            if ch == " ":
                continue
            if lvl > CORRUPT_THRESH[i] and rr.random() < 0.90:
                chars[i] = rr.choice(GLYPHS)

        base = Text("".join(chars), font=MONO,
                    font_size=int(30 * FONT_SCALE), color=C_WHITE)
        base.move_to(MSG_POS)

        grp = VGroup()
        g = glitch_amount(now) * lvl
        if g > 0.4:                            # tasteful RGB split
            off = 0.11
            red = base.copy().set_color(C_RED).shift(LEFT * off)
            red.set_opacity(0.50 * a)
            cya = base.copy().set_color(C_CYAN).shift(RIGHT * off)
            cya.set_opacity(0.50 * a)
            grp.add(red, cya)
            base.shift(RIGHT * rr.uniform(-0.06, 0.06))

        base.set_opacity(a)
        grp.add(base)
        return grp

    # =======================================================================
    # BEAT 6 — 19.0 → 21.0  : metronome
    # =======================================================================
    def beat_6(self):
        t0 = self.renderer.time

        # ---- 0.0 → 0.15 : glitch clears instantly -------------------------
        self._kill(self.msg_group, run_time=0.15)

        # ---- 0.15 → 0.70 : metronome fades in and is already swinging -----
        self.metro_t0 = self.renderer.time
        self.metro = always_redraw(self._make_metronome)
        self.add(self.metro)
        self.play(self.metro_op.animate.set_value(1.0), run_time=0.55)

        # ---- 0.70 → 2.00 : steady ticking hold ----------------------------
        self.wait(1.3)

        self._pad(t0, DURATIONS["beat_6"], "beat_6")

    def _make_metronome(self):
        a = self.metro_op.get_value()
        if a < 0.002:
            return VGroup()

        t = self.renderer.time - self.metro_t0
        theta = SWING_AMP * np.sin(2 * np.pi * SWING_FREQ * t + 0.9)
        pivot = np.array([0.0, METRO_Y + 0.95, 0.0])

        # body ------------------------------------------------------------
        body = Polygon(
            [-0.95, METRO_Y - 1.15, 0],
            [0.95, METRO_Y - 1.15, 0],
            [0.0, METRO_Y + 1.15, 0],
            stroke_color=C_AMBER, stroke_width=2.6,
            fill_color=C_AMBER, fill_opacity=0.05,
        )
        body.set_stroke(opacity=0.85 * a)
        body.set_fill(C_AMBER, opacity=0.05 * a)

        base = Line([-1.18, METRO_Y - 1.15, 0], [1.18, METRO_Y - 1.15, 0],
                    stroke_color=C_AMBER, stroke_width=3.2)
        base.set_stroke(opacity=0.90 * a)

        # pendulum ---------------------------------------------------------
        arm = Line(ORIGIN, DOWN * 1.55, stroke_color=C_WHITE, stroke_width=3.4)
        arm.set_stroke(C_WHITE, width=3.4, opacity=0.90 * a)

        weight = RoundedRectangle(width=0.26, height=0.20, corner_radius=0.05,
                                  stroke_color=C_AMBER, stroke_width=2.0,
                                  fill_color=C_AMBER, fill_opacity=0.95)
        weight.move_to(DOWN * 1.20)
        weight.set_stroke(C_AMBER, width=2.0, opacity=a)
        weight.set_fill(C_AMBER, opacity=0.95 * a)

        pend = VGroup(arm, weight)
        pend.rotate(theta, about_point=ORIGIN)
        pend.shift(pivot)

        # tick ring ---------------------------------------------------------
        arg = 2 * np.pi * SWING_FREQ * t + 0.9
        tau = (arg % np.pi) / (2 * np.pi * SWING_FREQ)
        ring = Circle(radius=0.42 + tau * 1.5,
                      stroke_color=C_AMBER, stroke_width=2.6,
                      fill_opacity=0.0)
        ring.set_stroke(opacity=max(0.0, 0.55 * (1 - tau / 0.38)) * a)
        ring.move_to(pivot)

        return VGroup(ring, base, body, pend)