"""
ClockDrift — 18-second vertical (9:16) Manim CE segment.

Render example:
    manim -r 1080,1920 --fps 30 -p drift_segment.py ClockDrift
"""

import math
import numpy as np
from manim import *

try:
    import manimpango
except Exception:
    manimpango = None

# ---------------------------------------------------------------------------
# Vertical 9:16 canvas configuration (x in [-4.5, 4.5], y in [-8, 8])
# ---------------------------------------------------------------------------
config.frame_width = 9
config.frame_height = 16
config.background_color = "#0B0F1A"


def _make_color(hex_str: str):
    """Return a Manim color object compatible across Manim CE versions."""
    try:
        return ManimColor(hex_str)
    except NameError:
        from colour import Color
        return Color(hex_str)


# ---------------------------------------------------------------------------
# Palette & visual style constants
# ---------------------------------------------------------------------------
BG_HEX = "#0B0F1A"
BG_COLOR = _make_color(BG_HEX)
PHONE_FILL = _make_color("#12192B")
SCREEN_FILL = _make_color("#0E1525")

CYAN = _make_color("#00E5FF")          # Local device / local crystal
AMBER = _make_color("#FFB800")         # Server / reference time
SOFT_WHITE = _make_color("#E8EEF5")    # Text, outlines, icons
RED_MAGENTA = _make_color("#FF3B6B")   # Error, heat, cost

# ---------------------------------------------------------------------------
# Timing & storyboard constants (all intra-beat times derive from BEAT_DURATIONS)
# ---------------------------------------------------------------------------
BEAT_DURATIONS = {
    "beat_1": 3.0,
    "beat_2": 5.0,
    "beat_3": 5.0,
    "beat_4": 5.0,
}
assert abs(sum(BEAT_DURATIONS.values()) - 18.0) < 1e-9, "BEAT_DURATIONS must sum to 18.0s"

B1_START = 0.0
B1_DUR = BEAT_DURATIONS["beat_1"]
B1_END = B1_START + B1_DUR

B2_START = B1_END
B2_DUR = BEAT_DURATIONS["beat_2"]
B2_END = B2_START + B2_DUR

B3_START = B2_END
B3_DUR = BEAT_DURATIONS["beat_3"]
B3_END = B3_START + B3_DUR

B4_START = B3_END
B4_DUR = BEAT_DURATIONS["beat_4"]
B4_END = B4_START + B4_DUR

TOTAL_DURATION = B4_END

# Feature flags & simulation parameters
INTRO_HANDOFF = True
SHOW_CONTEXT_ICONS = True
SHOW_FAINT_GRID = True

F_REF_VISUAL = 1.0          # Visual oscillation frequency (Hz, <= 1 Hz for 30fps anti-aliasing)
MS_PER_CYCLE = 5.5          # Exaggerated visual mapping: cycles -> ms
DOLLARS_PER_MS = 2_500_000
ELAPSED_HOURS_END = 4.0     # Beat 3 elapsed hours counter target
ERROR_AXIS_MAX_MS = 8       # Beat 4 ruler max (ms)

# Beat 1 tremor window (1.9s .. 2.6s for 18s version)
TREMOR_START = B1_START + (1.9 / 3.0) * B1_DUR
TREMOR_DUR = (0.7 / 3.0) * B1_DUR
TREMOR_END = TREMOR_START + TREMOR_DUR
TREMOR_PERIOD = TREMOR_DUR / 2.0  # 0.35s
TREMOR_AMP = 0.05

# Beat 4 counter bump/flash cutoff (17.65s for 18s version)
FLASH_CUTOFF_T = B4_END - 0.07 * B4_DUR

# Keyframe tables expressed via BEAT_DURATIONS so re-timing scales cleanly
DEFICIT_KEYFRAMES = [
    (B1_START, 0.00),                     # 0.0s
    (B2_START + 0.20 * B2_DUR, 0.00),     # 4.0s
    (B2_START + 0.70 * B2_DUR, 0.02),     # 6.5s
    (B3_END, 0.02),                       # 13.0s
    (B4_START + 0.40 * B4_DUR, 0.25),     # 15.0s
    (B4_END, 0.40),                       # 18.0s
]

HEAT_KEYFRAMES = [
    (B1_START, 0.0),                      # 0.0s
    (B2_START + 0.08 * B2_DUR, 0.0),      # 3.4s
    (B2_START + 0.72 * B2_DUR, 1.0),      # 6.6s
    (B4_END, 1.0),                        # 18.0s
]

# Wave spine geometry (persistent from Beat 1)
WAVE_X_MIN = -3.9
WAVE_X_MAX = 3.9
WAVE_SAMPLES = 100
WAVE_AMP = 0.6
WAVE_LAMBDA = 2.0
Y_REF = -0.6
Y_LOC = -2.6
Y_MID = 0.5 * (Y_REF + Y_LOC)  # -1.6

# Layout anchors (usable vertical band y in [-4.8, 6.1])
OFFSET_READOUT_POS = np.array([0.0, -4.1, 0.0])
PHONE_POS = np.array([-3.0, 3.4, 0.0])
THERMO_POS = np.array([0.0, 3.6, 0.0])
FORK_POS = np.array([3.0, 3.4, 0.0])
HEAT_LABEL_POS = np.array([0.0, 5.5, 0.0])

YOU_CLOCK_POS = np.array([-2.35, 3.2, 0.0])
SERVER_CLOCK_POS = np.array([2.35, 3.2, 0.0])
GLOBE_POS = np.array([0.0, 3.2, 0.0])
CLOCK_RADIUS = 1.35
HOURS_READOUT_POS = np.array([0.0, 5.45, 0.0])

RULER_Y = 2.8
RULER_X_MIN = -3.8
RULER_X_MAX = 3.8
DOLLAR_COUNTER_POS = np.array([0.0, 4.5, 0.0])
CANDLESTICK_POS = np.array([-1.3, 5.6, 0.0])
DATABASE_POS = np.array([1.3, 5.6, 0.0])

MAX_TEXT_WIDTH = 7.6
MIN_TEXT_HEIGHT = 0.25

# Fixed random seed for reproducibility
RNG = np.random.default_rng(42)


# ---------------------------------------------------------------------------
# Monospace font detection
# ---------------------------------------------------------------------------
def detect_mono_font() -> str:
    preferred = [
        "JetBrains Mono",
        "Menlo",
        "Consolas",
        "DejaVu Sans Mono",
        "Courier New",
    ]
    available = set()
    if manimpango is not None:
        try:
            available = set(manimpango.list_fonts())
        except Exception:
            available = set()
    for name in preferred:
        if name in available:
            return name
    return "monospace"


MONO_FONT = detect_mono_font()


# ---------------------------------------------------------------------------
# Pure math & signal helpers
# ---------------------------------------------------------------------------
def clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def eval_piecewise_smoothstep(t: float, keyframes) -> float:
    if t <= keyframes[0][0]:
        return keyframes[0][1]
    if t >= keyframes[-1][0]:
        return keyframes[-1][1]
    for i in range(len(keyframes) - 1):
        t0, v0 = keyframes[i]
        t1, v1 = keyframes[i + 1]
        if t0 <= t <= t1:
            s = smoothstep(t0, t1, t)
            return v0 + (v1 - v0) * s
    return keyframes[-1][1]


def eval_deficit(t: float) -> float:
    return eval_piecewise_smoothstep(t, DEFICIT_KEYFRAMES)


def eval_heat(t: float) -> float:
    return eval_piecewise_smoothstep(t, HEAT_KEYFRAMES)


def eval_tremor(t: float) -> float:
    if TREMOR_START <= t <= TREMOR_END:
        dt = t - TREMOR_START
        env = math.sin(math.pi * dt / TREMOR_DUR) ** 2
        return TREMOR_AMP * math.sin(2.0 * math.pi * dt / TREMOR_PERIOD) * env
    return 0.0


def heat_color(h: float):
    """Heat ramp: cyan (0.0) -> soft white (0.5) -> red-magenta (1.0). Never amber."""
    h = clamp(h, 0.0, 1.0)
    if h <= 0.5:
        return interpolate_color(CYAN, SOFT_WHITE, h * 2.0)
    return interpolate_color(SOFT_WHITE, RED_MAGENTA, (h - 0.5) * 2.0)


def verify_drift_profile(fps: int) -> None:
    """Integrate deficit(t) offline with numpy at render fps and assert targets."""
    dt = 1.0 / float(fps)
    n_steps = int(round(TOTAL_DURATION * fps))
    t_mid = (np.arange(n_steps, dtype=np.float64) + 0.5) * dt
    t_end = (np.arange(n_steps, dtype=np.float64) + 1.0) * dt

    deficits = np.array([eval_deficit(float(tm)) for tm in t_mid], dtype=np.float64)
    drift = np.cumsum(deficits * dt)
    err_ms = drift * MS_PER_CYCLE

    idx_b2 = min(int(round(B2_END * fps)) - 1, n_steps - 1)
    idx_b3 = min(int(round(B3_END * fps)) - 1, n_steps - 1)
    idx_b4 = n_steps - 1

    e_b2 = float(err_ms[idx_b2])
    e_b3 = float(err_ms[idx_b3])
    e_b4 = float(err_ms[idx_b4])

    print(
        f"[DriftCheck @ {fps}fps] "
        f"t={B2_END:.1f}s: {e_b2:.3f} ms | "
        f"t={B3_END:.1f}s: {e_b3:.3f} ms | "
        f"t={B4_END:.1f}s: {e_b4:.3f} ms"
    )

    # Print integer millisecond crossing times
    crossings = []
    max_int = int(math.floor(e_b4))
    for k in range(1, max_int + 1):
        hits = np.where(err_ms >= float(k))[0]
        if len(hits) > 0:
            crossings.append((k, float(t_end[hits[0]])))
    print(
        "[DriftCheck] Integer ms crossings: "
        + ", ".join(f"{k}ms @ {tc:.2f}s" for k, tc in crossings)
    )

    assert 0.22 <= e_b2 <= 0.38, f"Expected ~0.30 ms at t={B2_END}s, got {e_b2:.3f} ms"
    assert 0.72 <= e_b3 < 1.00, f"Expected ~0.85 ms (<1.0) at t={B3_END}s, got {e_b3:.3f} ms"
    assert 7.20 <= e_b4 <= 7.95, f"Expected 7.20-7.95 ms at t={B4_END}s, got {e_b4:.3f} ms"


# ---------------------------------------------------------------------------
# Visual helpers & reusable building blocks
# ---------------------------------------------------------------------------
def make_text(
    content: str,
    font_size: float = 32,
    color=SOFT_WHITE,
    weight=NORMAL,
    max_width: float = MAX_TEXT_WIDTH,
    min_height: float = MIN_TEXT_HEIGHT,
) -> Text:
    txt = Text(content, font=MONO_FONT, font_size=font_size, color=color, weight=weight)
    if txt.height > 0 and txt.height < min_height:
        txt.scale(min_height / txt.height)
    if txt.width > max_width:
        txt.scale(max_width / txt.width)
    return txt


def glow(
    builder_fn,
    color,
    base_width: float = 3.5,
    alpha: float = 1.0,
    layers=None,
) -> VGroup:
    """Stack 4 stroke copies with increasing width and decreasing opacity."""
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4:
        return group
    if layers is None:
        layers = [
            (4.4, 0.08),
            (2.8, 0.18),
            (1.7, 0.38),
            (1.0, 1.00),
        ]
    base = builder_fn()
    last_idx = len(layers) - 1
    for idx, (w_mult, op_mult) in enumerate(layers):
        mob = base if idx == last_idx else base.copy()
        mob.set_fill(opacity=0.0)
        mob.set_stroke(color=color, width=base_width * w_mult, opacity=op_mult * a)
        group.add(mob)
    return group


def pulse_ring(
    center,
    radius: float,
    color,
    alpha: float,
    base_width: float = 3.0,
) -> VGroup:
    """Build a glow-stacked circular ring pulse."""
    if alpha <= 1e-4 or radius <= 1e-4:
        return VGroup()

    def _circle():
        return Circle(radius=radius).move_to(center)

    return glow(_circle, color=color, base_width=base_width, alpha=alpha)


def build_background_grid() -> VGroup:
    grid = VGroup()
    for x in np.arange(-4.0, 4.5, 1.0):
        grid.add(
            Line([x, -8.0, 0.0], [x, 8.0, 0.0], stroke_color=SOFT_WHITE, stroke_width=0.8, stroke_opacity=0.04)
        )
    for y in np.arange(-7.0, 8.0, 1.0):
        grid.add(
            Line([-4.5, y, 0.0], [4.5, y, 0.0], stroke_color=SOFT_WHITE, stroke_width=0.8, stroke_opacity=0.04)
        )
    return grid


def build_wave_polyline(y_center: float, amplitude: float, phase: float) -> VMobject:
    xs = np.linspace(WAVE_X_MIN, WAVE_X_MAX, WAVE_SAMPLES)
    ys = y_center + amplitude * np.sin(2.0 * np.pi * (xs / WAVE_LAMBDA + phase))
    pts = np.column_stack([xs, ys, np.zeros_like(xs)])
    mob = VMobject()
    mob.set_points_as_corners(pts)
    return mob


def build_lane_tag(label: str, color, x_left: float, y_center: float) -> VGroup:
    txt = make_text(label, font_size=24, color=color, weight=BOLD, min_height=MIN_TEXT_HEIGHT)
    txt.set_opacity(0.85)
    txt.move_to([x_left + txt.width * 0.5, y_center, 0.0])
    backing = RoundedRectangle(
        width=txt.width + 0.24,
        height=txt.height + 0.14,
        corner_radius=0.06,
        fill_color=BG_COLOR,
        fill_opacity=0.88,
        stroke_width=0.0,
    ).move_to(txt.get_center())
    return VGroup(backing, txt)


def build_clock(
    center,
    radius: float,
    rim_color,
    hand_phase: float,
    hand_color,
    alpha: float,
    ghost_phase=None,
    wedge_cycles: float = 0.0,
    wedge_opacity_factor: float = 0.0,
) -> VGroup:
    """Build a minimal glowing clock face with optional ghost hand and drift wedge."""
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4:
        return group

    center = np.array(center, dtype=np.float64)

    # Dark backing disc
    bg_disc = Circle(radius=radius, fill_color=PHONE_FILL, fill_opacity=0.55 * a, stroke_width=0.0)
    bg_disc.move_to(center)
    group.add(bg_disc)

    # Translucent red-magenta wedge between ghost hand and local hand
    if ghost_phase is not None and wedge_opacity_factor > 1e-4 and abs(wedge_cycles) > 1e-4:
        delta_theta = clamp(abs(wedge_cycles) * 2.0 * math.pi, 0.0, 2.0 * math.pi - 1e-3)
        sign = 1.0 if wedge_cycles >= 0.0 else -1.0
        angle_ghost = math.pi * 0.5 - 2.0 * math.pi * (ghost_phase % 1.0)
        angles = np.linspace(angle_ghost, angle_ghost + sign * delta_theta, 28)
        r_wedge = radius * 0.88
        arc_pts = [
            center + np.array([r_wedge * math.cos(ang), r_wedge * math.sin(ang), 0.0])
            for ang in angles
        ]
        poly_pts = [center] + arc_pts + [center]
        wedge = VMobject()
        wedge.set_points_as_corners(poly_pts)
        wedge.set_fill(RED_MAGENTA, opacity=0.25 * wedge_opacity_factor * a)
        wedge.set_stroke(RED_MAGENTA, width=1.2, opacity=0.45 * wedge_opacity_factor * a)
        group.add(wedge)

    # Rim circle
    rim = Circle(radius=radius, stroke_color=rim_color, stroke_width=2.6, stroke_opacity=0.90 * a)
    rim.set_fill(opacity=0.0)
    rim.move_to(center)
    group.add(rim)

    # 12 tick marks (longer and brighter at 12 o'clock)
    for k in range(12):
        theta = 2.0 * math.pi * (k / 12.0)
        direction = np.array([math.sin(theta), math.cos(theta), 0.0])
        if k == 0:
            tick_len = 0.20 * radius
            t_width = 2.8
            t_op = 0.90 * a
        elif k % 3 == 0:
            tick_len = 0.13 * radius
            t_width = 2.0
            t_op = 0.65 * a
        else:
            tick_len = 0.08 * radius
            t_width = 1.4
            t_op = 0.42 * a
        p_outer = center + direction * (radius * 0.96)
        p_inner = center + direction * (radius * 0.96 - tick_len)
        group.add(Line(p_inner, p_outer, stroke_color=SOFT_WHITE, stroke_width=t_width, stroke_opacity=t_op))

    # Optional amber ghost hand at server angle
    if ghost_phase is not None:
        g_theta = 2.0 * math.pi * (ghost_phase % 1.0)
        g_dir = np.array([math.sin(g_theta), math.cos(g_theta), 0.0])
        ghost_line = Line(
            center,
            center + g_dir * (radius * 0.78),
            stroke_color=AMBER,
            stroke_width=2.2,
            stroke_opacity=0.35 * a,
        )
        group.add(ghost_line)

    # Primary glowing hand
    h_theta = 2.0 * math.pi * (hand_phase % 1.0)
    h_dir = np.array([math.sin(h_theta), math.cos(h_theta), 0.0])
    h_tip = center + h_dir * (radius * 0.78)
    group.add(glow(lambda: Line(center, h_tip), color=hand_color, base_width=3.6, alpha=a))

    # Center pivot dot
    pivot = Dot(point=center, radius=0.065, color=SOFT_WHITE, fill_opacity=a)
    group.add(pivot)
    return group


def build_phone_in_pocket(center, heat_val: float, shimmer: float, alpha: float) -> VGroup:
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4:
        return group

    center = np.array(center, dtype=np.float64)
    h_col = heat_color(heat_val)
    outline_col = interpolate_color(SOFT_WHITE, h_col, clamp(heat_val * 0.85, 0.0, 1.0))

    # Heat aura around phone body as heat rises
    if heat_val > 0.02:
        glow_alpha = clamp(heat_val * shimmer * 0.85 * a, 0.0, 1.0)
        group.add(
            glow(
                lambda: RoundedRectangle(width=1.1, height=2.1, corner_radius=0.14).move_to(center),
                color=h_col,
                base_width=3.2,
                alpha=glow_alpha,
            )
        )

    # Phone chassis & inner screen
    body = RoundedRectangle(
        width=1.1,
        height=2.1,
        corner_radius=0.14,
        fill_color=PHONE_FILL,
        fill_opacity=0.98 * a,
        stroke_color=outline_col,
        stroke_width=2.6,
        stroke_opacity=0.95 * a,
    ).move_to(center)
    screen = RoundedRectangle(
        width=0.90,
        height=1.72,
        corner_radius=0.07,
        fill_color=SCREEN_FILL,
        fill_opacity=0.95 * a,
        stroke_color=SOFT_WHITE,
        stroke_width=1.2,
        stroke_opacity=0.45 * a,
    ).move_to(center + np.array([0.0, -0.02, 0.0]))
    cam = Dot(
        point=center + np.array([0.0, 0.93, 0.0]),
        radius=0.035,
        color=SOFT_WHITE,
        fill_opacity=0.75 * a,
    )
    group.add(body, screen, cam)

    # Pocket layered IN FRONT of the lower part of the phone
    pocket_center = center + np.array([0.0, -0.62, 0.0])
    pocket = RoundedRectangle(
        width=1.7,
        height=1.3,
        corner_radius=0.16,
        fill_color=BG_COLOR,
        fill_opacity=1.0 * a,
        stroke_color=SOFT_WHITE,
        stroke_width=2.0,
        stroke_opacity=0.50 * a,
    ).move_to(pocket_center)
    stitch_y = pocket_center[1] + 0.54
    stitch = DashedLine(
        np.array([pocket_center[0] - 0.72, stitch_y, 0.0]),
        np.array([pocket_center[0] + 0.72, stitch_y, 0.0]),
        dash_length=0.10,
        dashed_ratio=0.55,
        stroke_color=SOFT_WHITE,
        stroke_width=1.4,
        stroke_opacity=0.45 * a,
    )
    group.add(pocket, stitch)
    return group


def build_heat_lines(phone_center, heat_val: float, rise_phase: float, alpha: float) -> VGroup:
    """Pool of 6 rising wavy heat lines above the phone."""
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4 or heat_val <= 0.02:
        return group

    phone_center = np.array(phone_center, dtype=np.float64)
    h_col = heat_color(heat_val)
    n_lines = 6
    x_offsets = np.linspace(-0.52, 0.52, n_lines)
    base_y = phone_center[1] + 1.15

    for idx in range(n_lines):
        frac = (rise_phase + idx / float(n_lines)) % 1.0
        line_op = math.sin(math.pi * frac) * heat_val * 0.78 * a
        if line_op <= 0.02:
            continue
        y0 = base_y + frac * 0.65
        ys = np.linspace(y0, y0 + 0.58, 16)
        xs = (
            phone_center[0]
            + x_offsets[idx]
            + 0.065 * np.sin(2.0 * math.pi * ((ys - y0) / 0.45 - frac * 1.0) + idx * 1.1)
        )
        pts = np.column_stack([xs, ys, np.zeros_like(xs)])
        wavy = VMobject()
        wavy.set_points_as_corners(pts)
        wavy.set_fill(opacity=0.0)
        wavy.set_stroke(color=h_col, width=2.2, opacity=line_op)
        group.add(wavy)
    return group


def build_thermometer(center, heat_val: float, alpha: float) -> VGroup:
    """Capsule + bulb thermometer filled with 30 discrete heat-ramp slices."""
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4:
        return group

    center = np.array(center, dtype=np.float64)
    cap_center = center + np.array([0.0, 0.20, 0.0])
    bulb_center = center + np.array([0.0, -1.22, 0.0])

    # Dark interior backing
    cap_bg = RoundedRectangle(
        width=0.50,
        height=2.70,
        corner_radius=0.25,
        fill_color=PHONE_FILL,
        fill_opacity=0.95 * a,
        stroke_width=0.0,
    ).move_to(cap_center)
    bulb_bg = Circle(
        radius=0.40,
        fill_color=PHONE_FILL,
        fill_opacity=0.95 * a,
        stroke_width=0.0,
    ).move_to(bulb_center)
    group.add(cap_bg, bulb_bg)

    # 30 stacked horizontal gradient slices
    n_slices = 30
    fill_bot = center[1] - 0.92
    fill_top = center[1] + 1.32
    total_h = fill_top - fill_bot
    slice_h = total_h / float(n_slices)
    inner_w = 0.30

    for i in range(n_slices):
        lo = i / float(n_slices)
        hi = (i + 1) / float(n_slices)
        if heat_val <= lo:
            continue
        frac_vis = clamp((heat_val - lo) / (hi - lo), 0.0, 1.0)
        s_col = heat_color(i / float(n_slices - 1))
        y_mid = fill_bot + (i + 0.5) * slice_h
        rect = Rectangle(
            width=inner_w,
            height=slice_h * 1.08,  # tiny overlap avoids subpixel hairline seams
            fill_color=s_col,
            fill_opacity=0.95 * frac_vis * a,
            stroke_width=0.0,
        ).move_to([center[0], y_mid, 0.0])
        group.add(rect)

    # Bulb liquid fill uses current heat color
    bulb_fill = Circle(
        radius=0.31,
        fill_color=heat_color(heat_val),
        fill_opacity=0.95 * a,
        stroke_width=0.0,
    ).move_to(bulb_center)
    group.add(bulb_fill)

    # Crisp capsule & bulb outlines + side scale ticks
    cap_outline = RoundedRectangle(
        width=0.50,
        height=2.70,
        corner_radius=0.25,
        fill_opacity=0.0,
        stroke_color=SOFT_WHITE,
        stroke_width=2.4,
        stroke_opacity=0.90 * a,
    ).move_to(cap_center)
    bulb_outline = Circle(
        radius=0.40,
        fill_opacity=0.0,
        stroke_color=SOFT_WHITE,
        stroke_width=2.4,
        stroke_opacity=0.90 * a,
    ).move_to(bulb_center)
    group.add(cap_outline, bulb_outline)

    for k in range(5):
        ty = fill_bot + (k / 4.0) * total_h
        group.add(
            Line(
                [center[0] + 0.30, ty, 0.0],
                [center[0] + 0.44, ty, 0.0],
                stroke_color=SOFT_WHITE,
                stroke_width=1.5,
                stroke_opacity=0.45 * a,
            )
        )
    return group


def build_tuning_fork(center, heat_val: float, phase_local: float, alpha: float) -> VGroup:
    """Tuning-fork outline with cantilever-swaying prong tips."""
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4:
        return group

    center = np.array(center, dtype=np.float64)
    scale = 0.45
    y_shift = -0.45  # visually center stem + prongs
    L = 3.0
    tip_x = 0.12 * math.sin(2.0 * math.pi * phase_local)
    n_seg = 12

    def dx(y_rel: float) -> float:
        u = y_rel / L
        return tip_x * (u * u)

    pts_2d = [
        (-0.225, -2.1),
        (-0.225, -0.5),
        (-0.75, -0.5),
    ]
    # Up outer left prong
    for y_rel in np.linspace(0.0, L, n_seg):
        pts_2d.append((-0.75 - dx(float(y_rel)), float(y_rel)))
    # Down inner left prong
    for y_rel in np.linspace(L, 0.0, n_seg):
        pts_2d.append((-0.25 - dx(float(y_rel)), float(y_rel)))
    # Inner U bridge
    pts_2d.extend([(-0.18, -0.15), (0.18, -0.15)])
    # Up inner right prong
    for y_rel in np.linspace(0.0, L, n_seg):
        pts_2d.append((0.25 + dx(float(y_rel)), float(y_rel)))
    # Down outer right prong
    for y_rel in np.linspace(L, 0.0, n_seg):
        pts_2d.append((0.75 + dx(float(y_rel)), float(y_rel)))
    pts_2d.extend([
        (0.75, -0.5),
        (0.225, -0.5),
        (0.225, -2.1),
        (-0.225, -2.1),
    ])

    pts_3d = np.array(
        [[center[0] + x * scale, center[1] + (y + y_shift) * scale, 0.0] for x, y in pts_2d],
        dtype=np.float64,
    )
    h_col = heat_color(heat_val)

    def _fork_mob():
        m = VMobject()
        m.set_points_as_corners(pts_3d)
        return m

    group.add(glow(_fork_mob, color=h_col, base_width=2.8, alpha=a))
    return group


def build_globe_icon(center, radius: float = 0.45, alpha: float = 1.0) -> VGroup:
    """Minimal globe icon from circle, equator line, and two meridian ellipses."""
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4:
        return group

    center = np.array(center, dtype=np.float64)
    op = 0.60 * a
    outline = Circle(radius=radius, stroke_color=SOFT_WHITE, stroke_width=2.0, stroke_opacity=op)
    outline.set_fill(opacity=0.0).move_to(center)

    equator = Line(
        center + np.array([-radius, 0.0, 0.0]),
        center + np.array([radius, 0.0, 0.0]),
        stroke_color=SOFT_WHITE,
        stroke_width=1.6,
        stroke_opacity=op,
    )
    meridian_wide = Ellipse(
        width=radius * 1.15,
        height=radius * 2.0,
        stroke_color=SOFT_WHITE,
        stroke_width=1.5,
        stroke_opacity=op,
    ).move_to(center)
    meridian_narrow = Ellipse(
        width=radius * 0.50,
        height=radius * 2.0,
        stroke_color=SOFT_WHITE,
        stroke_width=1.3,
        stroke_opacity=op * 0.85,
    ).move_to(center)
    group.add(outline, equator, meridian_wide, meridian_narrow)
    return group


def build_error_ruler(error_ms: float, alpha: float) -> VGroup:
    """Horizontal 0..8 ms ruler with glowing red-magenta progress bar and lit ticks."""
    group = VGroup()
    a = clamp(alpha, 0.0, 1.0)
    if a <= 1e-4:
        return group

    total_len = RULER_X_MAX - RULER_X_MIN  # 7.6
    spacing = total_len / float(ERROR_AXIS_MAX_MS)  # 0.95
    ms_floor = int(math.floor(error_ms))

    # Base horizontal axis
    axis = Line(
        [RULER_X_MIN, RULER_Y, 0.0],
        [RULER_X_MAX, RULER_Y, 0.0],
        stroke_color=SOFT_WHITE,
        stroke_width=2.2,
        stroke_opacity=0.45 * a,
    )
    group.add(axis)

    # Ticks 0..8; tick i >= 1 lights up when floor(error_ms) >= i
    for i in range(ERROR_AXIS_MAX_MS + 1):
        tx = RULER_X_MIN + i * spacing
        tick_h = 0.28 if (i == 0 or i == ERROR_AXIS_MAX_MS) else 0.22
        p_bot = np.array([tx, RULER_Y - tick_h * 0.5, 0.0])
        p_top = np.array([tx, RULER_Y + tick_h * 0.5, 0.0])
        lit = i >= 1 and ms_floor >= i
        if lit:
            group.add(glow(lambda pb=p_bot, pt=p_top: Line(pb, pt), color=RED_MAGENTA, base_width=3.2, alpha=a))
        else:
            group.add(
                Line(p_bot, p_top, stroke_color=SOFT_WHITE, stroke_width=2.0, stroke_opacity=0.55 * a)
            )

    # Glowing progress bar + leading dot
    bar_frac = clamp(error_ms / float(ERROR_AXIS_MAX_MS), 0.0, 1.0)
    x_lead = RULER_X_MIN + bar_frac * total_len
    if bar_frac > 1e-4:
        p_start = np.array([RULER_X_MIN, RULER_Y, 0.0])
        p_end = np.array([x_lead, RULER_Y, 0.0])
        group.add(glow(lambda: Line(p_start, p_end), color=RED_MAGENTA, base_width=4.6, alpha=a))

    lead_dot = Dot(point=[x_lead, RULER_Y, 0.0], radius=0.095, color=RED_MAGENTA, fill_opacity=a)
    lead_core = Dot(point=[x_lead, RULER_Y, 0.0], radius=0.045, color=SOFT_WHITE, fill_opacity=0.95 * a)
    group.add(lead_dot, lead_core)
    return group


def build_candlestick_icon(center) -> VGroup:
    """Minimal 4-candle trading chart icon (~0.8 tall, soft white ~55%)."""
    center = np.array(center, dtype=np.float64)
    group = VGroup()
    op = 0.55
    # (x_off, wick_low, wick_high, body_low, body_high, filled)
    candles = [
        (-0.27, -0.36, 0.14, -0.24, 0.02, False),
        (-0.09, -0.18, 0.34, -0.06, 0.22, True),
        (0.09, -0.26, 0.24, -0.14, 0.10, False),
        (0.27, -0.04, 0.40, 0.06, 0.30, True),
    ]
    for dx, wl, wh, bl, bh, filled in candles:
        x = center[0] + dx
        # Upper and lower wick segments outside body
        if wh > bh:
            group.add(Line([x, center[1] + bh, 0.0], [x, center[1] + wh, 0.0], stroke_color=SOFT_WHITE, stroke_width=1.6, stroke_opacity=op))
        if bl > wl:
            group.add(Line([x, center[1] + wl, 0.0], [x, center[1] + bl, 0.0], stroke_color=SOFT_WHITE, stroke_width=1.6, stroke_opacity=op))
        body = Rectangle(
            width=0.11,
            height=bh - bl,
            stroke_color=SOFT_WHITE,
            stroke_width=1.6,
            stroke_opacity=op,
            fill_color=SOFT_WHITE,
            fill_opacity=(0.35 if filled else 0.0),
        ).move_to([x, center[1] + 0.5 * (bl + bh), 0.0])
        group.add(body)
    return group


def build_database_icon(center) -> VGroup:
    """Minimal database cylinder (~0.8 tall, soft white ~55%)."""
    center = np.array(center, dtype=np.float64)
    group = VGroup()
    op = 0.55
    w = 0.62
    ell_h = 0.20
    y_top = center[1] + 0.28
    y_mid = center[1] + 0.00
    y_bot = center[1] - 0.28

    top_ell = Ellipse(width=w, height=ell_h, stroke_color=SOFT_WHITE, stroke_width=1.8, stroke_opacity=op)
    top_ell.set_fill(opacity=0.0).move_to([center[0], y_top, 0.0])

    left_side = Line([center[0] - w * 0.5, y_top, 0.0], [center[0] - w * 0.5, y_bot, 0.0], stroke_color=SOFT_WHITE, stroke_width=1.8, stroke_opacity=op)
    right_side = Line([center[0] + w * 0.5, y_top, 0.0], [center[0] + w * 0.5, y_bot, 0.0], stroke_color=SOFT_WHITE, stroke_width=1.8, stroke_opacity=op)

    def _lower_ell_arc(yc: float) -> VMobject:
        thetas = np.linspace(math.pi, 2.0 * math.pi, 20)
        pts = np.column_stack([
            center[0] + (w * 0.5) * np.cos(thetas),
            yc + (ell_h * 0.5) * np.sin(thetas),
            np.zeros_like(thetas),
        ])
        arc = VMobject()
        arc.set_points_as_corners(pts)
        arc.set_fill(opacity=0.0)
        arc.set_stroke(color=SOFT_WHITE, width=1.8, opacity=op)
        return arc

    group.add(top_ell, left_side, right_side, _lower_ell_arc(y_mid), _lower_ell_arc(y_bot))
    return group


# ---------------------------------------------------------------------------
# Main Scene
# ---------------------------------------------------------------------------
class ClockDrift(Scene):
    def now(self) -> float:
        renderer = getattr(self, "renderer", None)
        if renderer is not None and hasattr(renderer, "time"):
            return float(renderer.time)
        return float(getattr(self, "time", 0.0))

    def wait_until(self, t_abs: float) -> None:
        rem = t_abs - self.now()
        min_frame = 0.5 / float(config.frame_rate)
        if rem >= min_frame:
            try:
                self.wait(rem, frozen_frame=False)
            except TypeError:
                self.wait(rem)
        elif rem < -1e-3:
            print(f"[WARNING] Beat overran target {t_abs:.3f}s by {-rem:.4f}s (now={self.now():.3f}s)")

    def _log_beat_end(self, beat_name: str) -> None:
        dc = self.drift_cycles.get_value()
        err = dc * MS_PER_CYCLE
        print(
            f"[{beat_name}] elapsed={self.now():.3f}s | "
            f"t_seg={self.t_seg.get_value():.3f}s | "
            f"drift_cycles={dc:.4f} | error_ms={err:.3f}"
        )

    def _get_phase_local(self) -> float:
        t_cur = self.t_seg.get_value()
        return self.phase_ref.get_value() - self.drift_cycles.get_value() - eval_tremor(t_cur)

    def _get_error_ms(self) -> float:
        return self.drift_cycles.get_value() * MS_PER_CYCLE

    def construct(self) -> None:
        # 0. Verify drift integral offline before building visuals
        verify_drift_profile(int(config.frame_rate))

        # 1. MASTER CLOCK (added FIRST so its updater runs before all dependents)
        self.t_seg = ValueTracker(0.0)
        self.phase_ref = ValueTracker(0.0)
        self.drift_cycles = ValueTracker(0.0)
        self.heat = ValueTracker(0.0)
        self.heat_rise_phase = ValueTracker(0.0)

        self.master_clock = Mobject()
        self.master_clock.set_opacity(0.0)

        def _master_clock_updater(_mob, dt: float) -> None:
            t_cur = self.t_seg.get_value()
            if dt > 0.0:
                t_mid = t_cur + 0.5 * dt
                self.phase_ref.increment_value(F_REF_VISUAL * dt)
                self.drift_cycles.increment_value(eval_deficit(t_mid) * dt)
                h_mid = eval_heat(t_mid)
                self.heat_rise_phase.increment_value((0.18 + 0.45 * h_mid) * dt)
                t_new = t_cur + dt
                self.t_seg.set_value(t_new)
            else:
                t_new = t_cur
            self.heat.set_value(eval_heat(t_new))

        self.master_clock.add_updater(_master_clock_updater)
        self.add(self.master_clock)

        # Optional faint background grid
        if SHOW_FAINT_GRID:
            self.bg_grid = build_background_grid()
            self.add(self.bg_grid)

        # 2. Visibility & motion trackers for always_redraw elements
        self.wave_amp_factor = ValueTracker(0.0 if INTRO_HANDOFF else 1.0)
        self.y_ref_tracker = ValueTracker(Y_MID if INTRO_HANDOFF else Y_REF)
        self.y_loc_tracker = ValueTracker(Y_MID if INTRO_HANDOFF else Y_LOC)
        self.ref_color_mix = ValueTracker(0.0 if INTRO_HANDOFF else 1.0)
        self.ref_wave_alpha = ValueTracker(0.0 if INTRO_HANDOFF else 1.0)
        self.loc_wave_alpha = ValueTracker(1.0)
        self.connectors_alpha = ValueTracker(0.0 if INTRO_HANDOFF else 1.0)

        self.heat_icons_alpha = ValueTracker(0.0)
        self.clocks_alpha = ValueTracker(0.0)
        self.hours_alpha = ValueTracker(0.0)
        self.elapsed_hours = ValueTracker(0.0)
        self.ruler_alpha = ValueTracker(0.0)
        self.dollar_alpha = ValueTracker(0.0)
        self.offset_alpha = ValueTracker(0.0)

        # Active ring pulses: list of (start_t, x, y, r_start, r_end, duration, color)
        self.active_pulses = []
        # Traveling wave pulse window (Beat 2 at t = 5.6s)
        self.travel_pulse_start = B2_START + 0.52 * B2_DUR  # 5.6s
        self.travel_pulse_dur = 0.20 * B2_DUR              # 1.0s

        # 3. Persistent Wave Spine: connectors (behind waves) + REF wave + LOCAL wave
        self.crest_connectors = always_redraw(self._build_crest_connectors)
        self.ref_wave = always_redraw(self._build_ref_wave)
        self.loc_wave = always_redraw(self._build_loc_wave)
        self.travel_pulse = always_redraw(self._build_travel_pulse)

        self.server_wave_tag = build_lane_tag("SERVER", AMBER, WAVE_X_MIN + 0.05, Y_REF + WAVE_AMP + 0.24)
        self.you_wave_tag = build_lane_tag("YOU", CYAN, WAVE_X_MIN + 0.05, Y_LOC + WAVE_AMP + 0.24)
        if INTRO_HANDOFF:
            self.server_wave_tag.set_opacity(0.0)
            self.you_wave_tag.set_opacity(0.0)

        # 4. Top-panel always_redraw assemblies (driven by their own alpha trackers)
        self.heat_panel = always_redraw(self._build_heat_panel)
        self.clocks_panel = always_redraw(self._build_clocks_panel)
        self.ruler_panel = always_redraw(self._build_ruler_panel)
        self.pulse_layer = always_redraw(self._build_pulse_layer)

        # 5. Live text readouts (rebuilt via .become + .move_to inside updaters)
        self.offset_readout = self._make_offset_readout()
        self.hours_readout = self._make_hours_readout()
        self.dollar_counter = self._make_dollar_counter()

        # Add persistent layers in strict back-to-front order
        self.add(
            self.crest_connectors,
            self.ref_wave,
            self.loc_wave,
            self.travel_pulse,
            self.server_wave_tag,
            self.you_wave_tag,
            self.heat_panel,
            self.clocks_panel,
            self.ruler_panel,
            self.pulse_layer,
            self.offset_readout,
            self.hours_readout,
            self.dollar_counter,
        )

        # 6. Execute beats sequentially
        self.beat_1()
        self.beat_2()
        self.beat_3()
        self.beat_4()

    # -----------------------------------------------------------------------
    # always_redraw builders
    # -----------------------------------------------------------------------
    def _build_crest_connectors(self) -> VGroup:
        group = VGroup()
        base_a = self.connectors_alpha.get_value()
        if base_a <= 1e-4:
            return group

        t_cur = self.t_seg.get_value()
        ph_ref = self.phase_ref.get_value()
        dc = self.drift_cycles.get_value()
        trem = eval_tremor(t_cur)
        shift_cycles = dc + trem

        # Fade out cleanly before half-cycle pairing ambiguity
        ambiguity_fade = 1.0 - smoothstep(0.40, 0.50, dc)
        eff_a = base_a * ambiguity_fade
        if eff_a <= 1e-4:
            return group

        amp = WAVE_AMP * self.wave_amp_factor.get_value()
        y_ref_top = self.y_ref_tracker.get_value() + amp
        y_loc_top = self.y_loc_tracker.get_value() + amp

        blend = clamp(max(abs(dc) / 0.40, abs(trem) / TREMOR_AMP), 0.0, 1.0)
        line_col = interpolate_color(SOFT_WHITE, RED_MAGENTA, blend)
        loc_dot_col = heat_color(self.heat.get_value())

        def _edge_fade(x: float) -> float:
            return smoothstep(0.0, 0.55, WAVE_X_MAX - abs(x))

        k_min = int(math.floor((WAVE_X_MIN - 1.5) / WAVE_LAMBDA + ph_ref - 0.25))
        k_max = int(math.ceil((WAVE_X_MAX + 1.5) / WAVE_LAMBDA + ph_ref - 0.25))

        for k in range(k_min, k_max + 1):
            x_ref = WAVE_LAMBDA * (k + 0.25 - ph_ref)
            x_loc = x_ref + WAVE_LAMBDA * shift_cycles

            ef_ref = _edge_fade(x_ref)
            ef_loc = _edge_fade(x_loc)
            ef_line = min(ef_ref, ef_loc)

            if ef_line > 0.02:
                p1 = np.array([x_ref, y_ref_top, 0.0])
                p2 = np.array([x_loc, y_loc_top, 0.0])
                if np.linalg.norm(p2 - p1) > 1e-3:
                    line_op = (0.30 + 0.35 * blend) * eff_a * ef_line
                    dash = DashedLine(
                        p1,
                        p2,
                        dash_length=0.11,
                        dashed_ratio=0.55,
                        stroke_color=line_col,
                        stroke_width=1.8 + 0.8 * blend,
                        stroke_opacity=line_op,
                    )
                    group.add(dash)

            if ef_ref > 0.02:
                group.add(
                    Dot(
                        point=[x_ref, y_ref_top, 0.0],
                        radius=0.065,
                        color=AMBER,
                        fill_opacity=0.90 * eff_a * ef_ref,
                    )
                )
            if ef_loc > 0.02:
                group.add(
                    Dot(
                        point=[x_loc, y_loc_top, 0.0],
                        radius=0.065,
                        color=loc_dot_col,
                        fill_opacity=0.90 * eff_a * ef_loc,
                    )
                )
        return group

    def _build_ref_wave(self) -> VGroup:
        a = self.ref_wave_alpha.get_value()
        if a <= 1e-4:
            return VGroup()
        y_c = self.y_ref_tracker.get_value()
        amp = WAVE_AMP * self.wave_amp_factor.get_value()
        ph = self.phase_ref.get_value()
        col = interpolate_color(CYAN, AMBER, clamp(self.ref_color_mix.get_value(), 0.0, 1.0))
        return glow(lambda: build_wave_polyline(y_c, amp, ph), color=col, base_width=3.6, alpha=a)

    def _build_loc_wave(self) -> VGroup:
        a = self.loc_wave_alpha.get_value()
        if a <= 1e-4:
            return VGroup()
        y_c = self.y_loc_tracker.get_value()
        amp = WAVE_AMP * self.wave_amp_factor.get_value()
        ph = self._get_phase_local()
        col = heat_color(self.heat.get_value())
        return glow(lambda: build_wave_polyline(y_c, amp, ph), color=col, base_width=3.6, alpha=a)

    def _build_travel_pulse(self) -> VGroup:
        t_cur = self.t_seg.get_value()
        dt = t_cur - self.travel_pulse_start
        if dt < 0.0 or dt > self.travel_pulse_dur:
            return VGroup()
        u = dt / self.travel_pulse_dur
        x = WAVE_X_MIN + 0.3 + u * (WAVE_X_MAX - WAVE_X_MIN - 0.6)
        ph_loc = self._get_phase_local()
        y = Y_LOC + WAVE_AMP * math.sin(2.0 * math.pi * (x / WAVE_LAMBDA + ph_loc))
        rad = 0.16 + 0.24 * math.sin(math.pi * u)
        op = math.sin(math.pi * u) * 0.95
        return pulse_ring([x, y, 0.0], radius=rad, color=RED_MAGENTA, alpha=op, base_width=3.2)

    def _build_heat_panel(self) -> VGroup:
        a = self.heat_icons_alpha.get_value()
        if a <= 1e-4:
            return VGroup()
        t_cur = self.t_seg.get_value()
        h = self.heat.get_value()
        # Gentle +/-5% shimmer once hot (sine-driven, <= 1 Hz)
        shimmer = 1.0 + 0.05 * math.sin(2.0 * math.pi * 0.85 * t_cur) * smoothstep(0.85, 1.0, h)
        return VGroup(
            build_heat_lines(PHONE_POS, h, self.heat_rise_phase.get_value(), a),
            build_phone_in_pocket(PHONE_POS, h, shimmer, a),
            build_thermometer(THERMO_POS, h, a),
            build_tuning_fork(FORK_POS, h, self._get_phase_local(), a),
        )

    def _build_clocks_panel(self) -> VGroup:
        a = self.clocks_alpha.get_value()
        if a <= 1e-4:
            return VGroup()
        t_cur = self.t_seg.get_value()
        ph_ref = self.phase_ref.get_value()
        dc = self.drift_cycles.get_value()
        trem = eval_tremor(t_cur)
        ph_loc = ph_ref - dc - trem
        h_col = heat_color(self.heat.get_value())
        wedge_op = smoothstep(0.01, 0.04, dc)

        you_clock = build_clock(
            center=YOU_CLOCK_POS,
            radius=CLOCK_RADIUS,
            rim_color=h_col,
            hand_phase=ph_loc,
            hand_color=h_col,
            alpha=a,
            ghost_phase=ph_ref,
            wedge_cycles=dc + trem,
            wedge_opacity_factor=wedge_op,
        )
        server_clock = build_clock(
            center=SERVER_CLOCK_POS,
            radius=CLOCK_RADIUS,
            rim_color=AMBER,
            hand_phase=ph_ref,
            hand_color=AMBER,
            alpha=a,
        )
        globe = build_globe_icon(GLOBE_POS, radius=0.45, alpha=a)

        # Subtle dashed link segments connecting clocks across the globe
        left_link = DashedLine(
            [YOU_CLOCK_POS[0] + CLOCK_RADIUS + 0.08, GLOBE_POS[1], 0.0],
            [GLOBE_POS[0] - 0.52, GLOBE_POS[1], 0.0],
            dash_length=0.08,
            dashed_ratio=0.5,
            stroke_color=SOFT_WHITE,
            stroke_width=1.4,
            stroke_opacity=0.35 * a,
        )
        right_link = DashedLine(
            [GLOBE_POS[0] + 0.52, GLOBE_POS[1], 0.0],
            [SERVER_CLOCK_POS[0] - CLOCK_RADIUS - 0.08, GLOBE_POS[1], 0.0],
            dash_length=0.08,
            dashed_ratio=0.5,
            stroke_color=SOFT_WHITE,
            stroke_width=1.4,
            stroke_opacity=0.35 * a,
        )
        return VGroup(left_link, right_link, globe, you_clock, server_clock)

    def _build_ruler_panel(self) -> VGroup:
        a = self.ruler_alpha.get_value()
        if a <= 1e-4:
            return VGroup()
        return build_error_ruler(self._get_error_ms(), a)

    def _build_pulse_layer(self) -> VGroup:
        group = VGroup()
        t_cur = self.t_seg.get_value()
        for start_t, px, py, r0, r1, dur, col in self.active_pulses:
            dt = t_cur - start_t
            if 0.0 <= dt <= dur:
                u = dt / dur
                r = r0 + (r1 - r0) * smoothstep(0.0, 1.0, u)
                op = (1.0 - smoothstep(0.0, 1.0, u)) * 0.90
                group.add(pulse_ring([px, py, 0.0], radius=r, color=col, alpha=op, base_width=3.0))
        return group

    # -----------------------------------------------------------------------
    # Live Text readouts (.become + .move_to(fixed_anchor) inside updaters)
    # -----------------------------------------------------------------------
    def _make_offset_readout(self) -> Text:
        txt = make_text("+0.0 ms", font_size=40, color=SOFT_WHITE, weight=BOLD)
        txt.move_to(OFFSET_READOUT_POS)
        txt.set_opacity(0.0)
        state = {"key": None}

        def _updater(mob: Text) -> None:
            a = clamp(self.offset_alpha.get_value(), 0.0, 1.0)
            if a <= 1e-4:
                if state["key"] != "hidden":
                    mob.set_opacity(0.0)
                    state["key"] = "hidden"
                return
            err = self._get_error_ms()
            label_str = f"+{err:.1f} ms"
            col_t = round(smoothstep(0.0, 4.0, err), 2)
            a_q = round(a, 2)
            key = (label_str, col_t, a_q)
            if key == state["key"]:
                return
            state["key"] = key
            col = interpolate_color(SOFT_WHITE, RED_MAGENTA, col_t)
            new_txt = make_text(label_str, font_size=40, color=col, weight=BOLD)
            new_txt.set_opacity(a)
            new_txt.move_to(OFFSET_READOUT_POS)
            mob.become(new_txt)

        txt.add_updater(_updater)
        return txt

    def _make_hours_readout(self) -> Text:
        txt = make_text("+0.0 HRS", font_size=36, color=SOFT_WHITE, weight=BOLD)
        txt.move_to(HOURS_READOUT_POS)
        txt.set_opacity(0.0)
        state = {"key": None}

        def _updater(mob: Text) -> None:
            a = clamp(self.hours_alpha.get_value(), 0.0, 1.0)
            if a <= 1e-4:
                if state["key"] != "hidden":
                    mob.set_opacity(0.0)
                    state["key"] = "hidden"
                return
            hrs = self.elapsed_hours.get_value()
            label_str = f"+{hrs:.1f} HRS"
            a_q = round(a, 2)
            key = (label_str, a_q)
            if key == state["key"]:
                return
            state["key"] = key
            new_txt = make_text(label_str, font_size=36, color=SOFT_WHITE, weight=BOLD)
            new_txt.set_opacity(a)
            new_txt.move_to(HOURS_READOUT_POS)
            mob.become(new_txt)

        txt.add_updater(_updater)
        return txt

    def _make_dollar_counter(self) -> Text:
        txt = make_text("$0", font_size=76, color=SOFT_WHITE, weight=BOLD)
        txt.move_to(DOLLAR_COUNTER_POS)
        txt.set_opacity(0.0)
        state = {
            "last_floor": 0,
            "bump_start_t": -10.0,
            "key": None,
        }

        def _updater(mob: Text) -> None:
            t_cur = self.t_seg.get_value()
            err = self._get_error_ms()
            cur_floor = int(math.floor(err))
            a = clamp(self.dollar_alpha.get_value(), 0.0, 1.0)

            # Edge-triggered bump & leading-edge ring pulse on integer ms increments
            if cur_floor > state["last_floor"]:
                state["last_floor"] = cur_floor
                if t_cur <= FLASH_CUTOFF_T and a > 0.05:
                    state["bump_start_t"] = t_cur
                    bar_frac = clamp(err / float(ERROR_AXIS_MAX_MS), 0.0, 1.0)
                    x_lead = RULER_X_MIN + bar_frac * (RULER_X_MAX - RULER_X_MIN)
                    self.active_pulses.append((t_cur, x_lead, RULER_Y, 0.10, 0.55, 0.42, RED_MAGENTA))

            if a <= 1e-4:
                if state["key"] != "hidden":
                    mob.set_opacity(0.0)
                    state["key"] = "hidden"
                return

            dt_bump = t_cur - state["bump_start_t"]
            if 0.0 <= dt_bump <= 0.25:
                u = dt_bump / 0.25
                bump_scale = 1.0 + 0.12 * math.sin(math.pi * u)
                flash_t = smoothstep(0.0, 1.0, u)
                col = interpolate_color(RED_MAGENTA, SOFT_WHITE, flash_t)
            else:
                bump_scale = 1.0
                flash_t = 1.0
                col = SOFT_WHITE

            dollars = DOLLARS_PER_MS * cur_floor
            label_str = f"${dollars:,}"
            key = (label_str, round(bump_scale, 3), round(flash_t, 2), round(a, 2))
            if key == state["key"]:
                return
            state["key"] = key

            # Leave headroom for 1.12x bump so width never exceeds MAX_TEXT_WIDTH (7.6)
            new_txt = make_text(
                label_str,
                font_size=76,
                color=col,
                weight=BOLD,
                max_width=MAX_TEXT_WIDTH / 1.12,
            )
            new_txt.scale(bump_scale)
            new_txt.set_opacity(a)
            new_txt.move_to(DOLLAR_COUNTER_POS)
            mob.become(new_txt)

        txt.add_updater(_updater)
        return txt

    # -----------------------------------------------------------------------
    # Beat 1 (0.0 - 3.0s): "But there's a problem."
    # -----------------------------------------------------------------------
    def beat_1(self) -> None:
        self.next_section("beat_1")

        t_handoff_end = B1_START + 0.30 * B1_DUR           # 0.9s
        t_split_end = B1_START + (1.7 / 3.0) * B1_DUR      # 1.7s

        if INTRO_HANDOFF:
            # 0.0 - 0.9s: flat cyan stream resolves into a steady scrolling sine wave
            self.play(
                self.wave_amp_factor.animate.set_value(1.0),
                run_time=t_handoff_end - B1_START,
                rate_func=smooth,
            )

            # 0.9 - 1.7s: split into REF (amber, y=-0.6) and LOCAL (cyan, y=-2.6)
            split_dur = t_split_end - self.now()
            self.play(
                self.ref_wave_alpha.animate.set_value(1.0),
                self.y_ref_tracker.animate.set_value(Y_REF),
                self.y_loc_tracker.animate.set_value(Y_LOC),
                self.ref_color_mix.animate.set_value(1.0),
                self.connectors_alpha.animate.set_value(1.0),
                self.server_wave_tag.animate.set_opacity(1.0),
                self.you_wave_tag.animate.set_opacity(1.0),
                run_time=max(split_dur, 0.1),
                rate_func=smooth,
            )

        # 1.7 - 3.0s: sync hold -> brief tremor (1.9-2.6s, master-clock driven) -> calm hold
        self.wait_until(B1_END)
        self._log_beat_end("beat_1")

    # -----------------------------------------------------------------------
    # Beat 2 (3.0 - 8.0s): Heat shifts the rhythm
    # -----------------------------------------------------------------------
    def beat_2(self) -> None:
        self.next_section("beat_2")

        t_icons_in_end = B2_START + 0.18 * B2_DUR          # 3.9s
        t_offset_in_start = B2_START + 0.24 * B2_DUR       # 4.2s
        t_offset_in_end = B2_START + 0.34 * B2_DUR         # 4.7s
        t_crossfade_start = B2_START + 0.52 * B2_DUR       # 5.6s
        t_crossfade_dur = 0.08 * B2_DUR                    # 0.4s

        self.label_heat = make_text("HEAT", font_size=36, color=SOFT_WHITE, weight=BOLD)
        self.label_heat.move_to(HEAT_LABEL_POS)
        self.label_freq = make_text("FREQ SHIFT", font_size=36, color=SOFT_WHITE, weight=BOLD)
        self.label_freq.move_to(HEAT_LABEL_POS)

        # 3.0 - 3.9s: phone-in-pocket, thermometer, tuning fork, and "HEAT" fade in
        self.play(
            self.heat_icons_alpha.animate.set_value(1.0),
            FadeIn(self.label_heat),
            run_time=t_icons_in_end - self.now(),
            rate_func=smooth,
        )

        # Bring in the offset readout right as drift begins (4.0s onward)
        self.wait_until(t_offset_in_start)
        self.play(
            self.offset_alpha.animate.set_value(1.0),
            run_time=t_offset_in_end - self.now(),
            rate_func=smooth,
        )

        # 5.6s: crossfade "HEAT" -> "FREQ SHIFT" (traveling wave ring pulse triggers at 5.6s)
        self.wait_until(t_crossfade_start)
        self.play(
            FadeOut(self.label_heat),
            FadeIn(self.label_freq),
            run_time=t_crossfade_dur,
            rate_func=smooth,
        )

        # Hold hot with +/-5% phone shimmer through 8.0s
        self.wait_until(B2_END)
        self._log_beat_end("beat_2")

    # -----------------------------------------------------------------------
    # Beat 3 (8.0 - 13.0s): Hours pass, clocks diverge across the ocean
    # -----------------------------------------------------------------------
    def beat_3(self) -> None:
        self.next_section("beat_3")

        t_trans_end = B3_START + 0.14 * B3_DUR             # 8.7s
        t_globe_pulse = B3_START + 0.50 * B3_DUR           # 10.5s
        t_hours_end = B3_START + 0.92 * B3_DUR             # 12.6s

        self.you_clock_tag = make_text("YOU", font_size=24, color=SOFT_WHITE, weight=BOLD)
        self.you_clock_tag.set_opacity(0.65).move_to([YOU_CLOCK_POS[0], 1.42, 0.0])
        self.server_clock_tag = make_text("SERVER", font_size=24, color=AMBER, weight=BOLD)
        self.server_clock_tag.set_opacity(0.75).move_to([SERVER_CLOCK_POS[0], 1.42, 0.0])
        self.clock_tags = VGroup(self.you_clock_tag, self.server_clock_tag)

        # Transition Beat 2 heat row -> Beat 3 clocks, globe, and elapsed-hours readout
        self.play(
            self.heat_icons_alpha.animate.set_value(0.0),
            FadeOut(self.label_freq),
            self.clocks_alpha.animate.set_value(1.0),
            self.hours_alpha.animate.set_value(1.0),
            FadeIn(self.clock_tags),
            run_time=t_trans_end - self.now(),
            rate_func=smooth,
        )

        # Ramp elapsed hours across Beat 3, with a subtle globe pulse at midpoint
        half_hours = ELAPSED_HOURS_END * ((t_globe_pulse - t_trans_end) / (t_hours_end - t_trans_end))
        self.play(
            self.elapsed_hours.animate.set_value(half_hours),
            run_time=t_globe_pulse - self.now(),
            rate_func=linear,
        )
        self.active_pulses.append(
            (self.t_seg.get_value(), GLOBE_POS[0], GLOBE_POS[1], 0.46, 0.85, 0.65, SOFT_WHITE)
        )
        self.play(
            self.elapsed_hours.animate.set_value(ELAPSED_HOURS_END),
            run_time=t_hours_end - self.now(),
            rate_func=linear,
        )

        self.wait_until(B3_END)
        self._log_beat_end("beat_3")

    # -----------------------------------------------------------------------
    # Beat 4 (13.0 - 18.0s): Millisecond drift -> millions of dollars
    # -----------------------------------------------------------------------
    def beat_4(self) -> None:
        self.next_section("beat_4")

        t_trans_end = B4_START + 0.13 * B4_DUR             # 13.65s

        tag_zero = make_text("0", font_size=24, color=SOFT_WHITE)
        tag_zero.set_opacity(0.55).move_to([RULER_X_MIN + 0.08, RULER_Y - 0.45, 0.0])
        tag_max = make_text(f"{ERROR_AXIS_MAX_MS} ms", font_size=24, color=SOFT_WHITE)
        tag_max.set_opacity(0.55).move_to([RULER_X_MAX - tag_max.width * 0.42, RULER_Y - 0.45, 0.0])
        self.ruler_tags = VGroup(tag_zero, tag_max)

        trans_anims = [
            self.clocks_alpha.animate.set_value(0.0),
            self.hours_alpha.animate.set_value(0.0),
            FadeOut(self.clock_tags),
            self.ruler_alpha.animate.set_value(1.0),
            self.dollar_alpha.animate.set_value(1.0),
            FadeIn(self.ruler_tags),
        ]

        if SHOW_CONTEXT_ICONS:
            self.context_icons = VGroup(
                build_candlestick_icon(CANDLESTICK_POS),
                build_database_icon(DATABASE_POS),
            )
            trans_anims.append(FadeIn(self.context_icons))

        self.play(
            *trans_anims,
            run_time=t_trans_end - self.now(),
            rate_func=smooth,
        )

        # Escalating deficit drives the ruler, lit ticks, dollar bumps, and pulse rings through 18.0s
        self.wait_until(B4_END)
        self._log_beat_end("beat_4")