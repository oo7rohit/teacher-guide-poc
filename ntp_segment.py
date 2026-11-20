"""
Network Time Protocol (NTP) — 19-Second Vertical Social-Media Reel Segment (9:16)
Manim Community Edition (Cairo renderer, zero LaTeX dependencies, no external assets).

Voiceover sync (t=0.0s corresponds to 01:07 in the full reel):
  - Beat 1 (0.0 - 3.0s):  "So how do computers across the planet stay locked to the exact same heartbeat?"
  - Beat 2 (3.0 - 7.0s):  "They constantly whisper back and forth using a hidden system called the Network Time Protocol."
  - Beat 3 (7.0 - 11.0s): "Your computer fires a tiny timestamped ping at a distant server and waits for the echo."
  - Beat 4 (11.0 - 15.0s):"It measures how long the round trip took, cuts that delay in half,"
  - Beat 5 (15.0 - 19.0s):"and nudges its own vibrating crystal slightly faster or slower to match."
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
from manim import *

try:
    import manimpango
except Exception:
    manimpango = None


# ==============================================================================
# FRAME & RENDER CONFIGURATION (9:16 vertical, x in [-4.5, 4.5], y in [-8, 8])
# ==============================================================================
config.frame_width = 9.0
config.frame_height = 16.0
config.background_color = "#0B0F1A"


# ==============================================================================
# TWEAKABLE CONSTANTS
# ==============================================================================
RANDOM_SEED = 42

# Beat durations (must sum to 19.0s)
BEAT_DURATIONS = {
    "beat_1": 3.0,
    "beat_2": 4.0,
    "beat_3": 4.0,
    "beat_4": 4.0,
    "beat_5": 4.0,
}

# Palette
BG_COLOR = "#0B0F1A"
GRID_COLOR = "#162036"
CYAN = "#00E5FF"          # Healthy signal / local device
WHITE_TEXT = "#E8EEF7"    # Primary text
AMBER = "#FFB800"         # Clock / server / reference / measurement
RED_MAGENTA = "#FF3B6B"   # Error accent (kept unused/minimal here)
SLATE_DIM = "#52627A"     # Low-contrast structural lines & inactive diagram tags

# Typography (auto-detected monospace font)
PREFERRED_MONO_FONTS = [
    "JetBrains Mono",
    "Menlo",
    "Consolas",
    "DejaVu Sans Mono",
    "Liberation Mono",
    "Courier New",
]

# Timing & protocol measurement constants
ROUND_TRIP_MS = 180
ONE_WAY_MS = ROUND_TRIP_MS // 2
SERVER_PROC_MS = 10       # Visual server handling slice inside the round trip
PING_TIMESTAMP = "10:00:00.000"
SERVER_TIMESTAMP = "10:00:00.090"
ECHO_TIMESTAMP = "10:00:00.095"

# Beat 5 crystal frequency-nudge constants
OFFSET_MS = 12.0                    # Initial displayed clock offset (+ms)
INITIAL_PHASE_ERROR_CYCLES = 0.36   # ~0.35-cycle initial lag
SCOPE_FREQ_HZ = 1.6                 # Reference clock wave frequency (cycles/sec)
SCOPE_WINDOW_SEC = 1.75             # Seconds of history visible across scope width
CORR_START_T = 15.6                 # When the crystal nudge begins (absolute scene s)
CORR_END_T = 18.4                   # Exact lock moment (phase_error == 0 from here on)
CORR_OSC_FREQ = 1.32                # Cycles*0.5 parameter (< 1.5 => single zero crossing)
CORR_WINDOW_POWER = 3.0             # Smooth (1 - u^p)^2 envelope exponent

# World map projection & placement (safe band is y in [-4.8, 6.1])
MAP_WIDTH = 8.4
MAP_HEIGHT = 3.5
LON_MIN, LON_MAX = -180.0, 180.0
LAT_MIN, LAT_MAX = -56.0, 78.0
LAND_DOT_RADIUS = 0.027
LAND_DOT_OPACITY = 0.30
MAP_DIM_FACTOR = 0.58               # Dimming multiplier when map moves to top panel

MAP_CENTER_FULL = np.array([0.0, 0.55, 0.0])
MAP_TOP_CENTER = np.array([0.0, 3.65, 0.0])
MAP_TOP_SCALE = 0.90

# Cities: (longitude, latitude). CLIENT_CITY and SERVER_CITY are easily swappable.
CITIES = {
    "Bengaluru":    (77.59,  12.97),
    "Ashburn":      (-77.49, 39.04),
    "London":       (-0.12,  51.51),
    "Frankfurt":    (8.68,   50.11),
    "Tokyo":        (139.69, 35.68),
    "Sydney":       (151.21, -33.87),
    "Sao Paulo":    (-46.63, -23.55),
    "Johannesburg": (28.05,  -26.20),
    "Los Angeles":  (-118.24, 34.05),
    "Dubai":        (55.27,  25.20),
}
CLIENT_CITY = "Bengaluru"
SERVER_CITY = "Ashburn"

# Network arcs (all pairs have |delta_lon| <= 156 deg; none cross the antimeridian)
NETWORK_LINKS = [
    (CLIENT_CITY, SERVER_CITY),
    ("Bengaluru", "Dubai"),
    ("Bengaluru", "Tokyo"),
    ("Bengaluru", "Sydney"),
    ("Bengaluru", "Frankfurt"),
    ("Dubai", "Johannesburg"),
    ("Dubai", "Frankfurt"),
    ("Frankfurt", "London"),
    ("London", "Ashburn"),
    ("London", "Johannesburg"),
    ("Ashburn", "Los Angeles"),
    ("Ashburn", "Sao Paulo"),
    ("Sao Paulo", "Johannesburg"),
    ("Tokyo", "Sydney"),
]
PACKETS_PER_LINK = 2                # 28 total staggered bidirectional packets
PACKET_SPEED_RANGE = (0.38, 0.68)   # Arc-fraction per second

# Embedded coarse 96x36 dot-matrix world land mask ('#' = land, '.' = ocean)
# Overridden automatically if a `land_dots.json` file sits next to this script.
# Columns map lon [-180, +180]; rows map lat [+78, -56].
EMBEDDED_LAND_MASK = [
    ".....................######......##########........#................#########...................",
    "..................##########.....##########..................#....#######################.......",
    "....########.##############..####.#######...........####.######################################.",
    "....########################..###..#####..##.....#######.######################################.",
    ".....#################...#####.....###..........############################################....",
    "............###########...######..............#..####.####################################.#....",
    ".............###################..............###.#####################################...##....",
    "..............#################...............#########################################.........",
    "..............#################................#######################################...#......",
    "..............################...............###########.###########################....##......",
    "...............##############................###...#..######..########################..#.......",
    "................############..................#####......#########################......#.......",
    ".................##########...................############.########################.............",
    "..................#####...#..................#############.######...##############.#............",
    "...................#####..##................###############.######..#############...............",
    "....................#####...#...............###############..#####..######..####...#............",
    "......................###...................#################...###..####...####...#............",
    ".......................###...####............##################......###.....###...#............",
    ".........................###.######..........##################.......#.#...##.....#............",
    "...........................########............###############..............#..##...............",
    "..........................##########..............##########................##.##..#............",
    "..........................############............##########..................##......####......",
    "...........................############............########....................##......####.....",
    "...........................############............########.......................#...##........",
    "............................###########............########......................######.........",
    ".............................#########.............#######..#...................########........",
    ".............................#########.............#######..#..................##########.......",
    ".............................########...............#####...#.................###########.......",
    ".............................######.................#####.....................###########.......",
    ".............................######.................####......................###########.......",
    ".............................#####...................#........................##....####.....#..",
    ".............................####....................................................###....##..",
    ".............................###......................................................#.....#...",
    ".............................###...........................................................#....",
    ".............................##.................................................................",
    ".............................##.................................................................",
]


# ==============================================================================
# HELPER UTILITIES
# ==============================================================================
def detect_mono_font() -> str:
    """Return the first installed monospace font from PREFERRED_MONO_FONTS."""
    if manimpango is not None:
        try:
            installed = set(manimpango.list_fonts())
            for name in PREFERRED_MONO_FONTS:
                if name in installed:
                    return name
        except Exception:
            pass
    return "monospace"


MONO_FONT = detect_mono_font()


def make_label(
    text: str,
    font_size: int = 34,
    color: str = WHITE_TEXT,
    opacity: float = 1.0,
) -> Text:
    """Create crisp monospace Text (zero LaTeX, phone-legible sizing)."""
    t = Text(text, font=MONO_FONT, font_size=font_size, color=color)
    if opacity < 1.0:
        t.set_opacity(opacity)
    return t


def make_glow(
    mobj: VMobject,
    color: str | None = None,
    layers: int = 3,
    width_step: float = 4.5,
    max_opacity: float = 0.24,
    keep_fill: bool = False,
) -> VGroup:
    """
    Fake optical glow: stacks `layers` copies behind `mobj` with increasing
    stroke width and decreasing opacity. The crisp original sits on top (index -1).
    """
    glow_color = color if color is not None else mobj.get_stroke_color()
    base_width = max(mobj.get_stroke_width(), 1.5)
    glow_copies = []
    for i in range(layers, 0, -1):
        copy = mobj.copy()
        if not keep_fill:
            copy.set_fill(opacity=0.0)
        else:
            copy.set_fill(color=glow_color, opacity=max_opacity * (0.45 / i))
        frac = i / layers
        copy.set_stroke(
            color=glow_color,
            width=base_width + i * width_step,
            opacity=max_opacity * ((1.15 - frac) ** 1.3),
        )
        glow_copies.append(copy)
    return VGroup(*glow_copies, mobj)


def lonlat_to_map_local(lon: float, lat: float) -> np.ndarray:
    """Equirectangular projection centered at origin (before map group placement)."""
    u = (lon - LON_MIN) / (LON_MAX - LON_MIN) - 0.5
    v = (lat - LAT_MIN) / (LAT_MAX - LAT_MIN) - 0.5
    return np.array([u * MAP_WIDTH, v * MAP_HEIGHT, 0.0])


def load_land_lonlat() -> list[tuple[float, float]]:
    """
    Load [lon, lat] land coordinates from `land_dots.json` if present next to
    this script; otherwise derive them from EMBEDDED_LAND_MASK.
    Sorted left-to-right (ascending lon) for clean sweep-in reveal.
    """
    json_path = Path(__file__).resolve().parent / "land_dots.json"
    coords: list[tuple[float, float]] = []
    if json_path.is_file():
        try:
            raw = json.loads(json_path.read_text(encoding="utf-8"))
            for item in raw:
                lon, lat = float(item[0]), float(item[1])
                if LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX:
                    coords.append((lon, lat))
        except Exception:
            coords = []

    if not coords:
        rows = len(EMBEDDED_LAND_MASK)
        for r, row_str in enumerate(EMBEDDED_LAND_MASK):
            cols = len(row_str)
            lat = LAT_MAX - (r + 0.5) * (LAT_MAX - LAT_MIN) / rows
            for c, ch in enumerate(row_str):
                if ch == "#":
                    lon = LON_MIN + (c + 0.5) * (LON_MAX - LON_MIN) / cols
                    coords.append((lon, lat))

    coords.sort(key=lambda p: (p[0], -p[1]))
    return coords


def build_batched_land_dots(coords: list[tuple[float, float]]) -> VMobject:
    """
    Batch all land dots into ONE single VMobject of tiny filled squares.
    Renders in one Cairo draw call and supports smooth left-to-right Create().
    """
    batched = VMobject()
    r = LAND_DOT_RADIUS
    for lon, lat in coords:
        cx, cy, _ = lonlat_to_map_local(lon, lat)
        p0 = np.array([cx - r, cy - r, 0.0])
        p1 = np.array([cx + r, cy - r, 0.0])
        p2 = np.array([cx + r, cy + r, 0.0])
        p3 = np.array([cx - r, cy + r, 0.0])
        batched.start_new_path(p0)
        batched.add_points_as_corners([p1, p2, p3, p0])
    batched.set_fill(color=CYAN, opacity=LAND_DOT_OPACITY)
    batched.set_stroke(width=0.0)
    return batched


def make_lifted_arc(p0: np.ndarray, p1: np.ndarray) -> VMobject:
    """Smooth quadratic Bezier arching gracefully upward between two map points."""
    dist = float(np.linalg.norm(p1 - p0))
    lift = float(np.clip(0.20 * dist + 0.16, 0.24, 0.92))
    ctrl = 0.5 * (p0 + p1) + UP * lift
    arc = VMobject()
    # Convert quadratic Bezier (p0, ctrl, p1) to exact cubic Bezier control points
    c1 = p0 + (2.0 / 3.0) * (ctrl - p0)
    c2 = p1 + (2.0 / 3.0) * (ctrl - p1)
    arc.set_points_as_corners([p0, p0])
    arc.set_points(np.array([p0, c1, c2, p1]))
    return arc


def sample_subcurve(curve: VMobject, a: float, b: float, n: int = 24) -> VMobject:
    """Safely sample a sub-path of `curve` over proportion [a, b] (a <= b)."""
    a_c = float(np.clip(a, 0.0, 1.0))
    b_c = float(np.clip(b, 0.0, 1.0))
    sub = VMobject()
    if b_c - a_c < 1e-4:
        return sub
    ts = np.linspace(a_c, b_c, max(n, 4))
    pts = [curve.point_from_proportion(float(t)) for t in ts]
    sub.set_points_smoothly(pts)
    return sub


def build_client_icon() -> VGroup:
    """Minimal rounded-rectangle client device icon with glowing status dot."""
    screen = RoundedRectangle(
        width=0.68, height=0.44, corner_radius=0.07,
        stroke_color=CYAN, stroke_width=2.4, fill_color=BG_COLOR, fill_opacity=0.9,
    )
    dot = Dot(point=ORIGIN, radius=0.055, color=CYAN)
    base = Line(LEFT * 0.24, RIGHT * 0.24, color=CYAN, stroke_width=2.6)
    base.next_to(screen, DOWN, buff=0.07)
    return VGroup(screen, dot, base)


def build_server_icon() -> VGroup:
    """Minimal stacked-rack server icon in amber."""
    racks = VGroup()
    for _ in range(3):
        box = RoundedRectangle(
            width=0.68, height=0.145, corner_radius=0.04,
            stroke_color=AMBER, stroke_width=2.1, fill_color=BG_COLOR, fill_opacity=0.9,
        )
        led = Dot(point=box.get_left() + RIGHT * 0.11, radius=0.026, color=AMBER)
        racks.add(VGroup(box, led))
    racks.arrange(DOWN, buff=0.055)
    return racks


def build_stopwatch_dial(radius: float = 0.46) -> VGroup:
    """Minimal amber stopwatch dial (ring, crown, 12 ticks, pivot)."""
    ring = Circle(radius=radius, stroke_color=AMBER, stroke_width=2.4)
    stem = Line(UP * radius, UP * (radius + 0.11), stroke_color=AMBER, stroke_width=2.6)
    crown = Line(
        UP * (radius + 0.11) + LEFT * 0.11,
        UP * (radius + 0.11) + RIGHT * 0.11,
        stroke_color=AMBER, stroke_width=3.2,
    )
    ticks = VGroup()
    for k in range(12):
        ang = k * TAU / 12.0
        inner = radius * (0.76 if k % 3 == 0 else 0.85)
        outer = radius * 0.96
        ticks.add(
            Line(
                np.array([inner * math.cos(ang), inner * math.sin(ang), 0.0]),
                np.array([outer * math.cos(ang), outer * math.sin(ang), 0.0]),
                stroke_color=AMBER,
                stroke_width=2.0 if k % 3 == 0 else 1.2,
                stroke_opacity=0.85 if k % 3 == 0 else 0.45,
            )
        )
    pivot = Dot(ORIGIN, radius=0.045, color=AMBER)
    return VGroup(ring, stem, crown, ticks, pivot)


def build_vertical_bracket(y_top: float, y_bot: float, x: float, tick_len: float = 0.22) -> VMobject:
    """Clean C-shaped measurement bracket without LaTeX."""
    pts = [
        np.array([x + tick_len, y_top, 0.0]),
        np.array([x, y_top, 0.0]),
        np.array([x, y_bot, 0.0]),
        np.array([x + tick_len, y_bot, 0.0]),
    ]
    br = VMobject()
    br.set_points_as_corners(pts)
    br.set_stroke(color=AMBER, width=3.5)
    return br


def build_horizontal_bracket(x_left: float, x_right: float, y: float, tick_h: float = 0.10) -> VMobject:
    """Small horizontal bracket measuring crest-to-crest phase offset."""
    pts = [
        np.array([x_left, y + tick_h, 0.0]),
        np.array([x_left, y, 0.0]),
        np.array([x_right, y, 0.0]),
        np.array([x_right, y + tick_h, 0.0]),
    ]
    br = VMobject()
    br.set_points_as_corners(pts)
    br.set_stroke(color=AMBER, width=2.4)
    return br


def phase_error_cycles(tau: float) -> float:
    """
    Analytical damped phase error (in cycles) for Beat 5:
      - Constant INITIAL_PHASE_ERROR_CYCLES before CORR_START_T
      - Crosses zero once, overshoots cleanly, and settles with zero slope
      - Identically 0.0 from CORR_END_T onward
    """
    if tau <= CORR_START_T:
        return INITIAL_PHASE_ERROR_CYCLES
    if tau >= CORR_END_T:
        return 0.0
    u = (tau - CORR_START_T) / (CORR_END_T - CORR_START_T)
    window = (1.0 - (u ** CORR_WINDOW_POWER)) ** 2
    return INITIAL_PHASE_ERROR_CYCLES * window * math.cos(CORR_OSC_FREQ * math.pi * u)


def phase_error_derivative(tau: float) -> float:
    """Central-difference d(phase_error)/d(tau); negative => FASTER, positive => SLOWER."""
    eps = 1e-4
    return (phase_error_cycles(tau + eps) - phase_error_cycles(tau - eps)) / (2.0 * eps)


def smoothstep01(x: float) -> float:
    c = float(np.clip(x, 0.0, 1.0))
    return c * c * (3.0 - 2.0 * c)


# ==============================================================================
# MAIN SCENE
# ==============================================================================
class NetworkTimeProtocol(Scene):
    def construct(self) -> None:
        self.rng = np.random.default_rng(RANDOM_SEED)

        # Continuous simulation clock advanced every frame by updater
        self.sim_time = ValueTracker(0.0)
        self.sim_time.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(self.sim_time)

        # Quiet precision background grid
        self._build_background_grid()

        # Run all five timed beats sequentially
        t = 0.0
        for name in ("beat_1", "beat_2", "beat_3", "beat_4", "beat_5"):
            getattr(self, name)()
            t += BEAT_DURATIONS[name]
            self._pad_to(t, name)

    # ------------------------------------------------------------------
    # Timing helpers
    # ------------------------------------------------------------------
    def _scene_time(self) -> float:
        if hasattr(self, "renderer") and hasattr(self.renderer, "time"):
            return float(self.renderer.time)
        return float(getattr(self, "time", 0.0))

    def _pad_to(self, target_time: float, beat_name: str) -> None:
        rem = target_time - self._scene_time()
        if rem > 1e-3:
            self.wait(rem)
        self.sim_time.set_value(target_time)
        print(f"[{beat_name}] elapsed = {self._scene_time():.3f}s (target {target_time:.3f}s)")

    # ------------------------------------------------------------------
    # Background grid (very quiet)
    # ------------------------------------------------------------------
    def _build_background_grid(self) -> None:
        grid = VGroup()
        for x in np.arange(-4.0, 4.5, 1.0):
            grid.add(
                Line(
                    np.array([x, -8.0, 0.0]),
                    np.array([x, 8.0, 0.0]),
                    stroke_color=GRID_COLOR,
                    stroke_width=0.7,
                    stroke_opacity=0.32,
                )
            )
        for y in np.arange(-7.0, 8.0, 1.0):
            grid.add(
                Line(
                    np.array([-4.5, y, 0.0]),
                    np.array([4.5, y, 0.0]),
                    stroke_color=GRID_COLOR,
                    stroke_width=0.7,
                    stroke_opacity=0.32,
                )
            )
        self.add(grid)

    # ==================================================================
    # BEAT 1 (0.0 - 3.0s): The question — Out-of-sync planetary heartbeats
    # ==================================================================
    def beat_1(self) -> None:
        land_coords = load_land_lonlat()
        self.land_dots = build_batched_land_dots(land_coords)
        self.land_dots.move_to(MAP_CENTER_FULL)

        # Build city nodes positioned relative to the map center
        self.city_dots: dict[str, Dot] = {}
        self.city_halos: dict[str, Circle] = {}
        self.cities_group = VGroup()

        for city, (lon, lat) in CITIES.items():
            pos = MAP_CENTER_FULL + lonlat_to_map_local(lon, lat)
            halo = Circle(
                radius=0.11,
                stroke_width=0.0,
                fill_color=CYAN,
                fill_opacity=0.22,
            ).move_to(pos)
            dot = Dot(point=pos, radius=0.055, color=CYAN)
            self.city_dots[city] = dot
            self.city_halos[city] = halo
            self.cities_group.add(halo, dot)

        # Master map container (glides to top panel in Beat 3)
        self.map_group = VGroup(self.land_dots, self.cities_group)

        # Vertical cyan scanline synced to the left-to-right map reveal
        scan_x = ValueTracker(self.land_dots.get_left()[0])
        scan_op = ValueTracker(0.75)

        def _make_scanline() -> VGroup:
            x = scan_x.get_value()
            op = scan_op.get_value()
            y_top = MAP_CENTER_FULL[1] + MAP_HEIGHT * 0.52
            y_bot = MAP_CENTER_FULL[1] - MAP_HEIGHT * 0.52
            core = Line(
                np.array([x, y_bot, 0.0]),
                np.array([x, y_top, 0.0]),
                stroke_color=CYAN,
                stroke_width=2.0,
                stroke_opacity=op,
            )
            return make_glow(core, color=CYAN, layers=3, width_step=4.0, max_opacity=0.22 * op)

        scanline = always_redraw(_make_scanline)
        self.add(scanline)

        # 0.0 - 1.0s: Dot-matrix world map sweeps in left-to-right
        self.play(
            Create(self.land_dots, rate_func=smooth),
            scan_x.animate(rate_func=smooth).set_value(self.land_dots.get_right()[0]),
            scan_op.animate(rate_func=rate_functions.ease_in_quad).set_value(0.0),
            run_time=1.0,
        )
        self.remove(scanline)

        # Out-of-sync pulsing heartbeat rings (different periods, phases, slight irregularity)
        self.ring_master_opacity = ValueTracker(0.0)
        self.map_scale_tracker = ValueTracker(1.0)
        self.heartbeat_rings = VGroup()

        city_names = list(CITIES.keys())
        periods = self.rng.uniform(0.62, 1.48, size=len(city_names))
        phases = self.rng.uniform(0.0, 1.0, size=len(city_names))
        wobbles = self.rng.uniform(0.06, 0.14, size=len(city_names))

        for idx, city in enumerate(city_names):
            period = float(periods[idx])
            phase = float(phases[idx])
            wobble = float(wobbles[idx])
            dot_ref = self.city_dots[city]

            ring = Circle(radius=0.06, stroke_color=CYAN, stroke_width=2.0, stroke_opacity=0.0)

            def _make_ring_updater(d_ref, per, ph, wob):
                def _upd(mob: Circle) -> None:
                    op_master = self.ring_master_opacity.get_value()
                    if op_master <= 1e-3:
                        mob.set_stroke(opacity=0.0)
                        return
                    t_now = self.sim_time.get_value()
                    raw = (t_now / per) + ph + wob * math.sin(1.7 * t_now + ph * TAU)
                    u = raw % 1.0
                    sc = self.map_scale_tracker.get_value()
                    target_r = (0.06 + 0.34 * u) * sc
                    mob.become(
                        Circle(
                            radius=target_r,
                            stroke_color=CYAN,
                            stroke_width=2.2 * (1.0 - 0.55 * u),
                            stroke_opacity=0.80 * ((1.0 - u) ** 1.45) * op_master,
                        ).move_to(d_ref.get_center())
                    )
                return _upd

            ring.add_updater(_make_ring_updater(dot_ref, period, phase, wobble))
            self.heartbeat_rings.add(ring)

        self.add(self.heartbeat_rings)

        # 1.0 - 1.5s: City nodes appear + out-of-sync heartbeats begin
        self.play(
            LaggedStart(
                *[FadeIn(VGroup(self.city_halos[c], self.city_dots[c]), scale=0.4) for c in city_names],
                lag_ratio=0.06,
            ),
            self.ring_master_opacity.animate.set_value(1.0),
            run_time=0.5,
            rate_func=smooth,
        )

        # 1.5 - 3.0s: Let the planet's unsynchronized heartbeats breathe (no text)
        self.wait(1.5)

    # ==================================================================
    # BEAT 2 (3.0 - 7.0s): The whisper — Global NTP mesh -> YOU <-> SERVER
    # ==================================================================
    def beat_2(self) -> None:
        # Build 14 curved cyan arcs linking the cities
        self.link_arcs: dict[tuple[str, str], VMobject] = {}
        self.link_glows: dict[tuple[str, str], VGroup] = {}
        self.arcs_group = VGroup()

        for a, b in NETWORK_LINKS:
            p0 = self.city_dots[a].get_center()
            p1 = self.city_dots[b].get_center()
            core_arc = make_lifted_arc(p0, p1)
            core_arc.set_stroke(color=CYAN, width=1.6, opacity=0.28)
            glow_arc = make_glow(core_arc, color=CYAN, layers=2, width_step=3.5, max_opacity=0.10)
            self.link_arcs[(a, b)] = core_arc
            self.link_glows[(a, b)] = glow_arc
            self.arcs_group.add(glow_arc)

        # Add arcs to map_group so they transform together in Beat 3
        self.map_group.add(self.arcs_group)
        # Keep city dots visually on top of arcs
        self.bring_to_front(self.cities_group, self.heartbeat_rings)

        # 3.0 - 3.8s: Network arcs weave across the map while rings soften slightly
        self.play(
            LaggedStart(*[Create(g) for g in self.arcs_group], lag_ratio=0.05),
            self.ring_master_opacity.animate.set_value(0.32),
            run_time=0.8,
            rate_func=smooth,
        )

        # Build ~28 bidirectional light packets whispering along the arcs
        self.packet_master_opacity = ValueTracker(0.0)
        self.bg_packets = VGroup()

        for pair in NETWORK_LINKS:
            arc_ref = self.link_arcs[pair]
            for k in range(PACKETS_PER_LINK):
                direction = 1 if (k % 2 == 0) else -1
                speed = float(self.rng.uniform(*PACKET_SPEED_RANGE))
                phase = float(self.rng.uniform(0.0, 1.0))

                pkt_halo = Circle(radius=0.085, stroke_width=0.0, fill_color=CYAN, fill_opacity=0.0)
                pkt_core = Dot(ORIGIN, radius=0.036, color=WHITE_TEXT)
                pkt_core.set_opacity(0.0)
                pkt = VGroup(pkt_halo, pkt_core)

                def _make_pkt_updater(a_ref, d_dir, spd, ph):
                    def _upd(mob: VGroup) -> None:
                        op = self.packet_master_opacity.get_value()
                        if op <= 1e-3:
                            mob[0].set_fill(opacity=0.0)
                            mob[1].set_opacity(0.0)
                            return
                        u = (self.sim_time.get_value() * spd + ph) % 1.0
                        prop = u if d_dir > 0 else (1.0 - u)
                        # Soft fade at arc endpoints
                        edge_fade = math.sin(prop * math.pi) ** 0.35
                        pos = a_ref.point_from_proportion(prop)
                        mob.move_to(pos)
                        mob[0].set_fill(opacity=0.30 * edge_fade * op)
                        mob[1].set_opacity(0.95 * edge_fade * op)
                    return _upd

                pkt.add_updater(_make_pkt_updater(arc_ref, direction, speed, phase))
                self.bg_packets.add(pkt)

        self.add(self.bg_packets)

        # 3.8 - 4.5s: Packets fade in and whisper back and forth
        self.play(
            self.packet_master_opacity.animate.set_value(1.0),
            run_time=0.4,
            rate_func=smooth,
        )
        self.wait(0.3)

        # 4.5 - 5.0s: Single floating label "NETWORK TIME PROTOCOL" fades in
        ntp_label = make_label("NETWORK TIME PROTOCOL", font_size=40, color=WHITE_TEXT)
        ntp_label.move_to(np.array([0.0, -2.05, 0.0]))
        ntp_line = Line(LEFT * 2.5, RIGHT * 2.5, stroke_color=CYAN, stroke_width=1.6, stroke_opacity=0.55)
        ntp_line.next_to(ntp_label, DOWN, buff=0.18)
        ntp_banner = VGroup(ntp_label, ntp_line)

        self.play(FadeIn(ntp_banner, shift=UP * 0.15), run_time=0.5, rate_func=smooth)

        # 5.0 - 6.0s: Calm whisper hold
        self.wait(1.0)

        # 6.0 - 6.35s: NTP banner fades out; non-active arcs/packets/nodes dim
        active_pair = (CLIENT_CITY, SERVER_CITY)
        self.active_arc = self.link_arcs[active_pair]
        self.active_arc_glow = self.link_glows[active_pair]

        dim_anims = [
            FadeOut(ntp_banner, shift=DOWN * 0.12),
            self.packet_master_opacity.animate.set_value(0.0),
            self.ring_master_opacity.animate.set_value(0.0),
        ]
        for pair, g in self.link_glows.items():
            if pair != active_pair:
                dim_anims.append(g[-1].animate.set_stroke(opacity=0.10))
                for gl in g[:-1]:
                    dim_anims.append(gl.animate.set_stroke(opacity=0.02))
        for city, dot in self.city_dots.items():
            if city not in (CLIENT_CITY, SERVER_CITY):
                dim_anims.append(dot.animate.set_opacity(0.32))
                dim_anims.append(self.city_halos[city].animate.set_fill(opacity=0.06))

        self.play(*dim_anims, run_time=0.35, rate_func=smooth)

        # Remove background packets & beat-1 rings cleanly now that they are invisible
        self.bg_packets.clear_updaters()
        for pkt in self.bg_packets:
            pkt.clear_updaters()
        self.remove(self.bg_packets)
        for ring in self.heartbeat_rings:
            ring.clear_updaters()
        self.remove(self.heartbeat_rings)

        # 6.35 - 7.0s: Brighten active arc + YOU (cyan) and SERVER (amber) nodes & labels
        self.you_map_label = make_label("YOU", font_size=32, color=CYAN)
        self.server_map_label = make_label("SERVER", font_size=32, color=AMBER)

        self.you_map_label.next_to(self.city_dots[CLIENT_CITY], DOWN + RIGHT, buff=0.14)
        self.server_map_label.next_to(self.city_dots[SERVER_CITY], DOWN + LEFT, buff=0.14)

        # Attach position updaters so the labels glide smoothly with the map in Beat 3
        self.you_map_label.add_updater(
            lambda m: m.next_to(self.city_dots[CLIENT_CITY], DOWN + RIGHT, buff=0.13)
        )
        self.server_map_label.add_updater(
            lambda m: m.next_to(self.city_dots[SERVER_CITY], DOWN + LEFT, buff=0.13)
        )

        brighten_anims = [
            self.active_arc.animate.set_stroke(color=CYAN, width=2.4, opacity=0.72),
            self.active_arc_glow[0].animate.set_stroke(color=CYAN, width=10.5, opacity=0.14),
            self.active_arc_glow[1].animate.set_stroke(color=CYAN, width=6.0, opacity=0.24),
            self.city_dots[CLIENT_CITY].animate.scale(1.45).set_color(CYAN),
            self.city_halos[CLIENT_CITY].animate.scale(1.5).set_fill(color=CYAN, opacity=0.34),
            self.city_dots[SERVER_CITY].animate.scale(1.45).set_color(AMBER),
            self.city_halos[SERVER_CITY].animate.scale(1.5).set_fill(color=AMBER, opacity=0.34),
            FadeIn(self.you_map_label),
            FadeIn(self.server_map_label),
        ]
        self.play(*brighten_anims, run_time=0.65, rate_func=smooth)

    # ==================================================================
    # BEAT 3 (7.0 - 11.0s): Ping & echo (synchronized map + sequence diagram)
    # ==================================================================
    def beat_3(self) -> None:
        # Layout coordinates for the lower-panel sequence diagram (y in [-4.6, 1.2])
        self.client_x = -2.15
        self.server_x = 2.35
        self.y_header = 0.62
        self.y_line_top = 0.16
        self.y_line_bot = -4.20
        self.y_t1 = -0.25
        self.y_t2 = -1.85
        self.y_t3 = -2.20
        self.y_t4 = -3.80

        # Subtle horizontal panel divider
        self.panel_divider = Line(
            np.array([-4.0, 1.48, 0.0]),
            np.array([4.0, 1.48, 0.0]),
            stroke_color=GRID_COLOR,
            stroke_width=1.5,
            stroke_opacity=0.85,
        )

        # Diagram headers & lifelines
        client_icon = build_client_icon().move_to(np.array([self.client_x, self.y_header, 0.0]))
        server_icon = build_server_icon().move_to(np.array([self.server_x, self.y_header, 0.0]))
        client_hdr_tag = make_label("CLIENT", font_size=28, color=SLATE_DIM).next_to(client_icon, UP, buff=0.14)
        server_hdr_tag = make_label("SERVER", font_size=28, color=SLATE_DIM).next_to(server_icon, UP, buff=0.14)

        client_line = DashedLine(
            np.array([self.client_x, self.y_line_top, 0.0]),
            np.array([self.client_x, self.y_line_bot, 0.0]),
            dash_length=0.14,
            stroke_color=SLATE_DIM,
            stroke_width=2.0,
            stroke_opacity=0.70,
        )
        server_line = DashedLine(
            np.array([self.server_x, self.y_line_top, 0.0]),
            np.array([self.server_x, self.y_line_bot, 0.0]),
            dash_length=0.14,
            stroke_color=SLATE_DIM,
            stroke_width=2.0,
            stroke_opacity=0.70,
        )

        # Stopwatch to the left of the client lifeline (safely inside x > -4.5)
        self.sw_center = np.array([-3.42, -1.78, 0.0])
        sw_radius = 0.44
        sw_dial = build_stopwatch_dial(radius=sw_radius).move_to(self.sw_center)

        self.sw_ms = ValueTracker(0.0)
        self.sw_opacity = ValueTracker(1.0)

        def _make_sw_hand() -> VGroup:
            ms = self.sw_ms.get_value()
            op = self.sw_opacity.get_value()
            # Full rotation = 200 ms so 180 ms stops crisply at ~324 deg clockwise
            angle = PI / 2.0 - (ms / 200.0) * TAU
            tip = self.sw_center + np.array([
                sw_radius * 0.78 * math.cos(angle),
                sw_radius * 0.78 * math.sin(angle),
                0.0,
            ])
            hand = Line(self.sw_center, tip, stroke_color=AMBER, stroke_width=3.0, stroke_opacity=op)
            return make_glow(hand, color=AMBER, layers=3, width_step=3.2, max_opacity=0.25 * op)

        self.sw_hand = always_redraw(_make_sw_hand)

        def _make_sw_readout() -> Text:
            ms_int = int(round(self.sw_ms.get_value()))
            op = self.sw_opacity.get_value()
            txt = make_label(f"{ms_int} ms", font_size=30, color=AMBER, opacity=op)
            txt.move_to(self.sw_center + DOWN * 0.76)
            return txt

        self.sw_readout = always_redraw(_make_sw_readout)

        self.diagram_base = VGroup(
            client_icon, server_icon, client_hdr_tag, server_hdr_tag,
            client_line, server_line, sw_dial,
        )

        # 7.0 - 7.8s: Map glides to top panel (dimmed ~60% except active arc) & diagram builds
        self.play(
            self.map_group.animate.scale(MAP_TOP_SCALE).move_to(MAP_TOP_CENTER),
            self.map_scale_tracker.animate.set_value(MAP_TOP_SCALE),
            self.land_dots.animate.set_fill(opacity=LAND_DOT_OPACITY * MAP_DIM_FACTOR),
            FadeIn(self.panel_divider),
            FadeIn(client_icon, shift=DOWN * 0.15),
            FadeIn(server_icon, shift=DOWN * 0.15),
            FadeIn(client_hdr_tag),
            FadeIn(server_hdr_tag),
            Create(client_line),
            Create(server_line),
            FadeIn(sw_dial, scale=0.85),
            run_time=0.8,
            rate_func=smooth,
        )
        self.add(self.sw_hand, self.sw_readout)

        # Helper to construct small T1..T4 lifeline ticks
        def _make_tick(x: float, y: float, label_str: str, side: np.ndarray, col: str = SLATE_DIM) -> VGroup:
            tick = Line(
                np.array([x - 0.12, y, 0.0]),
                np.array([x + 0.12, y, 0.0]),
                stroke_color=col,
                stroke_width=2.6,
            )
            tag = make_label(label_str, font_size=28, color=col)
            tag.next_to(tick, side, buff=0.12)
            return VGroup(tick, tag)

        # 7.8 - 9.0s: PING leaves client -> server (SINGLE ValueTracker drives diagram + map)
        p1 = np.array([self.client_x, self.y_t1, 0.0])
        p2 = np.array([self.server_x, self.y_t2, 0.0])
        ping_t = ValueTracker(0.0)

        t1_mark = _make_tick(self.client_x, self.y_t1, "T1", LEFT, CYAN)
        self.add(t1_mark)

        def _make_ping_diag() -> VGroup:
            p = ping_t.get_value()
            if p < 1e-4:
                return VGroup()
            cur = interpolate(p1, p2, p)
            trail = Line(p1, cur, stroke_color=CYAN, stroke_width=3.2)
            glow_trail = make_glow(trail, color=CYAN, layers=3, width_step=4.2, max_opacity=0.26)
            head = Dot(cur, radius=0.075, color=WHITE_TEXT)
            head_halo = Circle(radius=0.14, stroke_width=0.0, fill_color=CYAN, fill_opacity=0.35).move_to(cur)
            return VGroup(glow_trail, head_halo, head)

        ping_diag_dyn = always_redraw(_make_ping_diag)

        # Tiny timestamp chip riding along the ping packet
        ping_chip_bg = RoundedRectangle(
            width=2.35, height=0.40, corner_radius=0.08,
            stroke_color=CYAN, stroke_width=1.4, fill_color=BG_COLOR, fill_opacity=0.92,
        )
        ping_chip_txt = make_label(PING_TIMESTAMP, font_size=28, color=CYAN)
        ping_chip = VGroup(ping_chip_bg, ping_chip_txt)

        def _upd_ping_chip(mob: VGroup) -> None:
            p = ping_t.get_value()
            cur = interpolate(p1, p2, p)
            x_clamped = float(np.clip(cur[0], self.client_x + 1.25, self.server_x - 1.25))
            mob.move_to(np.array([x_clamped, cur[1] + 0.42, 0.0]))

        ping_chip.add_updater(_upd_ping_chip)

        # Map pulse synchronized to the EXACT SAME ping_t ValueTracker
        def _make_ping_map() -> VGroup:
            p = ping_t.get_value()
            if p < 1e-4 or p > 0.999:
                return VGroup()
            tail = sample_subcurve(self.active_arc, max(0.0, p - 0.16), p, n=14)
            tail.set_stroke(color=CYAN, width=3.4, opacity=0.95)
            glow_tail = make_glow(tail, color=CYAN, layers=3, width_step=4.2, max_opacity=0.28)
            pos = self.active_arc.point_from_proportion(p)
            head = Dot(pos, radius=0.07, color=WHITE_TEXT)
            return VGroup(glow_tail, head)

        ping_map_dyn = always_redraw(_make_ping_map)
        self.add(ping_diag_dyn, ping_chip, ping_map_dyn)

        outbound_ms = (ROUND_TRIP_MS - SERVER_PROC_MS) / 2.0
        self.play(
            ping_t.animate.set_value(1.0),
            self.sw_ms.animate.set_value(outbound_ms),
            run_time=1.2,
            rate_func=linear,
        )

        # Freeze ping diagonal cleanly & remove completed map pulse
        self.remove(ping_diag_dyn, ping_map_dyn)
        ping_chip.clear_updaters()
        ping_static_line = make_glow(
            Line(p1, p2, stroke_color=CYAN, stroke_width=3.0),
            color=CYAN, layers=3, width_step=4.0, max_opacity=0.22,
        )
        self.add(ping_static_line)
        self.bring_to_front(ping_chip)

        # 9.0 - 9.3s: Server arrival flash, T2 tick, processing bar, server timestamp chip
        t2_mark = _make_tick(self.server_x, self.y_t2, "T2", RIGHT, AMBER)
        proc_bar_core = Line(
            np.array([self.server_x, self.y_t2, 0.0]),
            np.array([self.server_x, self.y_t3, 0.0]),
            stroke_color=AMBER,
            stroke_width=8.5,
        )
        proc_bar = make_glow(proc_bar_core, color=AMBER, layers=3, width_step=4.5, max_opacity=0.28)

        srv_flash_diag = Circle(radius=0.08, stroke_color=AMBER, stroke_width=3.0).move_to(p2)
        srv_flash_map = Circle(radius=0.08, stroke_color=AMBER, stroke_width=3.0).move_to(
            self.city_dots[SERVER_CITY].get_center()
        )

        srv_chip_bg = RoundedRectangle(
            width=2.35, height=0.40, corner_radius=0.08,
            stroke_color=AMBER, stroke_width=1.4, fill_color=BG_COLOR, fill_opacity=0.92,
        )
        srv_chip_txt = make_label(SERVER_TIMESTAMP, font_size=28, color=AMBER)
        srv_chip = VGroup(srv_chip_bg, srv_chip_txt).move_to(
            np.array([self.server_x - 1.32, 0.5 * (self.y_t2 + self.y_t3), 0.0])
        )

        self.add(t2_mark)
        self.play(
            Create(proc_bar),
            FadeIn(srv_chip, scale=0.92),
            FadeOut(ping_chip),
            srv_flash_diag.animate.scale(4.5).set_stroke(opacity=0.0),
            srv_flash_map.animate.scale(4.2).set_stroke(opacity=0.0),
            self.sw_ms.animate.set_value(outbound_ms + SERVER_PROC_MS),
            run_time=0.3,
            rate_func=linear,
        )
        self.remove(srv_flash_diag, srv_flash_map)

        # 9.3 - 10.5s: ECHO returns server -> client (SINGLE ValueTracker drives diagram + map)
        p3 = np.array([self.server_x, self.y_t3, 0.0])
        p4 = np.array([self.client_x, self.y_t4, 0.0])
        echo_t = ValueTracker(0.0)

        t3_mark = _make_tick(self.server_x, self.y_t3, "T3", RIGHT, AMBER)
        self.add(t3_mark)

        def _make_echo_diag() -> VGroup:
            e = echo_t.get_value()
            if e < 1e-4:
                return VGroup()
            cur = interpolate(p3, p4, e)
            trail = Line(p3, cur, stroke_color=CYAN, stroke_width=3.2)
            glow_trail = make_glow(trail, color=CYAN, layers=3, width_step=4.2, max_opacity=0.26)
            head = Dot(cur, radius=0.075, color=WHITE_TEXT)
            head_halo = Circle(radius=0.14, stroke_width=0.0, fill_color=AMBER, fill_opacity=0.38).move_to(cur)
            return VGroup(glow_trail, head_halo, head)

        echo_diag_dyn = always_redraw(_make_echo_diag)

        echo_chip_bg = RoundedRectangle(
            width=2.35, height=0.40, corner_radius=0.08,
            stroke_color=AMBER, stroke_width=1.4, fill_color=BG_COLOR, fill_opacity=0.92,
        )
        echo_chip_txt = make_label(ECHO_TIMESTAMP, font_size=28, color=AMBER)
        echo_chip = VGroup(echo_chip_bg, echo_chip_txt)

        def _upd_echo_chip(mob: VGroup) -> None:
            e = echo_t.get_value()
            cur = interpolate(p3, p4, e)
            x_clamped = float(np.clip(cur[0], self.client_x + 1.25, self.server_x - 1.25))
            mob.move_to(np.array([x_clamped, cur[1] - 0.42, 0.0]))

        echo_chip.add_updater(_upd_echo_chip)

        # Map return pulse synchronized to the EXACT SAME echo_t ValueTracker (1.0 -> 0.0)
        def _make_echo_map() -> VGroup:
            e = echo_t.get_value()
            if e < 1e-4 or e > 0.999:
                return VGroup()
            prop = 1.0 - e
            tail = sample_subcurve(self.active_arc, prop, min(1.0, prop + 0.16), n=14)
            tail.set_stroke(color=AMBER, width=3.4, opacity=0.95)
            glow_tail = make_glow(tail, color=AMBER, layers=3, width_step=4.2, max_opacity=0.28)
            pos = self.active_arc.point_from_proportion(prop)
            head = Dot(pos, radius=0.07, color=WHITE_TEXT)
            return VGroup(glow_tail, head)

        echo_map_dyn = always_redraw(_make_echo_map)
        self.add(echo_diag_dyn, echo_chip, echo_map_dyn)

        self.play(
            echo_t.animate.set_value(1.0),
            self.sw_ms.animate.set_value(float(ROUND_TRIP_MS)),
            run_time=1.2,
            rate_func=linear,
        )

        # Freeze echo diagonal cleanly & remove completed map pulse
        self.remove(echo_diag_dyn, echo_map_dyn)
        echo_chip.clear_updaters()
        echo_static_line = make_glow(
            Line(p3, p4, stroke_color=CYAN, stroke_width=3.0),
            color=CYAN, layers=3, width_step=4.0, max_opacity=0.22,
        )
        self.add(echo_static_line)
        self.bring_to_front(echo_chip)

        # 10.5 - 11.0s: Echo lands, T4 appears, stopwatch stops with crisp amber pulse ring
        t4_mark = _make_tick(self.client_x, self.y_t4, "T4", LEFT, CYAN)
        self.add(t4_mark)

        sw_stop_ring = Circle(radius=sw_radius, stroke_color=AMBER, stroke_width=3.2).move_to(self.sw_center)
        p4_ring = Circle(radius=0.08, stroke_color=CYAN, stroke_width=2.8).move_to(p4)
        client_map_ring = Circle(radius=0.08, stroke_color=CYAN, stroke_width=2.8).move_to(
            self.city_dots[CLIENT_CITY].get_center()
        )

        self.play(
            sw_stop_ring.animate.scale(2.0).set_stroke(opacity=0.0),
            p4_ring.animate.scale(4.0).set_stroke(opacity=0.0),
            client_map_ring.animate.scale(4.0).set_stroke(opacity=0.0),
            FadeOut(srv_chip),
            FadeOut(echo_chip),
            run_time=0.5,
            rate_func=smooth,
        )
        self.remove(sw_stop_ring, p4_ring, client_map_ring)

        # Store full diagram group for clean dimming & removal in Beats 4-5
        self.diagram_all = VGroup(
            self.diagram_base,
            ping_static_line,
            echo_static_line,
            proc_bar,
            t1_mark,
            t2_mark,
            t3_mark,
            t4_mark,
        )

    # ==================================================================
    # BEAT 4 (11.0 - 15.0s): Measure round trip, cut delay in half
    # ==================================================================
    def beat_4(self) -> None:
        # Freeze stopwatch updaters so we can dim/fade cleanly alongside diagram
        self.sw_hand.clear_updaters()
        self.sw_readout.clear_updaters()
        self.diagram_all.add(self.sw_hand, self.sw_readout)

        # Amber bracket from T1 to T4 along the client lifeline
        bracket_core = build_vertical_bracket(self.y_t1, self.y_t4, x=self.client_x - 0.34, tick_len=0.22)
        bracket_group = make_glow(bracket_core, color=AMBER, layers=3, width_step=4.5, max_opacity=0.26)

        # Dynamic amber highlight along the map arc (0 -> 1 in 11.0-12.2s, then 1 -> 0.5 in 13.6-14.4s)
        self.map_amber_end = ValueTracker(0.0)
        self.map_amber_opacity = ValueTracker(1.0)

        def _make_amber_map_arc() -> VGroup:
            end_p = self.map_amber_end.get_value()
            op = self.map_amber_opacity.get_value()
            if end_p < 1e-3 or op < 1e-3:
                return VGroup()
            sub = sample_subcurve(self.active_arc, 0.0, end_p, n=36)
            sub.set_stroke(color=AMBER, width=3.4, opacity=op)
            return make_glow(sub, color=AMBER, layers=3, width_step=4.6, max_opacity=0.26 * op)

        self.amber_map_arc = always_redraw(_make_amber_map_arc)
        self.add(self.amber_map_arc)
        self.bring_to_front(self.cities_group)

        # Clear map YOU/SERVER label updaters before fading them out (strict <=2 floating label budget)
        self.you_map_label.clear_updaters()
        self.server_map_label.clear_updaters()

        # 11.0 - 12.2s: Diagram dims to ~35%, amber bracket draws, full map arc lights up amber
        self.play(
            self.diagram_all.animate.set_opacity(0.32),
            FadeOut(self.you_map_label),
            FadeOut(self.server_map_label),
            Create(bracket_group),
            self.map_amber_end.animate.set_value(1.0),
            run_time=1.2,
            rate_func=smooth,
        )

        # 12.2 - 13.0s: Bracket morphs (ReplacementTransform) into horizontal rounded bar (6.0 x 0.45)
        bar_y = -1.65
        bar_w = 6.0
        bar_h = 0.46
        bar_core = RoundedRectangle(
            width=bar_w, height=bar_h, corner_radius=0.14,
            stroke_color=AMBER, stroke_width=3.0, fill_color=AMBER, fill_opacity=0.88,
        ).move_to(np.array([0.0, bar_y, 0.0]))
        bar_group = make_glow(bar_core, color=AMBER, layers=3, width_step=4.5, max_opacity=0.24)

        lbl_rt = make_label("ROUND TRIP", font_size=38, color=WHITE_TEXT).move_to(
            np.array([0.0, bar_y + 0.78, 0.0])
        )
        lbl_ms = make_label(f"{ROUND_TRIP_MS} ms", font_size=46, color=AMBER).move_to(
            np.array([0.0, bar_y - 0.78, 0.0])
        )

        self.play(
            ReplacementTransform(bracket_group, bar_group),
            self.diagram_all.animate.set_opacity(0.14),
            FadeIn(lbl_rt, shift=DOWN * 0.10),
            FadeIn(lbl_ms, shift=UP * 0.10),
            run_time=0.8,
            rate_func=smooth,
        )

        # 13.0 - 13.6s: Vertical amber knife line sweeps down through exact midpoint (x=0)
        knife_top = np.array([0.0, bar_y + 1.05, 0.0])
        knife_bot = np.array([0.0, bar_y - 1.05, 0.0])
        knife_core = Line(knife_top, knife_bot, stroke_color=WHITE_TEXT, stroke_width=3.0)
        knife_group = make_glow(knife_core, color=AMBER, layers=3, width_step=5.0, max_opacity=0.35)

        self.play(Create(knife_group), run_time=0.6, rate_func=rate_functions.ease_in_out_cubic)

        # 13.6 - 14.4s: Bar splits into two halves sliding apart; map highlights only up to midpoint
        half_w = bar_w / 2.0
        gap_half = 0.28

        left_core = RoundedRectangle(
            width=half_w, height=bar_h, corner_radius=0.12,
            stroke_color=AMBER, stroke_width=3.0, fill_color=AMBER, fill_opacity=0.90,
        ).move_to(np.array([-half_w / 2.0, bar_y, 0.0]))
        left_half = make_glow(left_core, color=AMBER, layers=3, width_step=4.2, max_opacity=0.26)

        right_core = RoundedRectangle(
            width=half_w, height=bar_h, corner_radius=0.12,
            stroke_color=AMBER, stroke_width=2.6, fill_color=AMBER, fill_opacity=0.88,
        ).move_to(np.array([half_w / 2.0, bar_y, 0.0]))
        right_half = make_glow(right_core, color=AMBER, layers=3, width_step=4.2, max_opacity=0.22)

        # Swap single bar seamlessly for two touching halves right as the cut completes
        self.remove(bar_group)
        self.add(left_half, right_half)
        self.bring_to_front(knife_group)

        lbl_half_left = make_label(f"{ONE_WAY_MS} ms", font_size=34, color=BG_COLOR).move_to(
            np.array([-(half_w / 2.0 + gap_half), bar_y, 0.0])
        )
        lbl_half_right = make_label(f"{ONE_WAY_MS} ms", font_size=34, color=WHITE_TEXT, opacity=0.35).move_to(
            np.array([+(half_w / 2.0 + gap_half), bar_y, 0.0])
        )
        lbl_div2 = make_label("/ 2", font_size=36, color=AMBER).move_to(
            np.array([0.0, bar_y - 0.80, 0.0])
        )
        lbl_one_way = make_label(f"ONE-WAY ~ {ONE_WAY_MS} ms", font_size=38, color=AMBER).move_to(
            np.array([0.0, bar_y + 0.82, 0.0])
        )

        # Midpoint marker dot on the map arc
        mid_pt = self.active_arc.point_from_proportion(0.5)
        mid_halo = Circle(radius=0.14, stroke_width=0.0, fill_color=AMBER, fill_opacity=0.36).move_to(mid_pt)
        mid_dot = Dot(mid_pt, radius=0.068, color=WHITE_TEXT)
        self.map_mid_marker = VGroup(mid_halo, mid_dot)

        self.play(
            FadeOut(knife_group),
            FadeOut(lbl_rt),
            FadeOut(lbl_ms),
            left_half.animate.shift(LEFT * gap_half),
            right_half.animate.shift(RIGHT * gap_half).set_opacity(0.24),
            FadeIn(lbl_half_left),
            FadeIn(lbl_half_right),
            FadeIn(lbl_one_way, shift=DOWN * 0.08),
            FadeIn(lbl_div2, shift=UP * 0.08),
            self.map_amber_end.animate.set_value(0.5),
            FadeIn(self.map_mid_marker, scale=0.4),
            run_time=0.8,
            rate_func=smooth,
        )

        # 14.4 - 15.0s: Calm hold on the halved one-way delay
        self.wait(0.6)

        self.beat4_group = VGroup(
            left_half, right_half, lbl_half_left, lbl_half_right, lbl_one_way, lbl_div2
        )

    # ==================================================================
    # BEAT 5 (15.0 - 19.0s): Nudge the crystal faster or slower to lock
    # ==================================================================
    def beat_5(self) -> None:
        # Oscilloscope geometry inside lower panel (y in [-4.6, 1.2])
        x_min, x_max = -3.75, 3.75
        scope_w = x_max - x_min
        v_scroll = scope_w / SCOPE_WINDOW_SEC   # Units per second (scrolling right -> left)
        amp = 0.50
        y_center = -1.35
        half_sep_max = 1.05                     # Y_REF = -0.30, Y_LOC = -2.40 initially

        self.scope_opacity = ValueTracker(0.0)
        self.wave_sep = ValueTracker(1.0)       # 1.0 = stacked; 0.0 = overlaid at lock
        self.guides_opacity = ValueTracker(0.0)
        self.offset_opacity = ValueTracker(0.0)

        xs = np.linspace(x_min, x_max, 140)

        def _tail_relax_factor(t_now: float) -> float:
            # Keeps authentic oscilloscope history through 18.0s, then smoothly
            # relaxes residual left-tail history so the full traces overlay cleanly at 18.4s.
            if t_now <= 18.0:
                return 1.0
            if t_now >= CORR_END_T:
                return 0.0
            return 1.0 - smoothstep01((t_now - 18.0) / (CORR_END_T - 18.0))

        def _eval_wave_points(t_now: float, y_base: float, is_local: bool) -> list[np.ndarray]:
            taus = t_now - (x_max - xs) / v_scroll
            relax = _tail_relax_factor(t_now) if is_local else 0.0
            pts = []
            for x_val, tau in zip(xs, taus):
                phase = TAU * SCOPE_FREQ_HZ * tau
                if is_local:
                    err = phase_error_cycles(float(tau)) * relax
                    phase -= TAU * err
                y_val = y_base + amp * math.sin(phase)
                pts.append(np.array([float(x_val), y_val, 0.0]))
            return pts

        # Reference wave (AMBER, SERVER)
        def _make_ref_wave() -> VGroup:
            op = self.scope_opacity.get_value()
            if op <= 1e-3:
                return VGroup()
            t_now = self.sim_time.get_value()
            y_ref = y_center + half_sep_max * self.wave_sep.get_value()
            pts = _eval_wave_points(t_now, y_ref, is_local=False)
            curve = VMobject()
            curve.set_points_smoothly(pts)
            curve.set_stroke(color=AMBER, width=3.2, opacity=op)
            return make_glow(curve, color=AMBER, layers=3, width_step=4.2, max_opacity=0.26 * op)

        # Local crystal wave (CYAN, YOU)
        def _make_loc_wave() -> VGroup:
            op = self.scope_opacity.get_value()
            if op <= 1e-3:
                return VGroup()
            t_now = self.sim_time.get_value()
            y_loc = y_center - half_sep_max * self.wave_sep.get_value()
            pts = _eval_wave_points(t_now, y_loc, is_local=True)
            curve = VMobject()
            curve.set_points_smoothly(pts)
            curve.set_stroke(color=CYAN, width=3.2, opacity=op)
            return make_glow(curve, color=CYAN, layers=3, width_step=4.2, max_opacity=0.26 * op)

        # Faint baselines & left-edge trace tags (part of scope diagram)
        def _make_scope_chrome() -> VGroup:
            op = self.scope_opacity.get_value()
            if op <= 1e-3:
                return VGroup()
            sep = self.wave_sep.get_value()
            y_ref = y_center + half_sep_max * sep
            y_loc = y_center - half_sep_max * sep
            b_ref = Line(
                np.array([x_min, y_ref, 0.0]), np.array([x_max, y_ref, 0.0]),
                stroke_color=AMBER, stroke_width=1.0, stroke_opacity=0.18 * op,
            )
            b_loc = Line(
                np.array([x_min, y_loc, 0.0]), np.array([x_max, y_loc, 0.0]),
                stroke_color=CYAN, stroke_width=1.0, stroke_opacity=0.18 * op,
            )
            tag_srv = make_label("SERVER", font_size=28, color=AMBER, opacity=0.85 * op)
            tag_srv.align_to(np.array([x_min, 0.0, 0.0]), LEFT)
            tag_srv.set_y(y_ref + amp + 0.24)

            tag_you = make_label("YOU", font_size=28, color=CYAN, opacity=0.85 * op)
            tag_you.align_to(np.array([x_min, 0.0, 0.0]), LEFT)
            if sep > 0.25:
                tag_you.set_y(y_loc + amp + 0.24)
            else:
                # When overlaid, sit neatly below the shared trace so tags never collide
                tag_you.set_y(y_loc - amp - 0.26)
            return VGroup(b_ref, b_loc, tag_srv, tag_you)

        # Faint vertical crest alignment guides + bracket between active crest pair
        def _make_crest_guides() -> VGroup:
            g_op = self.guides_opacity.get_value()
            if g_op <= 1e-3:
                return VGroup()
            t_now = self.sim_time.get_value()
            sep = self.wave_sep.get_value()
            y_ref = y_center + half_sep_max * sep
            y_loc = y_center - half_sep_max * sep
            y_top = y_ref + amp + 0.14
            y_bot = y_loc - amp - 0.14

            grp = VGroup()
            # Find reference crests: sin(2*pi*f*tau) == 1 => tau = (k + 0.25) / f
            tau_min = t_now - SCOPE_WINDOW_SEC
            k_start = math.floor(SCOPE_FREQ_HZ * tau_min - 0.25)
            k_end = math.ceil(SCOPE_FREQ_HZ * t_now - 0.25)

            crest_xs = []
            for k in range(k_start, k_end + 1):
                tau_c = (k + 0.25) / SCOPE_FREQ_HZ
                xc = x_max - v_scroll * (t_now - tau_c)
                if x_min + 0.15 <= xc <= x_max - 0.15:
                    crest_xs.append((xc, tau_c))
                    grp.add(
                        DashedLine(
                            np.array([xc, y_top, 0.0]),
                            np.array([xc, y_bot, 0.0]),
                            dash_length=0.10,
                            stroke_color=AMBER,
                            stroke_width=1.2,
                            stroke_opacity=0.28 * g_op,
                        )
                    )

            # Highlight bracket between the newest readable reference crest and its local partner
            err_now = phase_error_cycles(t_now) * _tail_relax_factor(t_now)
            wavelength = v_scroll / SCOPE_FREQ_HZ
            dx_err = err_now * wavelength
            if abs(dx_err) > 0.03 and crest_xs:
                # Choose the crest closest to x = +0.8 so the bracket stays near the newest region
                xc_ref, tau_c = min(crest_xs, key=lambda pair: abs(pair[0] - 0.8))
                err_here = phase_error_cycles(tau_c) * _tail_relax_factor(t_now)
                xc_loc = float(np.clip(xc_ref + err_here * wavelength, x_min + 0.15, x_max - 0.15))
                if abs(xc_loc - xc_ref) > 0.03:
                    y_br = y_center + 0.30
                    br = build_horizontal_bracket(min(xc_ref, xc_loc), max(xc_ref, xc_loc), y_br, tick_h=0.10)
                    br.set_stroke(color=AMBER, width=2.4, opacity=0.90 * g_op)
                    loc_guide = DashedLine(
                        np.array([xc_loc, y_br, 0.0]),
                        np.array([xc_loc, y_loc + amp, 0.0]),
                        dash_length=0.08,
                        stroke_color=CYAN,
                        stroke_width=1.4,
                        stroke_opacity=0.55 * g_op,
                    )
                    grp.add(loc_guide, br)
            return grp

        # Live OFFSET readout synced directly to phase_error_cycles(t)
        def _make_offset_readout() -> VGroup:
            o_op = self.offset_opacity.get_value()
            if o_op <= 1e-3:
                return VGroup()
            t_now = self.sim_time.get_value()
            err = phase_error_cycles(t_now)
            ms_val = OFFSET_MS * (err / INITIAL_PHASE_ERROR_CYCLES)
            if abs(ms_val) < 0.05:
                ms_str = "0.0 ms"
            elif ms_val > 0:
                ms_str = f"+{ms_val:.1f} ms"
            else:
                ms_str = f"{ms_val:.1f} ms"

            txt = make_label(f"OFFSET {ms_str}", font_size=34, color=WHITE_TEXT, opacity=o_op)
            pill = RoundedRectangle(
                width=txt.width + 0.36, height=txt.height + 0.22, corner_radius=0.09,
                stroke_color=AMBER, stroke_width=1.4, stroke_opacity=0.55 * o_op,
                fill_color=BG_COLOR, fill_opacity=0.88 * o_op,
            )
            box = VGroup(pill, txt).move_to(np.array([0.0, y_center - 0.05, 0.0]))
            return box

        # Map nodes pulse with the crests of the two waves (optional visual tie-in)
        self.map_crest_pulse_op = ValueTracker(0.0)

        def _make_map_crest_pulses() -> VGroup:
            m_op = self.map_crest_pulse_op.get_value()
            if m_op <= 1e-3:
                return VGroup()
            t_now = self.sim_time.get_value()
            # Sharp crest pulse on local wave -> YOU node (cyan)
            loc_phase = TAU * (SCOPE_FREQ_HZ * t_now - phase_error_cycles(t_now))
            loc_p = max(0.0, math.sin(loc_phase)) ** 6
            # Sharp crest pulse on reference wave -> SERVER node (amber)
            ref_phase = TAU * (SCOPE_FREQ_HZ * t_now)
            ref_p = max(0.0, math.sin(ref_phase)) ** 6

            r_you = Circle(
                radius=0.09 + 0.26 * (1.0 - loc_p * 0.4),
                stroke_color=CYAN, stroke_width=2.5, stroke_opacity=0.85 * loc_p * m_op,
            ).move_to(self.city_dots[CLIENT_CITY].get_center())
            r_srv = Circle(
                radius=0.09 + 0.26 * (1.0 - ref_p * 0.4),
                stroke_color=AMBER, stroke_width=2.5, stroke_opacity=0.85 * ref_p * m_op,
            ).move_to(self.city_dots[SERVER_CITY].get_center())
            return VGroup(r_you, r_srv)

        scope_chrome = always_redraw(_make_scope_chrome)
        crest_guides = always_redraw(_make_crest_guides)
        ref_wave = always_redraw(_make_ref_wave)
        loc_wave = always_redraw(_make_loc_wave)
        offset_readout = always_redraw(_make_offset_readout)
        map_crest_pulses = always_redraw(_make_map_crest_pulses)

        self.add(scope_chrome, crest_guides, ref_wave, loc_wave, offset_readout, map_crest_pulses)

        # 15.0 - 15.6s: Beat 4 bar & diagram fade out; scope traces & offset readout fade in
        self.play(
            FadeOut(self.beat4_group),
            FadeOut(self.diagram_all),
            FadeOut(self.map_mid_marker),
            self.map_amber_opacity.animate.set_value(0.0),
            self.scope_opacity.animate.set_value(1.0),
            self.guides_opacity.animate.set_value(1.0),
            self.offset_opacity.animate.set_value(1.0),
            self.map_crest_pulse_op.animate.set_value(1.0),
            run_time=0.6,
            rate_func=smooth,
        )
        self.remove(self.amber_map_arc)

        # Build UP-arrow "FASTER" and DOWN-arrow "SLOWER" indicators using Triangle primitives
        indicator_pos = np.array([0.0, -3.72, 0.0])

        up_arrow = Triangle(color=CYAN, fill_color=CYAN, fill_opacity=1.0, stroke_width=0.0)
        up_arrow.scale(0.16)
        lbl_faster = make_label("FASTER", font_size=36, color=CYAN)
        faster_ind = VGroup(up_arrow, lbl_faster).arrange(RIGHT, buff=0.18).move_to(indicator_pos)

        down_arrow = Triangle(color=AMBER, fill_color=AMBER, fill_opacity=1.0, stroke_width=0.0)
        down_arrow.scale(0.16).rotate(PI)
        lbl_slower = make_label("SLOWER", font_size=36, color=AMBER)
        slower_ind = VGroup(down_arrow, lbl_slower).arrange(RIGHT, buff=0.18).move_to(indicator_pos)

        # Find exact overshoot trough time where d(phase_error)/dt flips from <0 (FASTER) to >0 (SLOWER)
        ts_grid = np.linspace(CORR_START_T + 0.1, CORR_END_T - 0.1, 400)
        errs_grid = [phase_error_cycles(float(tv)) for tv in ts_grid]
        t_switch = float(ts_grid[int(np.argmin(errs_grid))])  # ~17.31s

        # 15.6 - t_switch: Crystal speeds up (tighter cycles on right); FASTER indicator active
        dur_faster = t_switch - CORR_START_T
        self.play(FadeIn(faster_ind, shift=UP * 0.12), run_time=0.25, rate_func=smooth)
        self.wait(max(0.0, dur_faster - 0.25))

        # t_switch - 18.4s: Overshoot -> crystal slows down (wider cycles on right); SLOWER indicator
        dur_slower = CORR_END_T - t_switch
        self.play(
            FadeOut(faster_ind, shift=DOWN * 0.10),
            FadeIn(slower_ind, shift=DOWN * 0.10),
            run_time=0.25,
            rate_func=smooth,
        )
        self.wait(max(0.0, dur_slower - 0.25))

        # 18.4 - 18.78s: Exact phase lock! Pulse ring flashes, waves overlay cleanly, readouts fade
        lock_ring_core = Circle(radius=0.15, stroke_color=CYAN, stroke_width=3.2).move_to(
            np.array([0.0, y_center, 0.0])
        )
        lock_ring = make_glow(lock_ring_core, color=CYAN, layers=3, width_step=4.5, max_opacity=0.28)
        self.add(lock_ring)

        self.play(
            self.wave_sep.animate.set_value(0.0),
            self.guides_opacity.animate.set_value(0.0),
            self.offset_opacity.animate.set_value(0.0),
            FadeOut(slower_ind, shift=DOWN * 0.08),
            lock_ring.animate.scale(9.5).set_stroke(opacity=0.0),
            run_time=0.38,
            rate_func=smooth,
        )
        self.remove(lock_ring)

        # 18.78 - 19.0s: Calm, steady hold in perfect unison
        self.wait(0.22)