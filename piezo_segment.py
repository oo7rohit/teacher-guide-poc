"""
piezo_segment.py — 27-second vertical (9:16) Manim CE animation
Topic: Piezoelectricity -> quartz tuning fork -> processor clock ticks (Hz to GHz).

Render examples:
  Fast preview:
    manim -r 540,960 --fps 15 -p piezo_segment.py PiezoelectricTick
  Final 30 fps render:
    manim -r 1080,1920 --fps 30 -p piezo_segment.py PiezoelectricTick
"""

import math
import numpy as np
from manim import *

try:
    import manimpango
except Exception:
    manimpango = None

# =============================================================================
# FRAME CONFIGURATION (9:16 vertical, x in [-4.5, 4.5], y in [-8, 8])
# =============================================================================
config.frame_width = 9.0
config.frame_height = 16.0

# =============================================================================
# TWEAKABLE CONSTANTS
# =============================================================================
RANDOM_SEED = 42

# Palette (matches preceding reel segments; no red-magenta or extra accents)
BG_COLOR = "#0B0F1A"
GRID_COLOR = "#162038"
CYAN = "#00E5FF"
AMBER = "#FFB800"
WHITE_SOFT = "#E8EEF5"
CHIP_FILL = "#0F1629"

config.background_color = BG_COLOR

# Intro handoff toggle:
# True  -> Beat 1 opens with full-size ticking metronome that parks top-left.
# False -> Skip Beat 1 handoff; fade parked metronome in at Beat 3 laser cut.
INTRO_METRONOME = True

# Beat durations (seconds). Edit these to re-time; all intra-beat events and
# keyframes derive from this dict.
BEAT_DURATIONS = {
    "beat_1": 6.0,
    "beat_2": 5.5,
    "beat_3": 5.5,
    "beat_4": 5.0,
    "beat_5": 5.0,
}
assert abs(sum(BEAT_DURATIONS.values()) - 27.0) < 1e-9, (
    f"BEAT_DURATIONS must sum to 27.0s, got {sum(BEAT_DURATIONS.values())}"
)


def _compute_beat_bounds(durations: dict) -> tuple[dict, dict]:
    starts, ends = {}, {}
    cursor = 0.0
    for key, dur in durations.items():
        starts[key] = cursor
        cursor += dur
        ends[key] = cursor
    return starts, ends


BEAT_STARTS, BEAT_ENDS = _compute_beat_bounds(BEAT_DURATIONS)


def beat_t(beat: str, frac: float) -> float:
    """Resolve a beat-local fraction [0, 1] into segment-absolute seconds."""
    return BEAT_STARTS[beat] + frac * BEAT_DURATIONS[beat]


# Master frequency keyframes: (beat, frac_in_beat, visual_freq_Hz)
# Evaluates to exact 27s timestamps:
#   (13.5, 0.0), (14.0, 2.5), (17.0, 2.5), (18.2, 2.0), (20.6, 2.0),
#   (22.0, 3.0), (23.4, 3.0), (24.2, 5.0), (27.0, 5.0)
FORK_FREQ_KEYFRAMES = [
    ("beat_3", 2.0 / 5.5, 0.0),
    ("beat_3", 2.5 / 5.5, 2.5),
    ("beat_3", 1.0,       2.5),
    ("beat_4", 1.2 / 5.0, 2.0),
    ("beat_4", 3.6 / 5.0, 2.0),
    ("beat_4", 1.0,       3.0),
    ("beat_5", 1.4 / 5.0, 3.0),
    ("beat_5", 2.2 / 5.0, 5.0),
    ("beat_5", 1.0,       5.0),
]

# Counter keyframes: (beat, frac_in_beat, log10(ticks_per_sec))
# Evaluates to exact 27s timestamps:
#   (18.2, 0.30), (20.6, 0.30), (22.0, 0.48), (23.4, 0.48),
#   (25.4, 9.40), (27.0, 9.40)
COUNTER_KEYFRAMES = [
    ("beat_4", 1.2 / 5.0, 0.30),
    ("beat_4", 3.6 / 5.0, 0.30),
    ("beat_4", 1.0,       0.48),
    ("beat_5", 1.4 / 5.0, 0.48),
    ("beat_5", 3.4 / 5.0, 9.40),
    ("beat_5", 1.0,       9.40),
]

# Physics & visual amplitudes
SQUEEZE_Y_FRAC = 0.15       # Vertical compression fraction at s = 1
SQUEEZE_X_FRAC = 0.04       # Horizontal expansion fraction at s = 1
SQUEEZE_ION_DY = 0.10       # +/- ion vertical separation at s = 1

VOLTAGE_ION_DX = 0.09       # +/- ion horizontal shift at v = 1
TIP_DEFLECTION = 1.10       # Cantilever bottom tip deflection (units) at v = 1

POS_ION_RADIUS = 0.125
NEG_ION_RADIUS = 0.185

FORK_AMP_TIP = 0.24         # Steady prong tip excursion at scale 1.0
FORK_STRIKE_BOOST = 0.60    # Initial strike overshoot multiplier
FORK_STRIKE_TAU = 0.50      # Strike decay time constant (s)
FORK_GHOST_OFFSETS = [
    (0.35, 0.18),           # (phase lag rad, stroke opacity)
    (0.70, 0.08),
]
FORK_SMEAR_COUNT = 7        # Static blur outlines between extremes in Beat 5

MET_ANGLE = 25.0 * DEGREES  # Peak pendulum deflection
MET_INTRO_FREQ = 1.0        # Hz during Beat 1 handoff
MET_PARK_POS = np.array([-3.3, 4.7, 0.0])
MET_PARK_SCALE = 0.35
MET_PARK_DIM_OP = 0.25
MET_PARK_WAKE_OP = 0.70

PULSE_SPEED = 5.0           # Discrete pulse travel speed (units/s)
PULSE_POOL_SIZE = 40        # Reusable discrete pulse mobjects
STREAM_DOT_COUNT = 48       # Beat 5 dashed-beam dot pool
STREAM_DOT_SPEED = 6.0      # Beat 5 stream speed (units/s)

COUNTER_FLICKER_AMP = 0.015 # +/-1.5% noise on final hold
CHIP_POS = np.array([0.0, -0.9, 0.0])
COUNTER_POS = np.array([0.0, -3.0, 0.0])
CAPTION_POS = np.array([0.0, -3.9, 0.0])

# Typography heights (in frame units; >= 0.25 ensures legibility on mobile)
LABEL_HEIGHT = 0.34
CAPTION_HEIGHT = 0.28
COUNTER_HEIGHT = 0.84

# Glow stroke stacking (width multiplier, opacity) — lines only, never atoms
GLOW_LAYERS = [
    (4.2, 0.08),
    (2.5, 0.16),
    (1.55, 0.30),
]


# =============================================================================
# UTILITY FUNCTIONS (MATH, FONT, PRIMITIVES, GLOW)
# =============================================================================
def detect_monospace_font() -> str:
    candidates = [
        "JetBrains Mono",
        "Menlo",
        "Consolas",
        "DejaVu Sans Mono",
        "Courier New",
    ]
    if manimpango is not None:
        try:
            installed = set(manimpango.list_fonts())
            installed_lower = {f.lower(): f for f in installed}
            for cand in candidates:
                if cand in installed:
                    return cand
                if cand.lower() in installed_lower:
                    return installed_lower[cand.lower()]
        except Exception:
            pass
    return "Monospace"


MONO_FONT = detect_monospace_font()


def calibrated_font_size(target_height: float, font: str = MONO_FONT) -> float:
    """Compute a Pango font_size that yields exact frame-unit cap height."""
    probe = Text("H", font=font, font_size=48)
    if probe.height <= 1e-6:
        return 36.0
    return 48.0 * (target_height / probe.height)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def resolve_keyframes(kf_spec: list) -> list[tuple[float, float]]:
    """Convert (beat, frac, val) keyframes into sorted (abs_time, val) pairs."""
    resolved = [(beat_t(b, f), float(v)) for (b, f, v) in kf_spec]
    resolved.sort(key=lambda pair: pair[0])
    return resolved


def eval_piecewise_smoothstep(keyframes: list[tuple[float, float]], t: float) -> float:
    """Smoothstep interpolation across sorted (time, value) keyframes."""
    if not keyframes:
        return 0.0
    if t <= keyframes[0][0]:
        return keyframes[0][1]
    if t >= keyframes[-1][0]:
        return keyframes[-1][1]
    for i in range(len(keyframes) - 1):
        t0, v0 = keyframes[i]
        t1, v1 = keyframes[i + 1]
        if t0 <= t <= t1:
            if abs(t1 - t0) < 1e-9:
                return v1
            u = smoothstep(t0, t1, t)
            return v0 + (v1 - v0) * u
    return keyframes[-1][1]


def format_counter(val: float) -> str:
    if val < 1000.0:
        return f"{int(round(val))}"
    if val < 1e6:
        return f"{val / 1e3:.1f}K"
    if val < 1e9:
        return f"{val / 1e6:.1f}M"
    return f"{val / 1e9:.2f}B"


def make_glow(
    base_builder,
    color=None,
    base_width=None,
    opacity_scale: float = 1.0,
    layers=GLOW_LAYERS,
) -> VGroup:
    """
    Stack 3 wider, lower-opacity glow strokes behind a core VMobject.
    Accepts either a builder callable (safe inside always_redraw) or a VMobject.
    """
    base = base_builder() if callable(base_builder) else base_builder
    glow_col = color if color is not None else base.get_stroke_color()
    bw = base_width if base_width is not None else base.get_stroke_width()
    base_op = base.get_stroke_opacity()
    if base_op is None:
        base_op = 1.0

    group = VGroup()
    eff_op = base_op * opacity_scale
    for width_mult, layer_op in layers:
        g = base.copy()
        g.set_fill(opacity=0.0)
        g.set_stroke(
            color=glow_col,
            width=bw * width_mult,
            opacity=layer_op * eff_op,
        )
        group.add(g)

    if opacity_scale != 1.0:
        base.set_stroke(opacity=eff_op)
        if base.get_fill_opacity() > 0:
            base.set_fill(opacity=base.get_fill_opacity() * opacity_scale)
    group.add(base)
    return group


def build_plus_sign(size: float = 0.14, color=AMBER, stroke_width: float = 2.6) -> VGroup:
    half = size * 0.5
    h_line = Line([-half, 0, 0], [half, 0, 0], color=color, stroke_width=stroke_width)
    v_line = Line([0, -half, 0], [0, half, 0], color=color, stroke_width=stroke_width)
    return VGroup(h_line, v_line)


def build_minus_sign(size: float = 0.14, color=CYAN, stroke_width: float = 2.6) -> VGroup:
    half = size * 0.5
    h_line = Line([-half, 0, 0], [half, 0, 0], color=color, stroke_width=stroke_width)
    return VGroup(h_line)


def build_primitive_arrow(
    start: np.ndarray,
    end: np.ndarray,
    color=CYAN,
    stroke_width: float = 2.4,
    head_len: float = 0.14,
    head_width: float = 0.11,
) -> VGroup:
    """Arrow built strictly from Line + Polygon primitives (no LaTeX/glyphs)."""
    start = np.array(start, dtype=float)
    end = np.array(end, dtype=float)
    vec = end - start
    dist = np.linalg.norm(vec)
    if dist < 1e-6:
        return VGroup()
    u = vec / dist
    perp = np.array([-u[1], u[0], 0.0])
    shaft_end = end - u * (head_len * 0.8)
    shaft = Line(start, shaft_end, color=color, stroke_width=stroke_width)
    tip = end
    base_l = end - u * head_len + perp * (head_width * 0.5)
    base_r = end - u * head_len - perp * (head_width * 0.5)
    head = Polygon(
        tip, base_l, base_r,
        color=color, fill_color=color, fill_opacity=1.0, stroke_width=0.5
    )
    return VGroup(shaft, head)


def build_background_grid() -> VGroup:
    """Subtle dark-navy drafting grid."""
    grid = VGroup()
    for x in np.arange(-4.0, 4.5, 1.0):
        grid.add(Line([x, -8, 0], [x, 8, 0], color=GRID_COLOR, stroke_width=0.8, stroke_opacity=0.22))
    for y in np.arange(-7.0, 8.0, 1.0):
        grid.add(Line([-4.5, y, 0], [4.5, y, 0], color=GRID_COLOR, stroke_width=0.8, stroke_opacity=0.22))
    return grid


# =============================================================================
# REUSABLE BUILDING BLOCK 1: PULSE RING POOL (EXPANDING GLOW RINGS)
# =============================================================================
class PulseRingPool(VGroup):
    """Fixed pool of reusable glowing pulse rings (zero per-frame allocations)."""

    def __init__(self, pool_size: int = 12, n_pts: int = 44, **kwargs):
        super().__init__(**kwargs)
        angles = np.linspace(0.0, TAU, n_pts, endpoint=True)
        self._unit_pts = np.column_stack([np.cos(angles), np.sin(angles), np.zeros(n_pts)])
        self._slots = []
        self._cursor = 0

        for _ in range(pool_size):
            ring_group = VGroup()
            for _layer in range(len(GLOW_LAYERS) + 1):
                vm = VMobject()
                vm.set_points_as_corners(self._unit_pts * 0.01)
                vm.set_fill(opacity=0.0)
                vm.set_stroke(color=CYAN, width=2.0, opacity=0.0)
                ring_group.add(vm)
            self.add(ring_group)
            self._slots.append({
                "group": ring_group,
                "active": False,
                "t_start": -10.0,
                "duration": 0.5,
                "center": ORIGIN.copy(),
                "r_start": 0.15,
                "r_end": 1.4,
                "color": CYAN,
                "base_width": 2.8,
                "max_opacity": 0.85,
            })

    def trigger(
        self,
        center: np.ndarray,
        t_now: float,
        color=CYAN,
        r_start: float = 0.15,
        r_end: float = 1.4,
        duration: float = 0.55,
        base_width: float = 2.8,
        max_opacity: float = 0.85,
    ):
        slot = self._slots[self._cursor]
        self._cursor = (self._cursor + 1) % len(self._slots)
        slot["active"] = True
        slot["t_start"] = t_now
        slot["duration"] = duration
        slot["center"] = np.array(center, dtype=float)
        slot["r_start"] = r_start
        slot["r_end"] = r_end
        slot["color"] = color
        slot["base_width"] = base_width
        slot["max_opacity"] = max_opacity

    def update_rings(self, t_now: float):
        for slot in self._slots:
            grp = slot["group"]
            if not slot["active"]:
                continue
            u = (t_now - slot["t_start"]) / max(slot["duration"], 1e-4)
            if u < 0.0 or u > 1.0:
                slot["active"] = False
                for vm in grp:
                    vm.set_stroke(opacity=0.0)
                continue

            # Ease-out expansion, smooth fade
            ease = 1.0 - (1.0 - u) ** 2
            r = slot["r_start"] + (slot["r_end"] - slot["r_start"]) * ease
            op = slot["max_opacity"] * ((1.0 - u) ** 1.5)
            pts = self._unit_pts * r + slot["center"]
            col = slot["color"]
            bw = slot["base_width"]

            for idx, (w_mult, l_op) in enumerate(GLOW_LAYERS):
                vm = grp[idx]
                vm.set_points_as_corners(pts)
                vm.set_stroke(color=col, width=bw * w_mult, opacity=l_op * op)
            core = grp[-1]
            core.set_points_as_corners(pts)
            core.set_stroke(color=col, width=bw, opacity=op)


# =============================================================================
# REUSABLE BUILDING BLOCK 2: PIEZOELECTRIC LATTICE
# =============================================================================
def cantilever_dx(
    y: float,
    y_top: float,
    beam_height: float,
    v: float,
    tip_deflection: float = TIP_DEFLECTION,
) -> float:
    """Quadratic cantilever bend x-offset clamped at y_top."""
    u = np.clip((y_top - y) / max(beam_height, 1e-6), 0.0, 1.0)
    return v * tip_deflection * (u ** 2)


def build_lattice(
    cols: int,
    rows: int,
    spacing: float,
    center: np.ndarray = ORIGIN,
    pos_radius: float = POS_ION_RADIUS,
    neg_radius: float = NEG_ION_RADIUS,
    bond_opacity: float = 0.25,
) -> dict:
    """
    Build a staggered 2D ionic crystal lattice with alternating + (amber) and
    - (cyan) ions and thin nearest-neighbor white bonds (no glow on atoms).
    Returns a dict holding the VGroup, atoms, bonds, base coords, and metadata.
    """
    center = np.array(center, dtype=float)
    atoms = VGroup()
    bonds = VGroup()

    base_positions = []
    charges = []
    grid_index = {}

    x_span = (cols - 1) * spacing
    y_span = (rows - 1) * spacing

    for r in range(rows):
        stagger = (0.25 if r % 2 == 1 else -0.25) * spacing
        for c in range(cols):
            x = center[0] + (c * spacing - 0.5 * x_span) + stagger
            y = center[1] + (0.5 * y_span - r * spacing)  # r=0 at top
            pos = np.array([x, y, 0.0])
            charge = 1 if (r + c) % 2 == 0 else -1
            idx = len(base_positions)
            grid_index[(r, c)] = idx
            base_positions.append(pos)
            charges.append(charge)

            if charge > 0:
                atom = Circle(
                    radius=pos_radius,
                    color=AMBER,
                    fill_color=AMBER,
                    fill_opacity=0.92,
                    stroke_width=1.2,
                )
            else:
                atom = Circle(
                    radius=neg_radius,
                    color=CYAN,
                    fill_color=CYAN,
                    fill_opacity=0.86,
                    stroke_width=1.2,
                )
            atom.move_to(pos)
            atoms.add(atom)

    # Nearest-neighbor bonds on the staggered grid
    bond_pairs = []
    for r in range(rows):
        for c in range(cols):
            i = grid_index[(r, c)]
            # Horizontal neighbor
            if c + 1 < cols:
                bond_pairs.append((i, grid_index[(r, c + 1)]))
            # Downward diagonal neighbors
            if r + 1 < rows:
                if r % 2 == 0:
                    # even row shifted -0.25, next odd row shifted +0.25
                    bond_pairs.append((i, grid_index[(r + 1, c)]))
                    if c - 1 >= 0:
                        bond_pairs.append((i, grid_index[(r + 1, c - 1)]))
                else:
                    # odd row shifted +0.25, next even row shifted -0.25
                    bond_pairs.append((i, grid_index[(r + 1, c)]))
                    if c + 1 < cols:
                        bond_pairs.append((i, grid_index[(r + 1, c + 1)]))

    for i, j in bond_pairs:
        line = Line(
            base_positions[i],
            base_positions[j],
            color=WHITE_SOFT,
            stroke_width=1.4,
            stroke_opacity=bond_opacity,
        )
        bonds.add(line)

    ys = [p[1] for p in base_positions]
    xs = [p[0] for p in base_positions]
    y_top = max(ys)
    y_bot = min(ys)
    x_left = min(xs)
    x_right = max(xs)

    group = VGroup(bonds, atoms)
    return {
        "group": group,
        "atoms": atoms,
        "bonds": bonds,
        "base_positions": np.array(base_positions, dtype=float),
        "charges": np.array(charges, dtype=int),
        "bond_pairs": bond_pairs,
        "center": center.copy(),
        "y_top": y_top,
        "y_bot": y_bot,
        "x_left": x_left,
        "x_right": x_right,
        "height": max(y_top - y_bot, 1e-6),
        "width": max(x_right - x_left, 1e-6),
    }


def attach_lattice_updater(
    lattice: dict,
    squeeze_tracker: ValueTracker,
    voltage_tracker: ValueTracker,
    enable_bend: bool = False,
    y_clamp: float = None,
    beam_height: float = None,
):
    """Single updater recomputing all ion positions & bonds via put_start_and_end_on."""
    base_pos = lattice["base_positions"]
    charges = lattice["charges"]
    atoms = lattice["atoms"]
    bonds = lattice["bonds"]
    bond_pairs = lattice["bond_pairs"]
    cx, cy = lattice["center"][0], lattice["center"][1]
    y_top = y_clamp if y_clamp is not None else lattice["y_top"]
    h = beam_height if beam_height is not None else lattice["height"]

    def _update(_mob):
        s = squeeze_tracker.get_value()
        v = voltage_tracker.get_value()
        curr = np.empty_like(base_pos)

        for idx in range(len(base_pos)):
            bx, by, _ = base_pos[idx]
            q = charges[idx]

            # Squeeze deformation about center + charge separation
            dx_c = (bx - cx) * (1.0 + SQUEEZE_X_FRAC * s)
            dy_c = (by - cy) * (1.0 - SQUEEZE_Y_FRAC * s)
            x = cx + dx_c
            y = cy + dy_c + q * SQUEEZE_ION_DY * s

            # Voltage ionic polarization + cantilever bend
            x += q * VOLTAGE_ION_DX * v
            if enable_bend and abs(v) > 1e-6:
                x += cantilever_dx(by, y_top, h, v, TIP_DEFLECTION)

            curr[idx] = (x, y, 0.0)
            atoms[idx].move_to(curr[idx])

        for b_idx, (i, j) in enumerate(bond_pairs):
            bonds[b_idx].put_start_and_end_on(curr[i], curr[j])

    lattice["group"].add_updater(_update)
    _update(lattice["group"])
    return _update


# =============================================================================
# REUSABLE BUILDING BLOCK 3: QUARTZ TUNING FORK
# =============================================================================
FORK_STEM_W = 0.45
FORK_STEM_H = 0.85
FORK_PRONG_W = 0.50
FORK_GAP_W = 0.50
FORK_PRONG_L = 3.00
FORK_BASE_Y = 1.30  # y where prongs meet U-base (total height = 4.30)


def _sample_segment(p0, p1, n: int) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    return p0[None, :] * (1.0 - t[:, None]) + p1[None, :] * t[:, None]


def _sample_cubic(p0, p1, p2, p3, n: int) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * p0
        + 3.0 * (omt ** 2) * t * p1
        + 3.0 * omt * (t ** 2) * p2
        + (t ** 3) * p3
    )


def build_fork_base_data() -> tuple[np.ndarray, np.ndarray]:
    """
    Build densely sampled closed tuning-fork outline in local coords
    (stem bottom at y=0, prong tips at y=4.3, total width=1.5).
    Returns (points [N, 3], side_tags [N] in {-1, 0, +1}).
    """
    hs = FORK_STEM_W * 0.5            # 0.225
    inner_x = FORK_GAP_W * 0.5        # 0.25
    outer_x = inner_x + FORK_PRONG_W  # 0.75
    y_stem_top = FORK_STEM_H          # 0.85
    y_base = FORK_BASE_Y              # 1.30
    y_top = y_base + FORK_PRONG_L     # 4.30

    parts = []
    tags = []

    def add_pts(arr, tag):
        parts.append(arr)
        tags.append(np.full(len(arr), tag, dtype=int))

    # 1. Stem bottom
    add_pts(_sample_segment(np.array([-hs, 0.0, 0.0]), np.array([hs, 0.0, 0.0]), 12), 0)
    # 2. Stem right wall
    add_pts(_sample_segment(np.array([hs, 0.0, 0.0]), np.array([hs, y_stem_top, 0.0]), 12), 0)
    # 3. Right outer shoulder curve
    add_pts(
        _sample_cubic(
            np.array([hs, y_stem_top, 0.0]),
            np.array([hs, y_base - 0.12, 0.0]),
            np.array([outer_x, y_stem_top + 0.05, 0.0]),
            np.array([outer_x, y_base, 0.0]),
            14,
        ),
        0,
    )
    # 4. Right prong outer edge
    add_pts(_sample_segment(np.array([outer_x, y_base, 0.0]), np.array([outer_x, y_top, 0.0]), 22), +1)
    # 5. Right prong top cap
    add_pts(_sample_segment(np.array([outer_x, y_top, 0.0]), np.array([inner_x, y_top, 0.0]), 12), +1)
    # 6. Right prong inner edge
    add_pts(_sample_segment(np.array([inner_x, y_top, 0.0]), np.array([inner_x, y_base, 0.0]), 22), +1)
    # 7. Inner rounded U crotch (semicircle radius 0.25)
    angles = np.linspace(0.0, -PI, 16, endpoint=False)
    u_arc = np.column_stack([
        inner_x * np.cos(angles),
        y_base + inner_x * np.sin(angles),
        np.zeros_like(angles),
    ])
    add_pts(u_arc, 0)
    # 8. Left prong inner edge
    add_pts(_sample_segment(np.array([-inner_x, y_base, 0.0]), np.array([-inner_x, y_top, 0.0]), 22), -1)
    # 9. Left prong top cap
    add_pts(_sample_segment(np.array([-inner_x, y_top, 0.0]), np.array([-outer_x, y_top, 0.0]), 12), -1)
    # 10. Left prong outer edge
    add_pts(_sample_segment(np.array([-outer_x, y_top, 0.0]), np.array([-outer_x, y_base, 0.0]), 22), -1)
    # 11. Left outer shoulder curve
    add_pts(
        _sample_cubic(
            np.array([-outer_x, y_base, 0.0]),
            np.array([-outer_x, y_stem_top + 0.05, 0.0]),
            np.array([-hs, y_base - 0.12, 0.0]),
            np.array([-hs, y_stem_top, 0.0]),
            14,
        ),
        0,
    )
    # 12. Stem left wall + close loop
    add_pts(_sample_segment(np.array([-hs, y_stem_top, 0.0]), np.array([-hs, 0.0, 0.0]), 12), 0)
    add_pts(np.array([[-hs, 0.0, 0.0]]), 0)

    pts = np.vstack(parts)
    side_tags = np.concatenate(tags)
    return pts, side_tags


FORK_BASE_PTS, FORK_SIDE_TAGS = build_fork_base_data()


def build_fork_points(
    tip_x: float = 0.0,
    scale: float = 1.0,
    stem_bottom_pos: np.ndarray = np.array([0.0, -0.2, 0.0]),
) -> np.ndarray:
    """
    Compute deformed tuning-fork outline points for a given prong tip displacement.
    Cantilever mode shape: dx = side * tip_x * ((y - y_base) / L)^2.
    """
    pts = FORK_BASE_PTS.copy()
    mask = FORK_SIDE_TAGS != 0
    if abs(tip_x) > 1e-6:
        y_rel = np.clip(pts[mask, 1] - FORK_BASE_Y, 0.0, FORK_PRONG_L)
        mode = (y_rel / FORK_PRONG_L) ** 2
        pts[mask, 0] += FORK_SIDE_TAGS[mask] * tip_x * mode

    pts *= scale
    pts += np.asarray(stem_bottom_pos, dtype=float)
    return pts


def fork_envelope(t_seg: float, t_strike: float) -> float:
    """Damped strike overshoot settling into steady unit amplitude."""
    if t_seg < t_strike:
        return 0.0
    rise = smoothstep(t_strike, t_strike + 0.20, t_seg)
    overshoot = 1.0 + FORK_STRIKE_BOOST * math.exp(-(t_seg - t_strike) / FORK_STRIKE_TAU)
    return rise * overshoot


# =============================================================================
# REUSABLE BUILDING BLOCK 4: METRONOME
# =============================================================================
def build_metronome_mobject(
    x_tr: ValueTracker,
    y_tr: ValueTracker,
    scale_tr: ValueTracker,
    op_tr: ValueTracker,
    blur_tr: ValueTracker,
    angle_fn,
) -> VGroup:
    """
    Dynamic metronome built from primitives:
      - Isosceles triangle body (1.8 base x 3.0 tall, soft white ~60%)
      - Pivoting pendulum arm + weight dot
      - Beat 5 blur fan sector + glowing extreme edge lines
    """

    def _build():
        cx = x_tr.get_value()
        cy = y_tr.get_value()
        sc = scale_tr.get_value()
        op = op_tr.get_value()
        blur = blur_tr.get_value()
        if op <= 1e-3:
            return VGroup()

        origin = np.array([cx, cy, 0.0])
        # Base triangle centered vertically around origin: base y = -1.5, apex y = +1.5
        p_bl = origin + np.array([-0.9 * sc, -1.5 * sc, 0.0])
        p_br = origin + np.array([0.9 * sc, -1.5 * sc, 0.0])
        p_top = origin + np.array([0.0, 1.5 * sc, 0.0])

        body = Polygon(
            p_bl, p_br, p_top,
            color=WHITE_SOFT,
            stroke_width=2.6 * max(sc, 0.55),
            stroke_opacity=0.60 * op,
            fill_color=BG_COLOR,
            fill_opacity=0.35 * op,
        )
        # Subtle base bar & tick notch
        base_bar = Line(
            origin + np.array([-0.68 * sc, -1.12 * sc, 0.0]),
            origin + np.array([0.68 * sc, -1.12 * sc, 0.0]),
            color=WHITE_SOFT,
            stroke_width=1.6 * max(sc, 0.55),
            stroke_opacity=0.35 * op,
        )

        pivot = origin + np.array([0.0, -1.12 * sc, 0.0])
        arm_len = 2.42 * sc
        weight_dist = 1.92 * sc

        grp = VGroup(body, base_bar)

        # Beat 5 motion-blur fan sector + glowing edge lines
        if blur > 1e-3:
            arc_angles = np.linspace(PI / 2 - MET_ANGLE, PI / 2 + MET_ANGLE, 24)
            arc_pts = [
                pivot + np.array([arm_len * math.cos(a), arm_len * math.sin(a), 0.0])
                for a in arc_angles
            ]
            fan = Polygon(
                pivot, *arc_pts,
                color=CYAN,
                fill_color=CYAN,
                fill_opacity=0.22 * blur * op,
                stroke_width=0.0,
                stroke_opacity=0.0,
            )
            grp.add(fan)
            for edge_sign in (-1.0, 1.0):
                ea = PI / 2 + edge_sign * MET_ANGLE
                tip = pivot + np.array([arm_len * math.cos(ea), arm_len * math.sin(ea), 0.0])
                edge_line = Line(
                    pivot, tip,
                    color=CYAN,
                    stroke_width=2.2 * max(sc, 0.6),
                    stroke_opacity=0.85 * blur * op,
                )
                grp.add(make_glow(edge_line, color=CYAN))

        # Crisp pendulum arm + weight dot (fades out into blur)
        crisp_op = (1.0 - blur) * op
        if crisp_op > 1e-3:
            ang = angle_fn()
            # Vertical is +Y (PI/2); positive angle tilts right
            theta = PI / 2 - ang
            dir_v = np.array([math.cos(theta), math.sin(theta), 0.0])
            tip = pivot + dir_v * arm_len
            weight_pos = pivot + dir_v * weight_dist

            arm = Line(
                pivot, tip,
                color=AMBER,
                stroke_width=3.0 * max(sc, 0.55),
                stroke_opacity=0.95 * crisp_op,
            )
            weight = Circle(
                radius=0.14 * sc,
                color=AMBER,
                fill_color=AMBER,
                fill_opacity=0.95 * crisp_op,
                stroke_width=1.0,
                stroke_opacity=crisp_op,
            ).move_to(weight_pos)
            pivot_dot = Circle(
                radius=0.08 * sc,
                color=WHITE_SOFT,
                fill_color=WHITE_SOFT,
                fill_opacity=0.85 * crisp_op,
                stroke_width=0.0,
            ).move_to(pivot)
            grp.add(arm, weight, pivot_dot)

        return grp

    return always_redraw(_build)


# =============================================================================
# REUSABLE BUILDING BLOCK 5: PCB POLYLINE PATH HELPER
# =============================================================================
class PolylinePath:
    """Arc-length parameterized polyline for PCB pulse & dot-stream motion."""

    def __init__(self, vertices: list[np.ndarray]):
        self.verts = [np.array(v, dtype=float) for v in vertices]
        self.seg_lens = [
            float(np.linalg.norm(self.verts[i + 1] - self.verts[i]))
            for i in range(len(self.verts) - 1)
        ]
        self.cum_lens = [0.0]
        for L in self.seg_lens:
            self.cum_lens.append(self.cum_lens[-1] + L)
        self.total_length = self.cum_lens[-1]

    def point_at_distance(self, d: float) -> np.ndarray:
        if d <= 0.0:
            return self.verts[0].copy()
        if d >= self.total_length:
            return self.verts[-1].copy()
        for i, L in enumerate(self.seg_lens):
            if d <= self.cum_lens[i + 1] or i == len(self.seg_lens) - 1:
                local = (d - self.cum_lens[i]) / max(L, 1e-9)
                return self.verts[i] * (1.0 - local) + self.verts[i + 1] * local
        return self.verts[-1].copy()

    def build_vmobject(self, color=CYAN, stroke_width=2.6, stroke_opacity=0.35) -> VMobject:
        vm = VMobject()
        vm.set_points_as_corners(self.verts)
        vm.set_stroke(color=color, width=stroke_width, opacity=stroke_opacity)
        vm.set_fill(opacity=0.0)
        return vm


# =============================================================================
# MAIN SCENE
# =============================================================================
class PiezoelectricTick(Scene):
    def construct(self):
        self.rng = np.random.default_rng(RANDOM_SEED)

        # Resolve re-timable keyframes into absolute segment times
        self.freq_kf = resolve_keyframes(FORK_FREQ_KEYFRAMES)
        self.counter_kf = resolve_keyframes(COUNTER_KEYFRAMES)

        # Calibrated font sizes (consistent world-unit heights)
        self.fs_label = calibrated_font_size(LABEL_HEIGHT)
        self.fs_caption = calibrated_font_size(CAPTION_HEIGHT)
        self.fs_counter = calibrated_font_size(COUNTER_HEIGHT)

        # Subtle background drafting grid
        self.grid = build_background_grid()
        self.add(self.grid)

        # ---------------------------------------------------------------------
        # MASTER CLOCK: single invisible Mobject integrating t_seg and phase
        # ---------------------------------------------------------------------
        self.t_seg = ValueTracker(0.0)
        self.phase = ValueTracker(0.0)
        self.master_clock = Mobject()
        self.master_clock.set_opacity(0.0)
        self.master_clock.add_updater(self._master_clock_update)
        self.add(self.master_clock)

        # Global reusable pulse-ring pool (kept on top layer)
        self.ring_pool = PulseRingPool(pool_size=14)
        self.ring_pool.add_updater(lambda m: m.update_rings(self.t_seg.get_value()))
        self.ring_pool.set_z_index(20)
        self.add(self.ring_pool)

        # Shared persistent state across beats
        self._init_metronome()

        # Run the 5 synced beats
        self.beat_1()
        self.beat_2()
        self.beat_3()
        self.beat_4()
        self.beat_5()

    # -------------------------------------------------------------------------
    # TIMING HELPERS
    # -------------------------------------------------------------------------
    def now(self) -> float:
        """Elapsed scene time compatible across Manim CE versions."""
        if hasattr(self, "renderer") and hasattr(self.renderer, "time"):
            return float(self.renderer.time)
        if hasattr(self, "time"):
            return float(self.time)
        return float(self.t_seg.get_value())

    def wait_until(self, t_abs: float):
        """Wait until segment-absolute time t_abs; warn on overrun."""
        rem = t_abs - self.now()
        if rem > 1e-4:
            self.wait(rem)
        elif rem < -0.025:
            print(
                f"[WARN] Timing overrun: target={t_abs:.3f}s, "
                f"actual={self.now():.3f}s (delta={rem:+.3f}s)"
            )

    def play_until(self, t_abs: float, *anims, **kwargs):
        """Play animations ending cleanly at t_abs (absorbs sub-frame rounding)."""
        dt_frame = 1.0 / max(config.frame_rate, 1)
        rt = max(dt_frame, t_abs - self.now())
        kwargs["run_time"] = rt
        self.play(*anims, **kwargs)

    def _master_clock_update(self, _mob, dt: float):
        if dt <= 0.0:
            return
        t_old = self.t_seg.get_value()
        t_new = t_old + dt
        self.t_seg.set_value(t_new)
        f_mid = eval_piecewise_smoothstep(self.freq_kf, 0.5 * (t_old + t_new))
        if f_mid > 0.0:
            self.phase.increment_value(TAU * f_mid * dt)

    def make_label(self, text_str: str, color=WHITE_SOFT) -> Text:
        return Text(
            text_str,
            font=MONO_FONT,
            font_size=self.fs_label,
            color=color,
            weight=BOLD,
        )

    # -------------------------------------------------------------------------
    # PERSISTENT METRONOME SETUP
    # -------------------------------------------------------------------------
    def _init_metronome(self):
        self.met_slaved = False
        self._intro_tick_fired = False
        self._met_last_cycle = 0

        if INTRO_METRONOME:
            self.met_x = ValueTracker(0.0)
            self.met_y = ValueTracker(0.9)
            self.met_scale = ValueTracker(1.0)
            self.met_op = ValueTracker(1.0)
        else:
            self.met_x = ValueTracker(MET_PARK_POS[0])
            self.met_y = ValueTracker(MET_PARK_POS[1])
            self.met_scale = ValueTracker(MET_PARK_SCALE)
            self.met_op = ValueTracker(0.0)

        self.met_blur = ValueTracker(0.0)

        t_handoff_move = beat_t("beat_1", 0.5 / 6.0)
        t_handoff_end = beat_t("beat_1", 1.2 / 6.0)
        t_b5_ticks_start = beat_t("beat_5", 0.0)
        t_b5_blur_start = beat_t("beat_5", 1.8 / 5.0)

        def _met_angle() -> float:
            t = self.t_seg.get_value()
            if self.met_slaved:
                # Subtle periodic ring during Beat 3-4 while slaved (Beat 5 rings synced to chip)
                cyc = int(self.phase.get_value() / TAU)
                if cyc > self._met_last_cycle:
                    self._met_last_cycle = cyc
                    if t < t_b5_ticks_start:
                        self.ring_pool.trigger(
                            center=np.array([self.met_x.get_value(), self.met_y.get_value(), 0.0]),
                            t_now=t,
                            color=AMBER,
                            r_start=0.25,
                            r_end=0.85,
                            duration=0.38,
                            base_width=1.8,
                            max_opacity=0.40,
                        )
                return MET_ANGLE * math.sin(self.phase.get_value())

            if not INTRO_METRONOME or t >= t_handoff_end:
                return 0.0

            # Mid-swing at t=0, ticking at 1 Hz, then easing to vertical by 1.2s
            theta = TAU * MET_INTRO_FREQ * t + 0.35 * PI
            ease_down = 1.0 - smoothstep(t_handoff_move, t_handoff_end, t)
            # Fire intro tick ring near the first swing peak (~0.10-0.25s)
            if not self._intro_tick_fired and t >= 0.08:
                self._intro_tick_fired = True
                self.ring_pool.trigger(
                    center=np.array([self.met_x.get_value(), self.met_y.get_value(), 0.0]),
                    t_now=t,
                    color=AMBER,
                    r_start=0.55,
                    r_end=2.35,
                    duration=0.60,
                    base_width=3.2,
                    max_opacity=0.80,
                )
            return MET_ANGLE * math.sin(theta) * ease_down

        self.metronome = build_metronome_mobject(
            self.met_x,
            self.met_y,
            self.met_scale,
            self.met_op,
            self.met_blur,
            _met_angle,
        )
        self.metronome.set_z_index(12)
        self.add(self.metronome)

    # =========================================================================
    # BEAT 1 (0.0 - 6.0s): Squeeze creates a spark
    # =========================================================================
    def beat_1(self):
        self.next_section("beat_1")
        b = "beat_1"

        # Intra-beat timestamps derived from BEAT_DURATIONS["beat_1"]
        t_hand_move = beat_t(b, 0.5 / 6.0)
        t_block_in = beat_t(b, 0.6 / 6.0)
        t_hand_end = beat_t(b, 1.2 / 6.0)
        t_setup_done = beat_t(b, 2.0 / 6.0)
        t_sq_end = beat_t(b, 3.6 / 6.0)
        t_lbl_spark = beat_t(b, 4.2 / 6.0)
        t_spark_on = beat_t(b, 4.3 / 6.0)
        t_spark_off = beat_t(b, 4.65 / 6.0)
        t_rel_start = beat_t(b, 4.8 / 6.0)
        t_rel_end = beat_t(b, 5.65 / 6.0)
        t_end = BEAT_ENDS[b]

        # Build 7x8 crystal block centered at (-0.4, 0.8)
        block_center = np.array([-0.4, 0.8, 0.0])
        self.squeeze_tr = ValueTracker(0.0)
        self.voltage_zero = ValueTracker(0.0)
        self.block_lattice = build_lattice(
            cols=7,
            rows=8,
            spacing=0.50,
            center=block_center,
        )
        self.block_updater = attach_lattice_updater(
            self.block_lattice,
            self.squeeze_tr,
            self.voltage_zero,
            enable_bend=False,
        )

        # Metal plates above & below block + spark-gap wires on right
        plate_w = 4.2
        plate_h = 0.17
        plate_cx = block_center[0]
        plate_x_right = plate_cx + plate_w * 0.5  # 1.7
        wire_x = 3.40
        gap_half = 0.25  # 0.50 unit spark gap
        gap_y = block_center[1]
        base_half_h = 0.5 * self.block_lattice["height"] + 0.34

        top_plate = Rectangle(
            width=plate_w,
            height=plate_h,
            color=WHITE_SOFT,
            fill_color=WHITE_SOFT,
            fill_opacity=0.85,
            stroke_width=1.2,
        )
        bot_plate = top_plate.copy()

        top_term = Circle(
            radius=0.075, color=WHITE_SOFT, fill_color=WHITE_SOFT, fill_opacity=0.95, stroke_width=0.0
        ).move_to([wire_x, gap_y + gap_half, 0.0])
        bot_term = Circle(
            radius=0.075, color=WHITE_SOFT, fill_color=WHITE_SOFT, fill_opacity=0.95, stroke_width=0.0
        ).move_to([wire_x, gap_y - gap_half, 0.0])

        top_wire = VMobject(color=WHITE_SOFT, stroke_width=2.6, stroke_opacity=0.80)
        bot_wire = VMobject(color=WHITE_SOFT, stroke_width=2.6, stroke_opacity=0.80)

        def _plate_y(sign: float) -> float:
            s = self.squeeze_tr.get_value()
            return block_center[1] + sign * base_half_h * (1.0 - SQUEEZE_Y_FRAC * s)

        def _update_plates_wires(_mob):
            yt = _plate_y(+1.0)
            yb = _plate_y(-1.0)
            top_plate.move_to([plate_cx, yt, 0.0])
            bot_plate.move_to([plate_cx, yb, 0.0])
            top_wire.set_points_as_corners([
                [plate_x_right, yt, 0.0],
                [wire_x, yt, 0.0],
                [wire_x, gap_y + gap_half, 0.0],
            ])
            bot_wire.set_points_as_corners([
                [plate_x_right, yb, 0.0],
                [wire_x, yb, 0.0],
                [wire_x, gap_y - gap_half, 0.0],
            ])

        plates_wires = VGroup(top_plate, bot_plate, top_wire, bot_wire, top_term, bot_term)
        plates_wires.add_updater(_update_plates_wires)
        _update_plates_wires(plates_wires)

        # 0.0 - 0.5s: intro metronome ticks at center
        self.wait_until(t_hand_move)

        # 0.5 - 2.0s: metronome parks top-left (0.5-1.2) while block + plates fade in (0.6-2.0)
        if INTRO_METRONOME:
            self.play_until(
                t_hand_end,
                self.met_x.animate.set_value(MET_PARK_POS[0]),
                self.met_y.animate.set_value(MET_PARK_POS[1]),
                self.met_scale.animate.set_value(MET_PARK_SCALE),
                self.met_op.animate.set_value(MET_PARK_DIM_OP),
                FadeIn(self.block_lattice["group"], run_time=(t_hand_end - t_block_in)),
                rate_func=rate_functions.smooth,
            )
            self.play_until(
                t_setup_done,
                FadeIn(plates_wires),
                rate_func=rate_functions.smooth,
            )
        else:
            self.wait_until(t_block_in)
            self.play_until(
                t_setup_done,
                FadeIn(self.block_lattice["group"]),
                FadeIn(plates_wires),
                rate_func=rate_functions.smooth,
            )

        # 2.0 - 3.6s: SQUEEZE — downward press arrows + label + lattice squeeze
        sq_label = self.make_label("SQUEEZE", color=WHITE_SOFT)
        sq_label.move_to([plate_cx, _plate_y(+1.0) + 1.15, 0.0])

        press_arrows = VGroup()
        for ax in [-1.5, -0.4, 0.7]:
            arr_top = build_primitive_arrow(
                [ax, _plate_y(+1.0) + 0.75, 0.0],
                [ax, _plate_y(+1.0) + 0.22, 0.0],
                color=AMBER,
                stroke_width=2.8,
                head_len=0.16,
                head_width=0.14,
            )
            arr_bot = build_primitive_arrow(
                [ax, _plate_y(-1.0) - 0.75, 0.0],
                [ax, _plate_y(-1.0) - 0.22, 0.0],
                color=AMBER,
                stroke_width=2.8,
                head_len=0.16,
                head_width=0.14,
            )
            press_arrows.add(arr_top, arr_bot)

        def _update_arrows(mob):
            yt = _plate_y(+1.0)
            yb = _plate_y(-1.0)
            xs = [-1.5, -0.4, 0.7]
            for i, ax in enumerate(xs):
                mob[2 * i].move_to([ax, yt + 0.46, 0.0])
                mob[2 * i + 1].move_to([ax, yb - 0.46, 0.0])

        press_arrows.add_updater(_update_arrows)

        self.play_until(
            t_sq_end,
            self.squeeze_tr.animate.set_value(1.0),
            FadeIn(sq_label),
            FadeIn(press_arrows),
            rate_func=rate_functions.smooth,
        )

        # 3.6 - 4.8s: CHARGE + SPARK
        n_charges = 12
        charge_prog = ValueTracker(0.0)
        charge_op = ValueTracker(0.0)

        pos_signs = VGroup(*[build_plus_sign(0.16, AMBER, 2.5) for _ in range(n_charges)])
        neg_signs = VGroup(*[build_minus_sign(0.16, CYAN, 2.5) for _ in range(n_charges)])
        charge_group = VGroup(pos_signs, neg_signs)

        # Evenly distributed starting x across the block
        start_xs = np.linspace(plate_cx - 1.55, plate_cx + 1.45, n_charges)

        def _pos_along_charge_path(sx: float, sign: float, u: float) -> np.ndarray:
            yt = _plate_y(sign)
            y_lat = block_center[1] + sign * (base_half_h * 0.65)
            p0 = np.array([sx, y_lat, 0.0])
            p1 = np.array([sx, yt + sign * 0.14, 0.0])
            p2 = np.array([wire_x, yt, 0.0])
            p3 = np.array([wire_x, gap_y + sign * (gap_half + 0.12), 0.0])
            path = PolylinePath([p0, p1, p2, p3])
            return path.point_at_distance(u * path.total_length)

        def _update_charges(_mob):
            p = charge_prog.get_value()
            op = charge_op.get_value()
            for i in range(n_charges):
                # Staggered motion so signs stream continuously toward the gap
                u = np.clip(p * 1.15 - (n_charges - 1 - i) * 0.045, 0.0, 0.96 - i * 0.025)
                pos_signs[i].move_to(_pos_along_charge_path(start_xs[i], +1.0, u))
                neg_signs[i].move_to(_pos_along_charge_path(start_xs[i], -1.0, u))
                pos_signs[i].set_stroke(opacity=op)
                neg_signs[i].set_stroke(opacity=op)

        charge_group.add_updater(_update_charges)
        _update_charges(charge_group)
        self.add(charge_group)

        # Lightning bolt + radiating spark rays (active 4.30 - 4.65s)
        spark_active = ValueTracker(0.0)
        spark_center = np.array([wire_x, gap_y, 0.0])
        ray_angles = np.linspace(0.0, TAU, 7, endpoint=False) + 0.2

        def _build_spark():
            val = spark_active.get_value()
            if val <= 0.01:
                return VGroup()
            # 7 jagged zigzag segments jumping the 0.50-unit gap
            n_segs = 7
            ys = np.linspace(gap_y + gap_half, gap_y - gap_half, n_segs + 1)
            xs = np.full(n_segs + 1, wire_x)
            xs[1:-1] += self.rng.uniform(-0.18, 0.18, size=n_segs - 1)
            pts = np.column_stack([xs, ys, np.zeros(n_segs + 1)])

            def _bolt_core():
                vm = VMobject()
                vm.set_points_as_corners(pts)
                vm.set_stroke(color=WHITE_SOFT, width=3.2, opacity=min(1.0, val * 1.4))
                return vm

            bolt = make_glow(_bolt_core, color=AMBER, base_width=3.6, opacity_scale=val)

            # Radiating spark lines
            rays = VGroup()
            ray_fade = val
            for ang in ray_angles:
                r0 = 0.14 + (1.0 - val) * 0.18
                r1 = r0 + 0.24 * val + self.rng.uniform(0.0, 0.12)
                d = np.array([math.cos(ang), math.sin(ang), 0.0])
                ray = Line(
                    spark_center + d * r0,
                    spark_center + d * r1,
                    color=AMBER,
                    stroke_width=2.0,
                    stroke_opacity=0.85 * ray_fade,
                )
                rays.add(ray)
            return VGroup(bolt, rays)

        spark_mob = always_redraw(_build_spark)
        spark_mob.set_z_index(15)
        self.add(spark_mob)

        # Charges stream toward gap (3.6 - 4.2s)
        self.play_until(
            t_lbl_spark,
            charge_prog.animate.set_value(0.88),
            charge_op.animate.set_value(0.95),
            rate_func=rate_functions.smooth,
        )

        # 4.2 - 4.3s: Crossfade "SQUEEZE" -> "SPARK"
        spark_label = self.make_label("SPARK", color=AMBER).move_to(sq_label.get_center())
        self.play_until(
            t_spark_on,
            FadeOut(sq_label),
            FadeIn(spark_label),
            charge_prog.animate.set_value(1.0),
            rate_func=rate_functions.smooth,
        )

        # 4.3s: Spark pop + flash ring
        spark_active.set_value(1.0)
        self.ring_pool.trigger(
            center=spark_center,
            t_now=self.t_seg.get_value(),
            color=AMBER,
            r_start=0.10,
            r_end=1.35,
            duration=0.42,
            base_width=3.4,
            max_opacity=0.95,
        )
        # Hold jagged lightning for 0.35s, decaying smoothly on the tail
        self.play_until(
            t_spark_off,
            spark_active.animate.set_value(0.0),
            rate_func=lambda u: max(0.0, (u - 0.55) / 0.45),
        )
        self.wait_until(t_rel_start)

        # 4.8 - 6.0s: RELEASE & calm hold
        self.play_until(
            t_rel_end,
            self.squeeze_tr.animate.set_value(0.0),
            charge_op.animate.set_value(0.0),
            FadeOut(press_arrows),
            FadeOut(spark_label),
            rate_func=rate_functions.smooth,
        )

        # Clean up beat-1-only helpers while keeping block + plates for Beat 2 handoff
        self.remove(charge_group, spark_mob, press_arrows)
        self.plates_wires_b1 = plates_wires
        self.plates_wires_b1_updater = _update_plates_wires

        self.wait_until(t_end)
        print(f"[beat_1] elapsed={self.now():.3f}s (target={t_end:.3f}s)")

    # =========================================================================
    # BEAT 2 (6.0 - 11.5s): Voltage makes it bend
    # =========================================================================
    def beat_2(self):
        self.next_section("beat_2")
        b = "beat_2"

        t_morph_end = beat_t(b, 1.0 / 5.5)   # 7.0s
        t_setup_end = beat_t(b, 1.8 / 5.5)   # 7.8s
        t_bend_lbl = beat_t(b, 2.0 / 5.5)    # 8.0s
        t_bend_r = beat_t(b, 2.8 / 5.5)      # 8.8s
        t_bend_l = beat_t(b, 3.8 / 5.5)      # 9.8s
        t_osc_mid = beat_t(b, 4.2 / 5.5)     # 10.2s
        t_osc_end = beat_t(b, 4.6 / 5.5)     # 10.6s
        t_end = BEAT_ENDS[b]                 # 11.5s

        # Remove Beat 1 updaters BEFORE morphing/fading
        self.block_lattice["group"].remove_updater(self.block_updater)
        self.plates_wires_b1.remove_updater(self.plates_wires_b1_updater)

        # Build tall 4x13 BEAM lattice clamped under anchor at y = 5.0
        anchor_y = 5.0
        beam_spacing = 0.43
        beam_rows = 13
        beam_cols = 4
        beam_center_y = anchor_y - 0.22 - 0.5 * (beam_rows - 1) * beam_spacing
        self.beam_lattice = build_lattice(
            cols=beam_cols,
            rows=beam_rows,
            spacing=beam_spacing,
            center=np.array([0.0, beam_center_y, 0.0]),
        )
        self.beam_y_clamp = anchor_y
        self.beam_h = anchor_y - self.beam_lattice["y_bot"]

        # Hatched anchor bar at y = 5.0
        anchor_bar = VGroup()
        anchor_line = Line([-1.35, anchor_y, 0.0], [1.35, anchor_y, 0.0], color=WHITE_SOFT, stroke_width=3.5)
        anchor_bar.add(anchor_line)
        for hx in np.linspace(-1.25, 1.15, 11):
            anchor_bar.add(
                Line(
                    [hx, anchor_y, 0.0],
                    [hx + 0.18, anchor_y + 0.24, 0.0],
                    color=WHITE_SOFT,
                    stroke_width=1.5,
                    stroke_opacity=0.60,
                )
            )
        self.anchor_bar = anchor_bar

        # Index-lerp atoms from Block (28+, 28-) to Beam (26+, 26-)
        block_pos_idx = [i for i, q in enumerate(self.block_lattice["charges"]) if q > 0]
        block_neg_idx = [i for i, q in enumerate(self.block_lattice["charges"]) if q < 0]
        beam_pos_idx = [i for i, q in enumerate(self.beam_lattice["charges"]) if q > 0]
        beam_neg_idx = [i for i, q in enumerate(self.beam_lattice["charges"]) if q < 0]

        morph_anims = [
            FadeOut(self.plates_wires_b1),
            FadeOut(self.block_lattice["bonds"]),
            FadeIn(anchor_bar),
        ]
        # Move matched positive & negative ions cleanly to beam positions
        for b_i, t_i in zip(block_pos_idx[: len(beam_pos_idx)], beam_pos_idx):
            morph_anims.append(
                self.block_lattice["atoms"][b_i].animate.move_to(
                    self.beam_lattice["base_positions"][t_i]
                )
            )
        for b_i, t_i in zip(block_neg_idx[: len(beam_neg_idx)], beam_neg_idx):
            morph_anims.append(
                self.block_lattice["atoms"][b_i].animate.move_to(
                    self.beam_lattice["base_positions"][t_i]
                )
            )
        # Fade out the 4 extra atoms (56 - 52 = 4)
        for extra_i in block_pos_idx[len(beam_pos_idx) :] + block_neg_idx[len(beam_neg_idx) :]:
            morph_anims.append(FadeOut(self.block_lattice["atoms"][extra_i]))

        # Bendable electrode plates along left and right beam faces
        self.voltage_tr = ValueTracker(0.0)
        self.polarity_tr = ValueTracker(1.0)    # +1: left +, right - ; -1: flipped
        self.efield_op_tr = ValueTracker(0.0)
        self.elec_op_tr = ValueTracker(0.0)
        self.wire_op_tr = ValueTracker(0.0)

        elec_half_w = 0.5 * self.beam_lattice["width"] + 0.34
        elec_y_top = anchor_y - 0.12
        elec_y_bot = self.beam_lattice["y_bot"] - 0.18
        elec_ys = np.linspace(elec_y_top, elec_y_bot, 22)
        bat_y = -3.20

        def _build_electrodes_and_field():
            v = self.voltage_tr.get_value()
            pol = self.polarity_tr.get_value()
            e_op = self.elec_op_tr.get_value()
            w_op = self.wire_op_tr.get_value()
            f_op = self.efield_op_tr.get_value()
            grp = VGroup()

            # Curved electrode plates following cantilever_dx
            if e_op > 1e-3:
                for side in (-1.0, +1.0):
                    pts = np.array([
                        [
                            side * elec_half_w + cantilever_dx(y, self.beam_y_clamp, self.beam_h, v),
                            y,
                            0.0,
                        ]
                        for y in elec_ys
                    ])
                    plate = VMobject()
                    plate.set_points_as_corners(pts)
                    plate.set_stroke(color=WHITE_SOFT, width=5.5, opacity=0.85 * e_op)
                    grp.add(plate)

                    # Electrode +/- signs when voltage/wiring is active
                    if w_op > 1e-3:
                        is_pos = (side < 0 and pol > 0) or (side > 0 and pol < 0)
                        for sy in np.linspace(elec_y_top - 0.7, elec_y_bot + 0.7, 4):
                            sx = (
                                side * (elec_half_w + 0.26)
                                + cantilever_dx(sy, self.beam_y_clamp, self.beam_h, v)
                            )
                            sgn = build_plus_sign(0.16, AMBER, 2.5) if is_pos else build_minus_sign(0.16, CYAN, 2.5)
                            sgn.move_to([sx, sy, 0.0]).set_stroke(opacity=0.90 * w_op)
                            grp.add(sgn)

            # E-field arrows bending with the beam
            if f_op > 1e-3:
                arr_ys = np.linspace(elec_y_top - 0.65, elec_y_bot + 0.65, 5)
                dir_sign = 1.0 if pol >= 0 else -1.0
                for ay in arr_ys:
                    bend = cantilever_dx(ay, self.beam_y_clamp, self.beam_h, v)
                    x_start = bend - dir_sign * (elec_half_w - 0.30)
                    x_end = bend + dir_sign * (elec_half_w - 0.30)
                    arr = build_primitive_arrow(
                        [x_start, ay, 0.0],
                        [x_end, ay, 0.0],
                        color=CYAN,
                        stroke_width=2.0,
                        head_len=0.14,
                        head_width=0.11,
                    )
                    arr.set_opacity(0.65 * f_op)
                    grp.add(arr)

            # Battery symbol at (0, -3.2) + wires bending with bottom electrode tips
            if w_op > 1e-3:
                dx_bot = cantilever_dx(elec_y_bot, self.beam_y_clamp, self.beam_h, v)
                l_tip = np.array([-elec_half_w + dx_bot, elec_y_bot, 0.0])
                r_tip = np.array([elec_half_w + dx_bot, elec_y_bot, 0.0])

                # Battery plates: long thin = +, short thick = -
                bat_gap = 0.24
                if pol >= 0:
                    l_h, l_w, l_c = 0.56, 2.6, AMBER
                    r_h, r_w, r_c = 0.28, 5.0, CYAN
                else:
                    l_h, l_w, l_c = 0.28, 5.0, CYAN
                    r_h, r_w, r_c = 0.56, 2.6, AMBER

                bat_l = Line([-bat_gap, bat_y - l_h * 0.5, 0], [-bat_gap, bat_y + l_h * 0.5, 0], color=l_c, stroke_width=l_w, stroke_opacity=0.95 * w_op)
                bat_r = Line([bat_gap, bat_y - r_h * 0.5, 0], [bat_gap, bat_y + r_h * 0.5, 0], color=r_c, stroke_width=r_w, stroke_opacity=0.95 * w_op)

                # Wires from battery out and up to moving electrode bottoms
                w_left = VMobject(color=WHITE_SOFT, stroke_width=2.4, stroke_opacity=0.72 * w_op)
                w_left.set_points_as_corners([
                    [-bat_gap, bat_y, 0.0],
                    [-2.25, bat_y, 0.0],
                    [-2.25, elec_y_bot - 0.45, 0.0],
                    [l_tip[0], elec_y_bot - 0.45, 0.0],
                    l_tip,
                ])
                w_right = VMobject(color=WHITE_SOFT, stroke_width=2.4, stroke_opacity=0.72 * w_op)
                w_right.set_points_as_corners([
                    [bat_gap, bat_y, 0.0],
                    [2.25, bat_y, 0.0],
                    [2.25, elec_y_bot - 0.45, 0.0],
                    [r_tip[0], elec_y_bot - 0.45, 0.0],
                    r_tip,
                ])
                # Battery +/- indicators
                s_l = build_plus_sign(0.16, AMBER, 2.4) if pol >= 0 else build_minus_sign(0.16, CYAN, 2.4)
                s_r = build_minus_sign(0.16, CYAN, 2.4) if pol >= 0 else build_plus_sign(0.16, AMBER, 2.4)
                s_l.move_to([-0.55, bat_y + 0.36, 0.0]).set_stroke(opacity=0.90 * w_op)
                s_r.move_to([0.55, bat_y + 0.36, 0.0]).set_stroke(opacity=0.90 * w_op)

                grp.add(w_left, w_right, bat_l, bat_r, s_l, s_r)

            return grp

        self.elec_rig = always_redraw(_build_electrodes_and_field)
        self.add(self.elec_rig)

        # 6.0 - 7.0s: Morph Block -> Beam & bring in electrodes
        self.play_until(
            t_morph_end,
            *morph_anims,
            self.elec_op_tr.animate.set_value(1.0),
            rate_func=rate_functions.smooth,
        )

        # Seamless pixel-identical swap from morphed block atoms to live beam lattice
        self.remove(self.block_lattice["group"], self.plates_wires_b1)
        self.beam_updater = attach_lattice_updater(
            self.beam_lattice,
            self.squeeze_tr,
            self.voltage_tr,
            enable_bend=True,
            y_clamp=self.beam_y_clamp,
            beam_height=self.beam_h,
        )
        self.beam_lattice["bonds"].set_opacity(0.0)
        self.add(self.beam_lattice["group"])

        # 7.0 - 7.8s: Battery, wires, E-field arrows, beam bonds, and "VOLTAGE" label
        volt_label = self.make_label("VOLTAGE", color=WHITE_SOFT).move_to([0.0, -4.25, 0.0])
        self.play_until(
            t_setup_end,
            self.beam_lattice["bonds"].animate.set_stroke(opacity=0.25),
            self.wire_op_tr.animate.set_value(1.0),
            self.efield_op_tr.animate.set_value(1.0),
            FadeIn(volt_label),
            rate_func=rate_functions.smooth,
        )

        # 7.8 - 8.8s: v goes 0 -> +1 (beam bends right); label crossfades to "BEND" at 8.0
        bend_label = self.make_label("BEND", color=CYAN).move_to(volt_label.get_center())
        self.play_until(
            t_bend_lbl,
            self.voltage_tr.animate.set_value(0.22),
            rate_func=rate_functions.smooth,
        )
        self.play_until(
            t_bend_r,
            self.voltage_tr.animate.set_value(1.0),
            FadeOut(volt_label, run_time=0.28),
            FadeIn(bend_label, run_time=0.28),
            rate_func=rate_functions.smooth,
        )

        # 8.8 - 9.8s: Polarity flips; v goes +1 -> -1 with slight overshoot
        self.polarity_tr.set_value(-1.0)

        def _overshoot_rate(u: float) -> float:
            # Smooth transition peaking at ~1.06 around u=0.80, settling at 1.0
            base = rate_functions.smooth(u)
            bump = 0.07 * math.sin(PI * min(1.0, max(0.0, (u - 0.35) / 0.65))) * (1.0 - u) * 2.5
            return base + bump

        self.play_until(
            t_bend_l,
            self.voltage_tr.animate.set_value(-1.0),
            rate_func=_overshoot_rate,
        )

        # 9.8 - 10.6s: Faster back-and-forth cycle (-1 -> +1 -> -1)
        self.polarity_tr.set_value(1.0)
        self.play_until(
            t_osc_mid,
            self.voltage_tr.animate.set_value(1.0),
            rate_func=rate_functions.ease_in_out_sine,
        )
        self.polarity_tr.set_value(-1.0)
        self.play_until(
            t_osc_end,
            self.voltage_tr.animate.set_value(-1.0),
            rate_func=rate_functions.ease_in_out_sine,
        )

        # 10.6 - 11.5s: Voltage cut; damped sine ring-down (~3 swings) to straight
        ring_dur = t_end - self.now()
        ring_prog = ValueTracker(0.0)

        def _damped_ring(_mob):
            u = ring_prog.get_value()
            taper = 1.0 - smoothstep(0.84, 1.0, u)
            # 2.5 full cycles = ~3 visible swings, decaying cleanly to 0
            val = -1.0 * math.exp(-3.6 * u) * math.cos(TAU * 2.5 * u) * taper
            self.voltage_tr.set_value(val)

        ring_driver = Mobject().set_opacity(0.0)
        ring_driver.add_updater(_damped_ring)
        self.add(ring_driver)

        self.play_until(
            t_end,
            ring_prog.animate.set_value(1.0),
            self.wire_op_tr.animate.set_value(0.20),
            self.efield_op_tr.animate.set_value(0.0),
            FadeOut(bend_label, run_time=min(0.45, ring_dur)),
            rate_func=rate_functions.linear,
        )

        ring_driver.remove_updater(_damped_ring)
        self.remove(ring_driver)
        self.voltage_tr.set_value(0.0)

        self.wait_until(t_end)
        print(f"[beat_2] elapsed={self.now():.3f}s (target={t_end:.3f}s)")

    # =========================================================================
    # BEAT 3 (11.5 - 17.0s): Cut a tuning fork, and it rings
    # =========================================================================
    def beat_3(self):
        self.next_section("beat_3")
        b = "beat_3"

        t_laser_start = beat_t(b, 0.6 / 5.5)   # 12.1s
        t_fork_reveal = beat_t(b, 1.7 / 5.5)   # 13.2s
        t_strike = beat_t(b, 2.0 / 5.5)        # 13.5s
        t_ring_settle = beat_t(b, 2.5 / 5.5)   # 14.0s
        t_wave_in = beat_t(b, 3.0 / 5.5)       # 14.5s
        t_lbl_in = beat_t(b, 3.1 / 5.5)        # 14.6s
        t_lbl_done = beat_t(b, 3.6 / 5.5)      # 15.1s
        t_end = BEAT_ENDS[b]                   # 17.0s

        self.t_strike = t_strike

        # 11.5 - 12.1s: Fade out battery/wires/anchor; dim beam lattice to ~25% slab
        self.beam_lattice["group"].remove_updater(self.beam_updater)

        prep_anims = [
            self.wire_op_tr.animate.set_value(0.0),
            self.elec_op_tr.animate.set_value(0.0),
            FadeOut(self.anchor_bar),
            self.beam_lattice["atoms"].animate.set_opacity(0.24),
            self.beam_lattice["bonds"].animate.set_stroke(opacity=0.08),
        ]
        if not INTRO_METRONOME:
            prep_anims.append(self.met_op.animate.set_value(MET_PARK_DIM_OP))

        self.play_until(t_laser_start, *prep_anims, rate_func=rate_functions.smooth)
        self.remove(self.elec_rig, self.anchor_bar)

        # 12.1 - 13.5s: LASER CUT tracing the fork outline at screen center (y in [-0.2, 4.1])
        self.fork_scale = ValueTracker(1.0)
        self.fork_stem_y = ValueTracker(-0.2)
        self.fork_op = ValueTracker(0.0)
        self.fork_blur = ValueTracker(0.0)

        full_laser_ref = VMobject()
        full_laser_ref.set_points_as_corners(
            build_fork_points(tip_x=0.0, scale=1.0, stem_bottom_pos=[0.0, -0.2, 0.0])
        )

        laser_prog = ValueTracker(0.0)
        laser_op = ValueTracker(1.0)

        def _build_laser():
            p = laser_prog.get_value()
            op = laser_op.get_value()
            if p <= 1e-3 or op <= 1e-3:
                return VGroup()

            def _partial():
                vm = VMobject()
                vm.pointwise_become_partial(full_laser_ref, 0.0, min(1.0, p))
                vm.set_stroke(color=AMBER, width=3.2, opacity=0.95 * op)
                return vm

            traced = make_glow(_partial, color=AMBER, base_width=3.2)
            tip_pt = full_laser_ref.point_from_proportion(min(1.0, p))
            head_halo = Circle(
                radius=0.18, color=AMBER, fill_color=AMBER, fill_opacity=0.35 * op, stroke_width=0.0
            ).move_to(tip_pt)
            head_core = Circle(
                radius=0.065, color=WHITE_SOFT, fill_color=WHITE_SOFT, fill_opacity=0.95 * op, stroke_width=0.0
            ).move_to(tip_pt)
            return VGroup(traced, head_halo, head_core)

        laser_mob = always_redraw(_build_laser)
        laser_mob.set_z_index(10)
        self.add(laser_mob)

        # Persistent dynamic tuning fork (oscillating + ghost trails + Beat 5 smear)
        def _build_fork():
            op = self.fork_op.get_value()
            if op <= 1e-3:
                return VGroup()
            sc = self.fork_scale.get_value()
            stem_pos = np.array([0.0, self.fork_stem_y.get_value(), 0.0])
            t = self.t_seg.get_value()
            ph = self.phase.get_value()
            env = fork_envelope(t, self.t_strike)
            blur = self.fork_blur.get_value()

            grp = VGroup()

            # Beat 5 motion-blur smear (cross-fades in via blur)
            if blur > 1e-3:
                smear_amps = np.linspace(-FORK_AMP_TIP, FORK_AMP_TIP, FORK_SMEAR_COUNT)
                for a in smear_amps:
                    sm = VMobject()
                    sm.set_points_as_corners(build_fork_points(a, sc, stem_pos))
                    sm.set_stroke(color=CYAN, width=2.2 * max(sc, 0.65), opacity=0.11 * blur * op)
                    sm.set_fill(color=CYAN, opacity=0.025 * blur * op)
                    grp.add(sm)

                def _rest_fork():
                    rf = VMobject()
                    rf.set_points_as_corners(build_fork_points(0.0, sc, stem_pos))
                    rf.set_stroke(color=CYAN, width=2.8 * max(sc, 0.65), opacity=0.62 * blur * op)
                    rf.set_fill(color=CYAN, opacity=0.10 * blur * op)
                    return rf

                grp.add(make_glow(_rest_fork, color=CYAN))

            # Oscillating fork + motion-blur ghost copies (fades out into blur)
            crisp = (1.0 - blur) * op
            if crisp > 1e-3:
                if env > 1e-3:
                    for lag, g_op in FORK_GHOST_OFFSETS:
                        g_tip = FORK_AMP_TIP * env * math.sin(ph - lag)
                        ghost = VMobject()
                        ghost.set_points_as_corners(build_fork_points(g_tip, sc, stem_pos))
                        ghost.set_stroke(color=CYAN, width=2.0 * max(sc, 0.65), opacity=g_op * crisp)
                        ghost.set_fill(opacity=0.0)
                        grp.add(ghost)

                tip_now = FORK_AMP_TIP * env * math.sin(ph)

                def _main_fork():
                    mf = VMobject()
                    mf.set_points_as_corners(build_fork_points(tip_now, sc, stem_pos))
                    mf.set_stroke(color=CYAN, width=3.0 * max(sc, 0.65), opacity=0.96 * crisp)
                    mf.set_fill(color=CYAN, opacity=0.12 * crisp)
                    return mf

                grp.add(make_glow(_main_fork, color=CYAN))

            return grp

        self.fork_mob = always_redraw(_build_fork)
        self.fork_mob.set_z_index(8)
        self.add(self.fork_mob)

        # Trace laser for first ~1.1s, then cross-fade slab into cyan fork silhouette
        self.play_until(
            t_fork_reveal,
            laser_prog.animate.set_value(0.84),
            rate_func=rate_functions.linear,
        )
        self.play_until(
            t_strike,
            laser_prog.animate.set_value(1.0),
            laser_op.animate.set_value(0.0),
            self.fork_op.animate.set_value(1.0),
            FadeOut(self.beam_lattice["group"]),
            rate_func=rate_functions.smooth,
        )
        self.remove(laser_mob, self.beam_lattice["group"])

        # 13.5 - 14.0s: STRIKE — amber ring at stem, master phase kicks, metronome wakes
        self.met_slaved = True
        self._met_last_cycle = int(self.phase.get_value() / TAU)
        self.ring_pool.trigger(
            center=np.array([0.0, 0.25, 0.0]),
            t_now=self.t_seg.get_value(),
            color=AMBER,
            r_start=0.12,
            r_end=1.25,
            duration=0.48,
            base_width=3.2,
            max_opacity=0.90,
        )
        self.play_until(
            t_ring_settle,
            self.met_op.animate.set_value(MET_PARK_WAKE_OP),
            rate_func=rate_functions.smooth,
        )

        # 14.0 - 17.0s: RING + phase-locked scrolling sine wave + "STEADY RHYTHM"
        wave_op = ValueTracker(0.0)
        wave_xs = np.linspace(-3.5, 3.5, 110)
        wave_y0 = -2.4
        wave_amp = 0.50
        wave_k = TAU / 2.2

        def _build_wave():
            op = wave_op.get_value()
            if op <= 1e-3:
                return VGroup()
            ph = self.phase.get_value()
            # sin(k*x + phase) scrolls cleanly right-to-left as phase increases
            ys = wave_y0 + wave_amp * np.sin(wave_k * wave_xs + ph)
            pts = np.column_stack([wave_xs, ys, np.zeros_like(wave_xs)])

            def _base_wave():
                vm = VMobject()
                vm.set_points_as_corners(pts)
                vm.set_stroke(color=CYAN, width=2.8, opacity=0.92 * op)
                return vm

            axis = Line(
                [-3.5, wave_y0, 0.0],
                [3.5, wave_y0, 0.0],
                color=WHITE_SOFT,
                stroke_width=1.1,
                stroke_opacity=0.22 * op,
            )
            return VGroup(axis, make_glow(_base_wave, color=CYAN))

        self.wave_mob = always_redraw(_build_wave)
        self.wave_op = wave_op
        self.add(self.wave_mob)

        self.play_until(t_wave_in, wave_op.animate.set_value(1.0), rate_func=rate_functions.smooth)
        self.wait_until(t_lbl_in)

        self.steady_label = self.make_label("STEADY RHYTHM", color=WHITE_SOFT).move_to([0.0, -3.8, 0.0])
        self.play_until(t_lbl_done, FadeIn(self.steady_label), rate_func=rate_functions.smooth)

        # Hold steady for the remainder of Beat 3 (~1.9s total, last ~1.2s+ rock-solid)
        self.wait_until(t_end)
        print(f"[beat_3] elapsed={self.now():.3f}s (target={t_end:.3f}s)")

    # =========================================================================
    # BEAT 4 (17.0 - 22.0s): Each flex sends a pulse to the processor
    # =========================================================================
    def beat_4(self):
        self.next_section("beat_4")
        b = "beat_4"

        t_fade_wave = beat_t(b, 0.45 / 5.0)    # 17.45s
        t_circuit_in = beat_t(b, 1.2 / 5.0)    # 18.2s
        t_pulse_lbl_in = beat_t(b, 1.4 / 5.0)  # 18.4s
        t_pulse_lbl_show = beat_t(b, 1.75 / 5.0)
        t_pulse_lbl_fade = beat_t(b, 2.45 / 5.0)
        t_pulse_lbl_out = beat_t(b, 2.8 / 5.0) # 19.8s
        t_end = BEAT_ENDS[b]                   # 22.0s

        # Build PCB trace (4 right-angle turns, length = 8.05 units) from stem (0, 3.4) to chip top (0, 0.35)
        pcb_verts = [
            np.array([0.0, 3.40, 0.0]),
            np.array([0.0, 2.65, 0.0]),
            np.array([2.50, 2.65, 0.0]),
            np.array([2.50, 1.15, 0.0]),
            np.array([0.0, 1.15, 0.0]),
            np.array([0.0, 0.35, 0.0]),
        ]
        self.pcb_path = PolylinePath(pcb_verts)
        self.pcb_trace_base = self.pcb_path.build_vmobject(
            color=CYAN, stroke_width=2.8, stroke_opacity=0.35
        )
        # Corner via dots
        self.pcb_vias = VGroup(*[
            Circle(
                radius=0.065,
                color=CYAN,
                fill_color=BG_COLOR,
                fill_opacity=1.0,
                stroke_width=2.0,
                stroke_opacity=0.70,
            ).move_to(v)
            for v in pcb_verts[1:-1]
        ])
        self.pcb_pad = Circle(
            radius=0.07,
            color=CYAN,
            fill_color=CYAN,
            fill_opacity=0.75,
            stroke_width=0.0,
        ).move_to(pcb_verts[-1])

        # Processor chip at (0, -0.9): 2.2 x 2.2 rounded square, 6 pins/side, 4x4 die
        chip_w = 2.2
        chip_body = RoundedRectangle(
            width=chip_w,
            height=chip_w,
            corner_radius=0.22,
            color=WHITE_SOFT,
            stroke_width=2.8,
            stroke_opacity=0.75,
            fill_color=CHIP_FILL,
            fill_opacity=0.95,
        ).move_to(CHIP_POS)

        pins = VGroup()
        pin_offsets = np.linspace(-0.78, 0.78, 6)
        pin_len = 0.24
        half = chip_w * 0.5
        for o in pin_offsets:
            # Top & bottom
            pins.add(Line(CHIP_POS + [o, half, 0], CHIP_POS + [o, half + pin_len, 0], color=WHITE_SOFT, stroke_width=2.2, stroke_opacity=0.65))
            pins.add(Line(CHIP_POS + [o, -half, 0], CHIP_POS + [o, -half - pin_len, 0], color=WHITE_SOFT, stroke_width=2.2, stroke_opacity=0.65))
            # Left & right
            pins.add(Line(CHIP_POS + [-half, o, 0], CHIP_POS + [-half - pin_len, o, 0], color=WHITE_SOFT, stroke_width=2.2, stroke_opacity=0.65))
            pins.add(Line(CHIP_POS + [half, o, 0], CHIP_POS + [half + pin_len, o, 0], color=WHITE_SOFT, stroke_width=2.2, stroke_opacity=0.65))

        die_frame = RoundedRectangle(
            width=1.42,
            height=1.42,
            corner_radius=0.10,
            color=CYAN,
            stroke_width=1.4,
            stroke_opacity=0.30,
            fill_opacity=0.0,
        ).move_to(CHIP_POS)

        die_squares = VGroup()
        die_offsets = np.linspace(-0.46, 0.46, 4)
        for dy in die_offsets:
            for dx in die_offsets:
                sq = Rectangle(
                    width=0.22,
                    height=0.22,
                    color=CYAN,
                    fill_color=CYAN,
                    fill_opacity=0.16,
                    stroke_width=1.0,
                    stroke_opacity=0.35,
                ).move_to(CHIP_POS + [dx, dy, 0.0])
                die_squares.add(sq)

        self.die_squares = die_squares
        self.die_phases = self.rng.uniform(0.0, TAU, size=len(die_squares))
        self.chip_group = VGroup(pins, chip_body, die_frame, die_squares)

        # Chip flash + steady-glow state
        self.chip_flash_time = -10.0
        self.chip_flash_strength = 0.0
        self.chip_steady_tr = ValueTracker(0.0)

        def _update_die(_mob):
            t = self.t_seg.get_value()
            steady = self.chip_steady_tr.get_value()
            dt_flash = t - self.chip_flash_time
            flash = (
                self.chip_flash_strength * math.exp(-dt_flash / 0.085)
                if 0.0 <= dt_flash < 0.75
                else 0.0
            )
            for idx, sq in enumerate(self.die_squares):
                # Subtle +/-10% shimmer when glowing steadily in Beat 5
                shimmer = 0.09 * math.sin(9.5 * t + self.die_phases[idx])
                base_op = 0.16 + 0.78 * flash * (1.0 - steady) + steady * (0.74 + shimmer)
                fill_op = float(np.clip(base_op, 0.14, 0.98))
                sq.set_fill(opacity=fill_op)
                sq.set_stroke(opacity=min(1.0, fill_op + 0.15))

        self.die_squares.add_updater(_update_die)

        # Live counter + caption ("TICKS / SEC")
        self.counter_op = ValueTracker(0.0)
        self.t_hold_flicker = beat_t("beat_5", 3.4 / 5.0)  # 25.4s
        self._last_counter_t = -1.0
        self._last_flicker_mult = 1.0

        self.counter_text = Text(
            "2", font=MONO_FONT, font_size=self.fs_counter, color=WHITE_SOFT, weight=BOLD
        ).move_to(COUNTER_POS)
        self.counter_text.set_opacity(0.0)

        def _update_counter(mob, dt):
            op = self.counter_op.get_value()
            if op <= 1e-3:
                mob.set_opacity(0.0)
                return
            t = self.t_seg.get_value()
            log_val = eval_piecewise_smoothstep(self.counter_kf, t)
            val = 10.0 ** log_val
            if t >= self.t_hold_flicker:
                if dt > 0.0 and abs(t - self._last_counter_t) > 1e-5:
                    self._last_counter_t = t
                    noise = float(self.rng.uniform(-1.0, 1.0))
                    self._last_flicker_mult = 1.0 + COUNTER_FLICKER_AMP * noise
                val *= self._last_flicker_mult

            txt_str = format_counter(val)
            new_txt = Text(
                txt_str,
                font=MONO_FONT,
                font_size=self.fs_counter,
                color=WHITE_SOFT,
                weight=BOLD,
            )
            new_txt.set_opacity(op)
            new_txt.move_to(COUNTER_POS)
            mob.become(new_txt)

        self.counter_text.add_updater(_update_counter)
        self.counter_caption = Text(
            "TICKS / SEC",
            font=MONO_FONT,
            font_size=self.fs_caption,
            color=WHITE_SOFT,
            weight=BOLD,
        ).move_to(CAPTION_POS)
        self.counter_caption.set_opacity(0.70)

        # 17.0 - 17.45s: Wave & label fade; fork starts gliding/scaling to top center
        self.play_until(
            t_fade_wave,
            self.wave_op.animate.set_value(0.0),
            FadeOut(self.steady_label),
            self.fork_scale.animate.set_value(0.50),
            self.fork_stem_y.animate.set_value(3.40),
            rate_func=rate_functions.smooth,
        )
        self.remove(self.wave_mob, self.steady_label)

        # 17.45 - 18.2s: PCB trace draws down to chip; chip + counter fade in
        self.add(self.counter_text)
        self.play_until(
            t_circuit_in,
            Create(self.pcb_trace_base),
            FadeIn(self.pcb_vias),
            FadeIn(self.pcb_pad),
            FadeIn(self.chip_group),
            self.counter_op.animate.set_value(1.0),
            FadeIn(self.counter_caption),
            rate_func=rate_functions.smooth,
        )

        # ---------------------------------------------------------------------
        # DISCRETE PULSE POOL (max 40 reusable pulses) — phase-locked spawner
        # ---------------------------------------------------------------------
        self.pulse_spawning_enabled = True
        self.pulse_pool_op = ValueTracker(1.0)
        self._pulse_phase_origin = self.phase.get_value()
        self._pulse_last_cycle = -1  # ensures pulse #0 launches immediately at 18.2s

        self._pulse_slots = []
        self.pulse_group = VGroup()
        for _ in range(PULSE_POOL_SIZE):
            halo_outer = Circle(radius=0.22, color=CYAN, fill_color=CYAN, fill_opacity=0.0, stroke_width=0.0)
            halo_mid = Circle(radius=0.13, color=CYAN, fill_color=CYAN, fill_opacity=0.0, stroke_width=0.0)
            core = Circle(radius=0.065, color=WHITE_SOFT, fill_color=WHITE_SOFT, fill_opacity=0.0, stroke_width=0.0)
            # Short glowing tail along active trace segment
            tail = Line(ORIGIN, ORIGIN, color=CYAN, stroke_width=4.0, stroke_opacity=0.0)
            p_mob = VGroup(tail, halo_outer, halo_mid, core)
            self.pulse_group.add(p_mob)
            self._pulse_slots.append({"mob": p_mob, "active": False, "dist": 0.0})

        self._pulse_cursor = 0
        self.t_b5_start = beat_t("beat_5", 0.0)           # 22.0s
        self.t_b5_ticks_end = beat_t("beat_5", 1.4 / 5.0) # 23.4s

        def _update_pulses(_mob, dt):
            if dt <= 0.0:
                return
            t = self.t_seg.get_value()
            g_op = self.pulse_pool_op.get_value()

            # Spawn one pulse per full cycle of master phase
            if self.pulse_spawning_enabled:
                cyc = int((self.phase.get_value() - self._pulse_phase_origin) / TAU)
                if cyc > self._pulse_last_cycle:
                    self._pulse_last_cycle = cyc
                    slot = self._pulse_slots[self._pulse_cursor]
                    self._pulse_cursor = (self._pulse_cursor + 1) % PULSE_POOL_SIZE
                    slot["active"] = True
                    slot["dist"] = 0.0

            # Advance active pulses along PCB polyline
            for slot in self._pulse_slots:
                pm = slot["mob"]
                if not slot["active"]:
                    continue
                slot["dist"] += PULSE_SPEED * dt
                if slot["dist"] >= self.pcb_path.total_length:
                    slot["active"] = False
                    pm[0].set_stroke(opacity=0.0)
                    pm[1].set_fill(opacity=0.0)
                    pm[2].set_fill(opacity=0.0)
                    pm[3].set_fill(opacity=0.0)

                    # Trigger chip arrival flash & ring (emphasized during Beat 5 ticks)
                    if g_op > 0.20:
                        in_b5_ticks = self.t_b5_start <= t <= self.t_b5_ticks_end + 0.15
                        self.chip_flash_time = t
                        self.chip_flash_strength = 1.0 if in_b5_ticks else 0.72
                        self.ring_pool.trigger(
                            center=CHIP_POS,
                            t_now=t,
                            color=CYAN,
                            r_start=0.85,
                            r_end=2.15 if in_b5_ticks else 1.75,
                            duration=0.36 if in_b5_ticks else 0.34,
                            base_width=3.6 if in_b5_ticks else 2.6,
                            max_opacity=0.95 if in_b5_ticks else 0.68,
                        )
                        if in_b5_ticks:
                            self.ring_pool.trigger(
                                center=MET_PARK_POS,
                                t_now=t,
                                color=AMBER,
                                r_start=0.28,
                                r_end=1.15,
                                duration=0.36,
                                base_width=2.8,
                                max_opacity=0.88,
                            )
                    continue

                d = slot["dist"]
                pos = self.pcb_path.point_at_distance(d)
                pos_prev = self.pcb_path.point_at_distance(max(0.0, d - 0.38))
                pm[0].put_start_and_end_on(pos_prev, pos)
                pm[0].set_stroke(opacity=0.55 * g_op)
                pm[1].move_to(pos).set_fill(opacity=0.16 * g_op)
                pm[2].move_to(pos).set_fill(opacity=0.45 * g_op)
                pm[3].move_to(pos).set_fill(opacity=0.98 * g_op)

        self.pulse_group.add_updater(_update_pulses)
        self.pulse_group.set_z_index(11)
        self.add(self.pulse_group)

        # 18.4 - 19.8s: Floating "PULSE" label next to the first pulse on top trace
        self.wait_until(t_pulse_lbl_in)
        pulse_label = self.make_label("PULSE", color=CYAN).move_to([1.35, 3.12, 0.0])
        self.play_until(t_pulse_lbl_show, FadeIn(pulse_label), rate_func=rate_functions.smooth)
        self.wait_until(t_pulse_lbl_fade)
        self.play_until(t_pulse_lbl_out, FadeOut(pulse_label), rate_func=rate_functions.smooth)

        # 19.8 - 22.0s: Hold while master clock ramps 2 -> 3 Hz and counter reaches 3
        self.wait_until(t_end)
        print(f"[beat_4] elapsed={self.now():.3f}s (target={t_end:.3f}s)")

    # =========================================================================
    # BEAT 5 (22.0 - 27.0s): Tick, tick, tick... billions
    # =========================================================================
    def beat_5(self):
        self.next_section("beat_5")
        b = "beat_5"

        t_accel = beat_t(b, 1.4 / 5.0)        # 23.4s
        t_blur_start = beat_t(b, 1.8 / 5.0)   # 23.8s
        t_dots_full = beat_t(b, 2.2 / 5.0)    # 24.2s
        t_beam_mid = beat_t(b, 2.8 / 5.0)     # 24.8s
        t_stream_done = beat_t(b, 3.0 / 5.0)  # 25.0s
        t_hold_start = beat_t(b, 3.4 / 5.0)   # 25.4s
        t_end = BEAT_ENDS[b]                  # 27.0s

        # 22.0 - 23.4s: THREE TICKS — steady 3 Hz, 3-4 strong chip + metronome pulses
        self.wait_until(t_accel)

        # 23.4 - 23.8s: Frequency begins ramping 3 -> 5 Hz, counter climbs
        self.wait_until(t_blur_start)

        # 23.8s: Switch from discrete pulse spawner to dashed-beam dot pool -> continuous glow line
        self.pulse_spawning_enabled = False

        # Fixed pool of 48 evenly spaced cyan dots flowing along the PCB trace at 6 units/s
        stream_dot_op = ValueTracker(0.0)
        stream_offset = ValueTracker(0.0)
        stream_dots = VGroup(*[
            Circle(
                radius=0.055,
                color=CYAN,
                fill_color=CYAN,
                fill_opacity=0.0,
                stroke_width=0.0,
            )
            for _ in range(STREAM_DOT_COUNT)
        ])
        spacing_d = self.pcb_path.total_length / STREAM_DOT_COUNT

        def _update_stream_dots(_mob, dt):
            if dt > 0.0:
                stream_offset.increment_value(STREAM_DOT_SPEED * dt)
            op = stream_dot_op.get_value()
            if op <= 1e-3:
                for d_mob in stream_dots:
                    d_mob.set_fill(opacity=0.0)
                return
            off = stream_offset.get_value()
            L = self.pcb_path.total_length
            for i, d_mob in enumerate(stream_dots):
                dist = (i * spacing_d + off) % L
                d_mob.move_to(self.pcb_path.point_at_distance(dist))
                d_mob.set_fill(opacity=0.92 * op)

        stream_dots.add_updater(_update_stream_dots)
        stream_dots.set_z_index(11)
        self.add(stream_dots)

        # Continuous glowing beam along the entire PCB trace (fades in 24.2 - 25.0s)
        beam_op = ValueTracker(0.0)

        def _build_continuous_beam():
            op = beam_op.get_value()
            if op <= 1e-3:
                return VGroup()

            def _core():
                vm = self.pcb_path.build_vmobject(
                    color=WHITE_SOFT, stroke_width=2.6, stroke_opacity=0.90 * op
                )
                return vm

            return make_glow(_core, color=CYAN, base_width=3.6, opacity_scale=op)

        continuous_beam = always_redraw(_build_continuous_beam)
        continuous_beam.set_z_index(10)
        self.add(continuous_beam)

        # 23.8 - 24.2s: Discrete pulses fade out, dashed dot stream fades in, blur & steady die start
        self.play_until(
            t_dots_full,
            self.pulse_pool_op.animate.set_value(0.0),
            stream_dot_op.animate.set_value(1.0),
            self.fork_blur.animate.set_value(0.40),
            self.met_blur.animate.set_value(0.40),
            self.chip_steady_tr.animate.set_value(0.45),
            rate_func=rate_functions.smooth,
        )
        self.remove(self.pulse_group)

        # 24.2 - 24.8s: Complete fork & metronome blur; continuous glowing line ramps in
        self.play_until(
            t_beam_mid,
            self.fork_blur.animate.set_value(1.0),
            self.met_blur.animate.set_value(1.0),
            self.chip_steady_tr.animate.set_value(1.0),
            beam_op.animate.set_value(0.85),
            stream_dot_op.animate.set_value(0.35),
            rate_func=rate_functions.smooth,
        )

        # 24.8 - 25.0s: Dots melt fully into the continuous glowing cyan beam
        self.play_until(
            t_stream_done,
            stream_dot_op.animate.set_value(0.0),
            beam_op.animate.set_value(1.0),
            rate_func=rate_functions.smooth,
        )
        self.remove(stream_dots)

        # 25.0 - 25.4s: Counter finishes climb to ~2.51B
        self.wait_until(t_hold_start)

        # 25.4 - 27.0s: Calm steady hold — stream glowing, chip shimmering ~90%,
        # counter flickering around ~2.50B, fork & metronome cleanly blurred, no flashes.
        self.wait_until(t_end)
        print(f"[beat_5] elapsed={self.now():.3f}s (target={t_end:.3f}s)")